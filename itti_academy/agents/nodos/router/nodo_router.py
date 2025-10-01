"""Módulo router principal como nodo del agente."""

from langchain_core.prompts import ChatPromptTemplate
from typing import Any, Dict

from itti_academy.agents.nodos.base_nodo import NodoBase
from itti_academy.agents.nodos.prompt_manager import load_prompt
from itti_academy.domain.value_objects.conversation import VALID_INTENTIONS
from itti_academy.utiles.utiles import IntencionUsuario, generar_bloque_intenciones


class NodoRouter(NodoBase):
    """Nodo router principal como clase hija de NodoBase."""

    def __init__(self, llm_model: Any):
        """Inicializa NodoRouter con modelo LLM."""
        super().__init__(nombre="router", prompt="prompt_router", llm=llm_model)

    def process(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Procesa el estado y determina el siguiente nodo."""
        mensaje_usuario = state.get("input_usuario")
        mensajes_previos = state.get("mensajes_previos", [])
        try:
            prompt_str = self.prompt if self.prompt is not None else ""
            chat_prompt = ChatPromptTemplate.from_messages(
                [("system", load_prompt(prompt_str)), ("human", "{mensaje_usuario}")]
            )
            chat_model = self.llm
            if chat_model is not None:
                structured_llm = chat_model.with_structured_output(IntencionUsuario)
                chain = chat_prompt | structured_llm
                nodos_descripcio = generar_bloque_intenciones(VALID_INTENTIONS)
                resultado = chain.invoke(
                    {
                        "mensaje_usuario": mensaje_usuario,
                        "opciones_validas": nodos_descripcio,
                        "historial": mensajes_previos,
                    }
                )
                intencion = resultado.intencion.lower()
            else:
                raise ValueError("LLM model is None in NodoRouter")
        except Exception as e:  # noqa: BLE001
            intencion = "fallback_answer"
            self.log(str(e), level="error")

        nodos_validos = VALID_INTENTIONS.get("nodos")
        destino = (
            intencion
            if nodos_validos is not None and intencion in nodos_validos and intencion != 'ninguna'
            else "fallback_answer"
        )
        self.log(f"Respuesta generada por NodoRouter, siguiente nodo: {destino}")
        return {
            **state,
            "conversation_status": "active",
            "next_node": destino,
        }
