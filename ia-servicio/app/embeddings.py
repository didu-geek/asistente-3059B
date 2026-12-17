import numpy as np

from .analizador import Fragmento
from .config import MODELO_EMBEDDINGS

_modelos: dict = {}


def cargar_modelo(nombre: str = MODELO_EMBEDDINGS):
    if nombre not in _modelos:
        try:
            from sentence_transformers import SentenceTransformer
            _modelos[nombre] = SentenceTransformer(nombre)
        except Exception as e:
            print(f"[embeddings] No se pudo cargar el modelo '{nombre}': {e}")
            _modelos[nombre] = None
    return _modelos[nombre]


def texto_para_embedding(f: Fragmento) -> str:
    if f.tipo == "codigo":
        cabecera = f"{f.lenguaje} {f.tipo_simbolo} {f.clase}.{f.simbolo}: {f.descripcion}"
    else:
        cabecera = f"Documento {f.archivo}, sección {f.simbolo}:"
    return f"{cabecera}\n{f.texto}"[:2000]


def codificar(textos: list[str], nombre: str = MODELO_EMBEDDINGS) -> np.ndarray | None:
    modelo = cargar_modelo(nombre)
    if modelo is None:
        return None
    return modelo.encode(textos, normalize_embeddings=True, show_progress_bar=False, batch_size=32)
