import re
from pathlib import Path

import chromadb
import pymupdf
from sentence_transformers import SentenceTransformer

RAIZ = Path(__file__).resolve().parent.parent  # raíz del repo, para no depender del directorio de trabajo
RUTA_PDF = RAIZ / "data" / "pdfs" / "convocatoria_2026.pdf"
RUTA_DB = str(RAIZ / "db")
NOMBRE_COLECCION = "oposiciones"
MODELO_EMBEDDINGS = "paraphrase-multilingual-MiniLM-L12-v2"
TAM_CHUNK = 500   # caracteres máximos por fragmento
SOLAPE = 100      # solape, solo al partir un párrafo muy largo
MIN_CHARS = 40    # los fragmentos más cortos se descartan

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

def es_formulario(texto):
    """Los formularios para rellenar tienen muchos huecos de puntos o guiones bajos."""
    return len(re.findall(r"_{3,}|\.{5,}", texto)) >= 5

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


# Comienzo de un apartado ("8.6 Reconocimiento...", "3.3.g) Carecer de...", "APÉNDICE 3")
APARTADO = re.compile(
    r"^(\d{1,2}(\.\d{1,2})*(\.[a-z]\))?\.?\s+[A-ZÁÉÍÓÚÑ¿]"
    r"|\d{1,2}(\.\d{1,2})*\.[a-z]\)\s"
    r"|APÉNDICE \d+)"
)
# Párrafo que es solo el título de un apartado, sin contenido
TITULO = re.compile(
    r"^(\d{1,2}(\.\d{1,2})*\.?\s+[A-ZÁÉÍÓÚÑ][^.:]{3,90}[.:]?$|APÉNDICE \d+.{0,90}$)"
)


def agrupar_por_apartados(bloques):
    """Separa los párrafos en apartados. Un título se queda con lo que viene detrás."""
    grupos = []
    for b in bloques:
        solo_titulos = grupos and all(TITULO.match(x) for x in grupos[-1])
        if not grupos or (APARTADO.match(b) and not solo_titulos):
            grupos.append([])
        grupos[-1].append(b)
    return grupos


def trocear(bloques, tam=TAM_CHUNK, solape=SOLAPE):
    """Trocea cada apartado por separado, para no mezclar dos en el mismo fragmento."""
    trozos = []
    for grupo in agrupar_por_apartados(bloques):
        trozos.extend(juntar_parrafos(grupo, tam, solape))
    return trozos


def juntar_parrafos(bloques, tam, solape):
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


def sacar_anio(nombre):
    """convocatoria_2026.pdf -> 2026 (0 si el nombre no lleva año)."""
    m = re.search(r"(20\d{2})", nombre)
    return int(m.group(1)) if m else 0


def guardar(fragmentos, modelo=None):
    """Convierte los fragmentos en vectores y los guarda en Chroma.

    Si se pasa un `modelo` ya cargado se reutiliza; si no, se carga aquí.
    """
    if modelo is None:
        modelo = SentenceTransformer(MODELO_EMBEDDINGS)

    cliente = chromadb.PersistentClient(path=RUTA_DB)
    try:
        cliente.delete_collection(NOMBRE_COLECCION)  # empezamos de cero cada vez
    except Exception:
        pass
    col = cliente.create_collection(NOMBRE_COLECCION, metadata={"hnsw:space": "cosine"})

    textos = [f["texto"] for f in fragmentos]
    vectores = modelo.encode(textos, normalize_embeddings=True, show_progress_bar=True)
    anio = sacar_anio(RUTA_PDF.name)

    col.add(
        ids=[f"frag-{i}" for i in range(len(fragmentos))],
        documents=textos,
        embeddings=vectores.tolist(),
        metadatas=[
            {"fuente": RUTA_PDF.name, "pagina": f["pagina"], "anio": anio}
            for f in fragmentos
        ],
    )
    print(f"Guardados {col.count()} fragmentos en '{RUTA_DB}'")


def construir_base(modelo=None):
    """Lee el PDF, lo trocea y guarda los vectores en Chroma (reconstruye la colección)."""
    doc = pymupdf.open(RUTA_PDF)

    fragmentos = []  # cada uno: {"pagina": n, "texto": "..."}
    for n, pagina in enumerate(doc, start=1):
        texto_pagina = pagina.get_text()
        if es_pagina_tabla(texto_pagina) or es_formulario(texto_pagina):
            continue
        for trozo in trocear(limpiar_bloques(pagina)):
            fragmentos.append({"pagina": n, "texto": trozo})

    cortos = [f for f in fragmentos if len(f["texto"]) < MIN_CHARS]
    fragmentos = [f for f in fragmentos if len(f["texto"]) >= MIN_CHARS]

    print(f"Descartados por cortos (<{MIN_CHARS} caracteres): {len(cortos)}")
    for f in cortos[:10]:
        print(f"  pág. {f['pagina']}: {f['texto']!r}")

    longitudes = [len(f["texto"]) for f in fragmentos]
    print(f"\nFragmentos a guardar: {len(fragmentos)}")
    print(f"Longitud media: {sum(longitudes) // len(longitudes)}\n")

    guardar(fragmentos, modelo)


def main():
    construir_base()


if __name__ == "__main__":
    main()