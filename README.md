# Asistente inteligente para el análisis de documentación técnica y código fuente

Prototipo del trabajo de innovación de la Maestría en Inteligencia Artificial (proyecto 3059B).

El asistente analiza proyectos escritos en **C#** y **PHP**, ya sea desde un repositorio **Git** o
desde una **carpeta local**, junto con su documentación. Con eso permite:

- Hacer preguntas en lenguaje natural sobre la arquitectura, los procesos y las reglas del sistema.
- Recibir respuestas con las **fuentes exactas**: archivo, líneas de código o sección del documento.
- Detectar **discrepancias** entre el código y la documentación: coincide, difiere o sin documentar.
- **Validar** cada respuesta (aceptarla, corregirla o marcarla como incorrecta) y conservar el historial.

El asistente no modifica código ni documentación: solo muestra evidencia. Las decisiones las toma la persona.

---

## Contenido

1. [Arquitectura](#arquitectura)
2. [Estructura del proyecto](#estructura-del-proyecto)
3. [Requisitos](#requisitos)
4. [Instalación en Windows](#instalación-en-windows)
5. [Uso](#uso)
6. [Cómo funciona el análisis](#cómo-funciona-el-análisis)
7. [El modelo Transformer: uso, ajuste fino y evaluación](#el-modelo-transformer-uso-ajuste-fino-y-evaluación)
8. [API](#api)
9. [Relación con los requisitos R1 a R7](#relación-con-los-requisitos-r1-a-r7)

---

## Arquitectura

La solución está dividida en tres aplicaciones independientes y una base de datos:

```
┌──────────────────────────┐   HTTPS + token    ┌──────────────────────────┐   HTTP + clave    ┌──────────────────────────┐
│ Frontend (PWA)           │ ─────────────────▶ │ Backend (API)            │ ────────────────▶ │ Servicio de IA           │
│ Vue 3 + Vuetify          │                    │ Laravel 13 + Sanctum     │                   │ Python + FastAPI         │
│ puerto 5173              │ ◀───────────────── │ puerto 8000              │ ◀──────────────── │ puerto 8001              │
└──────────────────────────┘                    └────────────┬─────────────┘                   └────────────┬─────────────┘
                                                             │ usuarios, sistemas,                          │ fragmentos, embeddings,
                                                             │ consultas y valoraciones                     │ estado de indexación
                                                             ▼                                              ▼
                                                ┌─────────────────────────────────────────────────────────────────────┐
                                                │ PostgreSQL 17 + pgvector  (base "asistente": esquema public y "ia") │
                                                └─────────────────────────────────────────────────────────────────────┘
```

| Capa | Tecnología | Responsabilidad |
|---|---|---|
| **Frontend** | Vue 3 (Composition API), Vuetify 4, Pinia, Vue Router, Vite, vite-plugin-pwa | Interfaz instalable como aplicación (PWA): asistente, documentación, código, discrepancias, historial y configuración de sistemas |
| **Backend** | PHP 8.5, Laravel 13, Laravel Sanctum | Autenticación con tokens, registro de sistemas, historial de consultas y validación humana. Es el único punto de entrada para el frontend |
| **Servicio de IA** | Python 3.11+, FastAPI, tree-sitter, sentence-transformers | Obtiene el código (Git o carpeta), lo analiza, calcula embeddings, busca y arma las respuestas |
| **Base de datos** | PostgreSQL 17 con pgvector | Guarda los datos de Laravel y, en el esquema `ia`, los fragmentos con sus vectores |

El servicio de IA no se expone al navegador. Solo Laravel lo llama, con una clave compartida (`IA_API_KEY`).

## Estructura del proyecto

```
asistente-3059B/
├── frontend/                 Vue 3 + Vuetify (PWA)
│   ├── src/views/            Pantallas: Asistente, Documentación, Código, Discrepancias, Historial, Sistemas, Configurar
│   ├── src/components/       Respuesta, visor de archivos, estado del sistema
│   ├── src/stores/           Sesión y sistemas (Pinia)
│   └── src/servicios/api.js  Cliente HTTP con el token de Sanctum
├── backend/                  Laravel 13
│   ├── app/Http/Controllers/Api/   AuthController, SistemaController, ConsultaController
│   ├── app/Services/IaServicio.php Cliente del servicio de IA
│   ├── database/migrations/        sistemas y consultas
│   ├── routes/api.php
│   └── tests/Feature/AsistenteTest.php
├── ia-servicio/              Servicio de IA en Python
│   ├── app/
│   │   ├── analizador.py     Lectura de C# y PHP con tree-sitter, y de documentos
│   │   ├── fuentes.py        Clonado y actualización de repositorios Git, carpetas locales
│   │   ├── indexador.py      Indexación incremental en segundo plano
│   │   ├── embeddings.py     Modelo Transformer
│   │   ├── busqueda.py       Búsqueda híbrida en PostgreSQL (texto completo + pgvector)
│   │   ├── respuestas.py     Arma la respuesta: resumen, componentes, pasos y fuentes
│   │   ├── discrepancias.py  Comparación código ↔ documentación
│   │   └── main.py           Endpoints
│   ├── sql/esquema.sql       Tablas del esquema ia
│   ├── scripts/              evaluar.py y entrenar.py
│   └── datos/preguntas_evaluacion.json
├── ejemplos/sistema_ventas/  Proyecto de ejemplo en C# y PHP con discrepancias sembradas
└── iniciar_*.bat             Arranque rápido en Windows
```

## Requisitos

| Herramienta | Versión | Notas |
|---|---|---|
| PHP | 8.5 (funciona desde 8.3) | Con las extensiones `pdo_pgsql`, `pgsql`, `mbstring`, `openssl`, `curl` |
| Composer | 2.x | |
| Node.js | 20 o superior | |
| Python | 3.11 o superior | |
| Git | cualquiera reciente | Necesario para analizar repositorios |
| PostgreSQL | 17 con pgvector | Instalado en Windows |

## Instalación en Windows

### 1. Base de datos

PostgreSQL se instala directamente en Windows.

1. Instala PostgreSQL 17 con el instalador de EDB (<https://www.postgresql.org/download/windows/>).
2. pgvector no viene incluido y hay que compilarlo una vez. Instala **Visual Studio Build Tools** con
   "Desarrollo para el escritorio con C++", abre **x64 Native Tools Command Prompt for VS** como administrador y ejecuta:
   ```bat
   set "PGROOT=C:\Program Files\PostgreSQL\17"
   cd %TEMP%
   git clone --branch v0.8.1 https://github.com/pgvector/pgvector.git
   cd pgvector
   set CL=/std:c17
   nmake /F Makefile.win clean
   nmake /F Makefile.win
   nmake /F Makefile.win install
   ```
3. Crea la base y activa la extensión:
   ```bat
   "C:\Program Files\PostgreSQL\17\bin\psql" -U postgres -p 5433 -c "CREATE DATABASE asistente;"
   "C:\Program Files\PostgreSQL\17\bin\psql" -U postgres -p 5433 -d asistente -c "CREATE EXTENSION vector;"
   ```

El servicio de IA crea la extensión `vector`, el esquema `ia` y sus tablas al arrancar.

### 2. Servicio de IA

```bat
cd C:\asistente-3059B\ia-servicio
python -m venv venv
venv\Scripts\activate
python -m pip install --upgrade pip
pip install torch --index-url https://download.pytorch.org/whl/cpu
pip install -r requirements.txt
copy .env.example .env
```

Edita `ia-servicio\.env`: la conexión a la base (`DATABASE_URL`) y una clave cualquiera en `IA_API_KEY`.
Después inicia el servicio:

```bat
uvicorn app.main:app --port 8001
```

La primera indexación descarga el modelo Transformer, de unos 470 MB. Después queda guardado en caché.

### 3. Backend (Laravel)

```bat
cd C:\asistente-3059B\backend
composer install
copy .env.example .env
php artisan key:generate
php artisan migrate
php artisan serve --port 8000
```

En `backend\.env` revisa los datos de la base (`DB_*`) y pon en `IA_API_KEY` **la misma clave** que en el servicio de IA.

### 4. Frontend (Vue)

```bat
cd C:\asistente-3059B\frontend
npm install
copy .env.example .env
npm run dev
```

Abre <http://localhost:5173>, crea una cuenta y registra tu primer sistema.

Los archivos `iniciar_ia.bat`, `iniciar_backend.bat` e `iniciar_frontend.bat` hacen estos pasos
automáticamente. Ejecuta cada uno en su propia ventana.

### Instalar como aplicación (PWA)

Genera la versión de producción con `npm run build` y sírvela con `npm run preview`. En Chrome o Edge
aparece el botón **Instalar** en la barra de direcciones. La aplicación instalada abre en su propia
ventana y, sin conexión, muestra los datos consultados más recientemente desde la caché.

## Uso

1. **Sistemas → Nuevo sistema.** Captura la información general y elige el origen del código:
   - **Repositorio Git:** URL `https://…`, `git@…` o `ssh://…`, y la rama si no es la principal.
     Para repositorios privados usa una URL con token o una llave SSH configurada en el equipo del servicio de IA.
   - **Carpeta local:** ruta del proyecto en el equipo donde corre el servicio de IA.
2. Opcionalmente, indica una carpeta adicional de documentación. Los documentos que están dentro del
   proyecto (`.md`, `.txt`, `.pdf`, `.docx`) se leen solos.
3. El sistema se indexa en segundo plano y la pantalla muestra el avance.
4. Usa **Asistente** para preguntar, **Documentación** y **Código fuente** para explorar,
   **Discrepancias** para revisar diferencias e **Historial** para ver y valorar las consultas.
5. Cuando el código cambie, pulsa **Actualizar índice**. Solo se procesan los archivos que cambiaron.

Para probar sin un proyecto propio, registra como carpeta local `C:\asistente-3059B\ejemplos\sistema_ventas`.

## Cómo funciona el análisis

### 1. Obtención del código

`fuentes.py` clona el repositorio con `git clone --depth 1`, o usa la carpeta local. En las siguientes
actualizaciones solo descarga los cambios con `git fetch` y `git reset`. Se omiten carpetas que no son
código del sistema (`bin`, `obj`, `vendor`, `node_modules`, `.git`…), archivos generados
(`*.Designer.cs`, `*.g.cs`) y archivos de más de 1 MB.

### 2. Análisis sintáctico con tree-sitter

`analizador.py` construye el árbol sintáctico de cada archivo con las gramáticas oficiales de tree-sitter
para C# y PHP. De cada archivo obtiene:

- **Clases**, interfaces, structs, records, enums y traits, con su namespace, propiedades y métodos.
- **Métodos**, constructores y funciones, con sus líneas exactas de inicio y fin.
- El **comentario de documentación** de cada elemento (`///` en C#, `/** */` en PHP).
- Las **dependencias**: `using`, `use`, `require` e `include`.

Cada clase y cada método se guarda como un **fragmento** con su ubicación, y eso permite citar las fuentes.
Los scripts sin clases se dividen en bloques de 80 líneas. Los documentos se dividen por secciones (títulos).

Se eligió tree-sitter porque tolera errores de sintaxis, es muy rápido (los 250 archivos de
eShopOnWeb se analizan en menos de un segundo) y usa la misma técnica para ambos lenguajes.

### 3. Indexación incremental

`indexador.py` calcula el hash SHA-256 de cada archivo y lo compara con el de la indexación anterior
(tabla `ia.archivos`). Solo procesa los archivos **nuevos o modificados** y borra los fragmentos de los
**eliminados**. Si cambia el modelo de embeddings, se reindexa todo.

### 4. Embeddings y almacenamiento

Cada fragmento se convierte en un vector de 384 dimensiones con el Transformer y se guarda en la
columna `embedding vector(384)` de `ia.fragmentos`, con un índice **HNSW** de pgvector. En la misma fila
se guarda un `tsvector` para la búsqueda por palabras.

### 5. Búsqueda híbrida

Cada pregunta hace dos búsquedas en PostgreSQL:

- **Léxica:** texto completo (`tsvector` y `ts_rank_cd`) sobre identificadores separados
  (`CalcularTotalConIva` → «calcular total con iva») y sin acentos.
- **Semántica:** distancia coseno de pgvector (`embedding <=> pregunta`), que encuentra fragmentos
  con el mismo significado aunque usen otras palabras.

Las dos listas se combinan con **Reciprocal Rank Fusion**. Los archivos de pruebas unitarias bajan de
prioridad para favorecer el código de la aplicación.

### 6. Respuesta

`respuestas.py` arma una respuesta estructurada (resumen, componentes, pasos y fuentes) **solo con el
contenido recuperado**, así que no inventa información. Si la pregunta no se relaciona con las fuentes,
responde que está fuera de alcance. Opcionalmente, un modelo de lenguaje local con
[Ollama](https://ollama.com) puede redactar el resumen: define `OLLAMA_MODELO=qwen2.5-coder:3b` en
`ia-servicio\.env`.

### 7. Discrepancias

`discrepancias.py` compara la documentación con el código:

- **Difiere:** la documentación menciona clases que no existen, o valores (porcentajes, montos) que
  no aparecen en la clase relacionada.
- **Coincide:** las clases y los valores mencionados sí están en el código.
- **Sin documentar:** clases o métodos que ningún documento menciona.

El proyecto de ejemplo tiene tres discrepancias sembradas a propósito: el descuento documentado
(10 % desde 3,000) contra el programado (15 % desde 5,000), la clase `GeneradorFactura`, que no existe,
y el método `exportarCsv`, que no está documentado.

## El modelo Transformer: uso, ajuste fino y evaluación

| Nivel | Qué se hace | Estado |
|---|---|---|
| Usar un modelo preentrenado | `paraphrase-multilingual-MiniLM-L12-v2`: un Transformer de 12 capas entrenado en más de 50 idiomas | Incluido |
| Ajuste fino | Entrenar el modelo con pares (texto, código) de proyectos C# y PHP | `scripts/entrenar.py` |
| Modelo generativo local | Redactar el resumen con un LLM local a partir de las fuentes | Opcional con Ollama |

**Ajuste fino.** `entrenar.py` genera pares automáticamente a partir de sistemas ya indexados
(comentario → método, nombre del método en palabras → método, título → sección) y entrena con
*MultipleNegativesRankingLoss*, una técnica de aprendizaje contrastivo:

```bat
cd C:\asistente-3059B\ia-servicio
python scripts\entrenar.py --sistemas 2 3 --salida modelos\ajustado --epocas 3
```

Para usar el modelo ajustado, pon `MODELO_EMBEDDINGS=modelos/ajustado` en `.env`, reinicia el servicio
y actualiza el índice. Entrena con sistemas distintos al que vas a evaluar para no inflar las métricas.

**Evaluación.** `evaluar.py` mide qué tan bien se recuperan los archivos correctos para un conjunto de
preguntas (`datos/preguntas_evaluacion.json`) con búsqueda léxica, semántica e híbrida:

```bat
python scripts\evaluar.py --sistema 1
```

| Métrica | Qué mide |
|---|---|
| Recall@k | Porcentaje de archivos esperados que aparecen entre los k primeros resultados |
| Acierto@1 | Si el primer resultado es un archivo esperado |
| MRR | Qué tan arriba aparece el primer resultado correcto |

Comparar estas métricas entre el modelo base y el ajustado es la base del objetivo específico 3.

## API

Todas las rutas, salvo registro y login, requieren el encabezado `Authorization: Bearer <token>`.

| Método | Ruta | Descripción |
|---|---|---|
| POST | `/api/registro` | Crear cuenta y obtener token |
| POST | `/api/login` | Iniciar sesión y obtener token |
| POST | `/api/logout` | Cerrar sesión (revoca el token) |
| GET | `/api/yo` | Usuario actual |
| GET, POST | `/api/sistemas` | Listar sistemas o registrar uno nuevo (inicia la indexación) |
| GET, PATCH, DELETE | `/api/sistemas/{id}` | Ver (incluye avance de indexación), editar o eliminar |
| POST | `/api/sistemas/{id}/reindexar` | Actualizar el índice |
| GET | `/api/sistemas/{id}/documentos` | Documentos analizados |
| GET | `/api/sistemas/{id}/codigo` | Archivos de código con sus clases y métodos |
| GET | `/api/sistemas/{id}/arquitectura` | Clases, módulos y dependencias |
| GET | `/api/sistemas/{id}/discrepancias` | Reporte de discrepancias |
| GET | `/api/sistemas/{id}/sugerencias` | Preguntas sugeridas para ese sistema |
| GET | `/api/sistemas/{id}/archivo?ruta=` | Contenido de un archivo del sistema |
| GET, POST | `/api/sistemas/{id}/consultas` | Historial paginado o nueva pregunta |
| PATCH | `/api/consultas/{id}` | Valorar una respuesta: `aceptada`, `corregida` (con comentario) o `marcada` |

La documentación interactiva del servicio de IA está en <http://localhost:8001/docs>.

## Relación con los requisitos R1 a R7

| Requisito | Cómo se cubre |
|---|---|
| R1 Consulta en lenguaje natural | Pantalla Asistente con preguntas libres y sugeridas |
| R2 Trazabilidad de fuentes | Cada respuesta cita archivo y líneas, o documento y sección, y permite abrir el archivo |
| R3 Detección de discrepancias | Pantalla Discrepancias: coincide, difiere y sin documentar |
| R4 Soporte multiformato | C# y PHP con tree-sitter; documentos Markdown, TXT, PDF y DOCX; repositorios Git o carpetas |
| R5 Validación humana | Aceptar, corregir o marcar cada respuesta; queda registrado en el historial |
| R6 Confidencialidad | Todo corre en infraestructura propia: el modelo se ejecuta localmente y el código no sale del equipo |
| R7 Usabilidad | Interfaz con Vuetify, navegación lateral, flujo de configuración en 4 pasos e instalable como PWA |
