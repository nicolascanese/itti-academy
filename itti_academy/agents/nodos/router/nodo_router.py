"""Modulo router principal como nodo del agente."""

from typing import Any, Dict, Optional

from langchain_core.prompts import ChatPromptTemplate

from itti_academy.agents.nodos.base_nodo import NodoBase
from itti_academy.agents.nodos.prompt_manager import load_prompt
from itti_academy.domain.value_objects.conversation import VALID_INTENTIONS
from itti_academy.utiles.utiles import IntencionUsuario, generar_bloque_intenciones


class NodoRouter(NodoBase):
    """Nodo router principal como clase hija de NodoBase."""

    def __init__(self, llm_model: Any):
        """Inicializa NodoRouter con modelo LLM."""
        super().__init__(nombre="router", prompt="prompt_router", llm=llm_model)

    def _determine_by_state(self, state: Dict[str, Any]) -> Optional[str]:
        """Evalua banderas del estado para evitar invocar al LLM innecesariamente."""

        if not state.get("saludo_mostrado"):
            return "welcome"
        if state.get("evaluation_complete"):
            return "finish"
        if state.get("ready_for_analysis"):
            return "analista"
        if state.get("awaiting_score") or state.get("need_next_question"):
            return "entrevistador"
        if state.get("collecting_details"):
            return "entrevistador"
        if state.get("current_question_dialog"):
            return "entrevistador"
        if state.get("conversation_history"):
            return "entrevistador"
        return None

    def process(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Procesa el estado y determina el siguiente nodo."""
        destino = self._determine_by_state(state)

        if destino is None:
            mensaje_usuario = state.get("input_usuario")
            mensajes_previos = state.get("mensajes_previos", [])
            try:
                prompt_str = self.prompt if self.prompt is not None else ""
                chat_prompt = ChatPromptTemplate.from_messages(
                    [("system", load_prompt(prompt_str)), ("human", "{mensaje_usuario}")]
                )
                chat_model = self.llm
                if chat_model is None:
                    raise ValueError("LLM model is None in NodoRouter")
                structured_llm = chat_model.with_structured_output(IntencionUsuario)
                chain = chat_prompt | structured_llm
                nodos_descripcion = generar_bloque_intenciones(VALID_INTENTIONS)
                resultado = chain.invoke(
                    {
                        "mensaje_usuario": mensaje_usuario,
                        "opciones_validas": nodos_descripcion,
                        "historial": mensajes_previos,
                    }
                )
                intencion = resultado.intencion.lower()
            except Exception as exc:  # noqa: BLE001
                intencion = "fallback_answer"
                self.log(str(exc), level="error")

            nodos_validos = VALID_INTENTIONS.get("nodos") or []
            destino = (
                intencion
                if intencion in nodos_validos and intencion != "ninguna"
                else "fallback_answer"
            )

        self.log(f"Respuesta generada por NodoRouter, siguiente nodo: {destino}")
        return {
            **state,
            "conversation_status": "active",
            "next_node": destino,
        }