"""Agent state value objects for LangGraph integration."""

from typing import Any, Dict, List, Optional, TypedDict, cast


class UserState(TypedDict, total=False):
    """Estado general del agente para LangGraph compatibility."""

    id_user: str
    id_conversacion: str
    input_usuario: str
    intencion: Optional[str]
    mensajes_previos: Optional[List[Dict[str, str]]]
    fecha_inicio: Optional[str]
    next_node: Optional[str]
    conversation_status: Optional[str]
    saludo_mostrado: Optional[bool]
    error: Optional[str]
    current_step: Optional[str]
    conversation_complete: Optional[bool]
    context_data: Optional[Dict[str, Any]]
    conversation_history: Optional[List[Dict[str, Any]]]
    user_profile: Optional[Dict[str, Any]]
    current_question_index: Optional[int]
    evaluation_complete: Optional[bool]
    agent_recommendations: Optional[Any]
    ready_for_analysis: Optional[bool]
    interview_summary: Optional[Dict[str, Any]]
    interview_summary_path: Optional[str]
    puntuaciones_acumuladas: Optional[List[Dict[str, Any]]]
    vector_usuario: Optional[Dict[str, float]]
    top_carreras_recomendadas: Optional[List[Dict[str, Any]]]
    analysis_result_path: Optional[str]
    memory_processed: Optional[bool]
    memory_summary: Optional[str]
    fallback_triggered: Optional[bool]
    collecting_details: Optional[bool]
    current_followup_turn: Optional[int]
    current_question_dialog: Optional[List[Dict[str, str]]]


DEFAULT_STATE_SCHEMA: Dict[str, Any] = {
    "conversation_history": [],
    "user_profile": {
        "respuestas_test": [],
        "intereses": [],
        "valores": [],
    },
    "current_question_index": 0,
    "evaluation_complete": False,
    "agent_recommendations": None,
    "ready_for_analysis": False,
    "interview_summary": None,
    "interview_summary_path": None,
    "puntuaciones_acumuladas": [],
    "vector_usuario": None,
    "top_carreras_recomendadas": None,
    "analysis_result_path": None,
    "memory_processed": False,
    "memory_summary": None,
    "fallback_triggered": False,
    "collecting_details": False,
    "current_followup_turn": 0,
    "current_question_dialog": [],
}


def apply_state_defaults(state: UserState) -> UserState:
    """Garantiza que los campos extendidos del estado existan con valores por defecto."""

    merged: Dict[str, Any] = dict(state)

    if not merged.get("conversation_history"):
        merged["conversation_history"] = []

    user_profile = merged.get("user_profile") or {}
    if not isinstance(user_profile, dict):
        user_profile = {}
    merged_user_profile = {
        "respuestas_test": list(user_profile.get("respuestas_test") or []),
        "intereses": list(user_profile.get("intereses") or []),
        "valores": list(user_profile.get("valores") or []),
    }
    for key, value in user_profile.items():
        if key not in merged_user_profile:
            merged_user_profile[key] = value
    merged["user_profile"] = merged_user_profile

    merged["current_question_index"] = int(merged.get("current_question_index") or 0)
    merged["evaluation_complete"] = bool(merged.get("evaluation_complete") or False)
    merged.setdefault("agent_recommendations", None)
    merged.setdefault("ready_for_analysis", False)
    merged.setdefault("interview_summary", None)
    merged.setdefault("interview_summary_path", None)

    puntuaciones = merged.get("puntuaciones_acumuladas")
    if puntuaciones is None:
        merged["puntuaciones_acumuladas"] = []
    elif isinstance(puntuaciones, list):
        merged["puntuaciones_acumuladas"] = list(puntuaciones)
    else:
        merged["puntuaciones_acumuladas"] = [puntuaciones]

    merged.setdefault("vector_usuario", None)
    merged.setdefault("top_carreras_recomendadas", None)
    merged.setdefault("analysis_result_path", None)
    merged.setdefault("memory_processed", False)
    merged.setdefault("memory_summary", None)
    merged.setdefault("fallback_triggered", False)
    merged.setdefault("context_data", {})

    merged["collecting_details"] = bool(merged.get("collecting_details") or False)
    merged["current_followup_turn"] = int(merged.get("current_followup_turn") or 0)
    dialog = merged.get("current_question_dialog")
    if isinstance(dialog, list):
        merged["current_question_dialog"] = list(dialog)
    else:
        merged["current_question_dialog"] = []

    return cast(UserState, merged)
