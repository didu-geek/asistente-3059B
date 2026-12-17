import threading

from fastapi import Depends, FastAPI, Header, HTTPException
from pydantic import BaseModel, Field

from . import bd, discrepancias, embeddings, indexador, respuestas
from .busqueda import Indice
from .config import IA_API_KEY, MODELO_EMBEDDINGS
from .fuentes import ErrorFuente, resolver_archivo

app = FastAPI(title="Servicio de IA - Asistente de documentación y código", version="2.0.0")


def verificar_clave(x_api_key: str = Header(default="")):
    if IA_API_KEY and x_api_key != IA_API_KEY:
        raise HTTPException(401, "Clave de API inválida")


class SolicitudIndexar(BaseModel):
    origen: str = Field(pattern="^(git|local)$")
    ubicacion: str = Field(min_length=1)
    rama: str | None = None
    ruta_docs: str | None = None


class SolicitudPregunta(BaseModel):
    pregunta: str = ""


@app.on_event("startup")
def iniciar():
    bd.crear_esquema()
    # Se deja todo listo en segundo plano para que la primera petición no espere
    threading.Thread(target=_precargar, daemon=True).start()


def _precargar():
    try:
        embeddings.cargar_modelo()
        with bd.conectar() as con:
            ids = [f[0] for f in con.execute("SELECT id FROM ia.sistemas WHERE estado = 'listo'").fetchall()]
        for sistema_id in ids:
            indice = Indice(sistema_id)
            respuestas.sugerencias(indice)
            discrepancias.detectar(indice)
        print(f"[inicio] Modelo y {len(ids)} sistemas precargados", flush=True)
    except Exception as e:
        print(f"[inicio] No se pudo precargar: {e}", flush=True)


def _listo(sistema_id: int) -> dict:
    datos = indexador.estado(sistema_id)
    if not datos:
        raise HTTPException(404, "El sistema no ha sido indexado")
    if datos["estado"] != "listo" and not datos["estadisticas"]:
        raise HTTPException(409, "El sistema todavía se está indexando")
    return datos


@app.get("/salud")
def salud():
    return {"estado": "ok", "modelo": MODELO_EMBEDDINGS}


@app.post("/sistemas/{sistema_id}/indexar", status_code=202, dependencies=[Depends(verificar_clave)])
def indexar(sistema_id: int, s: SolicitudIndexar):
    actual = indexador.estado(sistema_id)
    if actual and actual["estado"] == "indexando":
        raise HTTPException(409, "Ya hay una indexación en curso para este sistema")
    indexador.registrar(sistema_id, s.origen, s.ubicacion.strip(), s.rama, s.ruta_docs)
    indexador.iniciar(sistema_id)
    return indexador.estado(sistema_id)


@app.get("/sistemas/{sistema_id}/estado", dependencies=[Depends(verificar_clave)])
def estado(sistema_id: int):
    datos = indexador.estado(sistema_id)
    if not datos:
        raise HTTPException(404, "El sistema no ha sido indexado")
    return datos


@app.delete("/sistemas/{sistema_id}", dependencies=[Depends(verificar_clave)])
def eliminar(sistema_id: int):
    indexador.eliminar(sistema_id)
    return {"eliminado": sistema_id}


@app.post("/sistemas/{sistema_id}/preguntar", dependencies=[Depends(verificar_clave)])
def preguntar(sistema_id: int, p: SolicitudPregunta):
    _listo(sistema_id)
    return respuestas.responder(Indice(sistema_id), p.pregunta)


@app.get("/sistemas/{sistema_id}/sugerencias", dependencies=[Depends(verificar_clave)])
def sugerencias(sistema_id: int):
    _listo(sistema_id)
    return respuestas.sugerencias(Indice(sistema_id))


@app.get("/sistemas/{sistema_id}/documentos", dependencies=[Depends(verificar_clave)])
def documentos(sistema_id: int):
    _listo(sistema_id)
    salida = {}
    for f in Indice(sistema_id).fragmentos:
        if f.tipo == "documento":
            d = salida.setdefault(f.archivo, {"nombre": f.archivo, "tipo": f.lenguaje, "secciones": [], "descripcion": ""})
            if f.simbolo not in d["secciones"]:
                d["secciones"].append(f.simbolo)
            if not d["descripcion"]:
                d["descripcion"] = respuestas._primera_frase(f.texto)[:160]
    return list(salida.values())


@app.get("/sistemas/{sistema_id}/codigo", dependencies=[Depends(verificar_clave)])
def codigo(sistema_id: int):
    _listo(sistema_id)
    salida = {}
    for f in Indice(sistema_id).fragmentos:
        if f.tipo == "codigo":
            a = salida.setdefault(f.archivo, {"nombre": f.archivo, "lenguaje": f.lenguaje, "espacio": f.espacio,
                                              "clases": [], "metodos": [], "responsabilidad": ""})
            if f.tipo_simbolo == "clase":
                a["clases"].append(f.clase)
                a["responsabilidad"] = (a["responsabilidad"] + " " + f.descripcion).strip()
            elif f.tipo_simbolo in ("metodo", "funcion"):
                a["metodos"].append(f"{f.clase}.{f.simbolo}" if f.clase else f.simbolo)
    return list(salida.values())


@app.get("/sistemas/{sistema_id}/arquitectura", dependencies=[Depends(verificar_clave)])
def arquitectura(sistema_id: int):
    _listo(sistema_id)
    return respuestas.arquitectura(Indice(sistema_id))


@app.get("/sistemas/{sistema_id}/discrepancias", dependencies=[Depends(verificar_clave)])
def ver_discrepancias(sistema_id: int):
    _listo(sistema_id)
    return discrepancias.detectar(Indice(sistema_id))


@app.get("/sistemas/{sistema_id}/archivo", dependencies=[Depends(verificar_clave)])
def ver_archivo(sistema_id: int, ruta: str):
    datos = _listo(sistema_id)
    try:
        raiz, docs = indexador.carpetas(datos)
    except ErrorFuente as e:
        raise HTTPException(404, str(e))
    destino = resolver_archivo(raiz, docs, ruta)
    if destino is None:
        raise HTTPException(404, "Archivo no disponible")
    if destino.suffix.lower() in (".pdf", ".docx"):
        return {"ruta": ruta, "contenido": "(vista previa no disponible para este formato)"}
    return {"ruta": ruta, "contenido": destino.read_text(encoding="utf-8", errors="replace")}
