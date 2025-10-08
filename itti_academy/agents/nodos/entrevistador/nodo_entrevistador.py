"""Nodo entrevistador para el flujo de perfilamiento de itti_academy."""

import json
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from itti_academy.agents.nodos.base_nodo import NodoBase
from itti_academy.domain.value_objects.agent_state import UserState, apply_state_defaults
from itti_academy.infrastructure.config.settings import DATA_PATH



class NodoEntrevistador(NodoBase):
    """Gestiona la entrevista vocacional apoyándose en un LLM."""

    MAX_FOLLOWUP_TURNS = 3

    def __init__(self, llm_model: Any, questions_path: Optional[Path] = None) -> None:
        super().__init__(nombre="entrevistador", prompt="prompt_entrevistador", llm=llm_model)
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
        question_dialog: List[Dict[str, str]] = list(user_state.get("current_question_dialog") or [])
        followup_turn = int(user_state.get("current_followup_turn") or 0)
        collecting_details = bool(user_state.get("collecting_details") or False)
        awaiting_score = bool(user_state.get("awaiting_score") or False)
        need_next_question_flag = bool(user_state.get("need_next_question") or False)
        user_input = (user_state.get("input_usuario") or "").strip()

        ready_for_analysis = bool(user_state.get("ready_for_analysis") or False)
        summary_payload = user_state.get("interview_summary")
        summary_path = user_state.get("interview_summary_path")

        if total_questions == 0:
            assistant_reply = "Por ahora no tengo preguntas configuradas. Gracias por tu tiempo."
            mensajes_previos.append({"role": "assistant", "content": assistant_reply})
            return {
                **user_state,
                "mensajes_previos": mensajes_previos,
                "conversation_history": conversation_history,
                "puntuaciones_acumuladas": puntuaciones,
                "awaiting_score": False,
                "collecting_details": False,
                "current_followup_turn": 0,
                "current_question_dialog": [],
                "need_next_question": False,
                "ready_for_analysis": True,
                "interview_summary": summary_payload,
                "interview_summary_path": summary_path,
                "next_node": None,
            }

        current_index = int(user_state.get("current_question_index") or 0)
        current_index = max(0, min(current_index, total_questions))

        current_question = self._get_question(current_index)
        if current_question is None:
            return self._finalizar_entrevista(
                user_state,
                mensajes_previos,
                conversation_history,
                puntuaciones,
                current_index,
                total_questions,
            )

        upcoming_question = self._get_question(current_index + 1)

        existing_responses = self._extract_user_responses(question_dialog)
        if len(existing_responses) > followup_turn:
            followup_turn = len(existing_responses)
        if question_dialog and not collecting_details:
            collecting_details = True

        stage: Optional[str] = None
        if need_next_question_flag or not question_dialog:
            stage = "start"
            question_dialog = []
            collecting_details = False
        elif user_input and question_dialog:
            stage = "followup"

        if stage is None:
            awaiting_score = collecting_details
            return {
                **user_state,
                "mensajes_previos": mensajes_previos,
                "conversation_history": conversation_history,
                "puntuaciones_acumuladas": puntuaciones,
                "current_question_index": current_index,
                "awaiting_score": awaiting_score,
                "collecting_details": collecting_details,
                "current_followup_turn": followup_turn,
                "current_question_dialog": question_dialog,
                "need_next_question": False,
                "ready_for_analysis": ready_for_analysis,
                "interview_summary": summary_payload,
                "interview_summary_path": summary_path,
                "next_node": None,
            }

        if stage == "start":
            payload = self._build_llm_payload(
                mensajes_previos,
                question_dialog,
                "",
                current_question,
                upcoming_question,
                collecting_details,
                followup_turn,
                stage,
            )
            llm_result = self._invoke_llm(payload, user_state)
            assistant_reply = llm_result.get("assistant_reply") if isinstance(llm_result, dict) else None
            sanitized_reply = self._sanitize_assistant_reply(
                assistant_reply,
                (current_question or {}).get("pregunta") if current_question else None,
            )
            mensajes_previos.append({"role": "assistant", "content": sanitized_reply})
            question_dialog = [{"role": "assistant", "content": sanitized_reply}]
            collecting_details = True
            followup_turn = 0
            awaiting_score = True
            return {
                **user_state,
                "mensajes_previos": mensajes_previos,
                "conversation_history": conversation_history,
                "puntuaciones_acumuladas": puntuaciones,
                "current_question_index": current_index,
                "awaiting_score": awaiting_score,
                "collecting_details": collecting_details,
                "current_followup_turn": followup_turn,
                "current_question_dialog": question_dialog,
                "need_next_question": False,
                "ready_for_analysis": ready_for_analysis,
                "interview_summary": summary_payload,
                "interview_summary_path": summary_path,
                "next_node": None,
            }

        # stage == "followup"
        if user_input:
            question_dialog.append({"role": "user", "content": user_input})
            existing_responses = self._extract_user_responses(question_dialog)
            followup_turn = len(existing_responses)

        payload = self._build_llm_payload(
            mensajes_previos,
            question_dialog,
            user_input,
            current_question,
            upcoming_question,
            True,
            followup_turn,
            stage,
        )
        llm_result = self._invoke_llm(payload, user_state)
        assistant_reply = llm_result.get("assistant_reply") if isinstance(llm_result, dict) else None
        decision = (llm_result or {}).get("decision") if isinstance(llm_result, dict) else None
        raw_scores = llm_result.get("scores") if isinstance(llm_result, dict) else {}
        scores = raw_scores if isinstance(raw_scores, dict) else {}
        scores = self._filter_scores(scores, current_question)

        if decision not in ("ask_followup", "score"):
            decision = "score" if scores else "ask_followup"
        if decision == "ask_followup" and followup_turn >= self.MAX_FOLLOWUP_TURNS:
            decision = "score"

        sanitized_reply = self._sanitize_assistant_reply(
            assistant_reply,
            (upcoming_question or {}).get("pregunta") if decision == "score" and upcoming_question else None,
        )
        mensajes_previos.append({"role": "assistant", "content": sanitized_reply})

        if decision == "ask_followup":
            question_dialog.append({"role": "assistant", "content": sanitized_reply})
            collecting_details = True
            awaiting_score = True
            return {
                **user_state,
                "mensajes_previos": mensajes_previos,
                "conversation_history": conversation_history,
                "puntuaciones_acumuladas": puntuaciones,
                "current_question_index": current_index,
                "awaiting_score": awaiting_score,
                "collecting_details": collecting_details,
                "current_followup_turn": followup_turn,
                "current_question_dialog": question_dialog,
                "need_next_question": False,
                "ready_for_analysis": ready_for_analysis,
                "interview_summary": summary_payload,
                "interview_summary_path": summary_path,
                "next_node": None,
            }

        dialog_record = list(question_dialog)
        user_responses = self._extract_user_responses(dialog_record)
        combined_response = self._combine_user_responses(user_responses)
        registro: Dict[str, Any] = {
            "question_id": current_question.get("id") if current_question else None,
            "question": current_question.get("pregunta") if current_question else None,
            "turns": dialog_record,
            "user_responses": user_responses,
        }
        if combined_response:
            registro["combined_user_response"] = combined_response
        if sanitized_reply:
            registro["closing_message"] = sanitized_reply
        if scores:
            registro["scores"] = scores
        conversation_history.append(registro)

        score_entry: Dict[str, Any] = {"question_id": current_question.get("id") if current_question else None}
        if scores:
            score_entry["scores"] = scores
        if user_responses:
            score_entry["user_responses"] = user_responses
        if combined_response:
            score_entry["combined_user_response"] = combined_response
        puntuaciones.append(score_entry)

        next_index = current_index + 1
        followup_turn = 0
        if next_index < total_questions:
            current_index = next_index
            question_dialog = [{"role": "assistant", "content": sanitized_reply}]
            collecting_details = True
            awaiting_score = True
            ready_for_analysis = False
        else:
            question_dialog = []
            collecting_details = False
            awaiting_score = False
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
            "current_question_index": current_index,
            "awaiting_score": awaiting_score,
            "collecting_details": collecting_details,
            "current_followup_turn": followup_turn,
            "current_question_dialog": question_dialog,
            "need_next_question": False,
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
            "collecting_details": False,
            "current_followup_turn": 0,
            "current_question_dialog": [],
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
    def _sanitize_assistant_reply(
        self,
        reply: Optional[str],
        fallback_question: Optional[str] = None,
    ) -> str:
        if not reply:
            return fallback_question or self.get_fallback_response()
        cleaned = reply.strip()
        if cleaned.startswith("```"):
            cleaned = cleaned.strip("`")
            if cleaned.lower().startswith("json"):
                cleaned = cleaned[4:].lstrip()
        lowered = cleaned.lower()
        if "scores" in lowered:
            cleaned = cleaned.replace("scores", "").strip()
        if fallback_question and fallback_question not in cleaned:
            cleaned = f"{cleaned}\n\n{fallback_question}" if cleaned else fallback_question
        return cleaned or (fallback_question or self.get_fallback_response())

    def _build_llm_payload(
        self,
        mensajes_previos: List[Dict[str, str]],
        question_dialog: List[Dict[str, str]],
        user_input: str,
        current_question: Optional[Dict[str, Any]],
        next_question: Optional[Dict[str, Any]],
        collecting_details: bool,
        followup_turn: int,
        stage: str,
    ) -> Dict[str, Any]:
        recent_messages = mensajes_previos[-6:]
        user_turns = self._extract_user_responses(question_dialog)
        return {
            "estado": {
                "stage": stage,
                "collecting_details": collecting_details,
                "followup_turn": followup_turn,
                "max_followup_turns": self.MAX_FOLLOWUP_TURNS,
                "has_user_input": bool(user_input),
            },
            "pregunta_actual": self._question_payload(current_question),
            "proxima_pregunta": self._question_payload(next_question),
            "historial_detalle": question_dialog,
            "respuestas_usuario_previas": user_turns,
            "respuesta_usuario_actual": user_input,
            "tags_a_evaluar": list((current_question or {}).get("tags_a_evaluar") or []),
            "mensajes_previos": recent_messages,
        }

    def _invoke_llm(self, payload: Dict[str, Any], base_state: UserState) -> Dict[str, Any]:
        if self.llm is None:
            raise ValueError("LLM model is None in NodoEntrevistador")

        instrucciones = (
            "Analiza el payload JSON que se muestra a continuacion. "
            "Responde en tono cercano paraguayo y devuelve unicamente un JSON con los campos `assistant_reply`, `decision` y `scores`. "
            "`decision` debe ser `ask_followup` cuando quieras pedir mas detalles o `score` cuando ya puedas calificar. "
            "Incluye `scores` solo si `decision` es `score`; en ese caso genera un objeto con los tags solicitados y valores entre 1 y 10. "
            "Respeta el maximo de repreguntas indicado en `estado.max_followup_turns` y usa `estado.stage` para saber si debes formular la primera pregunta (`start`) o continuar profundizando (`followup`). "
            "Apoyate en `historial_detalle`, `respuestas_usuario_previas` y `respuesta_usuario_actual` para mantener el contexto. "
            "Nunca menciones la palabra scores ni reveles los valores numericos al usuario. "
            "Si `decision` es `score` y existe `proxima_pregunta`, agradece la informacion reunida y al final del mensaje formula textualmente `proxima_pregunta.pregunta`."
        )

        prompt = f"{instrucciones}\n\nPAYLOAD:\n{json.dumps(payload, ensure_ascii=False, indent=2)}"

        exec_state: Dict[str, Any] = {**base_state, "input_usuario": prompt}
        mensajes_previos = exec_state.get("mensajes_previos") or []
        if isinstance(mensajes_previos, list):
            mensajes_previos.append({"role": "assistant", "content": prompt})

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
    def _extract_user_responses(self, dialog: List[Dict[str, str]]) -> List[str]:
        responses: List[str] = []
        for turn in dialog:
            if turn.get("role") != "user":
                continue
            content = (turn.get("content") or "").strip()
            if content:
                responses.append(content)
        return responses

    def _combine_user_responses(self, responses: List[str]) -> str:
        if not responses:
            return ""
        return " ".join(responses).strip()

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


