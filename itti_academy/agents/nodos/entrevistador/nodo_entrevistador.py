"""Nodo entrevistador para el flujo de perfilamiento de itti_academy."""

import json
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from langchain_core.prompts import ChatPromptTemplate
from itti_academy.agents.nodos.base_nodo import NodoBase
from itti_academy.agents.nodos.prompt_manager import load_prompt
from itti_academy.domain.value_objects.agent_state import UserState, apply_state_defaults
from itti_academy.infrastructure.config.settings import DATA_PATH



class NodoEntrevistador(NodoBase):
    """Gestiona la entrevista vocacional apoyándose en un LLM."""

    def __init__(self, llm_model: Any, questions_path: Optional[Path] = None) -> None:
        super().__init__(nombre="entrevistador", prompt="entrevistador_agent", llm=llm_model)
        data_root = Path(DATA_PATH)
        default_path = questions_path or data_root / "Documentos" / "preguntas_perfilamiento.json"
        self.questions: List[Dict[str, Any]] = self._load_questions(default_path)

    # ------------------------------------------------------------------
    # Lógica principal
    # ------------------------------------------------------------------
    def process(self, state: Dict[str, Any]) -> Dict[str, Any]:
        self.log("Processing entrevistador node")

        user_state: UserState = apply_state_defaults(state)  # type: ignore[assignment]
        total_questions = len(self.questions)

        mensajes_previos: List[Dict[str, str]] = list(user_state.get("mensajes_previos") or [])
        conversation_history: List[Dict[str, Any]] = list(user_state.get("conversation_history") or [])
        puntuaciones: List[Dict[str, Any]] = list(user_state.get("puntuaciones_acumuladas") or [])
        user_input = (user_state.get("input_usuario") or "").strip()

        if total_questions == 0:
            assistant_reply = "Por ahora no tengo preguntas configuradas. Gracias por tu tiempo."
            mensajes_previos.append({"role": "assistant", "content": assistant_reply})
            return {
                **user_state,
                "mensajes_previos": mensajes_previos,
                "conversation_history": conversation_history,
                "puntuaciones_acumuladas": puntuaciones,
                "awaiting_score": False,
                "need_next_question": False,
                "ready_for_analysis": True,
                "next_node": None,
            }

        current_index = int(user_state.get("current_question_index") or 0)
        current_index = max(0, min(current_index, total_questions))

        awaiting_score = bool(user_state.get("awaiting_score"))
        asked_count = max(0, current_index)
        answered_count = len(conversation_history)
        if not awaiting_score and user_input and asked_count > answered_count:
            awaiting_score = True

        evaluate_index = current_index - 1 if awaiting_score else None
        question_to_evaluate = self._get_question(evaluate_index)
        if awaiting_score and question_to_evaluate is None:
            self.log("Awaiting score without a matching question. Resetting state.", level="warning")
            awaiting_score = False
            evaluate_index = None
            question_to_evaluate = None

        retry = awaiting_score and not user_input
        next_question_payload = question_to_evaluate if retry else self._get_question(current_index)

        if not awaiting_score and next_question_payload is None:
            return self._finalizar_entrevista(
                user_state,
                mensajes_previos,
                conversation_history,
                puntuaciones,
                current_index,
                total_questions,
            )

        llm_payload = self._build_llm_payload(
            mensajes_previos,
            user_input,
            question_to_evaluate,
            next_question_payload,
            awaiting_score,
            retry,
        )
        llm_result = self._invoke_llm(llm_payload, user_state)
        assistant_reply = llm_result.get("assistant_reply") if isinstance(llm_result, dict) else None
        if not assistant_reply:
            assistant_reply = self.get_fallback_response()
        raw_scores = llm_result.get("scores") if isinstance(llm_result, dict) else {}
        scores = raw_scores if isinstance(raw_scores, dict) else {}
        scores = self._filter_scores(scores, question_to_evaluate)

        sanitized_reply = self._sanitize_assistant_reply(
            assistant_reply,
            (next_question_payload or {}).get("pregunta") if next_question_payload else None,
        )

        if awaiting_score and not retry and question_to_evaluate:
            registro: Dict[str, Any] = {
                "question_id": question_to_evaluate.get("id"),
                "question": question_to_evaluate.get("pregunta"),
                "user_answer": user_input,
            }
            if scores:
                registro["scores"] = scores
                puntuaciones.append(
                    {
                        "question_id": question_to_evaluate.get("id"),
                        "scores": scores,
                    }
                )
            else:
                puntuaciones.append(
                    {
                        "question_id": question_to_evaluate.get("id"),
                        "user_answer": user_input,
                    }
                )
            conversation_history.append(registro)

        mensajes_previos.append({"role": "assistant", "content": sanitized_reply})

        summary_payload = user_state.get("interview_summary")
        summary_path = user_state.get("interview_summary_path")

        if retry:
            new_current_index = max(0, current_index)
            awaiting_score_after = True
        else:
            if next_question_payload is not None:
                new_current_index = min(current_index + 1, total_questions)
                awaiting_score_after = True
            else:
                new_current_index = current_index
                awaiting_score_after = False

        ready_for_analysis = bool(user_state.get("ready_for_analysis") or False)
        if not awaiting_score_after and not retry:
            ready_for_analysis = True
            if summary_payload is None:
                summary_payload = self._build_summary_payload(
                    state=user_state,
                    conversation_history=conversation_history,
                    puntuaciones=puntuaciones,
                    total_questions=total_questions,
                )
                summary_path = self._persist_summary(summary_payload)

        return {
            **user_state,
            "mensajes_previos": mensajes_previos,
            "conversation_history": conversation_history,
            "puntuaciones_acumuladas": puntuaciones,
            "current_question_index": new_current_index,
            "awaiting_score": awaiting_score_after,
            "need_next_question": retry,
            "ready_for_analysis": ready_for_analysis,
            "interview_summary": summary_payload,
            "interview_summary_path": summary_path,
            "next_node": None,
        }

    # ------------------------------------------------------------------
    # Helpers de ciclo
    # ------------------------------------------------------------------
    def get_fallback_response(self) -> str:
        return "Hubo un inconveniente evaluando tu respuesta. Intentemos con la siguiente pregunta."

    def _finalizar_entrevista(
        self,
        state: UserState,
        mensajes_previos: List[Dict[str, str]],
        conversation_history: List[Dict[str, Any]],
        puntuaciones: List[Dict[str, Any]],
        current_index: int,
        total_questions: int,
    ) -> Dict[str, Any]:
        completion = self._build_completion_message()
        mensajes_previos.append({"role": "assistant", "content": completion})
        summary_payload = state.get("interview_summary")
        summary_path = state.get("interview_summary_path")
        if summary_payload is None:
            summary_payload = self._build_summary_payload(
                state=state,
                conversation_history=conversation_history,
                puntuaciones=puntuaciones,
                total_questions=total_questions,
            )
            summary_path = self._persist_summary(summary_payload)
        return {
            **state,
            "mensajes_previos": mensajes_previos,
            "conversation_history": conversation_history,
            "puntuaciones_acumuladas": puntuaciones,
            "current_question_index": current_index,
            "awaiting_score": False,
            "need_next_question": False,
            "ready_for_analysis": True,
            "interview_summary": summary_payload,
            "interview_summary_path": summary_path,
            "next_node": None,
        }

    # ------------------------------------------------------------------
    # Carga de datos
    # ------------------------------------------------------------------
    def _load_questions(self, path: Path) -> List[Dict[str, Any]]:
        for candidate in self._candidate_paths(path, "preguntas_perfilamiento.json"):
            try:
                if candidate.exists():
                    with candidate.open("r", encoding="utf-8") as handle:
                        data = json.load(handle)
                    if isinstance(data, list):
                        self.log(f"Preguntas cargadas desde {candidate.resolve()}")
                        return [item for item in data if isinstance(item, dict)]
            except Exception as exc:  # pragma: no cover
                self.log(f"Error cargando preguntas de {candidate}: {exc}", level="error")
        self.log(
            "No se encontraron preguntas de perfilamiento. Verifica data/Documentos/preguntas_perfilamiento.json",
            level="error",
        )
        return []

    def _candidate_paths(self, original: Path, filename: str) -> List[Path]:
        paths: List[Path] = []
        target = original if original.name else original / filename
        bases = [target]
        if not target.is_absolute():
            bases.extend(
                [
                    Path.cwd() / target,
                    Path(__file__).resolve().parents[5] / target,
                    Path("data/Documentos") / filename,
                    Path.cwd() / "data/Documentos" / filename,
                    Path(__file__).resolve().parents[5] / "data/Documentos" / filename,
                ]
            )
        seen = set()
        unique: List[Path] = []
        for candidate in bases:
            resolved = candidate.resolve() if not candidate.is_absolute() else candidate
            if resolved in seen:
                continue
            seen.add(resolved)
            unique.append(resolved)
        return unique

    # ------------------------------------------------------------------
    # Interacción con el LLM
    # ------------------------------------------------------------------
    def _sanitize_assistant_reply(self, reply: str, fallback_question: Optional[str]) -> str:
        if not reply:
            return self.get_fallback_response()
        cleaned = reply.strip()
        if 'scores' in cleaned.lower():
            cleaned = 'Genial! Necesito un poquito mas de info para ayudarte mejor.'
        if fallback_question and fallback_question not in cleaned:
            cleaned = f"{cleaned}\n\n{fallback_question}"
        return cleaned

    def _build_llm_payload(
        self,
        mensajes_previos: List[Dict[str, str]],
        user_input: str,
        question_to_evaluate: Optional[Dict[str, Any]],
        next_question: Optional[Dict[str, Any]],
        awaiting_score: bool,
        retry: bool,
    ) -> Dict[str, Any]:
        recent_messages = mensajes_previos[-6:]
        tags = list((question_to_evaluate or {}).get("tags_a_evaluar") or [])
        return {
            "estado": {
                "awaiting_score": awaiting_score,
                "retry": retry,
            },
            "respuesta_usuario_actual": user_input,
            "pregunta_respondida": self._question_payload(question_to_evaluate),
            "proxima_pregunta": self._question_payload(next_question),
            "tags_a_evaluar": tags,
            "mensajes_previos": recent_messages,
        }

    def _invoke_llm(self, base_state: UserState, payload: Dict[str, Any]) -> Dict[str, Any]:
        if self.llm is None:
            raise ValueError("LLM model is None in NodoEntrevistador")

        instrucciones = (
            "Analiza el payload JSON que se muestra a continuacion. "
            "Responde en tono cercano paraguayo y devuelve unicamente un JSON con los campos "
            "`assistant_reply` y `scores`. Usa `proxima_pregunta` para formular la siguiente pregunta "
            "cuando exista y, si `estado.retry` es verdadero, vuelve a pedir la misma informacion. "
            "Para cada tag de `pregunta_respondida.tags_a_evaluar` asigna un puntaje entre 1 y 10, "
            "usando valores bajos cuando falte evidencia. Si no hay pregunta para evaluar devuelve "
            "un objeto vacio en `scores`."
        )

        prompt = f"{instrucciones}\n\nPAYLOAD:\n{json.dumps(payload, ensure_ascii=False, indent=2)}"

        # Reutilizamos la lógica del repositorio original: mismo estado con nuevo input
        exec_state: Dict[str, Any] = {**base_state, "input_usuario": prompt}
        mensajes_previos = exec_state.get("mensajes_previos") or []
        if isinstance(mensajes_previos, list):
            mensajes_previos.append({"role": "assistant", "content": prompt})

        # Invocamos el LLM (maneja ambos casos: con .invoke o llamable directo)
        if hasattr(self.llm, "invoke"):
            raw_response = self.llm.invoke(prompt)
        else:
            raw_response = self.llm(prompt)

        content = getattr(raw_response, "content", raw_response)
        return self._parse_llm_response(content)

    def _parse_llm_response(self, raw_response: str) -> Dict[str, Any]:
        if not raw_response:
            return {}

        cleaned = self._sanitize_llm_output(raw_response)
        parsed = self._try_parse_json(cleaned)
        if parsed is not None:
            return parsed

        try:
            start = cleaned.index("{")
            end = cleaned.rindex("}") + 1
            parsed = self._try_parse_json(cleaned[start:end])
            if parsed is not None:
                return parsed
        except ValueError:
            pass

        self.log(f"Could not parse interviewer response: {raw_response}", level="warning")
        return {}

    def _sanitize_llm_output(self, raw_response: str) -> str:
        cleaned = raw_response.strip()
        if cleaned.startswith("```"):
            cleaned = cleaned.strip("`")
            if cleaned.lower().startswith("json"):
                cleaned = cleaned[4:].lstrip()
        return cleaned

    def _try_parse_json(self, candidate: str) -> Optional[Dict[str, Any]]:
        try:
            parsed = json.loads(candidate)
            return parsed if isinstance(parsed, dict) else None
        except json.JSONDecodeError:
            return None

    def _format_historial(self, mensajes: List[Dict[str, str]]) -> str:
        if not mensajes:
            return "Sin mensajes previos"
        return "\n".join(
            f"{item.get('role', 'desconocido')}: {item.get('content', '')}" for item in mensajes
        )

    # ------------------------------------------------------------------
    # Utilitarios
    # ------------------------------------------------------------------
    def _filter_scores(
        self,
        scores_data: Any,
        question: Optional[Dict[str, Any]],
    ) -> Dict[str, float]:
        if not question or not isinstance(scores_data, dict):
            return {}
        filtered: Dict[str, float] = {}
        for tag in list(question.get("tags_a_evaluar") or []):
            if tag not in scores_data:
                continue
            try:
                value = float(scores_data[tag])
            except (TypeError, ValueError):
                continue
            value = max(1.0, min(10.0, value))
            filtered[str(tag)] = value
        return filtered

    def _question_payload(self, question: Optional[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
        if not question:
            return None
        return {
            "id": question.get("id"),
            "pregunta": question.get("pregunta"),
            "tags_a_evaluar": list(question.get("tags_a_evaluar") or []),
        }

    def _get_question(self, index: Optional[int]) -> Optional[Dict[str, Any]]:
        if index is None:
            return None
        if index < 0 or index >= len(self.questions):
            return None
        return self.questions[index]

    def _build_completion_message(self) -> str:
        return (
            "Genial, con eso ya tengo toda la info que necesitaba. "
            "Dame un momento y te cuento lo que veo para vos."
        )

    def _build_summary_payload(
        self,
        state: UserState,
        conversation_history: List[Dict[str, Any]],
        puntuaciones: List[Dict[str, Any]],
        total_questions: int,
    ) -> Dict[str, Any]:
        return {
            "id_user": state.get("id_user"),
            "session_id": state.get("id_conversacion"),
            "created_at": datetime.utcnow().isoformat(),
            "total_questions": total_questions,
            "answered_questions": len(conversation_history),
            "conversation_history": conversation_history,
            "puntuaciones": puntuaciones,
        }

    def _persist_summary(self, payload: Dict[str, Any]) -> str:
        base_dir = Path(DATA_PATH) / "interviews"
        base_dir.mkdir(parents=True, exist_ok=True)

        user_id = payload.get("id_user") or "unknown"
        session_id = payload.get("session_id") or "session"
        timestamp = datetime.utcnow().strftime("%Y%m%d%H%M%S")
        filename = f"{user_id}_{session_id}_{timestamp}.json"
        path = base_dir / filename

        with path.open("w", encoding="utf-8") as handle:
            json.dump(payload, handle, ensure_ascii=False, indent=2)

        return str(path)


