import os
import sys
from functools import cache

import openai
from dotenv import load_dotenv
from openai import OpenAI

from buscar import UMBRAL, buscar, distancia_minima

# Se prueban en orden: si uno está saturado (503) o sin cupo (429), se pasa al siguiente
MODELOS = ["gemini-3.5-flash-lite", "gemini-3.8-flash", "gemini-3.1-flash-lite"]
TOP_K = 4

SYSTEM = """Eres un asistente informativo sobre el acceso a las escalas de Tropa y Marinería (convocatoria 2026).

Reglas:
1. Responde SOLO con la información de los fragmentos que se te dan. No uses conocimiento externo.
2. Cita siempre la página de cada dato con el formato [pág. N].
3. Si la respuesta no está en los fragmentos, responde exactamente: "No lo sé con los documentos disponibles."
4. Responde en español, de forma clara y breve."""


def _leer_clave():
    """La clave de Gemini: primero de st.secrets (Streamlit Cloud o secrets.toml local) y, si no
    está, de la variable de entorno / .env (terminal y desarrollo local)."""
    try:
        import streamlit as st

        clave = st.secrets.get("GEMINI_API_KEY")
        if clave:
            return clave
    except Exception:
        pass  # sin streamlit o sin secretos configurados: se prueba con el entorno

    load_dotenv()
    clave = os.environ.get("GEMINI_API_KEY")
    if not clave:
        raise RuntimeError(
            "Falta GEMINI_API_KEY: defínela en st.secrets (.streamlit/secrets.toml) o en .env"
        )
    return clave


@cache
def _cliente():
    """Se crea la primera vez que se usa, no al importar el módulo."""
    return OpenAI(
        api_key=_leer_clave(),
        base_url="https://generativelanguage.googleapis.com/v1beta/openai/",
        max_retries=1,
    )


def preguntar_al_llm(mensajes):
    """Devuelve (texto, modelo usado). Prueba los modelos de la lista en orden."""
    cliente = _cliente()
    ultimo_error = None
    for modelo in MODELOS:
        try:
            resp = cliente.chat.completions.create(
                model=modelo, temperature=0, messages=mensajes
            )
            return resp.choices[0].message.content, modelo
        except openai.APIStatusError as e:
            if e.status_code in (429, 503):
                ultimo_error = e
                continue
            raise
    raise RuntimeError(f"Todos los modelos fallaron. Último error: {ultimo_error}")


def responder(pregunta):
    """Devuelve (respuesta, fragmentos usados, modelo usado)."""
    fragmentos = buscar(pregunta, k=TOP_K, reranquear=True)

    # El umbral mira el más cercano por embeddings: tras reordenar, puede no ser el primero
    if not fragmentos or distancia_minima(pregunta) > UMBRAL:
        return "No lo sé con los documentos disponibles.", fragmentos, None

    contexto = "\n\n".join(f"[pág. {f['pagina']}]\n{f['texto']}" for f in fragmentos)
    mensajes = [
        {"role": "system", "content": SYSTEM},
        {
            "role": "user",
            "content": f"<fragmentos>\n{contexto}\n</fragmentos>\n\nPregunta: {pregunta}",
        },
    ]
    texto, modelo = preguntar_al_llm(mensajes)
    return texto, fragmentos, modelo


def main():
    if len(sys.argv) < 2:
        sys.exit('Uso: python src/responder.py "tu pregunta"')

    pregunta = " ".join(sys.argv[1:])
    respuesta, fragmentos, modelo = responder(pregunta)

    print(f"\nPregunta: {pregunta}\n")
    print(respuesta)
    print("\n--- Fragmentos recuperados ---")
    for f in fragmentos:
        print(f"  pág. {f['pagina']}  (distancia {f['distancia']:.3f})")
    print(f"\nModelo usado: {modelo or 'ninguno (no se llamó al LLM)'}")


if __name__ == "__main__":
    main()