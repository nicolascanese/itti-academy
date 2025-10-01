"""Módulo para guardar el resumen de la conversación como nodo del agente."""

from typing import Any, Dict

from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate

from itti_academy.agents.nodos.base_nodo import NodoBase
from itti_academy.agents.nodos.prompt_manager import load_prompt
from itti_academy.services.tools.tool_guardar_resumen import SaveConversation, SaveSumary


class NodoMemory(NodoBase):
    """Nodo para guardar el resumen de la conversación como clase hija de NodoBase."""

    def __init__(self, llm_model: Any):
        """Inicializa NodoMemory con modelo LLM."""
        super().__init__(nombre="memory", prompt="prompt_memory", llm=llm_model)

    def process(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Procesa el estado y guarda el resumen de la conversación."""
        mensajes_previos = state.get("mensajes_previos", [])
        try:
            prompt_str = self.prompt if self.prompt is not None else ""
            chat_prompt = ChatPromptTemplate.from_messages(
                [("system", load_prompt(prompt_str))]
            )
            if self.llm is not None:
                chain = chat_prompt | self.llm | StrOutputParser()
                respuesta = chain.invoke({"historial": mensajes_previos}).strip()
                SaveConversation(dict(state))
                SaveSumary(respuesta, dict(state))
            else:
                raise ValueError("LLM model is None in NodoMemory")
        except Exception as e:
            respuesta = f"⚠️ Tuvimos un problema al procesar tu solicitud. Por favor intenta de nuevo. {e}"
            self.log(str(e), level="error")

        if "Tuvimos un problema" not in respuesta:
            self.log("Resumen guardado por NodoMemory")

        return {
            **state,
            "mensajes_previos": mensajes_previos,
            "conversation_status": "finished",
            "next_node": "welcome",
        }
