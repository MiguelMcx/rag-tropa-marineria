import random
import re
from pathlib import Path

import pymupdf

RUTA_PDF = Path("data/pdfs/convocatoria_2026.pdf")

TAM_CHUNK = 500   # caracteres máximos por fragmento
SOLAPE = 100      # solape, solo al partir un párrafo muy largo

# Patrones que identifican la cabecera del BOE (se repite en cada página)
PATRONES_CABECERA = [
    r"^BOLETÍN OFICIAL DEL ESTADO",
    r"^Núm\. \d+",
    r"^Sec\. [IVX]+\.[A-Z]\.",
    r"cve: BOE-",
    r"Verificable en https://www\.boe\.es",
]


def es_pagina_tabla(texto):
    """Las páginas de tablas de plazas llevan estas dos frases en su cabecera."""
    return "Especialidad" in texto and "Destino durante el compromiso" in texto


def es_cabecera(texto):
    return any(re.search(p, texto) for p in PATRONES_CABECERA)


def limpiar_bloques(pagina):
    """Devuelve los párrafos de una página, sin cabecera y con los espacios normalizados."""
    resultado = []
    for b in pagina.get_text("blocks"):
        if b[6] != 0:  # 0 = texto, 1 = imagen
            continue
        texto = " ".join(b[4].split())
        if not texto or es_cabecera(texto):
            continue
        resultado.append(texto)
    return resultado


def partir_largo(texto, tam, solape):
    """Parte un texto muy largo en trozos de tamaño fijo con solapamiento."""
    trozos, i = [], 0
    while i < len(texto):
        trozos.append(texto[i : i + tam])
        if i + tam >= len(texto):
            break
        i += tam - solape
    return trozos


def trocear(bloques, tam=TAM_CHUNK, solape=SOLAPE):
    """Junta párrafos completos hasta llegar al tamaño máximo, sin cortarlos."""
    trozos, actual = [], ""
    for b in bloques:
        if len(b) > tam:
            if actual:
                trozos.append(actual)
                actual = ""
            trozos.extend(partir_largo(b, tam, solape))
        elif actual and len(actual) + 1 + len(b) > tam:
            trozos.append(actual)
            actual = b
        else:
            actual = f"{actual} {b}".strip()
    if actual:
        trozos.append(actual)
    return trozos


def main():
    doc = pymupdf.open(RUTA_PDF)

    fragmentos = []  # cada uno: {"pagina": n, "texto": "..."}
    for n, pagina in enumerate(doc, start=1):
        if es_pagina_tabla(pagina.get_text()):
            continue
        for trozo in trocear(limpiar_bloques(pagina)):
            fragmentos.append({"pagina": n, "texto": trozo})

    longitudes = [len(f["texto"]) for f in fragmentos]
    print(f"Fragmentos: {len(fragmentos)}")
    print(
        f"Longitud media: {sum(longitudes) // len(longitudes)} | "
        f"mínima: {min(longitudes)} | máxima: {max(longitudes)}"
    )

    print("\n--- 5 fragmentos al azar ---")
    for f in random.sample(fragmentos, 5):
        print(f"\n[pág. {f['pagina']}] ({len(f['texto'])} caracteres)\n{f['texto']}")


if __name__ == "__main__":
    main()