"""Evalúa la búsqueda con la batería de preguntas de eval/preguntas.csv.

Mide solo la RECUPERACIÓN (no llama al LLM para responder): para cada pregunta con
respuesta comprueba si entre los k primeros fragmentos aparece alguno de la página
correcta. En las preguntas sin respuesta comprueba si el umbral las rechazaría.

Uso (desde la raíz del proyecto):
    python eval/evaluar.py --etiqueta v1.0.0
    python eval/evaluar.py --etiqueta prueba-k6 --k 6
    python eval/evaluar.py --etiqueta v1.2-reranker --reranker
    python eval/evaluar.py --etiqueta v1.2-reescritura --reescribir
    python eval/evaluar.py --etiqueta v1.2-ambos --reranker --reescribir

Formato de preguntas.csv (UTF-8, con cabecera):
    pregunta,paginas,tipo
    "¿Qué titulación mínima se exige?",7,normal
    "¿Puedo entrar si no tengo la eso?",7,coloquial
    "¿Cuál es la capital de Francia?",,sin_respuesta
  - paginas: página(s) del PDF donde está la respuesta; varias separadas por ';'
  - tipo: normal, coloquial o sin_respuesta (con paginas vacío)
"""
import argparse
import csv
import sys
from datetime import datetime
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "src"))

from buscar import CANDIDATOS, TOP_K, buscar, distancia_minima, reescribir  # noqa: E402

RUTA_PREGUNTAS = RAIZ / "eval" / "preguntas.csv"
RUTA_RESULTADOS = RAIZ / "eval" / "resultados.csv"
UMBRAL = 0.60  # el de la v1.0.0: por encima, el sistema responde "No lo sé"


def leer_preguntas():
    with open(RUTA_PREGUNTAS, encoding="utf-8-sig", newline="") as f:
        filas = list(csv.DictReader(f))
    if not filas or "pregunta" not in filas[0] or "paginas" not in filas[0]:
        sys.exit("preguntas.csv necesita las columnas: pregunta, paginas, tipo")
    return filas


def paginas_correctas(texto):
    return {int(p) for p in texto.replace(",", ";").split(";") if p.strip()}


def pct(a, b):
    return f"{a}/{b} ({a / b:.0%})" if b else "-"


def evaluar_con_respuesta(filas, k, reranquear, candidatos, con_reescritura):
    detalle = []
    for fila in filas:
        correctas = paginas_correctas(fila["paginas"])
        res = buscar(fila["pregunta"], k=k, reranquear=reranquear, candidatos=candidatos,
                     con_reescritura=con_reescritura)
        puesto = next((i for i, r in enumerate(res, 1) if r["pagina"] in correctas), None)
        detalle.append({"fila": fila, "puesto": puesto, "res": res})
    return detalle


def resumen(detalle):
    n = len(detalle)
    h1 = sum(1 for d in detalle if d["puesto"] == 1)
    hk = sum(1 for d in detalle if d["puesto"])
    mrr = sum(1 / d["puesto"] for d in detalle if d["puesto"]) / n if n else 0.0
    return n, h1, hk, mrr


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--etiqueta", default="sin-etiqueta", help="nombre de esta prueba, p. ej. v1.0.0")
    ap.add_argument("--k", type=int, default=TOP_K, help="fragmentos a recuperar")
    ap.add_argument("--reranker", action="store_true", help="reordenar los candidatos con el reranker")
    ap.add_argument("--reescribir", action="store_true", help="buscar también con la pregunta reescrita por el LLM")
    ap.add_argument("--candidatos", type=int, default=CANDIDATOS, help="candidatos que se reordenan (con --reranker)")
    args = ap.parse_args()

    filas = leer_preguntas()
    con = [f for f in filas if f["paginas"].strip()]
    sin = [f for f in filas if not f["paginas"].strip() and (f.get("tipo") or "").strip() == "sin_respuesta"]
    pendientes = len(filas) - len(con) - len(sin)
    if pendientes:
        print(f"AVISO: {pendientes} preguntas sin página y sin tipo 'sin_respuesta' se ignoran (pendientes de etiquetar)")

    detalle = evaluar_con_respuesta(con, args.k, args.reranker, args.candidatos, args.reescribir)
    n, h1, hk, mrr = resumen(detalle)

    partes = []
    if args.reescribir:
        partes.append("con reescritura")
    partes.append(f"reranker sobre {args.candidatos} candidatos" if args.reranker else "solo embeddings")
    modo = ", ".join(partes)
    print(f"\n=== Preguntas CON respuesta: {n} (k = {args.k}, {modo}) ===")
    print(f"  Acierto en el puesto 1 : {pct(h1, n)}")
    print(f"  Acierto en el top-{args.k}    : {pct(hk, n)}")
    print(f"  MRR (1 = siempre primero): {mrr:.2f}")

    tipos = sorted({(d["fila"].get("tipo") or "normal") for d in detalle})
    if len(tipos) > 1:
        print("\n  Por tipo de pregunta:")
        for t in tipos:
            sub = [d for d in detalle if (d["fila"].get("tipo") or "normal") == t]
            sn, s1, sk, _ = resumen(sub)
            print(f"    {t:<11} puesto 1: {pct(s1, sn):<12} top-{args.k}: {pct(sk, sn)}")

    if args.reescribir:
        print("\n=== Reescrituras hechas por el LLM ===")
        for d in detalle:
            print(f"  [{d['fila'].get('tipo') or 'normal'}] {d['fila']['pregunta']}")
            print(f"      -> {reescribir(d['fila']['pregunta'])}")

    rechazadas = 0
    if sin:
        print(f"\n=== Preguntas SIN respuesta: {len(sin)} ===")
        for f in sin:
            mejor = distancia_minima(f["pregunta"])
            rechaza = mejor > UMBRAL
            rechazadas += rechaza
            marca = "rechazada" if rechaza else "PASA al LLM"
            print(f"  {marca:<12} distancia {mejor:.3f}  {f['pregunta']}")
        print(f"  Rechazadas por el umbral ({UMBRAL}): {pct(rechazadas, len(sin))}")

    fallos = [d for d in detalle if not d["puesto"]]
    if fallos:
        print(f"\n=== {len(fallos)} FALLOS (la página correcta no está en el top-{args.k}) ===")
        for d in fallos:
            print(f"\n  - {d['fila']['pregunta']}")
            print(f"    esperado: pág. {d['fila']['paginas']}")
            for r in d["res"][:3]:
                print(f"    recuperado: pág. {r['pagina']} (distancia {r['distancia']:.3f})")

    nuevo = not RUTA_RESULTADOS.exists()
    with open(RUTA_RESULTADOS, "a", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        if nuevo:
            w.writerow(["fecha", "etiqueta", "k", "n_con", "puesto1", "topk", "mrr", "n_sin", "rechazadas"])
        w.writerow(
            [datetime.now().strftime("%Y-%m-%d %H:%M"), args.etiqueta, args.k,
             n, h1, hk, f"{mrr:.3f}", len(sin), rechazadas]
        )
    print(f"\nResultado guardado en {RUTA_RESULTADOS.name} con la etiqueta '{args.etiqueta}'")


if __name__ == "__main__":
    main()