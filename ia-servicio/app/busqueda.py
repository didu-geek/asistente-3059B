import re

from pgvector import Vector

from . import bd, embeddings
from .analizador import Fragmento
from .texto import tokenizar

CANDIDATOS = 50
# Con textos largos (por ejemplo una sección completa de un documento) la consulta tiene muchas palabras
# y ts_rank_cd tarda hasta 10 s en sistemas grandes. Arriba de este número se usa ts_rank, que es mucho más rápido.
MAX_TERMINOS_CD = 12
RE_PRUEBAS = re.compile(r"(^|/)(tests?|specs?)/|tests?\.(cs|php)$|\.Tests?/", re.I)
CAMPOS = ["frag_id", "tipo", "archivo", "texto", "linea_inicio", "linea_fin", "lenguaje", "espacio", "clase",
          "simbolo", "tipo_simbolo", "descripcion", "dependencias"]


# Datos que se calculan una vez por sistema y se reutilizan entre peticiones.
# Se guardan junto con la fecha "actualizado" de ia.sistemas: si el sistema se reindexa
# la fecha cambia y se vuelven a calcular.
_cache: dict = {}


def texto_lexico(f: Fragmento) -> str:
    # El nombre del símbolo se repite para darle más peso
    return f"{f.clase} {f.simbolo} {f.simbolo} {f.descripcion} {f.archivo} {f.texto}"


def _fragmento(fila) -> Fragmento:
    datos = dict(zip(CAMPOS, fila))
    datos["id"] = datos.pop("frag_id")
    return Fragmento(**{k: (v if v is not None else "") for k, v in datos.items()})


class Indice:
    """Búsqueda híbrida sobre los fragmentos de un sistema guardados en PostgreSQL."""

    def __init__(self, sistema_id: int):
        self.sistema_id = sistema_id
        with bd.conectar() as con:
            fila = con.execute("SELECT modelo, actualizado FROM ia.sistemas WHERE id = %s", (sistema_id,)).fetchone()
        self.modelo = fila[0] if fila else None
        self.version = fila[1] if fila else None
        self._vectores = {}

    def en_cache(self, nombre: str, calcular):
        """Regresa el valor guardado para este sistema o lo calcula con calcular() y lo guarda."""
        clave = (self.sistema_id, nombre)
        guardado = _cache.get(clave)
        if guardado and guardado[0] == self.version:
            return guardado[1]
        valor = calcular()
        _cache[clave] = (self.version, valor)
        return valor

    def vector(self, texto: str):
        # La misma pregunta se busca varias veces en una respuesta; se codifica solo una vez
        if texto not in self._vectores:
            self._vectores[texto] = Vector(embeddings.codificar([texto], self.modelo)[0])
        return self._vectores[texto]

    @property
    def usa_transformer(self) -> bool:
        return bool(self.modelo) and embeddings.cargar_modelo(self.modelo) is not None

    @property
    def modo(self) -> str:
        return "híbrido (léxico + Transformer en pgvector)" if self.usa_transformer else "léxico"

    @property
    def fragmentos(self) -> list[Fragmento]:
        # Cargar todos los fragmentos tarda más de un segundo en sistemas grandes, por eso se guardan en memoria
        def cargar():
            with bd.conectar() as con:
                filas = con.execute(f"SELECT {', '.join(CAMPOS)} FROM ia.fragmentos WHERE sistema_id = %s ORDER BY id",
                                    (self.sistema_id,)).fetchall()
            return [_fragmento(f) for f in filas]
        return self.en_cache("fragmentos", cargar)

    def _consulta_lexica(self, pregunta: str) -> str | None:
        tokens = sorted(set(tokenizar(pregunta)))
        return " | ".join(tokens) if tokens else None

    def buscar(self, pregunta: str, k: int = 6, modo: str = "hibrido", filtro: str | None = None):
        """Regresa [(fragmento, puntaje, detalle)]. modo: hibrido, lexico o semantico."""
        condicion = "AND tipo = %s" if filtro else ""
        extra = [filtro] if filtro else []
        lexico, semantico = {}, {}
        with bd.conectar() as con:
            consulta = self._consulta_lexica(pregunta)
            if consulta and modo != "semantico":
                rango = "ts_rank_cd" if consulta.count("|") < MAX_TERMINOS_CD else "ts_rank"
                filas = con.execute(
                    f"""SELECT id, {rango}(tokens, q) FROM ia.fragmentos, to_tsquery('simple', %s) q
                        WHERE sistema_id = %s AND tokens @@ q {condicion} ORDER BY 2 DESC LIMIT {CANDIDATOS}""",
                    (consulta, self.sistema_id, *extra)).fetchall()
                lexico = {i: float(p) for i, p in filas}
            if modo != "lexico" and self.usa_transformer:
                v = self.vector(pregunta)
                filas = con.execute(
                    f"""SELECT id, 1 - (embedding <=> %s) FROM ia.fragmentos
                        WHERE sistema_id = %s AND embedding IS NOT NULL {condicion}
                        ORDER BY embedding <=> %s LIMIT {CANDIDATOS}""",
                    (v, self.sistema_id, *extra, v)).fetchall()
                semantico = {i: float(s) for i, s in filas}

            puntajes = {}
            if modo == "lexico" or not semantico:
                puntajes = dict(lexico)
            elif modo == "semantico":
                puntajes = dict(semantico)
            else:
                # Reciprocal Rank Fusion
                for lista in (lexico, semantico):
                    for pos, i in enumerate(sorted(lista, key=lista.get, reverse=True), start=1):
                        puntajes[i] = puntajes.get(i, 0) + 1 / (60 + pos)
                for i in list(puntajes):
                    if i not in lexico and semantico.get(i, 0) < 0.2:
                        del puntajes[i]

            # Las pruebas unitarias bajan de prioridad frente al código de la aplicación
            if puntajes:
                rutas = dict(con.execute("SELECT id, archivo FROM ia.fragmentos WHERE id = ANY(%s)",
                                         (list(puntajes),)).fetchall())
                for i, ruta in rutas.items():
                    if RE_PRUEBAS.search(ruta):
                        puntajes[i] *= 0.5
            mejores = sorted(puntajes, key=puntajes.get, reverse=True)[:k]
            if not mejores:
                return []
            filas = con.execute(f"SELECT id, {', '.join(CAMPOS)} FROM ia.fragmentos WHERE id = ANY(%s)",
                                (mejores,)).fetchall()
        por_id = {f[0]: _fragmento(f[1:]) for f in filas}
        resultados = []
        for i in mejores:
            detalle = {"lexico": round(lexico.get(i, 0), 4)}
            if semantico:
                detalle["coseno"] = round(semantico.get(i, 0), 3)
            resultados.append((por_id[i], puntajes[i], detalle))
        return resultados

    def cobertura(self, pregunta: str) -> float:
        """Qué parte de las palabras de la pregunta aparece en las fuentes."""
        tokens = sorted(set(tokenizar(pregunta)))
        if not tokens:
            return 0.0
        with bd.conectar() as con:
            encontrados = con.execute(
                """SELECT count(*) FROM unnest(%s::text[]) t WHERE EXISTS (
                     SELECT 1 FROM ia.fragmentos WHERE sistema_id = %s AND tokens @@ to_tsquery('simple', t))""",
                (tokens, self.sistema_id)).fetchone()[0]
        return encontrados / len(tokens)
