"""Módulo principal de la API para el Agente Conversacional."""

from typing import Dict

from fastapi import Depends, FastAPI

from itti_academy.application.ports.input.agent_input_port import AgentInputPort
from itti_academy.application.use_cases.invoke_agent import InvokeAgentUseCase

from .models import InvokeRequest, InvokeResponse

app = FastAPI(
    title="Agente Conversacional - API",
    description="API para interactuar con el agente de IA conversacional.",
    version="1.0.0",
)


# Dependencia para obtener el caso de uso
def get_invoke_agent_use_case() -> AgentInputPort:
    """
    Esta función actúa como un proveedor de dependencias.

    En una aplicación más compleja, aquí se podría manejar la creación
    de instancias con sus dependencias de una manera más sofisticada
    (ej. un contenedor de inyección de dependencias).
    """
    return InvokeAgentUseCase()


@app.post("/invoke", response_model=InvokeResponse)
def invoke_agent(
    request: InvokeRequest,
    agent_use_case: AgentInputPort = Depends(get_invoke_agent_use_case),  # noqa: B008
) -> InvokeResponse:
    """
    Endpoint principal para interactuar con el agente.

    Recibe un mensaje de usuario y el estado de la conversación, y devuelve
    la respuesta generada por el agente.
    """
    response_message, updated_state = agent_use_case.invoke(
        user_id=request.user_id,
        conversation_id=request.conversation_id,
        message=request.message,
        state=request.state or {},
    )
    if response_message is None:
        response_message = "No se pudo generar una respuesta."
    return InvokeResponse(response=response_message, state=updated_state)


@app.get("/")
def read_root() -> Dict[str, str]:
    """Endpoint de bienvenida."""
    return {"message": "Bienvenido a la API del Agente Conversacional"}
