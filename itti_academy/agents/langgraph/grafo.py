# mypy: ignore-errors
"""Módulo que define el grafo de LangGraph para el agente."""

from typing import Any
from langgraph.graph import StateGraph, END
from itti_academy.domain.value_objects.agent_state import UserState

from langchain_core.runnables import RunnableLambda

from itti_academy.agents.nodos.bienvenida.nodo_bienvenida import NodoWelcome
from itti_academy.agents.nodos.fallback_answer.nodo_fallback_answer import NodoFallbackAnswer
from itti_academy.agents.nodos.finalizar.nodo_finalizar import NodoFinish
from itti_academy.agents.nodos.memoria.nodo_memoria import NodoMemory
# from itti_academy.agents.nodos.demo.nodo_demo import NodoDemo
from itti_academy.agents.nodos.router.nodo_router import NodoRouter
from itti_academy.agents.nodos.sub_router.nodo_sub_router import NodoSubRouter
from itti_academy.agents.nodos.entrevistador.nodo_entrevistador import NodoEntrevistador
from itti_academy.agents.nodos.analista.nodo_analista import NodoAnalista
from itti_academy.infrastructure.adapters.llm_model import LLMProvider
from itti_academy.infrastructure.config.settings import LLM_API_KEY, LLM_PROVIDER, MODEL_NAME


def get_grafo() -> Any:
    # Instanciar provedor LLM
    llm_provider = LLMProvider(
        provider=LLM_PROVIDER, model=MODEL_NAME, api_key=LLM_API_KEY
    )
    # Instanciar clase de nodos
    nodo_finish = NodoFinish(llm_provider.get_llm(temperature=1))
    nodo_bienvenida = NodoWelcome(llm_provider.get_llm(temperature=1))
    nodo_router = NodoRouter(llm_provider.get_llm(temperature=0))
    fallback_answer = NodoFallbackAnswer(llm_provider.get_llm(temperature=1))
    memory = NodoMemory(llm_provider.get_llm(temperature=0.3))
    sub_router = NodoSubRouter(llm_provider.get_llm(temperature=0))
    nodo_entrevistador = NodoEntrevistador(llm_provider.get_llm(temperature=0))
    nodo_analista = NodoAnalista()
    # demo = NodoDemo(llm_provider.get_llm(temperature=0.3))
    # creacion_cuenta = NodoCreacionCuenta(llm_provider.get_llm(temperature=0))
    # Usar UserState (TypedDict) como tipo de estado para StateGraph, forzando el tipado si es necesario

    builder = StateGraph(UserState)
    builder.set_entry_point("nodo_router")
    builder.add_node("nodo_router", RunnableLambda(nodo_router.run))
    builder.add_node("welcome", RunnableLambda(nodo_bienvenida.run))
    builder.add_node("fallback_answer", RunnableLambda(fallback_answer.run))
    builder.add_node("finish", RunnableLambda(nodo_finish.run))
    builder.add_node("memory", RunnableLambda(memory.run))
    builder.add_node("aperturar_rescatar_cb", RunnableLambda(sub_router.run))
    builder.add_node("entrevistador", RunnableLambda(nodo_entrevistador.run))
    builder.add_node("analista", RunnableLambda(nodo_analista.run))
    builder.add_edge("welcome", END)
    builder.add_edge("fallback_answer", END)
    builder.add_edge("entrevistador", END)
    builder.add_edge("analista", END)
    builder.add_edge("finish", "memory")
    builder.add_edge("memory", END)
    builder.add_conditional_edges(
        "aperturar_rescatar_cb",
        lambda state: state["next_node_sub"],
        {
            "fallback_answer": "fallback_answer",
        },
    )
    builder.add_conditional_edges(
        "nodo_router",
        lambda state: state["next_node"],
        {
            "welcome": "welcome",
            "fallback_answer": "fallback_answer",
            "finish": "finish",
            "entrevistador": "entrevistador",
            "analista": "analista",
        },
    )
    return builder.compile()


app = get_grafo()
