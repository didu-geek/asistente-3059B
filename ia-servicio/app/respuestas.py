from __future__ import annotations

import json
import re
import urllib.request
from collections import OrderedDict

from .analizador import Fragmento
from .busqueda import Indice
from .config import OLLAMA_KEEP_ALIVE, OLLAMA_MODELO, OLLAMA_URL
from .texto import quitar_acentos

UMBRAL_COBERTURA = 0.34
UMBRAL_COSENO = 0.35
# Contexto que se le pasa a Ollama: las mejores fuentes, recortadas.
# Menos texto = menos tokens que leer; num_predict limita lo largo de la respuesta.
LLM_FUENTES = 4
LLM_CARACTERES = 600
LLM_NUM_PREDICT = 260

PREGUNTAS_GENERALES = [
    "¿Cuál es la arquitectura del sistema?",
    "¿Qué componentes acceden a la base de datos?",
    "¿Cómo se validan los datos que captura el usuario?",
    "¿Cómo se maneja la autenticación de usuarios?",
]


def sugerencias(indice) -> list[str]:
    # Preguntas generales más dos sobre las clases con más dependencias del sistema
    clases = arquitectura(indice)["clases"]
    principales = sorted(clases, key=lambda c: -len(c["usa"]) - len(c["metodos"]))[:2]
    return PREGUNTAS_GENERALES + [f"¿Qué hace la clase {c['nombre']}?" for c in principales]


def _intencion(pregunta: str) -> str:
    p = quitar_acentos(pregunta.lower())
    if re.search(r"arquitectura|estructura|componentes del sistema|modulos|capas", p):
        return "arquitectura"
    if re.search(r"proceso|flujo|pasos|como funciona|como se", p):
        return "proceso"
    return "general"


def _fuente(f: Fragmento, puntaje: float, detalle: dict) -> dict:
    return {
        "cita": f.cita(), "tipo": f.tipo, "archivo": f.archivo, "lenguaje": f.lenguaje,
        "linea_inicio": f.linea_inicio, "linea_fin": f.linea_fin,
        "simbolo": f"{f.clase}.{f.simbolo}" if f.tipo == "codigo" and f.clase and f.clase != f.simbolo else f.simbolo,
        "fragmento": f.texto[:900], "relevancia": round(puntaje, 4), "detalle": detalle,
    }


def _pasos_documento(f: Fragmento) -> list[str]:
    return [re.sub(r"^\s*(\d+[.)]|[-*])\s*", "", l).strip()
            for l in f.texto.split("\n") if re.match(r"^\s*(\d+[.)]|[-*])\s+", l)]


def _pasos_codigo(f: Fragmento, clases: set[str]) -> list[str]:
    pasos = []
    for linea in f.texto.split("\n")[1:]:
        l = linea.strip()
        if re.match(r"(if|foreach|for|while)\b", l):
            pasos.append(f"Evalúa: {l.rstrip('{').strip()}")
        elif l.startswith("throw"):
            pasos.append(f"Si no se cumple, lanza error: {l.rstrip(';')}")
        elif l.startswith("return") and len(pasos) > 0:
            pasos.append(f"Regresa: {l[6:].strip().rstrip(';')}")
        else:
            for obj, met in re.findall(r"([\w$>-]+)[.:>-]+(\w+)\s*\(", l):
                if met[0].isupper() or obj.lstrip("_$").lower() in {c.lower() for c in clases} or obj.startswith(("_", "$this")):
                    pasos.append(f"Llama a {obj.lstrip('_$')}.{met}()")
                    break
    vistos, unicos = set(), []
    for p in pasos:
        if p not in vistos:
            vistos.add(p); unicos.append(p)
    return unicos[:10]


def _nombre(f: Fragmento) -> str:
    return f"{f.clase}.{f.simbolo}" if f.tipo_simbolo == "metodo" and f.clase else (f.clase or f.simbolo)


def _primera_frase(texto: str) -> str:
    plano = re.sub(r"(?m)^\s*(\d+[.)]|[-*])\s+", "", texto).replace("\n", " ").strip()
    frases, salida = re.split(r"(?<=[.!?])\s+", plano), ""
    for f in frases:
        salida = f"{salida} {f}".strip()
        if len(salida) > 60:
            break
    return salida[:300]


def arquitectura(indice: Indice) -> dict:
    # Solo cambia cuando se reindexa el sistema, así que se calcula una vez
    return indice.en_cache("arquitectura", lambda: _calcular_arquitectura(indice))


def _calcular_arquitectura(indice: Indice) -> dict:
    clases = OrderedDict()
    for f in indice.fragmentos:
        if f.tipo == "codigo" and f.tipo_simbolo == "clase":
            clases[f.clase] = {"nombre": f.clase, "archivo": f.archivo, "lenguaje": f.lenguaje,
                               "descripcion": f.descripcion, "lineas": f"{f.linea_inicio}-{f.linea_fin}", "modulo": f.espacio,
                               "metodos": [], "usa": set()}
    # Antes se buscaba cada clase con una expresión regular dentro de cada método (miles x miles).
    # Ahora se sacan las palabras del método una vez y se cruzan con los nombres de clase.
    simples = {c for c in clases if re.fullmatch(r"\w+", c)}
    raras = [c for c in clases if c not in simples]
    for f in indice.fragmentos:
        if f.tipo == "codigo" and f.tipo_simbolo == "metodo" and f.clase in clases:
            clases[f.clase]["metodos"].append(f.simbolo)
            usadas = simples.intersection(re.findall(r"\w+", f.texto))
            usadas |= {c for c in raras if re.search(rf"\b{re.escape(c)}\b", f.texto)}
            usadas.discard(f.clase)
            clases[f.clase]["usa"] |= usadas
    for c in clases.values():
        c["usa"] = sorted(c["usa"])
        c["modulo"] = c["modulo"] or (c["archivo"].rsplit("/", 1)[0] if "/" in c["archivo"] else "(raíz)")
    lenguajes = sorted({c["lenguaje"] for c in clases.values()})
    archivos = sorted({f.archivo for f in indice.fragmentos if f.tipo == "codigo"})
    docs = sorted({f.archivo for f in indice.fragmentos if f.tipo == "documento"})
    return {"lenguajes": lenguajes, "archivos_codigo": len(archivos), "documentos": len(docs),
            "clases": list(clases.values())}


def _redactar_con_llm(pregunta: str, fuentes: list[dict]) -> str | None:
    modelo = OLLAMA_MODELO
    if not modelo:
        return None
    contexto = "\n\n".join(f"[{i+1}] {s['cita']}\n{s['fragmento'][:LLM_CARACTERES]}"
                             for i, s in enumerate(fuentes[:LLM_FUENTES]))
    prompt = ("Eres un asistente que explica sistemas de software. Responde en español, en un solo párrafo "
              "de máximo 4 oraciones, usando SOLO las fuentes. Cita las fuentes como [1], [2]. "
              "Si las fuentes no bastan, dilo.\n\n"
              f"Fuentes:\n{contexto}\n\nPregunta: {pregunta}\nRespuesta:")
    try:
        req = urllib.request.Request(
            OLLAMA_URL + "/api/generate",
            data=json.dumps({"model": modelo, "prompt": prompt, "stream": False, "keep_alive": OLLAMA_KEEP_ALIVE,
                             "options": {"temperature": 0.1, "num_predict": LLM_NUM_PREDICT}}).encode(),
            headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=120) as r:
            datos = json.loads(r.read())
        texto = datos["response"].strip()
        # Si se cortó por num_predict, se deja hasta la última oración completa
        if datos.get("done_reason") == "length" and "." in texto:
            texto = texto[:texto.rfind(".") + 1]
        return texto
    except Exception as e:
        print(f"[respuestas] Ollama no disponible: {e}")
        return None


def responder(indice: Indice, pregunta: str, k: int = 6) -> dict:
    pregunta = (pregunta or "").strip()
    base = {"pregunta": pregunta, "modo_busqueda": indice.modo, "generado_por": "extractivo",
            "resumen": "", "componentes": [], "pasos": [], "fuentes": []}
    if not pregunta:
        return {**base, "estado": "vacia", "resumen": "Escribe una pregunta o elige una de las sugeridas."}

    resultados = indice.buscar(pregunta, k=k)
    cobertura = indice.cobertura(pregunta)
    max_cos = max((d.get("coseno", 0) for _, _, d in resultados), default=0)
    if not resultados or (cobertura < UMBRAL_COBERTURA and max_cos < UMBRAL_COSENO):
        return {**base, "estado": "fuera_de_alcance",
                "resumen": "La pregunta parece salir del alcance de las fuentes cargadas: no encontré "
                           "código ni documentación relacionados. Reformúlala con términos del sistema.",
                "diagnostico": {"cobertura_lexica": round(cobertura, 2), "coseno_maximo": round(max_cos, 3)}}

    intencion = _intencion(pregunta)
    codigo = [r for r in resultados if r[0].tipo == "codigo"]
    docs = [r for r in resultados if r[0].tipo == "documento"]
    fuentes = [_fuente(*r) for r in resultados]
    todas_clases = indice.en_cache("clases", lambda: {f.clase for f in indice.fragmentos if f.clase})
    descripciones = indice.en_cache("descripciones", lambda: {
        f.clase: f.descripcion for f in reversed(indice.fragmentos) if f.clase and f.tipo_simbolo == "clase"})

    componentes = OrderedDict()
    for f, puntaje, _ in codigo:
        if f.clase and f.clase not in componentes and puntaje >= 0.5 * codigo[0][1]:
            desc = descripciones.get(f.clase, "")
            componentes[f.clase] = {"nombre": f.clase, "archivo": f.archivo,
                                    "lenguaje": f.lenguaje, "descripcion": desc}

    partes, pasos = [], []
    if intencion == "arquitectura":
        a = arquitectura(indice)
        modulos = OrderedDict()
        for c in a["clases"]:
            modulos.setdefault(c["modulo"], []).append(c["nombre"])
        partes.append(f"El sistema está escrito en {', '.join(a['lenguajes'])} y tiene "
                      f"{a['archivos_codigo']} archivos de código con {len(a['clases'])} clases, "
                      f"más {a['documentos']} documentos técnicos.")
        principales = sorted(modulos.items(), key=lambda m: -len(m[1]))[:8]
        partes.append("Módulos principales: " + "; ".join(
            f"{m} ({len(cs)} clases: {', '.join(cs[:4])}{'…' if len(cs) > 4 else ''})" for m, cs in principales) + ".")
        if len(modulos) > 8:
            partes.append(f"Hay {len(modulos) - 8} módulos más; consulta la vista Código fuente para verlos todos.")
        relaciones = sorted((c for c in a["clases"] if c["usa"]), key=lambda c: -len(c["usa"]))[:15]
        pasos = [f"Dependencia: {c['nombre']} → {', '.join(c['usa'][:8])}" for c in relaciones]
        mas_conectadas = sorted(a["clases"], key=lambda c: -len(c["usa"]) - len(c["metodos"]))[:12]
        componentes = OrderedDict((c["nombre"], {k: c[k] for k in ("nombre", "archivo", "lenguaje", "descripcion")})
                                  for c in mas_conectadas)
    else:
        principal = codigo[0][0] if codigo else None
        if principal:
            texto = f"Lo encontré implementado principalmente en `{_nombre(principal)}` ({principal.cita()})"
            partes.append(texto + (f": {principal.descripcion}" if principal.descripcion else "."))
            tope = codigo[0][1]
            for f, puntaje, _ in codigo[1:4]:
                if f.descripcion and f.clase != principal.clase and puntaje >= 0.6 * tope:
                    partes.append(f"También interviene `{_nombre(f)}` ({f.cita()}): {f.descripcion}")
                    break
        if docs:
            d = docs[0][0]
            partes.append(f"La documentación lo describe en «{d.simbolo}» ({d.archivo}): {_primera_frase(d.texto)}")
        if intencion == "proceso" or principal and principal.tipo_simbolo == "metodo":
            if docs and _pasos_documento(docs[0][0]):
                pasos += [f"Según la documentación: {p}" for p in _pasos_documento(docs[0][0])]
            metodo = None
            if principal:
                metodo = principal if principal.tipo_simbolo == "metodo" else next(
                    (f for f, _, _ in indice.buscar(pregunta, k=30, filtro="codigo")
                     if f.tipo_simbolo == "metodo" and f.clase == principal.clase), None)
            if metodo:
                pasos += [f"Según el código ({_nombre(metodo)}): {p}" for p in _pasos_codigo(metodo, todas_clases)]
        componentes = OrderedDict(list(componentes.items())[:3])

    resumen = " ".join(partes)
    llm = _redactar_con_llm(pregunta, fuentes)
    return {**base, "estado": "ok", "intencion": intencion,
            "resumen": llm or resumen,
            "generado_por": f"ollama:{OLLAMA_MODELO}" if llm else "extractivo",
            "componentes": list(componentes.values()), "pasos": pasos, "fuentes": fuentes}
