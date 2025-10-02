"""Value objects related to conversations and messages."""

from enum import Enum
from typing import List

from pydantic import BaseModel


class Message(BaseModel):
    """Represents a single message in a conversation."""

    role: str
    content: str


class Conversation(BaseModel):
    """Represents a conversation with a list of messages."""

    messages: List[Message]


class ConversationStatus(Enum):
    """Enumeration of possible conversation statuses."""

    ACTIVE = "active"
    COMPLETED = "completed"
    ABANDONED = "abandoned"
    ERROR = "error"


class MessageRole(Enum):
    """Enumeration of message roles in conversation."""

    USER = "user"
    ASSISTANT = "assistant"
    SYSTEM = "system"


VALID_INTENTIONS_DEMO = {
    "nodos": ["onboarding", "maths"],
    "descripcion": [
        "El usuario desea hacer el onboarding del producto",
        "El usuario desea realizar una operacion matematica",
    ],
}


VALID_INTENTIONS = {
    "nodos": ["welcome", "finish", "entrevistador", "analista", "fallback_answer", "demo"],
    "descripcion": [
        "Inicio de la conversacion o saludo. El usuario busca saludar, presentarse o recuperar el hilo inicial.",
        "El usuario desea terminar la sesion, cerrar la conversacion o darla por finalizada.",
        "Ingreso al flujo de entrevista vocacional para recopilar informacion del usuario.",
        "Analisis y recomendacion de carreras segun la informacion recopilada.",
        "El mensaje no expresa una intencion clara relacionada con productos/inversiones o esta fuera de dominio. Usar para redireccion o pedir clarificacion.",
        "Prueba de que el flujo sirve y que entre al agente demo, haga la operacion y regrese al flujo principal.",
    ],
}

