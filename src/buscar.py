import argparse
import os
import sys
import time
from itertools import zip_longest

import chromadb
import openai
from dotenv import load_dotenv
from openai import OpenAI
from sentence_transformers import CrossEncoder, SentenceTransformer

load_dotenv()

RUTA_DB = "db"
NOMBRE_COLECCION = "oposiciones"
MODELO_EMBEDDINGS = "paraphrase-multilingual-MiniLM-L12-v2"
MODELO_RERANKER = "cross-encoder/mmarco-mMiniLMv2-L12-H384-v1"
TOP_K = 4
CANDIDATOS = 20  # cuántos fragmentos se piden a la base antes de reordenarlos
# Si hasta el fragmento más cercano está más lejos que esto, se responde "No lo sé" sin llamar
# al LLM. Es alto a propósito: las distancias de preguntas con y sin respuesta se solapan, y
# con 0.60 se rechazaban preguntas válidas. El "no lo sé" fino lo decide el LLM.
UMBRAL = 0.75

# Para la reescritura de preguntas: se prueban en orden si uno está saturado (503) o sin cupo (429)
MODELOS_LLM = ["gemini-3.5-flash-lite", "gemini-3.8-flash", "gemini-3.1-flash-lite"]
PAUSA_ENTRE_LLAMADAS = 4.5  # segundos; el plan gratuito limita las peticiones por minuto
REINTENTOS = 3  # vueltas por la lista de modelos antes de rendirse
ESPERA_REINTENTO = 15  # segundos entre vueltas

REESCRITOR = """Reescribes preguntas de opositores para buscarlas en el texto de la convocatoria oficial (BOE) de acceso a Tropa y Marinería.

Reglas:
- Devuelve SOLO la consulta reescrita, en una línea de máximo 20 palabras.
- Usa el vocabulario formal de la convocatoria. Ejemplos: "eso" -> "Graduado en Educación Secundaria Obligatoria"; "papeles" -> "documentación"; "apuntarme" -> "solicitud de cita previa".
- No añadas datos, cifras ni condiciones que la pregunta no contenga.
- No respondas a la pregunta."""

modelo = SentenceTransformer(MODELO_EMBEDDINGS)
coleccion = chromadb.PersistentClient(path=RUTA_DB).get_collection(NOMBRE_COLECCION)

_reranker = None  # se carga solo la primera vez que se usa
_cliente = None  # idem
_ultima_llamada = 0.0
_cache_reescrituras = {}


def _cargar_reranker():
    global _reranker
    if _reranker is None:
        _reranker = CrossEncoder(MODELO_RERANKER)
    return _reranker


def _cargar_cliente():
    global _cliente
    if _cliente is None:
        if not os.environ.get("GEMINI_API_KEY"):
            sys.exit("Falta GEMINI_API_KEY (ponla en el archivo .env) para usar la reescritura.")
        _cliente = OpenAI(
            api_key=os.environ["GEMINI_API_KEY"],
            base_url="https://generativelanguage.googleapis.com/v1beta/openai/",
            max_retries=1,
        )
    return _cliente


def reescribir(pregunta):
    """Reescribe la pregunta con el vocabulario de la convocatoria.

    Si el LLM no responde, devuelve la pregunta original (la búsqueda sigue funcionando).
    """
    global _ultima_llamada
    if pregunta in _cache_reescrituras:
        return _cache_reescrituras[pregunta]

    cliente = _cargar_cliente()
    mensajes = [
        {"role": "system", "content": REESCRITOR},
        {"role": "user", "content": pregunta},
    ]

    espera = PAUSA_ENTRE_LLAMADAS - (time.time() - _ultima_llamada)
    if espera > 0:
        time.sleep(espera)

    resultado = pregunta
    for vuelta in range(REINTENTOS):
        if vuelta:
            time.sleep(ESPERA_REINTENTO)
        for nombre in MODELOS_LLM:
            try:
                resp = cliente.chat.completions.create(
                    model=nombre, temperature=0, messages=mensajes
                )
            except openai.APIStatusError as e:
                if e.status_code in (429, 503):
                    continue
                raise
            texto = (resp.choices[0].message.content or "").strip()
            linea = texto.splitlines()[0].strip(' "«»') if texto else ""
            if linea:
                resultado = linea
            break
        else:
            continue
        break
    else:
        print(f"AVISO: el LLM no respondió; se usa la pregunta original: {pregunta}")

    _ultima_llamada = time.time()
    _cache_reescrituras[pregunta] = resultado
    return resultado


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


def _intercalar(listas, n):
    """Mezcla listas por turnos (1.º de A, 1.º de B, 2.º de A...) sin repetir fragmentos.

    Así ninguna de las dos búsquedas tapa a la otra, aunque sus distancias no se parezcan.
    """
    vistos = set()
    salida = []
    for grupo in zip_longest(*listas):
        for c in grupo:
            if c is None or c["texto"] in vistos:
                continue
            vistos.add(c["texto"])
            salida.append(c)
    return salida[:n]


def buscar(pregunta, k=TOP_K, reranquear=False, candidatos=CANDIDATOS, con_reescritura=False):
    """Devuelve los k fragmentos más útiles para la pregunta.

    Base (v1.0.0): los k más cercanos por embeddings.
    con_reescritura=True: se busca también con la pregunta reescrita por el LLM y
        se intercalan los resultados de las dos búsquedas.
    reranquear=True: se piden `candidatos` a la base y un modelo que lee pregunta y
        fragmento juntos los reordena; se devuelven los k mejores. El reranker siempre
        lee la pregunta ORIGINAL del usuario.
    'distancia' es siempre la de los embeddings de la búsqueda que trajo el fragmento.
    """
    n = max(candidatos, k) if reranquear else k
    encontrados = _mas_parecidos(pregunta, n)

    if con_reescritura:
        nueva = reescribir(pregunta)
        if nueva != pregunta:
            encontrados = _intercalar([encontrados, _mas_parecidos(nueva, n)], 2 * n if reranquear else k)

    if not reranquear:
        return encontrados[:k]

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
    ap.add_argument("--reescribir", action="store_true", help="buscar también con la pregunta reescrita")
    args = ap.parse_args()

    pregunta = " ".join(args.pregunta)
    print(f"\nPregunta: {pregunta}")
    if args.reescribir:
        print(f"Reescrita como: {reescribir(pregunta)}")
    print()
    resultados = buscar(pregunta, reranquear=args.reranker, con_reescritura=args.reescribir)
    for i, r in enumerate(resultados, start=1):
        extra = f" | puntuación {r['puntuacion']:.2f}" if "puntuacion" in r else ""
        print(f"{i}. [pág. {r['pagina']}] distancia {r['distancia']:.3f}{extra}")
        print(f"   {r['texto'][:300]}\n")


if __name__ == "__main__":
    main()