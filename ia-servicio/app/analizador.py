import re
from dataclasses import dataclass, field, asdict

import tree_sitter_c_sharp
import tree_sitter_php
from tree_sitter import Language, Parser

LENGUAJES = {".cs": "C#", ".php": "PHP"}
DOCUMENTOS = {".md": "Markdown", ".txt": "Texto", ".pdf": "PDF", ".docx": "DOCX"}

_PARSERS = {
    "C#": Parser(Language(tree_sitter_c_sharp.language())),
    "PHP": Parser(Language(tree_sitter_php.language_php())),
}

TIPOS_CLASE = {
    "class_declaration", "interface_declaration", "struct_declaration", "enum_declaration",
    "record_declaration", "record_struct_declaration", "trait_declaration",
}
TIPOS_METODO = {"method_declaration", "constructor_declaration", "destructor_declaration"}
TIPOS_FUNCION = {"function_definition", "local_function_statement"}
TIPOS_ESPACIO = {"namespace_declaration", "file_scoped_namespace_declaration", "namespace_definition"}
TIPOS_INCLUDE = {"require_expression", "require_once_expression", "include_expression", "include_once_expression"}
TIPOS_PROPIEDAD = {"property_declaration", "field_declaration"}

LINEAS_POR_BLOQUE = 80


@dataclass
class Fragmento:
    id: str
    tipo: str              # codigo o documento
    archivo: str
    texto: str
    linea_inicio: int = 0
    linea_fin: int = 0
    lenguaje: str = ""
    espacio: str = ""
    clase: str = ""
    simbolo: str = ""
    tipo_simbolo: str = ""  # clase, metodo, funcion, archivo, seccion
    descripcion: str = ""
    dependencias: list[str] = field(default_factory=list)

    def a_dict(self) -> dict:
        return asdict(self)

    def cita(self) -> str:
        if self.tipo == "codigo":
            return f"{self.archivo}:{self.linea_inicio}-{self.linea_fin}"
        return f"{self.archivo} § {self.simbolo}" if self.simbolo else self.archivo


def _texto(nodo) -> str:
    return nodo.text.decode("utf-8", errors="replace")


def _nombre(nodo) -> str:
    n = nodo.child_by_field_name("name")
    return _texto(n) if n else ""


def _limpiar_comentario(texto: str) -> str:
    texto = texto.replace("*/", " ")
    texto = re.sub(r"</?\w+[^>]*>", " ", texto)            # etiquetas XML de C#
    texto = re.sub(r"/\*\*?|\*/|///?|^\s*\*", " ", texto, flags=re.M)
    texto = re.sub(r"@\w+.*", " ", texto)                   # @param, @return de PHPDoc
    return re.sub(r"\s+", " ", texto).strip()


def _comentario_previo(nodo) -> str:
    partes = []
    previo = nodo.prev_named_sibling
    # Comentarios pegados justo antes del nodo
    while previo is not None and previo.type == "comment" and previo.end_point[0] >= nodo.start_point[0] - 1:
        partes.insert(0, _texto(previo))
        nodo, previo = previo, previo.prev_named_sibling
    return _limpiar_comentario(" ".join(partes))


def _encabezado(nodo) -> str:
    texto = _texto(nodo)
    corte = texto.find("{")
    return re.sub(r"\s+", " ", texto[:corte if corte > 0 else 200]).strip()


def _dependencias(raiz, lenguaje: str) -> list[str]:
    deps = []
    pila = [raiz]
    while pila:
        n = pila.pop()
        if n.type == "using_directive":
            deps.append(_texto(n).replace("using", "", 1).strip(" ;"))
        elif n.type == "namespace_use_declaration":
            deps.append(_texto(n).replace("use", "", 1).strip(" ;"))
        elif n.type in TIPOS_INCLUDE:
            cadena = re.search(r"['\"]([^'\"]+)['\"]", _texto(n))
            if cadena:
                deps.append(cadena.group(1))
        elif n.type in TIPOS_CLASE or n.type in TIPOS_METODO:
            continue
        pila.extend(reversed(n.named_children))
    return list(dict.fromkeys(deps))


def analizar_codigo(ruta: str, contenido: bytes) -> list[Fragmento]:
    extension = "." + ruta.rsplit(".", 1)[-1].lower()
    lenguaje = LENGUAJES[extension]
    arbol = _PARSERS[lenguaje].parse(contenido)
    deps = _dependencias(arbol.root_node, lenguaje)
    fragmentos: list[Fragmento] = []

    def nuevo(nodo, clase, espacio, simbolo, tipo_simbolo, texto=None, descripcion=None):
        frag_id = f"{ruta}::{clase + '.' if clase and clase != simbolo else ''}{simbolo}"
        return Fragmento(
            id=frag_id, tipo="codigo", archivo=ruta, texto=texto if texto is not None else _texto(nodo),
            linea_inicio=nodo.start_point[0] + 1, linea_fin=nodo.end_point[0] + 1, lenguaje=lenguaje,
            espacio=espacio, clase=clase, simbolo=simbolo, tipo_simbolo=tipo_simbolo,
            descripcion=_comentario_previo(nodo) if descripcion is None else descripcion, dependencias=deps)

    def recorrer(nodo, clase="", espacio=""):
        for hijo in nodo.named_children:
            if hijo.type in TIPOS_ESPACIO:
                if hijo.child_by_field_name("body") is None and hijo.type != "namespace_declaration":
                    # namespace App; aplica a lo que sigue en el archivo
                    espacio = _nombre(hijo) or espacio
                recorrer(hijo, clase, _nombre(hijo) or espacio)
            elif hijo.type in TIPOS_CLASE:
                nombre = _nombre(hijo)
                metodos, propiedades = [], []
                cuerpo = hijo.child_by_field_name("body")
                for m in (cuerpo.named_children if cuerpo else []):
                    if m.type in TIPOS_METODO:
                        metodos.append(_nombre(m) or nombre)
                    elif m.type in TIPOS_PROPIEDAD:
                        propiedades += re.findall(r"(\$?\w+)\s*(?:[{=;]|$)", _texto(m).split("\n")[0])[:1]
                descripcion = _comentario_previo(hijo)
                resumen = (f"{_encabezado(hijo)}\n// {descripcion}\n// Propiedades: {', '.join(propiedades) or '-'}\n"
                           f"// Métodos: {', '.join(metodos) or '-'}\n// Dependencias: {', '.join(deps) or '-'}\n"
                           + _texto(hijo)[:6000])
                fragmentos.append(nuevo(hijo, nombre, espacio, nombre, "clase", resumen, descripcion))
                recorrer(hijo, nombre, espacio)
            elif hijo.type in TIPOS_METODO:
                fragmentos.append(nuevo(hijo, clase, espacio, _nombre(hijo) or clase, "metodo"))
            elif hijo.type in TIPOS_FUNCION and not clase:
                fragmentos.append(nuevo(hijo, "", espacio, _nombre(hijo), "funcion"))
            elif hijo.type in ("declaration_list", "compilation_unit", "program", "class_body"):
                recorrer(hijo, clase, espacio)

    recorrer(arbol.root_node)

    if not fragmentos:
        # Scripts sin clases ni funciones: se dividen en bloques de líneas
        lineas = contenido.decode("utf-8", errors="replace").split("\n")
        for inicio in range(0, len(lineas), LINEAS_POR_BLOQUE):
            bloque = "\n".join(lineas[inicio:inicio + LINEAS_POR_BLOQUE])
            if bloque.strip():
                fin = min(inicio + LINEAS_POR_BLOQUE, len(lineas))
                fragmentos.append(Fragmento(
                    id=f"{ruta}#{inicio + 1}", tipo="codigo", archivo=ruta, texto=bloque,
                    linea_inicio=inicio + 1, linea_fin=fin, lenguaje=lenguaje,
                    simbolo=ruta.rsplit("/", 1)[-1], tipo_simbolo="archivo", dependencias=deps))
    return fragmentos


def _texto_documento(ruta_absoluta, extension: str) -> str:
    if extension in (".md", ".txt"):
        return ruta_absoluta.read_text(encoding="utf-8", errors="replace")
    if extension == ".pdf":
        from pypdf import PdfReader
        return "\n".join(p.extract_text() or "" for p in PdfReader(str(ruta_absoluta)).pages)
    if extension == ".docx":
        import docx
        lineas = []
        for p in docx.Document(str(ruta_absoluta)).paragraphs:
            estilo = (p.style.name or "").lower()
            if estilo.startswith(("heading", "título", "titulo")) and p.text.strip():
                nivel = re.findall(r"\d", estilo)
                lineas.append("#" * int(nivel[0] if nivel else 1) + " " + p.text)
            else:
                lineas.append(p.text)
        return "\n".join(lineas)
    return ""


def analizar_documento(ruta: str, ruta_absoluta) -> list[Fragmento]:
    extension = ruta_absoluta.suffix.lower()
    lineas = _texto_documento(ruta_absoluta, extension).split("\n")
    secciones, actual, titulo, inicio = [], [], ruta_absoluta.stem, 1
    for i, linea in enumerate(lineas, start=1):
        if re.match(r"^#{1,6}\s", linea):
            if "".join(actual).strip():
                secciones.append((titulo, inicio, i - 1, "\n".join(actual)))
            titulo, actual, inicio = linea.lstrip("#").strip(), [], i
        else:
            actual.append(linea)
    if "".join(actual).strip():
        secciones.append((titulo, inicio, len(lineas), "\n".join(actual)))

    fragmentos = []
    for n, (titulo, ini, fin, texto) in enumerate(secciones):
        for t, k in enumerate(range(0, len(texto), 1500)):
            fragmentos.append(Fragmento(
                id=f"{ruta}#{n}.{t}", tipo="documento", archivo=ruta, texto=texto[k:k + 1500].strip(),
                linea_inicio=ini, linea_fin=fin, simbolo=titulo, tipo_simbolo="seccion",
                lenguaje=DOCUMENTOS[extension]))
    return fragmentos
