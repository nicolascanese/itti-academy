"""Módulo principal de la API para el Agente Conversacional."""

import codecs
from typing import Dict

from fastapi import Depends, FastAPI, HTTPException, Request

from itti_academy.application.ports.input.agent_input_port import AgentInputPort
from itti_academy.application.use_cases.invoke_agent import InvokeAgentUseCase
from itti_academy.services import generate_paraphrased_questionnaire

from .models import InvokeRequest, InvokeResponse, ParaphraseRequest, ParaphraseResponse

app = FastAPI(
    title="Agente Conversacional - API",
    description="API para interactuar con el agente de IA conversacional.",
    version="1.0.0",
)


@app.middleware("http")
async def strip_bom_middleware(request: Request, call_next):
    """Remueve un BOM UTF-8 de cuerpos JSON antes de que FastAPI los procese."""

    content_type = request.headers.get("content-type", "")
    if "application/json" in content_type.lower():
        body = await request.body()
        if body.startswith(codecs.BOM_UTF8):
            clean_body = body[len(codecs.BOM_UTF8) :]

            async def receive():
                return {"type": "http.request", "body": clean_body, "more_body": False}

            request._body = clean_body  # type: ignore[attr-defined]
            request._receive = receive  # type: ignore[attr-defined]
    response = await call_next(request)
    return response


# Dependencia para obtener el caso de uso
def get_invoke_agent_use_case() -> AgentInputPort:
    """Retorna el caso de uso de invocación del agente."""

    return InvokeAgentUseCase()


@app.post("/invoke", response_model=InvokeResponse)
def invoke_agent(
    request: InvokeRequest,
    agent_use_case: AgentInputPort = Depends(get_invoke_agent_use_case),  # noqa: B008
) -> InvokeResponse:
    """Endpoint principal para interactuar con el agente."""

    response_message, updated_state = agent_use_case.invoke(
        user_id=request.user_id,
        conversation_id=request.conversation_id,
        message=request.message,
        state=request.state or {},
    )
    if response_message is None:
        response_message = "No se pudo generar una respuesta."
    return InvokeResponse(response=response_message, state=updated_state)


@app.post("/questionnaires/paraphrased", response_model=ParaphraseResponse)
def paraphrase_questionnaire(request: ParaphraseRequest) -> ParaphraseResponse:
    """Genera un cuestionario multiopción en lenguaje coloquial."""

    temperature = request.temperature if request.temperature is not None else 0.5
    try:
        payload = generate_paraphrased_questionnaire(
            id_cuestionario=request.questionnaire_id,
            temperature=temperature,
            tono=request.tono,
            preguntas=request.preguntas,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    questionnaire_id = str(
        payload.get("id_cuestionario")
        or request.questionnaire_id
        or "default"
    )
    saved_path = payload.get("saved_path") if isinstance(payload.get("saved_path"), str) else None
    tono_utilizado = payload.get("tono_utilizado")
    preguntas_generadas = payload.get("preguntas_generadas")

    return ParaphraseResponse(
        questionnaire_id=questionnaire_id,
        generated_at=payload.get("generated_at"),
        tono_utilizado=tono_utilizado if isinstance(tono_utilizado, str) else None,
        preguntas_generadas=list(preguntas_generadas) if isinstance(preguntas_generadas, list) else None,
        saved_path=saved_path,
        paraphrased_questionnaire=payload,
    )


@app.get("/")
def read_root() -> Dict[str, str]:
    """Endpoint de bienvenida."""

    return {"message": "Bienvenido a la API del Agente Conversacional"}
