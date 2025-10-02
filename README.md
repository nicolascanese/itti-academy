# itti_academy

## Propósito y alcance
Plataforma educativa con un agente conversacional que guía a jóvenes (15–25 años) a través de saludo, entrevista vocacional y recomendaciones finales.

## Arquitectura (resumen)
- **LangGraph**: `agents/langgraph/grafo.py` arma el flujo y conecta cada nodo.
- **Nodos** (`agents/nodos/*`): clases que heredan de `NodoBase` para bienvenida, router, entrevistador, analista, memoria, etc.
- **Dominio** (`domain/value_objects`): contratos y estructuras tipadas del estado.
- **Infraestructura** (`infrastructure/config/settings.py` y adaptadores): configuración LLM y rutas de datos.
- **Prompts** (`agents/prompts/*.md`): plantillas Markdown inyectadas en los nodos que usan LLM.

## Stack
- Python 3.11 (entorno `.venv`).
- LangGraph / LangChain / langchain-openai (advertencias recientes sugieren langchain-openai˜0.3).
- NumPy para métricas de similitud.

## Cómo ejecutar
1. Activar el entorno virtual:
   ```bash
   .venv\Scripts\activate   # Windows
   source .venv/bin/activate # macOS/Linux
   ```
2. Configurar `.env` (claves LLM, rutas) y asegurarse de que existan:
   - `data/Documentos/preguntas_perfilamiento.json`
   - `data/Documentos/carreras_academy.json`
3. Probar el flujo desde consola interactiva:
   ```bash
   python tests/manual_chat.py
   ```
   El script usa `input()`, por lo que debe correrse en una terminal (no en runners sin stdin).

## Cambios recientes
- Los nodos `entrevistador` y `analista` se migraron a `agents/nodos/*`, heredando de `NodoBase` y usando prompts Markdown.
- El prompt `entrevistador_agent.md` se movió a `agents/prompts/` y ahora usa placeholders alineados con LangGraph.
- `_invoke_llm` del entrevistador volvió al enfoque directo (prompt JSON + parseo manual) para evitar errores de `with_structured_output`.
- Se añadieron rutas fallback para cargar preguntas/recomendaciones y sanitización básica de respuestas del LLM.
