"""Módulo para la gestión de prompts del agente."""

from pathlib import Path

from itti_academy.infrastructure.config.settings import PROMPTS_PATH


def load_prompt(prompt_name: str) -> str:
    """Carga el prompt desde el archivo correspondiente."""
    path = Path(f"{PROMPTS_PATH}/{prompt_name}.md")
    template_str = path.read_text(encoding="utf-8")

    return template_str
