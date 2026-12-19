# 🗺️ Roadmap

Cada versión termina con una medición. Una mejora solo se queda si sube la nota de la evaluación. Las versiones se pueden reordenar según lo que más valga la pena.

> Estado actual: **v1.2.0** (ver [CHANGELOG](../CHANGELOG.md)).

## Próximas versiones

### v1.1 · Evaluación (la base de todo)
- [x] Batería de 25-30 preguntas en `eval/preguntas.csv`, con la página correcta
- [x] Incluir preguntas coloquiales, con siglas y sin respuesta en el documento
- [x] `eval/evaluar.py`: acierto en el puesto 1 y en el top 4, con registro en `eval/resultados.csv`
- [x] Tabla de resultados de la v1.0.0 en el README
- **Hecho cuando:** hay un número de partida reproducible con un solo comando

### v1.2 · Calidad de la recuperación
Una mejora cada vez, midiendo antes y después:
- [x] Reescritura de la pregunta: probada y descartada (sin mejora: 68% / 94% con y sin ella)
- [x] Modelo de embeddings mejor para español: probado `multilingual-e5-base` y descartado (empate: 68% / 94%)
- [x] Troceado por apartados numerados, con el título pegado a su contenido: puesto 1 del 68% al 74%, top-4 del 94% al 97%
- [x] Descartar formularios y apéndices con campos en blanco: mismo acierto (68% / 94%) con 37 fragmentos menos
- [x] Reranker (`--reranker`): puesto 1 del 50% al 68%, top-4 del 88% al 94%
- [x] Calibrar el umbral con preguntas que sí y que no tienen respuesta: de 0.60 a 0.75, las distancias se solapan y el "no lo sé" lo decide el LLM
- **Hecho cuando:** el acierto en el puesto 1 mejora de forma medible respecto a la v1.1


### v1.3 · Interfaz y demo
- [x] Interfaz web con Streamlit (`src/app.py`): respuesta, citas `[pág. N]` y fragmentos usados con su página
- [x] Preguntas de ejemplo, historial, botón "Nueva consulta" y aviso de proyecto no oficial
- [x] Límites de uso: 15 preguntas por sesión y 300 caracteres por pregunta
- [x] Clave de Gemini en `st.secrets` (con `.env` como respaldo local); `db/`, `.env` y `secrets.toml` fuera de git
- [x] La app genera la base vectorial sola si no existe, para arrancar en Streamlit Cloud
- [x] Despliegue público en Streamlit Cloud con la clave en secretos
- **Hecho cuando:** cualquiera puede probarlo desde un enlace

### v1.4 · Más documentos
- [ ] Indexar varios PDFs (convocatoria 2025, guía de trayectoria profesional)
- [ ] Filtrar por año usando los metadatos que ya se guardan (`anio`, `fuente`)
- [ ] Mostrar el nombre del documento en las citas, no solo la página
- [ ] Preguntas de evaluación que dependan del año
- **Hecho cuando:** una pregunta sobre 2025 y otra sobre 2026 devuelven datos de su año

### v1.5 · Modelo local y conversación
- [ ] Ollama como alternativa a Gemini, configurable
- [ ] Comparación de calidad entre modelos con la misma evaluación
- [ ] Memoria de la conversación para preguntas de seguimiento

### v2.0 · Tablas de plazas y producción
- [ ] Extraer e indexar las páginas de tablas por filas (especialidad y destino), hoy descartadas
- [ ] Base SQLite para preguntas de contar o comparar plazas
- [ ] Búsqueda híbrida (semántica + palabras clave) si la evaluación lo justifica
- [ ] API (FastAPI), tests automáticos y CI

## Cómo trabajar cada versión

La rama `main` siempre contiene la última versión estable. Cada versión nueva sigue este ciclo:

```bash
# 1. Rama para la funcionalidad
git checkout -b feature/evaluacion

# 2. Desarrollar y hacer commits
git commit -m "Añade script de evaluación de la recuperación"

# 3. Apuntar los cambios en CHANGELOG.md, bajo [Sin publicar]

# 4. Abrir un Pull Request hacia main y fusionarlo

# 5. Al publicar: mover [Sin publicar] a su versión con fecha,
#    actualizar la tabla de versiones del README y crear la etiqueta
git tag -a v1.1.0 -m "v1.1.0: evaluación"
git push origin v1.1.0
```

Después, en GitHub: **Releases → Draft a new release** y elige la etiqueta.

### Qué número toca

| Cambio | Ejemplo | Sube |
|---|---|---|
| Arreglo sin cambiar el comportamiento | Corregir un fallo de troceado | `1.0.0` → `1.0.1` |
| Funcionalidad nueva compatible | Evaluación, interfaz web, más documentos | `1.0.0` → `1.1.0` |
| Cambio que rompe el uso anterior | Cambiar la estructura de `db/` o los comandos | `1.x` → `2.0.0` |