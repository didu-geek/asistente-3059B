import re
import unicodedata

STOPWORDS = set("""
a al algo como con cual cuales cuando de del el ella en entre es esta este esto la las
le lo los mas me mi muy no o para pero por que se si sin sobre su sus te tiene un una
uno unos y ya the of and to in is it for on dame dime explica explicame cual cuales
hay sistema hace donde quien
""".split())


def quitar_acentos(texto: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", texto) if unicodedata.category(c) != "Mn")


def separar_identificadores(texto: str) -> str:
    # CalcularTotalConIva -> Calcular Total Con Iva
    texto = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", texto)
    texto = re.sub(r"([A-Z]+)([A-Z][a-z])", r"\1 \2", texto)
    return texto.replace("_", " ")


def tokenizar(texto: str) -> list[str]:
    texto = quitar_acentos(separar_identificadores(texto)).lower()
    tokens = re.findall(r"[a-z0-9]+", texto)
    return [raiz(t) for t in tokens if t not in STOPWORDS and len(t) > 1]


def raiz(token: str) -> str:
    # Quita el plural y recorta a 6 letras: registro / registrar -> regist
    for sufijo in ("es", "s"):
        if len(token) > 4 and token.endswith(sufijo):
            token = token[: -len(sufijo)]
            break
    return token[:6]
