from abc import ABC, abstractmethod
from typing import Any, Dict


class AgentInputPort(ABC):
    """
    Puerto de entrada para interactuar con el agente conversacional.
    Define el contrato que los adaptadores de entrada (como la API REST) deben seguir.
    """

    @abstractmethod
    def invoke(self, user_id: str, thread_id: str, message: str) -> Dict[str, Any]:
        """
        Invoca al agente con un nuevo mensaje y retorna la respuesta.

        :param user_id: Identificador único del usuario.
        :param thread_id: Identificador de la conversación (hilo).
        :param message: Mensaje del usuario.
        :return: Un diccionario con la respuesta del agente.
        """
        pass
