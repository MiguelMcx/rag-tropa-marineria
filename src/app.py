import streamlit as st

from responder import responder

EJEMPLOS = [
    "¿Cuál es la edad máxima para presentarse?",
    "¿Qué titulación mínima se exige?",
    "¿Qué pruebas físicas hay?",
    "¿Cuántos puntos da el permiso de conducir?",
]

st.set_page_config(page_title="Asistente Tropa y Marinería", page_icon="⚓")


def mostrar_respuesta(m):
    st.markdown(m["texto"])
    if m["fragmentos"]:
        paginas = sorted({f["pagina"] for f in m["fragmentos"]})
        with st.expander("Fuentes consultadas · págs. " + ", ".join(map(str, paginas))):
            for f in m["fragmentos"]:
                with st.container(border=True):
                    st.markdown(f"**Página {f['pagina']}**")
                    st.caption(f["texto"])


if "mensajes" not in st.session_state:
    st.session_state.mensajes = []

with st.sidebar:
    st.header("⚓ Tropa y Marinería")
    st.write(
        "Asistente que responde sobre la convocatoria oficial de 2026 "
        "citando la página del BOE de donde sale cada dato."
    )
    st.subheader("Precisión de la búsqueda")
    col1, col2 = st.columns(2)
    col1.metric("Puesto 1", "74 %")
    col2.metric("Top 4", "97 %")
    st.caption("Medido sobre 34 preguntas con respuesta, etiquetadas a mano.")

    st.subheader("Cómo funciona")
    st.markdown(
        "1. Búsqueda semántica en el documento\n"
        "2. Reordenación con un reranker\n"
        "3. Respuesta de Gemini usando solo esos fragmentos"
    )
    st.link_button(
        "Ver código en GitHub",
        "https://github.com/MiguelMcx/rag-tropa-marineria",
        use_container_width=True,
    )
    if st.session_state.mensajes and st.button("Nueva consulta", use_container_width=True):
        st.session_state.mensajes = []
        st.rerun()
    st.divider()
    st.caption("Proyecto independiente, no oficial. Verifica siempre la información en el BOE.")

st.title("¿Qué quieres saber de la convocatoria?")
st.caption("Respuestas basadas en el BOE, con la página exacta. Cada pregunta se responde por separado.")

pregunta = st.chat_input("Escribe tu pregunta...")

hueco = st.empty()
if not st.session_state.mensajes and not pregunta:
    with hueco.container():
        st.markdown("**Prueba con una de estas:**")
        columnas = st.columns(2)
        for i, ejemplo in enumerate(EJEMPLOS):
            if columnas[i % 2].button(ejemplo, use_container_width=True):
                pregunta = ejemplo
    if pregunta:
        hueco.empty()

for m in st.session_state.mensajes:
    with st.chat_message(m["rol"]):
        if m["rol"] == "user":
            st.markdown(m["texto"])
        else:
            mostrar_respuesta(m)

if pregunta:
    with st.chat_message("user"):
        st.markdown(pregunta)
    with st.chat_message("assistant"):
        try:
            with st.spinner("Consultando la convocatoria..."):
                texto, fragmentos, modelo = responder(pregunta)
        except Exception as e:
            print(f"Error al responder: {e!r}")
            st.error("El servicio no está disponible ahora mismo. Inténtalo de nuevo en unos segundos.")
            st.stop()
        m = {"rol": "assistant", "texto": texto, "fragmentos": fragmentos if modelo else []}
        mostrar_respuesta(m)
    st.session_state.mensajes += [{"rol": "user", "texto": pregunta}, m]
    st.rerun()
