"""Módulo que define el nodo de bienvenida del agente."""

from langchain.agents import AgentExecutor, create_openai_functions_agent
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from datetime import datetime
from itti_academy.agents.nodos.base_nodo import NodoBase
from itti_academy.agents.nodos.prompt_manager import load_prompt
from itti_academy.domain.value_objects.conversation import VALID_INTENTIONS
from itti_academy.services.tools.tool_get_memoria import get_memoria
from itti_academy.utiles.utiles import generar_bloque_intenciones
from typing import Any, Dict


class NodoWelcome(NodoBase):
    """Nodo que da la bienvenida al usuario."""

    def __init__(self, llm_model: Any):
        """Inicializa el nodo de bienvenida."""
        super().__init__(
            nombre="welcome",
            prompt="prompt_welcome",
            llm=llm_model,
            tools=[get_memoria],
        )
        self.logger.info("Nodo de bienvenida inicializado.")

    def process(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Ejecuta la lógica de bienvenida."""
        self.logger.info("Procesando nodo de bienvenida.")
        if state.get("saludo_mostrado"):
            self.logger.info("Saludo de bienvenida ya mostrado, omitiendo nodo.")
            return state

        mensaje = state.get("input_usuario")
        id_user = state.get("id_user")
        mensajes_previos = state.get("mensajes_previos", [])
        tools = self.tools

        try:
            self.logger.debug("Cargando prompt: %s", self.prompt)
            prompt_str = self.prompt if self.prompt is not None else ""
            chat_prompt = ChatPromptTemplate.from_messages(
                [
                    ("system", load_prompt(prompt_str)),
                    ("human", "{mensaje_usuario}"),
                    MessagesPlaceholder(variable_name="agent_scratchpad"),
                ]
            )
            nodos_descripcion = generar_bloque_intenciones(VALID_INTENTIONS)
            if self.llm is not None:
                agent = create_openai_functions_agent(self.llm, tools, chat_prompt)
            else:
                raise ValueError("LLM model is None in NodoWelcome")
            executor = AgentExecutor(agent=agent, tools=tools, verbose=True)

            self.logger.info(
                "Invocando agente de bienvenida para el usuario: %s", id_user
            )
            respuesta = executor.invoke(
                {
                    "mensaje_usuario": mensaje,
                    "opciones_validas": nodos_descripcion,
                    "id_user": id_user,
                }
            )["output"].strip()
            self.logger.info("Respuesta generada por el agente de bienvenida.")

        except Exception as e:
            self.logger.error(
                "Error al procesar el nodo de bienvenida: %s", e, exc_info=True
            )
            respuesta = "Lo siento, ha ocurrido un error inesperado. Por favor, intenta de nuevo."
            return state

        # Manejo del historial de mensajes como lista de dicts
        if isinstance(mensajes_previos, list):
            mensajes_previos.append({"role": "assistant", "content": respuesta})
        else:
            mensajes_previos = [{"role": "assistant", "content": respuesta}]
        self.logger.debug("Respuesta añadida al historial de mensajes.")
        # Marcar que el saludo ya fue mostrado
        state["saludo_mostrado"] = True
        # Actualizar el estado de la conversación
        state["conversation_status"] = "active"
        state['fecha_inicio'] = datetime.now().isoformat()
        return {
            **state,
            "mensajes_previos": mensajes_previos,
        }
