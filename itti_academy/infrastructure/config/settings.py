"""Configuración global de la aplicación y variables de entorno."""

import os

from dotenv import load_dotenv

load_dotenv()

# LLM Configuration
LLM_API_KEY = os.getenv("LLM_API_KEY")
MODEL_NAME = os.getenv("MODEL_NAME", "gpt-3.5-turbo")
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "openai")

# AWS Configuration
AWS_REGION_NAME = os.getenv("AWS_REGION_NAME")
AWS_ACCESS_KEY_ID = os.getenv("AWS_ACCESS_KEY_ID")
AWS_SECRET_ACCESS_KEY = os.getenv("AWS_SECRET_ACCESS_KEY")
AWS_SESSION_TOKEN = os.getenv("AWS_SESSION_TOKEN")

# Application Configuration


CONVERSATIONS_BASE_PATH = os.getenv("CONVERSATIONS_BASE_PATH", "data/conversations/")
MEMORY_PATH = os.getenv("MEMORY_PATH", "data/memory/")
PROMPTS_PATH = os.getenv("PROMPTS_PATH", "agents/prompts")
DATA_PATH = os.getenv("DATA_PATH", "data/")

# Validation
if not LLM_API_KEY:
    raise ValueError("LLM_API_KEY must be configured in environment variables")
