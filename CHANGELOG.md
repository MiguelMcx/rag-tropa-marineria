# Changelog

Todos los cambios relevantes del proyecto se documentan en este archivo.

El formato sigue [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/) y el proyecto usa [Versionado Semántico](https://semver.org/lang/es/).

## [Sin publicar]

### Añadido
- Reranker opcional (`--reranker`) que reordena 20 candidatos: puesto 1 del 50% al 68%, top-4 del 88% al 94%.

### Cambiado
- La ingesta descarta las páginas de formularios con campos en blanco: de 378 a 341 fragmentos, con el mismo acierto (puesto 1 68%, top-4 94%).

### Probado y descartado
- Reescritura de la pregunta con LLM (`--reescribir`): no mejora al reranker (puesto 1 68%, top-4 94%) y añade coste y latencia. Queda desactivada.
- Embeddings `intfloat/multilingual-e5-base`: empata con MiniLM usando el reranker (puesto 1 68%, top-4 94%) y el modelo pesa bastante más.

## [1.1.0] - 2026-12-11

### Añadido
- Banco de 40 preguntas etiquetadas (`eval/preguntas.csv`).
- Script de evaluación (`eval/evaluar.py`): puesto 1, top-k, MRR y rechazo de preguntas sin respuesta.
- Registro de experimentos en `eval/resultados.csv`.

## [1.0.0] - 2026-12-10

Primera versión: sistema RAG completo por línea de comandos sobre la convocatoria 2026 de Tropa y Marinería.

### Añadido
- **Ingesta** (`src/ingest.py`): lectura del PDF con PyMuPDF, eliminación de las cabeceras repetidas del BOE y descarte de las páginas de tablas de plazas.
- **Troceado por párrafos** (máx. 500 caracteres, solape de 100 solo en párrafos largos) y descarte de fragmentos de menos de 40 caracteres.
- **Embeddings multilingües** (`paraphrase-multilingual-MiniLM-L12-v2`) almacenados en ChromaDB con distancia coseno.
- **Búsqueda semántica** (`src/buscar.py`) de los 4 fragmentos más parecidos.
- **Respuestas con LLM** (`src/responder.py`) vía Gemini con API compatible con OpenAI, siempre con cita de página `[pág. N]`.
- **Umbral de confianza** (0.60): si ningún fragmento se parece lo bastante, responde "No lo sé con los documentos disponibles." sin llamar al LLM.
- **Respaldo entre modelos**: si un modelo devuelve 429 o 503, se prueba el siguiente de la lista.
- Utilidades de diagnóstico `src/probar_gemini.py` y `src/probar_modelos.py`.
- `README.md`, `CHANGELOG.md`, `ROADMAP.md` y `.env.example`.

### Corregido
- `requirements.txt` ahora incluye `python-dotenv`, que `responder.py` y `probar_modelos.py` importaban sin que estuviera declarado.

### Limitaciones conocidas
- Las tablas de plazas no se indexan, así que no se pueden responder preguntas sobre plazas concretas.
- Solo hay un documento y solo línea de comandos.

[Sin publicar]: https://github.com/MiguelMcx/rag-tropa-marineria/compare/v1.1.0...HEAD
[1.1.0]: https://github.com/MiguelMcx/rag-tropa-marineria/compare/v1.0.0...v1.1.0
[1.0.0]: https://github.com/MiguelMcx/rag-tropa-marineria/releases/tag/v1.0.0
