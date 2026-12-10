# 🗺️ Roadmap

Ideas para las próximas versiones. No son compromisos: se reordenan según lo que más valga la pena.

> Estado actual: **v1.0.0** (ver [CHANGELOG](CHANGELOG.md)).

## Próximas versiones

### v1.1 · Interfaz de chat
- [ ] Interfaz web sencilla (Streamlit o Gradio) para preguntar sin usar la terminal
- [ ] Mostrar las citas `[pág. N]` y los fragmentos usados junto a la respuesta

### v1.2 · Tablas de plazas
- [ ] Extraer e indexar las páginas de tablas (especialidad y destino), hoy descartadas
- [ ] Responder preguntas sobre plazas concretas

### v1.3 · Más documentos
- [ ] Indexar varios PDFs (otras convocatorias, años anteriores)
- [ ] Filtrar por año usando los metadatos que ya se guardan (`anio`, `fuente`)

### v1.4 · Conversación
- [ ] Memoria de la conversación para preguntas de seguimiento
- [ ] Mostrar el nombre del documento en las citas, no solo la página

### v2.0 · Calidad y despliegue
- [ ] Conjunto de preguntas de evaluación para medir la calidad de las respuestas
- [ ] Búsqueda híbrida (semántica + palabras clave) y reordenación de resultados
- [ ] API (FastAPI) y despliegue
- [ ] Tests automáticos

## Cómo trabajar cada versión

La rama `main` siempre contiene la última versión estable. Cada versión nueva sigue este ciclo:

```bash
# 1. Rama para la funcionalidad
git checkout -b feature/interfaz-web

# 2. Desarrollar y hacer commits
git commit -m "Añade interfaz web con Streamlit"

# 3. Apuntar los cambios en CHANGELOG.md, bajo [Sin publicar]

# 4. Abrir un Pull Request hacia main y fusionarlo

# 5. Al publicar: mover [Sin publicar] a su versión con fecha,
#    actualizar la tabla de versiones del README y crear la etiqueta
git tag -a v1.1.0 -m "v1.1.0: interfaz web"
git push origin v1.1.0
```

Después, en GitHub: **Releases → Draft a new release** y elige la etiqueta.

### Qué número toca

| Cambio | Ejemplo | Sube |
|---|---|---|
| Arreglo sin cambiar el comportamiento | Corregir un fallo de troceado | `1.0.0` → `1.0.1` |
| Funcionalidad nueva compatible | Interfaz web, tablas de plazas | `1.0.0` → `1.1.0` |
| Cambio que rompe el uso anterior | Cambiar la estructura de `db/` o los comandos | `1.x` → `2.0.0` |
