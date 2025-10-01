"""Modelos de datos para la API."""

from typing import Any, Dict, Optional

from pydantic import BaseModel


class InvokeRequest(BaseModel):
    """Modelo de solicitud para el endpoint de invocación."""

    user_id: str
    conversation_id: str
    message: str
    state: Optional[Dict[str, Any]] = None  # Nuevo campo para el estado completo


class InvokeResponse(BaseModel):
    """Modelo de respuesta para el endpoint de invocación."""

    response: str
    state: Optional[Dict[str, Any]] = None  # Retornar el estado actualizado
