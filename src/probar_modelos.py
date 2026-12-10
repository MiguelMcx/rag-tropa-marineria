import os

import openai
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

cliente = OpenAI(
    api_key=os.environ["GEMINI_API_KEY"],
    base_url="https://generativelanguage.googleapis.com/v1beta/openai/",
    max_retries=0,  # que falle rápido y nos enseñe el error
)

CANDIDATOS = [
    "gemini-3.8-flash",
    "gemini-3.5-flash-lite",
    "gemini-3.1-flash-lite",
    "gemini-3.5-flash",
    "gemini-flash-lite-latest",
    "gemma-4-31b-it",
]

for modelo in CANDIDATOS:
    try:
        resp = cliente.chat.completions.create(
            model=modelo,
            messages=[{"role": "user", "content": "Responde solo con la palabra: OK"}],
        )
        print(f"FUNCIONA  {modelo}: {resp.choices[0].message.content.strip()}")
    except openai.APIStatusError as e:
        print(f"FALLA     {modelo}: error {e.status_code} -> {e.response.text[:200]}")