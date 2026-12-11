import argparse

import chromadb
from sentence_transformers import CrossEncoder, SentenceTransformer

RUTA_DB = "db"
NOMBRE_COLECCION = "oposiciones"
MODELO_EMBEDDINGS = "paraphrase-multilingual-MiniLM-L12-v2"
MODELO_RERANKER = "cross-encoder/mmarco-mMiniLMv2-L12-H384-v1"
TOP_K = 4
CANDIDATOS = 20  # cuántos fragmentos se piden a la base antes de reordenarlos

modelo = SentenceTransformer(MODELO_EMBEDDINGS)
coleccion = chromadb.PersistentClient(path=RUTA_DB).get_collection(NOMBRE_COLECCION)

_reranker = None  # se carga solo la primera vez que se usa


def _cargar_reranker():
    global _reranker
    if _reranker is None:
        _reranker = CrossEncoder(MODELO_RERANKER)
    return _reranker


def _mas_parecidos(pregunta, n):
    """Los n fragmentos más cercanos a la pregunta según los embeddings."""
    vector = modelo.encode([pregunta], normalize_embeddings=True).tolist()
    res = coleccion.query(query_embeddings=vector, n_results=n)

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

    Sin reranquear (como en la v1.0.0): los k más cercanos por embeddings.
    Con reranquear=True: se piden `candidatos` a la base y un modelo que lee
    pregunta y fragmento juntos los reordena; se devuelven los k mejores.
    'distancia' siempre es la de los embeddings (no cambia con el reranker).
    """
    if not reranquear:
        return _mas_parecidos(pregunta, k)

    encontrados = _mas_parecidos(pregunta, max(candidatos, k))
    pares = [(pregunta, c["texto"]) for c in encontrados]
    puntuaciones = _cargar_reranker().predict(pares)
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
    for i, r in enumerate(buscar(pregunta, reranquear=args.reranker), start=1):
        extra = f" | puntuación {r['puntuacion']:.2f}" if "puntuacion" in r else ""
        print(f"{i}. [pág. {r['pagina']}] distancia {r['distancia']:.3f}{extra}")
        print(f"   {r['texto'][:300]}\n")


if __name__ == "__main__":
    main()