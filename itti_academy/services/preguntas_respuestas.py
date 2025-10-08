"""Servicio para obtener cuestionarios multiopcion parafraseados."""

from __future__ import annotations

from typing import Any, Dict, Iterable, Optional

from itti_academy.agents.nodos.preguntas_respuestas.nodo_preguntas_respuestas import (
    NodoPreguntasRespuestas,
)
from itti_academy.infrastructure.adapters.llm_model import LLMProvider


def generate_paraphrased_questionnaire(
    id_cuestionario: Optional[str] = None,
    *,
    temperature: Optiona[float] = None,
    tono: Optional[str] = None,
    preguntas: Optional[Iterable[Any]] = None,
    llm: Optional[Any] = None,
) -> Dict[str, Any]:
    """Genera un cuestionario parafraseado listo para consumo del front."""

    llm_instance = llm
    if llm_instance is None:
        provider = LLMProvider()
        llm_instance = provider.get_llm(temperature=temperature)

    node = NodoPreguntasRespuestas(llm_instance)
    state: Dict[str, Any] = {}
    if id_cuestionario:
        state["id_cuestionario"] = id_cuestionario
    if tono:
        state["tono"] = tono
    if preguntas:
        state["preguntas"] = list(preguntas)

    result_state = node.process(state)
    status = result_state.get("paraphrase_status")
    if status != "completed":
        detail = result_state.get("paraphrase_error") or "No se pudo generar el cuestionario parafraseado"
        raise ValueError(detail)

    payload = result_state.get("paraphrased_questionnaire")
    if not isinstance(payload, dict):
        raise ValueError("Respuesta inesperada del agente preguntas_respuestas")

    saved_path = result_state.get("paraphrased_path")
    if isinstance(saved_path, str):
        payload["saved_path"] = saved_path
    return payload
