# HANDOFF

## Current status & challenges
- Flujo principal cargado en `agents/langgraph/grafo.py`; los nodos base (router, welcome, finish, memory) funcionan.
- Nodo entrevistador (`agents/nodos/entrevistador/nodo_entrevistador.py`) ya reutiliza el prompt Markdown y genera un payload JSON, pero el parseo del resultado aún falla intermitentemente (`assistant_reply` ausente). El último cambio volvió al enfoque del repositorio original (construir prompt completo y parsear el JSON manualmente) pero queda por conectar el modelo chat a la firma esperada.
- Nodo analista (`agents/nodos/analista/nodo_analista.py`) calcula correctamente recomendaciones con NumPy una vez que el entrevistador aporta puntuaciones.

## Próximos pasos sugeridos
1. Ajustar `_invoke_llm` del entrevistador para enviar mensajes en formato chat (`self.llm.invoke([SystemMessage(...), HumanMessage(...)])`) y mapear el resultado a `dict`; actualmente se pasa un string plano.
2. Validar que `data/Documentos/preguntas_perfilamiento.json` y `data/Documentos/carreras_academy.json` existan y cumplan el esquema (lista de dict).
3. Reprobar el CLI manual (`python tests/manual_chat.py`) en un entorno interactivo hasta obtener una respuesta JSON tipo:
   ```json
   {
     "assistant_reply": "Purete, empecemos con la primera pregunta...",
     "scores": {
       "intereses_tecnologicos": 7.0,
       "habilidades_comunicacion": 4.0
     }
   }
   ```
4. Añadir pruebas automatizadas (por ejemplo, fixtures con payloads estáticos para `_invoke_llm` y `_parse_llm_response`).

## Artefactos y datasets
- Preguntas: `data/Documentos/preguntas_perfilamiento.json`
- Catálogo carreras: `data/Documentos/carreras_academy.json`
- Prompts: `agents/prompts/`
- CLI de prueba: `tests/manual_chat.py`
- Logs de error recientes (ver consola PowerShell) muestran advertencias sobre structured output y parsing de `assistant_reply`.

## Esquemas/contratos
- El LLM debe devolver un JSON con las claves `assistant_reply: str` y `scores: Dict[str, float]`.
- El estado LangGraph usa `domain/value_objects/agent_state.py::UserState` como contrato compartido.

## Entorno
- Python 3.11 (ver `.venv`).
- Paquetes principales: LangChain, LangGraph, langchain-openai, NumPy.
- Evitar crear entornos duplicados; reutilizar `.venv` y sincronizar dependencias con las versiones ya instaladas.

## Test log
- `python tests/manual_chat.py` (desde PowerShell) sigue fallando con `"assistant_reply"` ausente; revisar la salida antes de avanzar.
