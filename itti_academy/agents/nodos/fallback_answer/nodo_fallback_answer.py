"""Módulo para manejar intenciones incorrectas como nodo del agente."""

from typing import Any, Dict

from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate

from itti_academy.agents.nodos.base_nodo import NodoBase
from itti_academy.agents.nodos.prompt_manager import load_prompt
from itti_academy.domain.value_objects.conversation import VALID_INTENTIONS


class NodoFallbackAnswer(NodoBase):
    """Nodo para manejar intenciones incorrectas como clase hija de NodoBase."""

    def __init__(self, llm_model: Any):
        """Inicializa NodoFallbackAnswer con modelo LLM."""
        super().__init__(
            nombre="fallback_answer", prompt="prompt_fallback_answer", llm=llm_model
        )
        self.logger.info("Nodo FallbackAnswer inicializado.")

    def process(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Procesa el estado y retorna el resultado para fallback."""
        self.logger.info("Procesando nodo FallbackAnswer.")
        opciones_validas = VALID_INTENTIONS.get("nodos")
        mensaje = state["input_usuario"]
        mensajes_previos = state.get("mensajes_previos", [])
        if not isinstance(mensajes_previos, list):
            mensajes_previos = []
        try:
            self.logger.debug("Cargando prompt: %s", self.prompt)
            prompt_str = self.prompt if self.prompt is not None else ""
            chat_prompt = ChatPromptTemplate.from_messages(
                [("system", load_prompt(prompt_str)), ("human", "{mensaje_usuario}")]
            )
            if self.llm is not None:
                chain = chat_prompt | self.llm | StrOutputParser()
                self.logger.info("Invocando cadena de fallback.")
                respuesta = chain.invoke(
                    {
                        "mensaje_usuario": mensaje,
                        "historial": mensajes_previos,
                        "opciones_validas": opciones_validas,
                    }
                ).strip()
                self.logger.info("Respuesta de fallback generada.")
            else:
                raise ValueError("LLM model is None in NodoFallbackAnswer")
        except Exception as e:
            respuesta = f"⚠️ Tuvimos un problema al procesar tu solicitud. Por favor intenta de nuevo. {e}"
            self.log(str(e), level="error")

        mensajes_previos.append({"role": "assistant", "content": respuesta})
        self.log("answer generada por NodoFallbackAnswer")
        return {
            **state,
            "intencion": None,
            "mensajes_previos": mensajes_previos,
            "conversation_status": "active",
            "next_node": "nodo_router",
        }
