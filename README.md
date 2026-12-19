<div align="center">

# ⚓ RAG · Tropa y Marinería

**Pregunta en lenguaje natural sobre la convocatoria 2026 de acceso a las escalas de Tropa y Marinería y obtén respuestas con la página exacta del BOE.**

![Versión](https://img.shields.io/badge/versi%C3%B3n-v1.2.0-1f6feb?style=for-the-badge)
![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)
![ChromaDB](https://img.shields.io/badge/ChromaDB-vectores-FF6F00?style=for-the-badge)
![Gemini](https://img.shields.io/badge/Gemini-LLM-8E75B2?style=for-the-badge&logo=googlegemini&logoColor=white)

[Demo](#-demo) · [Cómo funciona](#-cómo-funciona) · [Instalación](#-instalación) · [Uso](#-uso) · [Limitaciones](#️-limitaciones-de-la-v1) · [Versiones](#️-versiones)

</div>

---

## 🎬 Demo

🔗 **Prueba la app:** _enlace pendiente de publicar_

![La app respondiendo sobre la edad máxima, con la cita de la página del BOE](docs/img/captura.jpg)

> La demo pública admite **15 preguntas por sesión** y **300 caracteres por pregunta**, para proteger la cuota gratuita de Gemini. Tras un periodo de inactividad la app se duerme y la primera visita puede tardar un par de minutos en arrancar.

## ✨ ¿Qué es?

Un sistema **RAG** (*Retrieval-Augmented Generation*) sobre el PDF oficial de la convocatoria 2026. En vez de dejar que un modelo "se invente" la respuesta, primero **busca los fragmentos relevantes del documento** y solo entonces le pide al LLM que conteste **usando únicamente ese texto**.

- 📌 **Cita siempre la fuente**: cada dato lleva su `[pág. N]`.
- 🛑 **Admite cuando no sabe**: si la respuesta no está en el documento, responde `No lo sé con los documentos disponibles.` (y si la pregunta no se parece en nada, ni siquiera llama al LLM).
- 🇪🇸 **Todo en español**: embeddings multilingües y respuestas en español.
- 🔁 **Resistente a fallos**: si un modelo está saturado (`503`) o sin cupo (`429`), prueba automáticamente con el siguiente.

## 🧠 Cómo funciona

```mermaid
flowchart LR
    subgraph INGESTA ["1 · Ingesta (una sola vez)"]
        A["📄 PDF del BOE"] --> B["🧹 Limpia cabeceras<br/>y páginas de tablas"]
        B --> C["✂️ Trocea por apartados<br/>(≤500 caracteres)"]
        C --> D["🔢 Embeddings<br/>MiniLM multilingüe"]
        D --> E[("🗄️ ChromaDB<br/>db/")]
    end

    subgraph CONSULTA ["2 · Consulta"]
        Q["❓ Pregunta"] --> F["🔎 Búsqueda semántica + reranker<br/>20 candidatos → top 4"]
        E --> F
        F --> G{"¿Distancia<br/>≤ 0.75?"}
        G -- No --> H["🛑 No lo sé"]
        G -- Sí --> I["🤖 Gemini<br/>responde solo con el contexto"]
        I --> J["✅ Respuesta + [pág. N]"]
    end
```

## 🗂️ Estructura del proyecto

```
rag-tropa-marineria/
├── data/
│   └── pdfs/
│       └── convocatoria_2026.pdf   # documento fuente (BOE)
├── src/
│   ├── app.py                      # interfaz web (Streamlit)
│   ├── ingest.py                   # PDF → fragmentos → vectores → ChromaDB
│   ├── buscar.py                   # búsqueda semántica + reranker
│   └── responder.py                # búsqueda + LLM → respuesta con citas
├── eval/
│   ├── preguntas.csv               # preguntas etiquetadas con su página
│   ├── evaluar.py                  # mide la recuperación (sin LLM)
│   └── resultados.csv              # registro de experimentos
├── docs/
│   ├── ROADMAP.md                  # próximas versiones
│   └── img/captura.jpg             # captura de la app para este README
├── .streamlit/config.toml          # tema de la interfaz
├── .env.example                    # plantilla de variables de entorno
├── CHANGELOG.md                    # historial de versiones
└── requirements.txt
```

## 🚀 Instalación

**Requisitos:** Python 3.10+ y una API key de Gemini ([consíguela en Google AI Studio](https://aistudio.google.com/apikey)).

```bash
# 1. Clona el repositorio
git clone https://github.com/MiguelMcx/rag-tropa-marineria.git
cd rag-tropa-marineria

# 2. Crea y activa un entorno virtual
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

# 3. Instala las dependencias
pip install -r requirements.txt

# 4. Configura tu API key
cp .env.example .env            # Windows: copy .env.example .env
# edita .env y pon tu GEMINI_API_KEY
```

> La primera ejecución descarga el modelo de embeddings (unos cientos de MB), así que tardará un poco más.

## 💬 Uso

Todos los comandos se lanzan **desde la raíz del repositorio**.

### 1. Indexar el documento

```bash
python src/ingest.py
```

Lee el PDF, lo trocea y guarda los vectores en `db/`. Cada ejecución **reconstruye la colección desde cero**.

> Este paso es opcional para la app: si `db/` no existe, `streamlit run` la genera sola al arrancar (así funciona en Streamlit Cloud).

### 2. Abrir la app

```bash
streamlit run src/app.py
```

Se abre en `http://localhost:8501`, con preguntas de ejemplo y las fuentes de cada respuesta. La clave se lee de `st.secrets` (`.streamlit/secrets.toml`) y, si no está, de `.env`.

### 3. Preguntar desde la terminal

```bash
python src/responder.py "¿Cuál es el plazo para presentar la solicitud?"
```

Imprime la respuesta con sus citas `[pág. N]`, los fragmentos recuperados (con su distancia) y el modelo que contestó.

### 4. Solo buscar (sin LLM)

Útil para depurar qué está recuperando el sistema:

```bash
python src/buscar.py "requisitos de edad" --reranker
```

## ⚙️ Parámetros ajustables

| Parámetro | Valor | Archivo | Qué controla |
|---|---|---|---|
| `TAM_CHUNK` | `500` | `ingest.py` | Caracteres máximos por fragmento |
| `SOLAPE` | `100` | `ingest.py` | Solape al partir un párrafo muy largo |
| `MIN_CHARS` | `40` | `ingest.py` | Los fragmentos más cortos se descartan |
| `MODELO_EMBEDDINGS` | `paraphrase-multilingual-MiniLM-L12-v2` | `ingest.py`, `buscar.py` | Modelo que genera los vectores |
| `TOP_K` | `4` | `buscar.py`, `responder.py` | Fragmentos que se pasan al LLM |
| `UMBRAL` | `0.75` | `buscar.py` | Distancia coseno máxima; por encima se responde "No lo sé" |
| `MODELOS` | 3 modelos Gemini | `responder.py` | Orden de prueba si uno falla con 429/503 |

Si cambias el modelo de embeddings, vuelve a ejecutar `python src/ingest.py`.

## Resultados de evaluación

Medido con 40 preguntas etiquetadas a mano (34 con respuesta y 6 sin ella). La página esperada es la del visor del PDF.

| Versión | Puesto 1 | Top-4 | MRR |
|---|---|---|---|
| v1.0.0 | 50% | 88% | 0.67 |
| v1.2.0 | **74%** | **97%** | **0.84** |

**Limitaciones:** el banco es pequeño y la mayoría de preguntas son del autor. Mide solo la recuperación, no la respuesta final del LLM. Algunas preguntas tienen más de una página válida y solo se etiquetó una.

## ⚠️ Limitaciones de la v1

- **Las tablas de plazas no están indexadas.** Las páginas de tablas (especialidades y destinos) se descartan a propósito en la ingesta, así que el sistema no puede responder sobre plazas concretas.
- **Las preguntas muy coloquiales pueden fallar** (p. ej. "¿puedo entrar si no tengo la eso?").
- **Un solo documento**: la convocatoria 2026.
- **Sin memoria de conversación**: cada pregunta se trata de forma independiente.
- **No es una fuente oficial.** Es una herramienta informativa; ante cualquier duda, consulta siempre el BOE y los canales oficiales del Ministerio de Defensa.

## 🏷️ Versiones

El proyecto sigue [Versionado Semántico](https://semver.org/lang/es/) y cada versión queda registrada en:

- 📜 [`CHANGELOG.md`](CHANGELOG.md): qué cambió en cada versión.
- 🗺️ [`docs/ROADMAP.md`](docs/ROADMAP.md): qué viene después y cómo se trabaja cada versión.
- 🔖 [Releases](https://github.com/MiguelMcx/rag-tropa-marineria/releases): cada versión publicada, con su código.

| Versión | Estado | Resumen |
|---|---|---|
| **v1.2.0** | ✅ Actual | Mejor recuperación: reranker, troceado por apartados y umbral calibrado |
| v1.1.0 | Publicada | Evaluación de la recuperación con preguntas etiquetadas |
| v1.0.0 | Publicada | RAG completo por línea de comandos: ingesta, búsqueda semántica y respuestas con citas |
| v1.3+ | 🧭 Planificada | Ver el [roadmap](docs/ROADMAP.md) |

## 🛠️ Stack

[PyMuPDF](https://pymupdf.readthedocs.io/) · [sentence-transformers](https://www.sbert.net/) · [ChromaDB](https://www.trychroma.com/) · [Gemini](https://ai.google.dev/) (vía API compatible con OpenAI)

---

<div align="center">

Hecho con ⚓ por [MiguelMcx](https://github.com/MiguelMcx)

</div>
