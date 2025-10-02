from typing import Any, Dict, Optional, Tuple

from itti_academy.agents.langgraph.grafo import app  # Importamos el grafo compilado
from itti_academy.application.ports.input.agent_input_port import AgentInputPort
from itti_academy.domain.value_objects.agent_state import UserState, apply_state_defaults



class InvokeAgentUseCase(AgentInputPort):
    """
    Caso de uso para invocar al agente.
    Esta clase es la implementación del puerto de entrada y orquesta la
    interacción con el grafo de LangGraph.
    """

    def invoke(
        self,
        user_id: str,
        conversation_id: str,
        message: str,
        state: Optional[Dict[str, Any]] = None,
    ) -> Tuple[Any, Dict[str, Any]]:
        """
        Invoca al agente con un nuevo mensaje y estado.

        Args:
            user_id: ID del usuario.
            conversation_id: ID de la conversación.
            message: Mensaje del usuario.
            state: Estado actual de la conversación.

        Returns:
            Una tupla (respuesta del agente, estado actualizado).
        """
        # Si no se recibe estado, crear uno nuevo
        if state is None:
            state = {}
        # Usar UserState para asegurar estructura
        user_state: UserState = {
            "id_user": user_id,
            "id_conversacion": conversation_id,
            "input_usuario": message,
            "intencion": state.get("intencion"),
            "mensajes_previos": state.get("mensajes_previos", []),
            "fecha_inicio": state.get("fecha_inicio"),
        }
        # Añadir el nuevo mensaje como dict
        mensajes_previos = user_state["mensajes_previos"] or []
        mensajes_previos.append({"role": "user", "content": message})
        user_state["mensajes_previos"] = mensajes_previos
        # Definir el nodo inicial si no existe
        if "next_node" not in state:
            state["next_node"] = "nodo_router"
        # Invocar el grafo con el estado actualizado
        state = apply_state_defaults({**state, **user_state})
        final_state = app.invoke(state)
        # Obtener la respuesta del agente
        respuesta = final_state.get("response")
        if respuesta is None:
            # Extraer la última respuesta del asistente desde mensajes_previos
            mensajes_previos = final_state.get("mensajes_previos", [])
            respuesta = None
            for msg in reversed(mensajes_previos):
                if msg.get("role") == "assistant":
                    respuesta = msg.get("content")
                    break
            if respuesta is None:
                respuesta = "No se pudo generar una respuesta."
        return respuesta, final_state
