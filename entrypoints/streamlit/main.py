"""Módulo principal para la aplicación de chatbot de ueno casa de bolsa."""

import json
import os
import sys
import uuid
from datetime import datetime
from pathlib import Path

import requests  # Importamos requests
import streamlit as st

# IMPORTANT: Add project root to sys.path for Streamlit compatibility
# Streamlit changes the working directory, so we need to explicitly add the project root
ROOT_PATH = Path(__file__).resolve().parent.parent.parent

# Force ROOT_PATH to be first in sys.path, removing any existing instances
# This ensures our 'itti_academy.' package is found before any potential built-in itti_academy. module
root_path_str = str(ROOT_PATH)
while root_path_str in sys.path:
    sys.path.remove(root_path_str)
sys.path.insert(0, root_path_str)

# Clear module cache to avoid Streamlit caching issues
# Streamlit's hot-reloading can cache old module imports
modules_to_clear = [
    'itti_academy.',
    'itti_academy..infrastructure',
    'itti_academy..infrastructure.config',
    'itti_academy..infrastructure.config.settings',
    'itti_academy..infrastructure.logging',
    'itti_academy..infrastructure.logging.logger',
]
for module_name in modules_to_clear:
    if module_name in sys.modules:
        del sys.modules[module_name]

from itti_academy.infrastructure.config.settings import CONVERSATIONS_BASE_PATH  # noqa: E402
from itti_academy.infrastructure.logging.logger import get_logger  # noqa: E402

logger = get_logger(__name__)

# URL de la API de FastAPI
API_URL = "http://127.0.0.1:8000/invoke"

# Verify API key
if not os.getenv("LLM_API_KEY"):
    logger.error("No se encontró LLM_API_KEY en las variables de entorno")
    raise ValueError("No se encontró LLM_API_KEY en las variables de entorno")

# Initialize session state
if "estado" not in st.session_state:
    st.session_state.estado = {
        "id_user": str("1036648868"),
        "id_conversacion": str(uuid.uuid4()),
        "mensajes_previos": [],
        "fecha_inicio": str(datetime.now().isoformat()),
    }
    logger.info("Estado de sesión inicializado")


# Setup UI
st.title("💰 ueno casa de bolsa")
st.sidebar.title("ueno casa de bolsa")
st.sidebar.markdown(
    """
    ### 📝 Instrucciones

    1. Escribe tu pregunta en el cuadro de texto.
    2. Presiona **Enter** para recibir una respuesta.
    3. Puedes consultar temas relacionados con:
    - 💳 **Activar casa de bolsa**
    - 💰 **Aperturar productos casa bolsa**
    - 🏦 **Rescatar saldo y abonar a cuenta**
    """
)

# Mostrar todos los mensajes acumulados en el estado
for msg in st.session_state.estado["mensajes_previos"]:
    msg_clean = msg["content"].replace("$", r"\\$")
    st.chat_message(msg["role"]).write(msg_clean)

# Chat input
if prompt := st.chat_input("¿En qué te puedo ayudar?"):
    logger.info("Nuevo mensaje de usuario: %s", prompt)
    # Añadir mensaje del usuario al historial y mostrarlo inmediatamente
    st.session_state.estado["mensajes_previos"].append(
        {"role": "user", "content": prompt}
    )
    with st.chat_message("user"):
        st.markdown(prompt)

    # Preparar la solicitud a la API
    payload = {
        "user_id": st.session_state.estado["id_user"],
        "conversation_id": st.session_state.estado["id_conversacion"],
        "message": prompt,
        "state": st.session_state.estado,
    }

    # Invocar el endpoint de la API en lugar del grafo directamente
    try:
        with st.spinner("Pensando..."):
            response = requests.post(API_URL, json=payload)
            response.raise_for_status()

            api_response = response.json()
            agent_reply = api_response.get(
                "response", "No he podido procesar tu solicitud en este momento."
            )

            # Añadir la respuesta del agente al historial y mostrarla
            st.session_state.estado["mensajes_previos"].append(
                {"role": "assistant", "content": agent_reply}
            )
            with st.chat_message("assistant"):
                st.markdown(agent_reply.replace("$", r"\\$"))

            logger.info("Respuesta generada para el usuario.")

    except requests.exceptions.RequestException as e:
        st.error(f"Error al conectar con la API del agente: {e}")
        logger.error("Error al conectar con la API del agente: %s", e)
        # Opcional: eliminar el último mensaje del usuario si la API falla
        st.session_state.estado["mensajes_previos"].pop()


# Finalize conversation button
st.sidebar.markdown("")
st.sidebar.markdown(
    """
🚑 **Si deseas finalizar la conversación y guardar tu historial,
haz clic en el botón de abajo:**"""
)

if st.sidebar.button("👉 Finalizar conversación"):
    carpeta_destino = CONVERSATIONS_BASE_PATH
    os.makedirs(carpeta_destino, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    file_name = (
        f"{st.session_state.estado['id_user']}_{timestamp}_"
        f"{st.session_state.estado['id_conversacion']}.json"
    )
    nombre_archivo = os.path.join(
        carpeta_destino,
        file_name,
    )

    with open(nombre_archivo, "w", encoding="utf-8") as f:
        json.dump(st.session_state.estado, f, ensure_ascii=False, indent=4)

    st.success(f"✅ Conversación guardada en {nombre_archivo}")
    logger.info("Conversación guardada en %s", nombre_archivo)
    st.session_state.clear()
