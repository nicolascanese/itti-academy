from abc import ABC, abstractmethod
from typing import Any, Dict, Optional, Tuple


class AgentInputPort(ABC):
    """
    Puerto de Entrada que define cómo los adaptadores externos (como la API)
    pueden interactuar con el caso de uso del agente.
    """

    @abstractmethod
    def invoke(
        self,
        user_id: str,
        conversation_id: str,
        message: str,
        state: Optional[Dict[str, Any]] = None,
    ) -> Tuple[Any, Dict[str, Any]]:
        """
        Invoca al agente con un nuevo mensaje y el estado de la conversación.

        Args:
            user_id: Identificador único del usuario.
            conversation_id: Identificador único de la conversación (thread_id).
            message: El mensaje del usuario.
            state: Estado actual de la conversación (opcional).

        Returns:
            Una tupla (respuesta generada por el agente, estado actualizado).
        """
        pass
