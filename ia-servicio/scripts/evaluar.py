"""Mide la recuperación de fuentes de un sistema ya indexado.

Uso (desde ia-servicio):
    python scripts/evaluar.py --sistema 1
    python scripts/evaluar.py --sistema 1 --preguntas datos/preguntas_evaluacion.json -k 5
"""
import argparse
import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
from app.busqueda import Indice  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--sistema", type=int, required=True, help="id del sistema en la base de datos")
ap.add_argument("--preguntas", default=str(RAIZ / "datos" / "preguntas_evaluacion.json"))
ap.add_argument("-k", type=int, default=5)
a = ap.parse_args()

preguntas = json.loads(Path(a.preguntas).read_text(encoding="utf-8"))
indice = Indice(a.sistema)
modos = ["lexico"] + (["semantico", "hibrido"] if indice.usa_transformer else [])
print(f"Sistema {a.sistema} · modelo: {indice.modelo or 'sin modelo'} · {len(preguntas)} preguntas · k={a.k}\n")

print(f"{'modo':<10} {'Recall@' + str(a.k):>10} {'Acierto@1':>10} {'MRR':>8}")
for modo in modos:
    recall = acierto = mrr = 0.0
    for p in preguntas:
        archivos = []
        for f, _, _ in indice.buscar(p["pregunta"], k=a.k * 3, modo=modo):
            nombre = Path(f.archivo).name
            if nombre not in archivos:
                archivos.append(nombre)
        archivos = archivos[:a.k]
        esperadas = set(p["esperadas"])
        recall += len(esperadas & set(archivos)) / len(esperadas)
        acierto += bool(archivos) and archivos[0] in esperadas
        posicion = next((i + 1 for i, x in enumerate(archivos) if x in esperadas), None)
        mrr += 1 / posicion if posicion else 0
    n = len(preguntas)
    print(f"{modo:<10} {recall / n:>10.3f} {acierto / n:>10.3f} {mrr / n:>8.3f}")
