import os
import sys

from dotenv import load_dotenv
from openai import OpenAI

from buscar import buscar

load_dotenv()

MODELO = "gemini-flash-latest"  # el mismo que te funcionó en probar_gemini.py
TOP_K = 4
UMBRAL = 0.60  # si el mejor fragmento está más lejos, respondemos "no lo sé"

SYSTEM = """Eres un asistente informativo sobre el acceso a las escalas de Tropa y Marinería (convocatoria 2026).

Reglas:
1. Responde SOLO con la información de los fragmentos que se te dan. No uses conocimiento externo.
2. Cita siempre la página de cada dato con el formato [pág. N].
3. Si la respuesta no está en los fragmentos, responde exactamente: "No lo sé con los documentos disponibles."
4. Responde en español, de forma clara y breve."""

cliente = OpenAI(
    api_key=os.environ["GEMINI_API_KEY"],
    base_url="https://generativelanguage.googleapis.com/v1beta/openai/",
)


def responder(pregunta):
    """Devuelve (respuesta, fragmentos usados)."""
    fragmentos = buscar(pregunta, k=TOP_K)

    if not fragmentos or fragmentos[0]["distancia"] > UMBRAL:
        return "No lo sé con los documentos disponibles.", fragmentos

    contexto = "\n\n".join(f"[pág. {f['pagina']}]\n{f['texto']}" for f in fragmentos)
    resp = cliente.chat.completions.create(
        model=MODELO,
        temperature=0,
        messages=[
            {"role": "system", "content": SYSTEM},
            {
                "role": "user",
                "content": f"<fragmentos>\n{contexto}\n</fragmentos>\n\nPregunta: {pregunta}",
            },
        ],
    )
    return resp.choices[0].message.content, fragmentos


def main():
    if len(sys.argv) < 2:
        sys.exit('Uso: python src/responder.py "tu pregunta"')

    pregunta = " ".join(sys.argv[1:])
    respuesta, fragmentos = responder(pregunta)

    print(f"\nPregunta: {pregunta}\n")
    print(respuesta)
    print("\n--- Fragmentos recuperados ---")
    for f in fragmentos:
        print(f"  pág. {f['pagina']}  (distancia {f['distancia']:.3f})")


if __name__ == "__main__":
    main()