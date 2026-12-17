import hashlib
import re
import shutil
import subprocess
from pathlib import Path

from .analizador import DOCUMENTOS, LENGUAJES
from .config import CARPETA_REPOS

CARPETAS_IGNORADAS = {
    ".git", ".vs", ".vscode", ".idea", "bin", "obj", "vendor", "node_modules", "packages",
    "storage", "cache", "dist", "build", "wwwroot", "public/build",
}
ARCHIVOS_IGNORADOS = re.compile(r"(\.Designer\.cs|\.g\.cs|\.g\.i\.cs|AssemblyInfo\.cs|\.min\.\w+)$", re.I)
TAMANO_MAXIMO = 1_000_000  # bytes


class ErrorFuente(Exception):
    pass


def _git(*args, cwd=None):
    r = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, timeout=900)
    if r.returncode != 0:
        raise ErrorFuente(r.stderr.strip() or "Error al ejecutar git")
    return r.stdout.strip()


def preparar_repositorio(sistema_id: int, url: str, rama: str | None) -> tuple[Path, str]:
    """Clona el repositorio o lo actualiza si ya existe. Regresa la carpeta y el commit."""
    if not url or url.startswith("-"):
        raise ErrorFuente("URL de repositorio no válida")
    if shutil.which("git") is None:
        raise ErrorFuente("No se encontró git instalado en el equipo")
    destino = CARPETA_REPOS / str(sistema_id)
    if (destino / ".git").exists():
        actual = _git("remote", "get-url", "origin", cwd=destino)
        if actual != url:
            shutil.rmtree(destino, ignore_errors=True)
    if (destino / ".git").exists():
        _git("fetch", "--depth", "1", "origin", rama or "HEAD", cwd=destino)
        _git("reset", "--hard", "FETCH_HEAD", cwd=destino)
    else:
        destino.parent.mkdir(parents=True, exist_ok=True)
        shutil.rmtree(destino, ignore_errors=True)
        args = ["clone", "--depth", "1"] + (["--branch", rama] if rama else []) + ["--", url, str(destino)]
        _git(*args)
    return destino, _git("rev-parse", "--short", "HEAD", cwd=destino)


def carpeta_local(ruta: str) -> Path:
    carpeta = Path(ruta).expanduser()
    if not carpeta.is_dir():
        raise ErrorFuente(f"No existe la carpeta: {ruta}")
    return carpeta.resolve()


def listar_archivos(raiz: Path, extensiones: dict) -> list[Path]:
    archivos = []
    for p in raiz.rglob("*"):
        if not p.is_file() or p.suffix.lower() not in extensiones:
            continue
        relativa = p.relative_to(raiz).as_posix().lower()
        partes = set(relativa.split("/")[:-1])
        if partes & CARPETAS_IGNORADAS or any(c in relativa for c in CARPETAS_IGNORADAS if "/" in c):
            continue
        if ARCHIVOS_IGNORADOS.search(p.name) or p.stat().st_size > TAMANO_MAXIMO:
            continue
        archivos.append(p)
    return sorted(archivos)


def hash_archivo(ruta: Path) -> str:
    return hashlib.sha256(ruta.read_bytes()).hexdigest()


def inventario(raiz: Path, ruta_docs: Path | None) -> dict[str, tuple[Path, str]]:
    """Archivos de código y documentos a indexar: {ruta_relativa: (ruta_absoluta, tipo)}."""
    archivos = {}
    for p in listar_archivos(raiz, LENGUAJES):
        archivos[p.relative_to(raiz).as_posix()] = (p, "codigo")
    for p in listar_archivos(raiz, DOCUMENTOS):
        archivos[p.relative_to(raiz).as_posix()] = (p, "documento")
    if ruta_docs:
        for p in listar_archivos(ruta_docs, DOCUMENTOS):
            archivos["docs-extra/" + p.relative_to(ruta_docs).as_posix()] = (p, "documento")
    return archivos


def resolver_archivo(raiz: Path, ruta_docs: Path | None, relativa: str) -> Path | None:
    """Ruta absoluta de un archivo indexado, sin salir de las carpetas del sistema."""
    if relativa.startswith("docs-extra/") and ruta_docs:
        base, relativa = ruta_docs, relativa[len("docs-extra/"):]
    else:
        base = raiz
    destino = (base / relativa).resolve()
    if base.resolve() not in destino.parents or not destino.is_file():
        return None
    return destino
