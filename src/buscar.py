import sys

import chromadb
from sentence_transformers import SentenceTransformer

RUTA_DB = "db"
NOMBRE_COLECCION = "oposiciones"
MODELO_EMBEDDINGS = "paraphrase-multilingual-MiniLM-L12-v2"
TOP_K = 4

modelo = SentenceTransformer(MODELO_EMBEDDINGS)
coleccion = chromadb.PersistentClient(path=RUTA_DB).get_collection(NOMBRE_COLECCION)


def buscar(pregunta, k=TOP_K):
    """Devuelve los k fragmentos más parecidos a la pregunta."""
    vector = modelo.encode([pregunta], normalize_embeddings=True).tolist()
    res = coleccion.query(query_embeddings=vector, n_results=k)

    resultados = []
    for texto, meta, dist in zip(
        res["documents"][0], res["metadatas"][0], res["distances"][0]
    ):
        resultados.append(
            {"texto": texto, "pagina": meta["pagina"], "distancia": dist}
        )
    return resultados


def main():
    if len(sys.argv) < 2:
        sys.exit('Uso: python src/buscar.py "tu pregunta"')

    pregunta = " ".join(sys.argv[1:])
    print(f"\nPregunta: {pregunta}\n")
    for i, r in enumerate(buscar(pregunta), start=1):
        print(f"{i}. [pág. {r['pagina']}] distancia {r['distancia']:.3f}")
        print(f"   {r['texto'][:300]}\n")


if __name__ == "__main__":
    main()