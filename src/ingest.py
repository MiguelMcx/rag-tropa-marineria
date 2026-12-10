import re
from pathlib import Path

import pymupdf

RUTA_PDF = Path("data/pdfs/convocatoria_2026.pdf")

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


def main():
    doc = pymupdf.open(RUTA_PDF)

    paginas = []  # lista de (nº de página, [párrafos])
    n_tablas = 0
    for n, pagina in enumerate(doc, start=1):
        if es_pagina_tabla(pagina.get_text()):
            n_tablas += 1
            continue
        paginas.append((n, limpiar_bloques(pagina)))

    total_bloques = sum(len(bloques) for _, bloques in paginas)
    print(f"Páginas totales: {len(doc)}")
    print(f"Páginas de tabla (descartadas): {n_tablas}")
    print(f"Páginas de texto: {len(paginas)}")
    print(f"Bloques de texto limpios: {total_bloques}")

    # Comprobación visual con una página
    n, bloques = paginas[2]
    print(f"\n--- Página {n}: {len(bloques)} bloques ---")
    for b in bloques[:3]:
        print(f"* {b}\n")
    print("Último bloque:", bloques[-1])


if __name__ == "__main__":
    main()