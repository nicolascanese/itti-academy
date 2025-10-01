"""Módulo para el proveedor agnóstico de modelos LLM."""

import os
from typing import Optional

from dotenv import load_dotenv
from langchain_openai import ChatOpenAI

from itti_academy.infrastructure.config.settings import LLM_API_KEY, LLM_PROVIDER, MODEL_NAME

# Cargar variables de entorno al inicio
load_dotenv()

# Asegurarse de que la API key esté configurada
api_key = LLM_API_KEY
if not api_key:
    print("Variables de entorno disponibles:", list(os.environ.keys()))
    raise ValueError(
        "OPENAI_API_KEY no está configurada en las variables de entorno. "
        "Por favor, verifica el archivo .env"
    )


def llm(modelo: str, temperature: float = 1) -> ChatOpenAI:
    """Retorna una instancia de ChatOpenAI configurada."""
    llm = ChatOpenAI(model=modelo, temperature=temperature)

    return llm


class LLMProvider:
    """Proveedor agnóstico de LLMs.

    Permite swap dinámico entre OpenAI, Anthropic y Gemini. Configurable por variable de entorno o parámetro.
    """

    def __init__(
        self,
        provider: Optional[str] = None,
        api_key: Optional[str] = None,
        model: Optional[str] = None,
        temperature: float = 1,
    ) -> None:
        """Inicializa el proveedor de LLMs con los parámetros dados."""
        self.provider = provider or LLM_PROVIDER
        self.api_key = api_key or LLM_API_KEY
        self.model = model or MODEL_NAME
        self.temperature = temperature
        if not self.api_key:
            raise ValueError("API key no configurada. Verifica tu .env")

    def get_llm(
        self, model: Optional[str] = None, temperature: Optional[float] = None
    ) -> ChatOpenAI:
        """Retorna una instancia del modelo LLM configurado."""
        model = model or self.model
        temperature = temperature if temperature is not None else self.temperature

        if self.provider == "openai":
            return ChatOpenAI(
                model=model, temperature=temperature, openai_api_key=self.api_key
            )
        raise NotImplementedError(f"Proveedor {self.provider} no soportado")
