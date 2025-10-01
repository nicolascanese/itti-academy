# mypy: ignore-errors
"""Módulo para orquestar sub-flujo de apertura y rescate como nodo del agente."""

from langchain_core.prompts import ChatPromptTemplate
from typing import Any, Dict

from itti_academy.agents.nodos.base_nodo import NodoBase
from itti_academy.agents.nodos.prompt_manager import load_prompt
from itti_academy.domain.value_objects.conversation import VALID_INTENTIONS_DEMO
from itti_academy.services.tools.tool_validar_cuenta import verify_account
from itti_academy.utiles.utiles import IntencionUsuarioDemo, generar_bloque_intenciones

class NodoSubRouter(NodoBase):
    """Nodo para orquestar sub-flujo de apertura y rescate como clase hija de NodoBase."""

    def __init__(self, llm_model: Any):
        """Inicializa NodoSubRouter con modelo LLM."""
        super().__init__(nombre="sub_router", prompt="prompt_sub_router", llm=llm_model)

    def process(self, state: Dict[str, Any]) -> Dict[str, Any]:
        cliente_id = state.get("id_user")
        if not isinstance(cliente_id, str) or not cliente_id:
            state["error"] = "ID de usuario no válido."
            state["next_node_sub"] = "fallback_answer"
            return state
        mensaje_usuario = state.get("input_usuario")
        mensajes_previos = state.get("mensajes_previos", [])
        info_cliente = verify_account(cliente_id)
        if not (isinstance(info_cliente, dict) and info_cliente.get("account")):
            state["next_node_sub"] = "your_node"
            return state
        try:
            prompt_str = self.prompt if self.prompt is not None else ""
            chat_prompt = ChatPromptTemplate.from_messages(
                [
                    ("system", load_prompt(prompt_str)),
                    ("human", str(mensaje_usuario) if mensaje_usuario is not None else ""),
                ]
            )
            chat_model = self.llm
            if chat_model is not None:
                structured_llm = chat_model.with_structured_output(IntencionUsuarioDemo)
                chain = chat_prompt | structured_llm
                nodos_descripcio = generar_bloque_intenciones(VALID_INTENTIONS_DEMO)
                resultado = chain.invoke(
                    {
                        "mensaje_usuario": str(mensaje_usuario) if mensaje_usuario is not None else "",
                        "historial": mensajes_previos,
                        "nodos_descripcio": nodos_descripcio,
                    }
                )
            else:
                state["next_node_sub"] = "error_llm_model"
                return state
        except Exception as e:
            state["next_node_sub"] = "fallback_answer"
            state["error"] = str(e)
            return state
        if isinstance(mensajes_previos, list):
            mensajes_previos.append({"role": "assistant", "content": str(resultado)})
        state["mensajes_previos"] = mensajes_previos
        state["next_node_sub"] = getattr(resultado, 'intencion', None)
        return state
