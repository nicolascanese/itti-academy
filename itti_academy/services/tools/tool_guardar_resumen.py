"""Herramientas para guardar conversaciones y resúmenes."""

import json
import os
from datetime import datetime

from itti_academy.domain.value_objects.conversation import ConversationStatus
from itti_academy.infrastructure.config.settings import (
    CONVERSATIONS_BASE_PATH,
    MEMORY_PATH,
)


def SaveConversation(state: dict) -> None:  # noqa: N802 (mantener nombre original)
    """Guarda la conversación completa en data/conversations."""
    id_conversacion = state.get("id_conversacion")
    fecha_inicio = state.get("fecha_inicio")
    id_user = state.get("id_user")
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    conversation_data = {
        "id_user": id_user,
        "id_conversacion": id_conversacion,
        "fecha_inicio": fecha_inicio,
        "fecha_finalizacion": datetime.now().isoformat(),
        "conversation_status": ConversationStatus.COMPLETED.value,
        "mensajes_previos": state.get("mensajes_previos", []),
    }

    conversations_dir = CONVERSATIONS_BASE_PATH
    os.makedirs(conversations_dir, exist_ok=True)

    conversation_filename = os.path.join(
        conversations_dir, f"{str(id_user)}_{timestamp}_{str(id_conversacion)}.json"
    )

    with open(conversation_filename, "w", encoding="utf-8") as f:
        json.dump(conversation_data, f, ensure_ascii=False, indent=4)

    return None


def SaveSumary(text: str, state: dict) -> None:  # noqa: N802
    """Genera y guarda un Json con el resumen de la conversación."""
    id_conversacion = state.get("id_conversacion")
    fecha_inicio = state.get("fecha_inicio")
    id_user = state.get("id_user")

    memory = {
        "id_user": id_user,
        "id_conversacion": id_conversacion,
        "fecha_inicio": fecha_inicio,
        "resumen": text,
    }

    memory_dir = MEMORY_PATH
    os.makedirs(memory_dir, exist_ok=True)
    memory_filename = os.path.join(
        memory_dir, f"{str(id_user)}_{str(id_conversacion)}.json"
    )

    with open(memory_filename, "w", encoding="utf-8") as f:
        json.dump(memory, f, ensure_ascii=False, indent=4)

    return None
