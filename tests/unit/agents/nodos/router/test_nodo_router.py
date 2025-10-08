from unittest.mock import MagicMock, patch

import pytest

from itti_academy.agents.nodos.router.nodo_router import NodoRouter
from itti_academy.utiles.utiles import IntencionUsuario


class MockLLM:
    def __init__(self, return_value=None, side_effect=None):
        self.return_value = return_value
        self.side_effect = side_effect

    def with_structured_output(self, cls):
        mock = MagicMock()
        if self.side_effect:
            mock.invoke.side_effect = self.side_effect
        else:
            mock.invoke.return_value = self.return_value
        return mock


@pytest.fixture
def mock_logger():
    logger = MagicMock()
    return logger


def test_init_sets_attributes():
    llm = MockLLM()
    nodo = NodoRouter(llm_model=llm)
    assert nodo.nombre == 'router'
    assert nodo.prompt == 'prompt_router'
    assert nodo.llm == llm


@patch('itti_academy.agents.nodos.router.nodo_router.load_prompt', return_value='PROMPT')
@patch(
    'itti_academy.agents.nodos.router.nodo_router.generar_bloque_intenciones',
    return_value='INTENTIONS',
)
@patch(
    'itti_academy.agents.nodos.router.nodo_router.VALID_INTENTIONS',
    {"nodos": ["entrevistador", "finish"]},
)
def test_process_valid_intent(mock_valid_intentions, mock_gen, mock_load):
    llm = MockLLM(return_value=IntencionUsuario(intencion="entrevistador"))
    logger = MagicMock()
    nodo = NodoRouter(llm_model=llm)
    nodo.logger = logger

    state = {'input_usuario': 'test', 'mensajes_previos': []}
    result = nodo.process(state)

    assert result['next_node'] == 'entrevistador'
    assert result['conversation_status'] == 'active'


@patch('itti_academy.agents.nodos.router.nodo_router.load_prompt', return_value='PROMPT')
@patch(
    'itti_academy.agents.nodos.router.nodo_router.generar_bloque_intenciones',
    return_value='INTENTIONS',
)
@patch(
    'itti_academy.agents.nodos.router.nodo_router.VALID_INTENTIONS',
    {"nodos": ["entrevistador", "finish"]},
)
def test_process_ninguna_intent(mock_valid_intentions, mock_gen, mock_load):
    llm = MockLLM(return_value=IntencionUsuario(intencion="ninguna"))
    logger = MagicMock()
    nodo = NodoRouter(llm_model=llm)
    nodo.logger = logger

    state = {'input_usuario': 'test', 'mensajes_previos': []}
    result = nodo.process(state)

    assert result['next_node'] == 'fallback_answer'
    assert result['conversation_status'] == 'active'


@patch('itti_academy.agents.nodos.router.nodo_router.load_prompt', return_value='PROMPT')
@patch(
    'itti_academy.agents.nodos.router.nodo_router.generar_bloque_intenciones',
    return_value='INTENTIONS',
)
@patch(
    'itti_academy.agents.nodos.router.nodo_router.VALID_INTENTIONS',
    {"nodos": ["entrevistador", "finish"]},
)
def test_process_invalid_intent(mock_valid_intentions, mock_gen, mock_load):
    llm = MockLLM(return_value=IntencionUsuario(intencion="invalid"))
    logger = MagicMock()
    nodo = NodoRouter(llm_model=llm)
    nodo.logger = logger

    state = {'input_usuario': 'test', 'mensajes_previos': []}
    result = nodo.process(state)

    assert result['next_node'] == 'fallback_answer'
    assert result['conversation_status'] == 'active'


@patch('itti_academy.agents.nodos.router.nodo_router.load_prompt', return_value='PROMPT')
@patch(
    'itti_academy.agents.nodos.router.nodo_router.generar_bloque_intenciones',
    return_value='INTENTIONS',
)
def test_process_exception(mock_gen, mock_load):
    llm = MockLLM(side_effect=Exception("test error"))
    logger = MagicMock()
    nodo = NodoRouter(llm_model=llm)
    nodo.logger = logger

    state = {'input_usuario': 'test', 'mensajes_previos': []}
    result = nodo.process(state)

    assert result['next_node'] == 'fallback_answer'
    assert result['conversation_status'] == 'active'


@patch('itti_academy.agents.nodos.router.nodo_router.load_prompt', return_value='PROMPT')
def test_process_llm_none(mock_load):
    logger = MagicMock()
    nodo = NodoRouter(llm_model=None)
    nodo.logger = logger

    state = {'input_usuario': 'test', 'mensajes_previos': []}
    result = nodo.process(state)

    assert result['next_node'] == 'fallback_answer'
    assert result['conversation_status'] == 'active'
