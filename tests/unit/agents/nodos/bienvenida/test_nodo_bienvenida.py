from unittest.mock import MagicMock, patch

import pytest

from itti_academy.agents.nodos.bienvenida.nodo_bienvenida import NodoWelcome


@pytest.fixture
def mock_llm():
    return MagicMock()


@pytest.fixture
def mock_logger():
    logger = MagicMock()
    logger.info = MagicMock()
    logger.debug = MagicMock()
    logger.error = MagicMock()
    return logger


@patch('itti_academy.agents.nodos.bienvenida.nodo_bienvenida.create_openai_functions_agent')
@patch('itti_academy.agents.nodos.bienvenida.nodo_bienvenida.AgentExecutor')
@patch('itti_academy.agents.nodos.bienvenida.nodo_bienvenida.load_prompt', return_value='PROMPT')
@patch(
    'itti_academy.agents.nodos.bienvenida.nodo_bienvenida.generar_bloque_intenciones',
    return_value='INTENTIONS',
)
def test_process_normal(
    mock_int, mock_prompt, mock_executor, mock_agent, mock_llm, mock_logger
):
    nodo = NodoWelcome(llm_model=mock_llm)
    nodo.logger = mock_logger
    mock_agent.return_value = 'agent'
    mock_executor.return_value.invoke.return_value = {'output': 'Bienvenido!'}
    state = {'input_usuario': 'hola', 'id_user': 'u1', 'mensajes_previos': []}
    result = nodo.process(state)
    assert result['saludo_mostrado'] is True
    assert result['conversation_status'] == 'active'
    assert 'fecha_inicio' in result
    assert result['mensajes_previos'][-1]['content'] == 'Bienvenido!'


@patch('itti_academy.agents.nodos.bienvenida.nodo_bienvenida.create_openai_functions_agent')
@patch('itti_academy.agents.nodos.bienvenida.nodo_bienvenida.AgentExecutor')
def test_process_saludo_ya_mostrado(mock_executor, mock_agent, mock_llm, mock_logger):
    nodo = NodoWelcome(llm_model=mock_llm)
    nodo.logger = mock_logger
    state = {'saludo_mostrado': True, 'mensajes_previos': []}
    result = nodo.process(state)
    assert result == state


@patch(
    'itti_academy.agents.nodos.bienvenida.nodo_bienvenida.create_openai_functions_agent',
    side_effect=Exception('fail'),
)
def test_process_error(mock_agent, mock_llm, mock_logger):
    nodo = NodoWelcome(llm_model=mock_llm)
    nodo.logger = mock_logger
    state = {'input_usuario': 'hola', 'id_user': 'u1', 'mensajes_previos': []}
    result = nodo.process(state)
    # En caso de error, el método retorna el estado original
    assert result == state


def test_init_sets_attributes(mock_llm):
    nodo = NodoWelcome(llm_model=mock_llm)
    assert nodo.nombre == 'welcome'
    assert nodo.prompt == 'prompt_welcome'
    assert nodo.llm == mock_llm
    assert callable(nodo.tools[0])


@patch('itti_academy.agents.nodos.bienvenida.nodo_bienvenida.create_openai_functions_agent')
@patch('itti_academy.agents.nodos.bienvenida.nodo_bienvenida.AgentExecutor')
@patch('itti_academy.agents.nodos.bienvenida.nodo_bienvenida.load_prompt', return_value='PROMPT')
@patch(
    'itti_academy.agents.nodos.bienvenida.nodo_bienvenida.generar_bloque_intenciones',
    return_value='INTENTIONS',
)
def test_process_mensajes_previos_no_lista(
    mock_int, mock_prompt, mock_executor, mock_agent, mock_llm, mock_logger
):
    nodo = NodoWelcome(llm_model=mock_llm)
    nodo.logger = mock_logger
    mock_agent.return_value = 'agent'
    mock_executor.return_value.invoke.return_value = {'output': 'Bienvenido!'}
    state = {'input_usuario': 'hola', 'id_user': 'u1', 'mensajes_previos': None}
    result = nodo.process(state)
    assert isinstance(result['mensajes_previos'], list)
    assert result['mensajes_previos'][-1]['content'] == 'Bienvenido!'
