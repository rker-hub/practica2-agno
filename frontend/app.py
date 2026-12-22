
import streamlit as st
import requests

API = "http://localhost:7777"
AGENT_ID = "asistente-academico"
KNOWLEDGE_ID = "3fb3bd55-c2fc-2bd3-5765-2feda226df55"
USER_ID = "Kerly Ronquillo"

st.set_page_config(
    page_title="Asistente Académico IA",
    page_icon="🎓",
    layout="wide"
)

st.title("🎓 Asistente Académico IA")
st.caption("Asistente inteligente con Agno, Ollama y Qdrant")

# Comprobar conexión con AgentOS
try:
    respuesta = requests.get(f"{API}/health", timeout=5)
    respuesta.raise_for_status()
    st.success("Conexión con AgentOS establecida")
except requests.RequestException as error:
    st.error(f"No se pudo conectar con AgentOS: {error}")
    st.stop()

# Identificación del usuario
if "user_id" not in st.session_state:
    st.session_state.user_id = ""

if not st.session_state.user_id:
    st.subheader("Iniciar sesión")
    usuario = st.text_input("Nombre de usuario")

    if st.button("Ingresar"):
        if usuario.strip():
            st.session_state.user_id = USER_ID
            st.rerun()
        else:
            st.warning("Escribe un nombre de usuario.")
    st.stop()

st.sidebar.success(f"Usuario: {USER_ID}")

if st.sidebar.button("Cerrar sesión"):
    st.session_state.user_id = ""
    st.session_state.session_id = None
    st.rerun()

# Consultar agentes
try:
    agentes_respuesta = requests.get(f"{API}/agents", timeout=10)
    agentes_respuesta.raise_for_status()
    st.sidebar.caption("Backend conectado correctamente")
except requests.RequestException as error:
    st.error(f"No se pudieron consultar los agentes: {error}")
    st.stop()

# Cargar documentos PDF
st.subheader("📚 Base de conocimientos")
st.write("Sube documentos PDF para que el asistente pueda consultarlos.")

archivo = st.file_uploader(
    "Selecciona un documento PDF",
    type=["pdf"]
)

if archivo is not None:
    st.write(f"Documento seleccionado: **{archivo.name}**")

    if st.button("📤 Subir documento a la base de conocimientos"):
        try:
            with st.spinner("Subiendo y procesando el documento..."):
                archivos = {
                    "file": (
                        archivo.name,
                        archivo.getvalue(),
                        "application/pdf"
                    )
                }

                datos = {
                    "name": archivo.name,
                    "description": "Documento académico cargado desde Streamlit",
                    "chunk_size": 1000,
                    "chunk_overlap": 200
                }

                subida = requests.post(
                    f"{API}/knowledge/content",
                    params={"knowledge_id": KNOWLEDGE_ID},
                    files=archivos,
                    data=datos,
                    timeout=240
                )

                subida.raise_for_status()
                resultado_subida = subida.json()

            st.success("¡Documento enviado correctamente!")
            st.json(resultado_subida)

        except requests.RequestException as error:
            st.error(f"No se pudo subir el documento: {error}")
            if error.response is not None:
                st.code(error.response.text)

        except ValueError:
            st.error("El servidor no devolvió una respuesta JSON válida.")

st.divider()

# Consultar sesiones del agente
try:
    sesiones_respuesta = requests.get(
        f"{API}/sessions",
        params={
            "type": "agent",
            "component_id": AGENT_ID,
            "limit": 50
        },
        timeout=10
    )
    sesiones_respuesta.raise_for_status()

    datos = sesiones_respuesta.json()
    sesiones = datos.get("data", datos.get("sessions", []))

    if not isinstance(sesiones, list):
        sesiones = []

    sesiones = [
        s for s in sesiones
        if s.get("user_id", "").strip().lower() == USER_ID.lower()
    ]

    sesiones.sort(
        key=lambda s: s.get("updated_at", ""),
        reverse=True
    )

except requests.RequestException as error:
    sesiones = []
    st.sidebar.warning(
        f"No se pudieron cargar las conversaciones: {error}"
    )

st.sidebar.subheader("Mis conversaciones")

# Crear conversación
if st.sidebar.button("➕ Nueva conversación"):
    try:
        nueva = requests.post(
            f"{API}/sessions",
            params={"type": "agent"},
            json={
                "agent_id": AGENT_ID,
                "user_id": USER_ID,
                "session_name": "Nueva conversación"
            },
            timeout=15
        )
        nueva.raise_for_status()

        datos_nueva = nueva.json()
        if isinstance(datos_nueva.get("data"), dict):
            datos_nueva = datos_nueva["data"]

        st.session_state.session_id = (
            datos_nueva.get("session_id")
            or datos_nueva.get("id")
        )

        if not st.session_state.session_id:
            st.error("AgentOS no devolvió el identificador de la conversación.")
        else:
            st.rerun()

    except (requests.RequestException, ValueError, AttributeError) as error:
        st.sidebar.error(f"No se pudo crear la sesión: {error}")

# Seleccionar conversaciones anteriores
vistos = set()

for sesion in sesiones:
    sid = sesion.get("session_id") or sesion.get("id")

    if not sid or sid in vistos:
        continue

    vistos.add(sid)
    nombre = sesion.get("session_name") or "Conversación"

    if st.sidebar.button(nombre, key=str(sid)):
        st.session_state.session_id = sid
        st.rerun()

if "session_id" not in st.session_state:
    st.session_state.session_id = None

st.subheader("💬 Chat académico")

if not st.session_state.session_id:
    st.info(
        "Selecciona una conversación o crea una nueva en el menú lateral."
    )

# Enviar pregunta al agente
mensaje = st.chat_input("Escribe tu pregunta académica...")

if mensaje:
    with st.chat_message("user"):
        st.write(mensaje)

    if not st.session_state.session_id:
        st.warning("Primero crea una nueva conversación.")
    else:
        with st.chat_message("assistant"):
            with st.spinner("El asistente está pensando..."):
                try:
                    resultado = requests.post(
                        f"{API}/agents/{AGENT_ID}/runs",
                        files={
                            "message": (None, mensaje),
                            "session_id": (
                                None,
                                st.session_state.session_id
                            ),
                            "user_id": (None, USER_ID),
                            "stream": (None, "false")
                        },
                        timeout=180
                    )

                    resultado.raise_for_status()
                    contenido = resultado.json()

                    respuesta_ia = contenido.get("content")

                    if respuesta_ia:
                        st.markdown(respuesta_ia)
                    else:
                        st.write("Respuesta recibida de AgentOS:")
                        st.json(contenido)

                except requests.RequestException as error:
                    st.error(f"Error al consultar el asistente: {error}")

                    if error.response is not None:
                        st.code(error.response.text)

                except ValueError:
                    st.error("AgentOS no devolvió una respuesta JSON válida.")
                    st.code(resultado.text)

st.divider()

st.caption(
    "Proyecto académico desarrollado con Agno, Streamlit, Ollama y Qdrant."
)







