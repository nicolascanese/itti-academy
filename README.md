# itti_academy

## Descripción
plataforma de multiagente para enseñanza de it

## Arquitectura Hexagonal

### Estructura del Proyecto
```
itti_academy/
├── src/
│   ├── domain/
│   │   ├── entities/
│   │   ├── value_objects/
│   │   ├── repositories/
│   │   └── services/
│   ├── application/
│   │   ├── use_cases/
│   │   └── services/
│   ├── infrastructure/
│   │   ├── adapters/
│   │   └── repositories/
│   ├── agents/
│   │   ├── nodos/
│   │   ├── prompts/
│   │   └── langgraph/
│   └── utiles/
├── tests/
└── entrypoints/
    ├── api/
    └── streamlit/
```

## Instalación

```bash
# Activar entorno virtual
source .venv/bin/activate  # Linux/Mac
# o
.venv\\Scripts\\activate  # Windows
```
### Instalar dependencias
```bash

uv sync --active
# install pre-commit
uv pip install -e ".[dev]"
pre-commit install
# install fastapi
uv pip install -e ".[web]"
# install streamlit
uv pip install -e ".[streamlit]"

```
### Set .env variables
```bash
cp .env.example .env
```
Editar `.env` con las variables necesarias, como la API_KEY.

### Levantar FastAPI
```bash
uvicorn entrypoints.api.main:app --reload
```
### Levantar streamlit
```bash
streamlit run entrypoints/streamlit/main.py
```

### Run coverage
```bash
pytest --cov=test_agent --cov-report=html
```


### Componentes Principales

#### Domain Layer
- **Value Objects**: `UserState` (para el estado del agente en LangGraph), `ConversationStatus`, `MessageRole`, `VALID_INTENTIONS`.

#### Infrastructure Layer
- **LLM Adapters**: `LLMProvider` para la creación de instancias de modelos de lenguaje (actualmente configurado para OpenAI).
- **Config**: Gestión de la configuración de la aplicación, como las claves de API y los nombres de los modelos.
- **Logging**: Configuración del sistema de logs para la aplicación.

#### Agents Layer
- **LangGraph Integration**: `grafo.py` define el flujo conversacional utilizando `StateGraph`.
- **Node Implementations**: Nodos modulares que representan los pasos en el grafo, como `NodoRouter`, `NodoWelcome`, `NodoFinish`, `NodoMemory`, `NodoFallbackAnswer` y `NodoSubRouter`.
- **Prompts**: Plantillas de prompts en archivos Markdown para guiar las respuestas del LLM.
## Autor
Nicolás Canese
