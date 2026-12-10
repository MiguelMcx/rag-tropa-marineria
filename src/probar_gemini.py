import os

from openai import OpenAI

cliente = OpenAI(
    api_key=os.environ["GEMINI_API_KEY"],
    base_url="https://generativelanguage.googleapis.com/v1beta/openai/",
)

MODELO = ""  # tras la primera ejecución, pon aquí un modelo "flash" de la lista

print("Modelos disponibles:")
for m in cliente.models.list():
    print("  ", m.id.replace("models/", ""))

if MODELO:
    resp = cliente.chat.completions.create(
        model=MODELO,
        messages=[{"role": "user", "content": "Responde solo con la palabra: OK"}],
    )
    print("\nRespuesta del modelo:", resp.choices[0].message.content)