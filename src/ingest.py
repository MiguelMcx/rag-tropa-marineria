from pathlib import Path
import pymupdf
def es_pagina_tabla(texto):
    return "Especialidad" in texto and "Destino durante el compromiso" in texto

ruta = Path("data/pdfs/convocatoria_2026.pdf")

doc = pymupdf.open(ruta)
print(f"Página:{len(doc)}")

paginas_texto = []
for n, pagina in enumerate(doc, start=1):
    texto = pagina.get_text()
    if not es_pagina_tabla(texto):
        paginas_texto.append((n, texto))

print(f"Páginas de texto: {len(paginas_texto)} de {len(doc)}")

n, texto = paginas_texto[2]      # la tercera página de texto
print(f"--- Página {n} ---")
print(texto)