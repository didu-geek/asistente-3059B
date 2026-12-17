import os
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent


def _cargar_env():
    # Lee ia-servicio/.env sin depender de otra librería
    archivo = RAIZ / ".env"
    if not archivo.exists():
        return
    for linea in archivo.read_text(encoding="utf-8").splitlines():
        linea = linea.strip()
        if linea and not linea.startswith("#") and "=" in linea:
            clave, valor = linea.split("=", 1)
            os.environ.setdefault(clave.strip(), valor.strip())


_cargar_env()

DATABASE_URL = os.environ.get("DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/asistente")
IA_API_KEY = os.environ.get("IA_API_KEY", "")
MODELO_EMBEDDINGS = os.environ.get("MODELO_EMBEDDINGS", "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2")
CARPETA_REPOS = (RAIZ / os.environ.get("CARPETA_REPOS", "repos")).resolve()
OLLAMA_MODELO = os.environ.get("OLLAMA_MODELO", "")
# En Windows "localhost" intenta primero IPv6 (::1) y Ollama solo escucha en IPv4:
# eso agregaba unos 2 segundos a cada pregunta. Con 127.0.0.1 la conexión es directa.
OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://127.0.0.1:11434").replace("://localhost", "://127.0.0.1")
# Cuánto tiempo se queda el modelo cargado en la tarjeta de video después de la última pregunta
OLLAMA_KEEP_ALIVE = os.environ.get("OLLAMA_KEEP_ALIVE", "30m")
