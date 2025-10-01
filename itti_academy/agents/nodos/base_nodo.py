"""Módulo que define la clase base para los nodos del grafo conversacional."""

import logging
from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional

from itti_academy.domain.value_objects.conversation import Message
from itti_academy.infrastructure.logging.logger import get_logger


class NodoBase(ABC):
    """
    Clase base abstracta para todos los nodos del grafo conversacional.

    Proporciona estructura común, logging y métodos utilitarios.
    """

    def __init__(
        self,
        nombre: str,
        prompt: Optional[str] = None,
        tools: Optional[List[Any]] = None,
        llm: Optional[Any] = None,
        logger: Optional[logging.Logger] = None,
    ):
        """
        Inicializa un nodo base con nombre, prompt, herramientas, modelo LLM y logger.

        Args:
            nombre (str): Nombre identificador del nodo.
            prompt (Optional[str]): Prompt asociado al nodo (si aplica).
            tools (Optional[List[Any]]): Lista de herramientas externas (si aplica).
            llm (Optional[Any]): Modelo de lenguaje a utilizar (si aplica).
            logger (Optional[logging.Logger]): Logger personalizado (opcional).
        """
        self.nombre = nombre
        self.prompt = prompt
        self.tools = tools or []
        self.llm = llm
        self.logger = logger or get_logger(nombre)

    @abstractmethod
    def process(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """
        Lógica principal del nodo. Debe ser implementada por cada subclase.

        Args:
            state (Dict[str, Any]): Estado actual de la conversación o flujo.

        Returns:
            Dict[str, Any]: Estado actualizado tras ejecutar la lógica del nodo.
        """
        pass

    def run(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """
        Orquesta la ejecución del nodo.

        Realiza logging, ejecuta la lógica principal y maneja errores.

        Args:
            state (Dict[str, Any]): Estado actual de la conversación o flujo.
        Returns:
            Dict[str, Any]: Estado actualizado tras ejecutar el nodo o tras un error.
        """
        try:
            print(f"Ejecutando nodo: {self.nombre}")
            return self.process(state)
        except Exception as e:
            return self.handle_error(e, state)

    def get_prompt(self) -> Optional[str]:
        """
        Devuelve el prompt asociado al nodo, si existe.

        Returns:
            Optional[str]: Prompt del nodo o None.
        """
        return self.prompt

    def get_tools(self) -> List[Any]:
        """
        Devuelve la lista de herramientas asociadas al nodo.

        Returns:
            List[Any]: Lista de herramientas (puede estar vacía).
        """
        return self.tools

    def get_llm(self) -> Optional[Any]:
        """
        Devuelve el modelo de lenguaje asociado al nodo, si existe.

        Returns:
            Optional[Any]: Modelo LLM o None.
        """
        return self.llm

    def handle_error(self, e: Exception, state: Dict[str, Any]) -> Dict[str, Any]:
        """
        Maneja errores durante la ejecución, registra y actualiza el historial.

        Args:
            e (Exception): Excepción capturada.
            state (Dict[str, Any]): Estado actual de la conversación o flujo.
        Returns:
            Dict[str, Any]: Estado actualizado con el mensaje de error agregado.
        """
        self.log(f"Error en nodo {self.nombre}: {e}", level="error")
        mensajes_previos = state.get("mensajes_previos", [])
        mensaje_error = {
            "role": "assistant",
            "content": (
                f"⚠️ Tuvimos un problema en el nodo {self.nombre}. "
                f"Por favor intenta de nuevo. {e}"
            ),
        }
        # Si es Conversation, agregar al atributo messages como Message
        if hasattr(mensajes_previos, "messages") and isinstance(
            mensajes_previos.messages, list
        ):
            mensajes_previos.messages.append(Message(**mensaje_error))
        # Si es lista, usar append
        elif isinstance(mensajes_previos, list):
            mensajes_previos.append(mensaje_error)
        # Si no existe, crear lista nueva
        else:
            mensajes_previos = [mensaje_error]
        return {**state, "mensajes_previos": mensajes_previos}

    def log(self, msg: str, level: str = "info") -> None:
        """
        Registra un mensaje en el logger del nodo con el nivel especificado.

        Args:
            msg (str): Mensaje a registrar.
            level (str): Nivel de log ('info', 'error', 'warning', etc.).
        """
        if hasattr(self.logger, level):
            getattr(self.logger, level)(msg)
        else:
            self.logger.info(msg)
