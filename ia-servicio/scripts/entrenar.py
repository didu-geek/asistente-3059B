"""Ajuste fino del modelo de embeddings con pares (texto, código).

Los pares salen de los sistemas ya indexados en la base de datos:
  comentario del método -> código del método
  nombre del método en palabras -> código del método
  título de sección -> texto de la sección

Uso (desde ia-servicio):
    python scripts/entrenar.py --sistemas 2 3 --salida modelos/ajustado --epocas 3

Para que la evaluación sea justa, entrena con sistemas distintos al que vas a evaluar.
Después pon MODELO_EMBEDDINGS=modelos/ajustado en .env y vuelve a indexar.
"""
import argparse
import random
import re
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
from app.busqueda import Indice  # noqa: E402
from app.config import MODELO_EMBEDDINGS  # noqa: E402
from app.texto import separar_identificadores  # noqa: E402


def generar_pares(sistemas):
    pares = []
    for sistema_id in sistemas:
        for f in Indice(sistema_id).fragmentos:
            if f.tipo == "codigo":
                codigo = re.sub(r"(?m)^// .*\n?", "", f.texto)[:2000]
                if f.descripcion:
                    pares.append((f.descripcion, codigo))
                nombre = separar_identificadores(f.simbolo).lower()
                if f.tipo_simbolo == "metodo" and len(nombre.split()) >= 2:
                    pares.append((f"{nombre} en {separar_identificadores(f.clase).lower()}", codigo))
            elif f.simbolo and len(f.texto) > 40:
                pares.append((f.simbolo, f.texto[:2000]))
    return pares


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sistemas", type=int, nargs="+", required=True)
    ap.add_argument("--modelo", default=MODELO_EMBEDDINGS)
    ap.add_argument("--salida", default=str(RAIZ / "modelos" / "ajustado"))
    ap.add_argument("--epocas", type=int, default=3)
    ap.add_argument("--lote", type=int, default=16)
    a = ap.parse_args()

    pares = generar_pares(a.sistemas)
    print(f"Pares de entrenamiento: {len(pares)}")
    if len(pares) < 10:
        sys.exit("Hay muy pocos pares. Indexa más proyectos o proyectos con más comentarios.")
    random.seed(42)
    random.shuffle(pares)

    from sentence_transformers import InputExample, SentenceTransformer, losses
    from torch.utils.data import DataLoader

    modelo = SentenceTransformer(a.modelo)
    ejemplos = [InputExample(texts=[t, c]) for t, c in pares]
    cargador = DataLoader(ejemplos, shuffle=True, batch_size=min(a.lote, len(ejemplos)))
    perdida = losses.MultipleNegativesRankingLoss(modelo)
    modelo.fit(train_objectives=[(cargador, perdida)], epochs=a.epocas,
               warmup_steps=max(1, int(0.1 * len(cargador) * a.epocas)), show_progress_bar=True)
    Path(a.salida).mkdir(parents=True, exist_ok=True)
    modelo.save(a.salida)
    print(f"Modelo guardado en {a.salida}")


if __name__ == "__main__":
    main()
