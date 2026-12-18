import argparse
from typing import NamedTuple

import chromadb
from sentence_transformers import CrossEncoder, SentenceTransformer

from ingest import MODELO_EMBEDDINGS, NOMBRE_COLECCION, RUTA_DB, construir_base

MODELO_RERANKER = "cross-encoder/mmarco-mMiniLMv2-L12-H384-v1"
TOP_K = 4
CANDIDATOS = 20  # cuántos fragmentos se piden a la base antes de reordenarlos
# Si hasta el fragmento más cercano está más lejos que esto, se responde "No lo sé" sin llamar
# al LLM. Es alto a propósito: las distancias de preguntas con y sin respuesta se solapan, y
# con 0.60 se rechazaban preguntas válidas. El "no lo sé" fino lo decide el LLM.
UMBRAL = 0.75


class Recursos(NamedTuple):
    modelo: SentenceTransformer
    reranker: CrossEncoder
    coleccion: object  # chromadb.Collection


def _abrir_coleccion():
    """La colección ya construida, o None si no existe o está vacía."""
    try:
        col = chromadb.PersistentClient(path=RUTA_DB).get_collection(NOMBRE_COLECCION)
        return col if col.count() > 0 else None
    except Exception:
        return None


def cargar_recursos():
    """Carga los modelos y abre la colección; si no existe, la genera desde el PDF.

    Es costoso (descarga de modelos, ingesta): hay que llamarlo una sola vez y reutilizar el
    resultado. La app lo envuelve en st.cache_resource.
    """
    modelo = SentenceTransformer(MODELO_EMBEDDINGS)
    coleccion = _abrir_coleccion()
    if coleccion is None:
        print("No hay base vectorial: se genera desde el PDF (solo la primera vez).")
        construir_base(modelo)
        coleccion = _abrir_coleccion()
        if coleccion is None:
            raise RuntimeError("La ingesta terminó pero la colección sigue vacía.")
    return Recursos(modelo, CrossEncoder(MODELO_RERANKER), coleccion)


_recursos = None


def usar_recursos(recursos):
    """Fija los recursos ya cargados (los de st.cache_resource, en la app)."""
    global _recursos
    _recursos = recursos


def _r():
    """Los recursos en uso; en la terminal y la evaluación se cargan la primera vez."""
    global _recursos
    if _recursos is None:
        _recursos = cargar_recursos()
    return _recursos


def _mas_parecidos(pregunta, n):
    """Los n fragmentos más cercanos a la pregunta según los embeddings."""
    r = _r()
    vector = r.modelo.encode([pregunta], normalize_embeddings=True).tolist()
    res = r.coleccion.query(query_embeddings=vector, n_results=n)

    resultados = []
    for texto, meta, dist in zip(
        res["documents"][0], res["metadatas"][0], res["distances"][0]
    ):
        resultados.append(
            {"texto": texto, "pagina": meta["pagina"], "distancia": dist}
        )
    return resultados


def buscar(pregunta, k=TOP_K, reranquear=False, candidatos=CANDIDATOS):
    """Devuelve los k fragmentos más útiles para la pregunta.

    Sin reranker: los k más cercanos por embeddings.
    Con reranquear=True: se piden `candidatos` a la base y un modelo que lee pregunta y
    fragmento juntos los reordena; se devuelven los k mejores.
    'distancia' es siempre la de los embeddings.
    """
    encontrados = _mas_parecidos(pregunta, max(candidatos, k) if reranquear else k)
    if not reranquear:
        return encontrados[:k]

    pares = [(pregunta, c["texto"]) for c in encontrados]
    puntuaciones = _r().reranker.predict(pares)
    for c, p in zip(encontrados, puntuaciones):
        c["puntuacion"] = float(p)
    encontrados.sort(key=lambda c: c["puntuacion"], reverse=True)
    return encontrados[:k]


def distancia_minima(pregunta):
    """Distancia del fragmento más cercano por embeddings (la que usa el umbral)."""
    return _mas_parecidos(pregunta, 1)[0]["distancia"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pregunta", nargs="+")
    ap.add_argument("--reranker", action="store_true", help="reordenar con el reranker")
    args = ap.parse_args()

    pregunta = " ".join(args.pregunta)
    print(f"\nPregunta: {pregunta}\n")
    resultados = buscar(pregunta, reranquear=args.reranker)
    for i, r in enumerate(resultados, start=1):
        extra = f" | puntuación {r['puntuacion']:.2f}" if "puntuacion" in r else ""
        print(f"{i}. [pág. {r['pagina']}] distancia {r['distancia']:.3f}{extra}")
        print(f"   {r['texto'][:300]}\n")


if __name__ == "__main__":
    main()