"""Módulo para finalizar la conversación como nodo del agente."""

from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from typing import Any, Dict

from itti_academy.agents.nodos.base_nodo import NodoBase
from itti_academy.agents.nodos.prompt_manager import load_prompt


class NodoFinish(NodoBase):
    """Nodo que finaliza la conversación con el usuario inversor."""

    def __init__(self, llm_model: Any):
        """Inicializa NodoFinish con modelo LLM."""
        super().__init__(nombre="finish", prompt="prompt_finish", llm=llm_model)

    def process(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Ejecuta la lógica de finalización."""
        mensaje = state.get("input_usuario")
        if mensaje is None:
            return self.handle_error(
                Exception("No se recibió input_usuario en el estado."), state
            )
        mensajes_previos = state.get("mensajes_previos", [])

        try:
            prompt_str = self.prompt if self.prompt is not None else ""
            chat_prompt = ChatPromptTemplate.from_messages(
                [("system", load_prompt(prompt_str)), ("human", "{mensaje_usuario}")]
            )
            if self.llm is not None:
                chain = chat_prompt | self.llm | StrOutputParser()
                respuesta = chain.invoke(
                    {"mensaje_usuario": mensaje, "historial": mensajes_previos}
                ).strip()
            else:
                raise ValueError("LLM model is None in NodoFinish")
        except Exception as e:
            return self.handle_error(e, state)

        mensajes_previos.append({"role": "assistant", "content": respuesta})
        self.log("Respuesta generada por NodoFinish")
        return {
            **state,
            "mensajes_previos": mensajes_previos,
            "conversation_status": "finished",
            "next_node": "memory",
            # "next_node": "welcome"
        }
