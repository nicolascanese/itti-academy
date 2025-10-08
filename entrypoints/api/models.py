"""Modelos de datos para la API."""

from typing import Any, Dict, List, Optional, Union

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


class ParaphraseRequest(BaseModel):
    """Solicitud para generar cuestionario parafraseado."""

    questionnaire_id: Optional[str] = None
    temperature: Optional[float] = None
    tono: Optional[str] = None
    preguntas: Optional[List[Union[int, str]]] = None


class ParaphraseResponse(BaseModel):
    """Respuesta para el endpoint de cuestionarios parafraseados."""

    questionnaire_id: str
    generated_at: Optional[str] = None
    tono_utilizado: Optional[str] = None
    preguntas_generadas: Optional[List[str]] = None
    saved_path: Optional[str] = None
    paraphrased_questionnaire: Dict[str, Any]
