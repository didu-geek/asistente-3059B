import threading
import traceback

from psycopg.types.json import Jsonb

from . import bd, embeddings, fuentes
from .analizador import analizar_codigo, analizar_documento
from .config import MODELO_EMBEDDINGS
from .texto import tokenizar

_en_proceso: set[int] = set()
_candado = threading.Lock()
LOTE = 64


def registrar(sistema_id: int, origen: str, ubicacion: str, rama: str | None, ruta_docs: str | None):
    with bd.conectar() as con:
        con.execute(
            """INSERT INTO ia.sistemas (id, origen, ubicacion, rama, ruta_docs, estado, progreso, mensaje)
               VALUES (%s, %s, %s, %s, %s, 'pendiente', 0, NULL)
               ON CONFLICT (id) DO UPDATE SET origen = EXCLUDED.origen, ubicacion = EXCLUDED.ubicacion,
                 rama = EXCLUDED.rama, ruta_docs = EXCLUDED.ruta_docs, estado = 'pendiente',
                 progreso = 0, mensaje = NULL, actualizado = now()""",
            (sistema_id, origen, ubicacion, rama or None, ruta_docs or None))


def iniciar(sistema_id: int) -> bool:
    with _candado:
        if sistema_id in _en_proceso:
            return False
        _en_proceso.add(sistema_id)
    threading.Thread(target=_ejecutar, args=(sistema_id,), daemon=True).start()
    return True


def _estado(sistema_id: int, **campos):
    asignaciones = ", ".join(f"{k} = %s" for k in campos)
    valores = [Jsonb(v) if isinstance(v, dict) else v for v in campos.values()]
    with bd.conectar() as con:
        con.execute(f"UPDATE ia.sistemas SET {asignaciones}, actualizado = now() WHERE id = %s",
                    (*valores, sistema_id))


def carpetas(sistema: dict):
    """Carpeta raíz del código y carpeta extra de documentos de un sistema ya registrado."""
    if sistema["origen"] == "git":
        raiz = fuentes.CARPETA_REPOS / str(sistema["id"])
    else:
        raiz = fuentes.carpeta_local(sistema["ubicacion"])
    docs = fuentes.carpeta_local(sistema["ruta_docs"]) if sistema.get("ruta_docs") else None
    return raiz, docs


def _ejecutar(sistema_id: int):
    try:
        _indexar(sistema_id)
    except Exception as e:
        traceback.print_exc()
        _estado(sistema_id, estado="error", mensaje=str(e)[:500])
    finally:
        with _candado:
            _en_proceso.discard(sistema_id)


def _indexar(sistema_id: int):
    with bd.conectar() as con:
        fila = con.execute("SELECT id, origen, ubicacion, rama, ruta_docs, modelo FROM ia.sistemas WHERE id = %s",
                           (sistema_id,)).fetchone()
    sistema = dict(zip(["id", "origen", "ubicacion", "rama", "ruta_docs", "modelo"], fila))
    _estado(sistema_id, estado="indexando", progreso=0, mensaje="Obteniendo el código")

    commit = None
    if sistema["origen"] == "git":
        raiz, commit = fuentes.preparar_repositorio(sistema_id, sistema["ubicacion"], sistema["rama"])
    else:
        raiz = fuentes.carpeta_local(sistema["ubicacion"])
    docs = fuentes.carpeta_local(sistema["ruta_docs"]) if sistema["ruta_docs"] else None
    archivos = fuentes.inventario(raiz, docs)
    if not any(tipo == "codigo" for _, tipo in archivos.values()):
        raise fuentes.ErrorFuente("No se encontraron archivos .cs ni .php en el proyecto")

    usar_modelo = embeddings.cargar_modelo() is not None
    if usar_modelo:
        dim_bd = bd.dimension_embedding()
        dim_modelo = embeddings.codificar(["prueba"]).shape[1]
        if dim_bd and dim_modelo != dim_bd:
            raise ValueError(f"El modelo genera vectores de {dim_modelo} dimensiones y la columna "
                             f"ia.fragmentos.embedding es vector({dim_bd}). Ajusta sql/esquema.sql.")

    with bd.conectar() as con:
        previos = dict(con.execute("SELECT ruta, hash FROM ia.archivos WHERE sistema_id = %s",
                                   (sistema_id,)).fetchall())
        # Si cambió el modelo hay que recalcular todo
        if sistema["modelo"] != (MODELO_EMBEDDINGS if usar_modelo else None):
            previos = {}
            con.execute("DELETE FROM ia.fragmentos WHERE sistema_id = %s", (sistema_id,))
            con.execute("DELETE FROM ia.archivos WHERE sistema_id = %s", (sistema_id,))

    hashes = {ruta: fuentes.hash_archivo(p) for ruta, (p, _) in archivos.items()}
    eliminados = [r for r in previos if r not in archivos]
    pendientes = [r for r in archivos if previos.get(r) != hashes[r]]
    sin_cambios = len(archivos) - len(pendientes)

    with bd.conectar() as con:
        for ruta in eliminados + [r for r in pendientes if r in previos]:
            con.execute("DELETE FROM ia.fragmentos WHERE sistema_id = %s AND archivo = %s", (sistema_id, ruta))
            con.execute("DELETE FROM ia.archivos WHERE sistema_id = %s AND ruta = %s", (sistema_id, ruta))

    errores = []
    for i in range(0, len(pendientes), LOTE):
        lote = pendientes[i:i + LOTE]
        fragmentos, procesados = [], []
        for ruta in lote:
            ruta_abs, tipo = archivos[ruta]
            try:
                if tipo == "codigo":
                    fragmentos += analizar_codigo(ruta, ruta_abs.read_bytes())
                else:
                    fragmentos += analizar_documento(ruta, ruta_abs)
                procesados.append(ruta)
            except Exception as e:
                errores.append(f"{ruta}: {e}")
        vectores = embeddings.codificar([embeddings.texto_para_embedding(f) for f in fragmentos]) \
            if usar_modelo and fragmentos else None
        _guardar(sistema_id, fragmentos, vectores, [(r, archivos[r][1], hashes[r]) for r in procesados])
        avance = int(100 * min(i + LOTE, len(pendientes)) / max(len(pendientes), 1))
        _estado(sistema_id, progreso=avance, mensaje=f"Procesando archivos ({min(i + LOTE, len(pendientes))} de {len(pendientes)})")

    with bd.conectar() as con:
        resumen = con.execute(
            """SELECT count(*) FILTER (WHERE tipo = 'codigo' AND tipo_simbolo = 'clase'),
                      count(*) FILTER (WHERE tipo = 'codigo' AND tipo_simbolo IN ('metodo', 'funcion')),
                      count(*), array_remove(array_agg(DISTINCT lenguaje) FILTER (WHERE tipo = 'codigo'), NULL)
               FROM ia.fragmentos WHERE sistema_id = %s""", (sistema_id,)).fetchone()
        conteo = dict(con.execute("SELECT tipo, count(*) FROM ia.archivos WHERE sistema_id = %s GROUP BY tipo",
                                  (sistema_id,)).fetchall())
    estadisticas = {
        "archivos_codigo": conteo.get("codigo", 0), "documentos": conteo.get("documento", 0),
        "clases": resumen[0], "metodos": resumen[1], "fragmentos": resumen[2], "lenguajes": sorted(resumen[3]),
        "nuevos_o_modificados": len(pendientes), "sin_cambios": sin_cambios, "eliminados": len(eliminados),
        "commit": commit, "busqueda": "híbrida (léxica + Transformer)" if usar_modelo else "solo léxica",
        "errores": errores[:20],
    }
    mensaje = None if usar_modelo else "No se pudo cargar el modelo de embeddings: solo hay búsqueda léxica"
    _estado(sistema_id, estado="listo", progreso=100, mensaje=mensaje, estadisticas=estadisticas,
            modelo=MODELO_EMBEDDINGS if usar_modelo else None)


def _guardar(sistema_id, fragmentos, vectores, archivos):
    from .busqueda import texto_lexico
    with bd.conectar() as con, con.transaction():
        with con.cursor() as cur:
            cur.executemany(
                """INSERT INTO ia.fragmentos (sistema_id, archivo, frag_id, tipo, lenguaje, espacio, clase, simbolo,
                     tipo_simbolo, linea_inicio, linea_fin, descripcion, dependencias, texto, tokens, embedding)
                   VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,to_tsvector('simple', %s),%s)""",
                [(sistema_id, f.archivo, f.id, f.tipo, f.lenguaje, f.espacio, f.clase, f.simbolo, f.tipo_simbolo,
                  f.linea_inicio, f.linea_fin, f.descripcion, Jsonb(f.dependencias), f.texto,
                  " ".join(tokenizar(texto_lexico(f))), vectores[n] if vectores is not None else None)
                 for n, f in enumerate(fragmentos)])
            cur.executemany(
                "INSERT INTO ia.archivos (sistema_id, ruta, tipo, hash) VALUES (%s,%s,%s,%s) "
                "ON CONFLICT (sistema_id, ruta) DO UPDATE SET hash = EXCLUDED.hash",
                [(sistema_id, r, t, h) for r, t, h in archivos])


def estado(sistema_id: int) -> dict | None:
    with bd.conectar() as con:
        fila = con.execute("SELECT id, origen, ubicacion, rama, ruta_docs, modelo, estado, progreso, mensaje, "
                           "estadisticas, actualizado FROM ia.sistemas WHERE id = %s", (sistema_id,)).fetchone()
    if not fila:
        return None
    campos = ["id", "origen", "ubicacion", "rama", "ruta_docs", "modelo", "estado", "progreso", "mensaje",
              "estadisticas", "actualizado"]
    datos = dict(zip(campos, fila))
    datos["actualizado"] = datos["actualizado"].isoformat()
    return datos


def eliminar(sistema_id: int):
    with bd.conectar() as con:
        con.execute("DELETE FROM ia.sistemas WHERE id = %s", (sistema_id,))
    import shutil
    shutil.rmtree(fuentes.CARPETA_REPOS / str(sistema_id), ignore_errors=True)
