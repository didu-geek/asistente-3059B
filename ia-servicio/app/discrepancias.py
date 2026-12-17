from __future__ import annotations

import re

from .busqueda import Indice
from .texto import tokenizar

MAXIMO_HALLAZGOS = 300
RE_IDENTIFICADOR = re.compile(r"`([A-Za-z_]\w*)`|\b([A-Z][a-z0-9]+(?:[A-Z][a-z0-9]+)+)\b")


def _numeros_documento(texto: str) -> list[tuple[str, set[float]]]:
    texto = re.sub(r"(?m)^\s*\d+[.)]\s", " ", texto)  # quita numeración de listas
    salida = []
    texto = re.sub(r"\bv?\d+\.\d+(\.\d+)+\b|\bv?\d+\.\d+(?!\s*%)", " ", texto)  # versiones
    for m in re.finditer(r"(\d{1,3}(?:,\d{3})+|\d+(?:\.\d+)?)\s*(%|por ciento)?", texto):
        valor = float(m.group(1).replace(",", ""))
        equivalentes = {valor}
        if m.group(2):
            equivalentes.add(round(valor / 100, 6))
        salida.append((m.group(0).strip(), equivalentes))
    return salida


def _numeros_codigo(texto: str) -> set[float]:
    sin_comentarios = re.sub(r"//.*|/\*[\s\S]*?\*/|#.*", " ", texto)
    nums = set()
    for n in re.findall(r"(?<![\w.])(\d+(?:\.\d+)?)[mMdDfF]?\b", sin_comentarios):
        v = float(n)
        nums |= {v, round(v * 100, 6)} if v < 1 else {v}
    return nums


def _ultima_parte(nombre: str) -> str:
    partes = re.findall(r"[A-Z][a-z0-9]+", nombre)
    return partes[-1] if partes else nombre


def detectar(indice: Indice) -> dict:
    # El resultado solo cambia al reindexar, así que se calcula una vez por sistema
    return indice.en_cache("discrepancias", lambda: _detectar(indice))


def _detectar(indice: Indice) -> dict:
    codigo = [f for f in indice.fragmentos if f.tipo == "codigo"]
    docs = [f for f in indice.fragmentos if f.tipo == "documento"]
    clases = {f.clase for f in codigo if f.clase}
    simbolos = clases | {f.simbolo for f in codigo}
    sufijos = {_ultima_parte(c) for c in clases if _ultima_parte(c) != c}
    # Se agrupa en una sola pasada; antes se recorría todo el código una vez por cada clase
    partes_clase, cita_clase = {}, {}
    for f in codigo:
        if f.clase:
            partes_clase.setdefault(f.clase, []).append(f.texto)
            if f.tipo_simbolo == "clase":
                cita_clase.setdefault(f.clase, f.cita())
    texto_clase = {c: "\n".join(t) for c, t in partes_clase.items()}
    hallazgos = []

    for d in docs:
        texto = d.texto
        citados = {a for a, _ in RE_IDENTIFICADOR.findall(texto) if a and a[0].isupper()}
        camel = {b for _, b in RE_IDENTIFICADOR.findall(texto) if b}
        mencionados = citados | camel
        # Una palabra CamelCase sin comillas solo cuenta si termina como alguna clase real (…Controller, …Service)
        inexistentes = sorted(m for m in mencionados if m not in simbolos and
                              (m in citados or _ultima_parte(m) in sufijos))
        existentes = sorted(m for m in mencionados if m in clases)
        for m in inexistentes:
            hallazgos.append({"estado": "difiere", "documento": d.cita(), "codigo": None,
                              "afirmacion": texto.strip()[:300],
                              "detalle": f"La documentación menciona `{m}`, pero no existe en el código analizado."})
        # Clases relacionadas: las mencionadas y la del fragmento de código más parecido.
        relacionadas = list(existentes)
        similares = indice.buscar(f"{d.simbolo} {texto}", k=1, filtro="codigo")
        if similares and similares[0][0].clase and similares[0][0].clase not in relacionadas:
            relacionadas.append(similares[0][0].clase)
        # Sin una clase mencionada solo se comparan porcentajes y montos con separador de miles
        numeros = [(t, eq) for t, eq in _numeros_documento(texto)
                   if existentes or "%" in t or "por ciento" in t or "," in t]
        if numeros and relacionadas:
            en_codigo = set().union(*(_numeros_codigo(texto_clase[c]) for c in relacionadas))
            distintos = [t for t, eq in numeros if not eq & en_codigo]
            ubicacion = ", ".join(cita_clase.get(c, c) for c in relacionadas)
            if distintos:
                valores = sorted(v for v in en_codigo if v not in (0, 1, 2, 100))
                hallazgos.append({"estado": "difiere", "documento": d.cita(), "codigo": ubicacion,
                                  "afirmacion": texto.strip()[:300],
                                  "detalle": f"Valores en la documentación que no aparecen en el código: "
                                             f"{', '.join(distintos)}. En el código hay: "
                                             f"{', '.join(f'{v:g}' for v in valores) or 'ninguno'}."})
            else:
                hallazgos.append({"estado": "coincide", "documento": d.cita(), "codigo": ubicacion,
                                  "afirmacion": texto.strip()[:300],
                                  "detalle": "Los valores de la documentación aparecen en el código: "
                                             + ", ".join(t for t, _ in numeros) + "."})
        elif existentes and not inexistentes:
            hallazgos.append({"estado": "coincide", "documento": d.cita(),
                              "codigo": ", ".join(existentes), "afirmacion": texto.strip()[:300],
                              "detalle": "Las clases mencionadas existen en el código."})

    # Elementos de código que la documentación no menciona.
    tokens_docs = [set(tokenizar(f"{d.simbolo} {d.texto}")) for d in docs]
    texto_docs = "\n".join(d.texto for d in docs)
    for f in codigo:
        if f.tipo_simbolo == "clase":
            if not re.search(rf"\b{re.escape(f.clase)}\b", texto_docs):
                hallazgos.append({"estado": "sin documentar", "documento": None, "codigo": f.cita(),
                                  "afirmacion": f"Clase {f.clase}",
                                  "detalle": f"La clase `{f.clase}` no se menciona en ningún documento."})
        elif f.tipo_simbolo == "metodo" and f.simbolo != f.clase and not f.simbolo.startswith("__"):
            if re.search(rf"\b{re.escape(f.simbolo)}\b", texto_docs):
                continue
            partes = tokenizar(f.simbolo)
            if partes and max((len(set(partes) & t) / len(partes) for t in tokens_docs), default=0) < 0.5:
                hallazgos.append({"estado": "sin documentar", "documento": None, "codigo": f.cita(),
                                  "afirmacion": f"Método {f.clase}.{f.simbolo}",
                                  "detalle": f"El método `{f.clase}.{f.simbolo}` no parece estar descrito en la documentación."})

    resumen = {e: sum(h["estado"] == e for h in hallazgos) for e in ("coincide", "difiere", "sin documentar")}
    # En proyectos grandes se limita la lista; el resumen conserva los totales
    orden = {"difiere": 0, "coincide": 1, "sin documentar": 2}
    hallazgos = sorted(hallazgos, key=lambda h: orden[h["estado"]])[:MAXIMO_HALLAZGOS]
    return {"resumen": resumen, "hallazgos": hallazgos,
            "nota": "Resultados heurísticos: revísalos antes de modificar código o documentación."}
