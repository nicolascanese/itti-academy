from unittest.mock import MagicMock, patch

import pytest

from itti_academy.agents.nodos.sub_router.nodo_sub_router import NodoSubRouter
from itti_academy.utiles.utiles import IntencionUsuarioDemo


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
    nodo = NodoSubRouter(llm_model=llm)
    assert nodo.nombre == 'sub_router'
    assert nodo.prompt == 'prompt_sub_router'
    assert nodo.llm == llm


@patch('itti_academy.agents.nodos.sub_router.nodo_sub_router.verify_account')
def test_process_invalid_user_id(mock_verify_account):
    llm = MockLLM()
    nodo = NodoSubRouter(llm_model=llm)

    # Probar con cliente_id None
    state = {'id_user': None, 'mensajes_previos': []}
    result = nodo.process(state)
    assert result['next_node_sub'] == 'fallback_answer'
    assert 'error' in result

    # Probar con cliente_id vacío
    state = {'id_user': '', 'mensajes_previos': []}
    result = nodo.process(state)
    assert result['next_node_sub'] == 'fallback_answer'
    assert 'error' in result

    # Verificar que no se llamó a verify_account
    mock_verify_account.assert_not_called()


@patch('itti_academy.agents.nodos.sub_router.nodo_sub_router.verify_account')
def test_process_account_not_found(mock_verify_account):
    mock_verify_account.return_value = {'status': 'not_found'}
    llm = MockLLM()
    nodo = NodoSubRouter(llm_model=llm)

    state = {'id_user': 'test_id', 'mensajes_previos': []}
    result = nodo.process(state)
    assert result['next_node_sub'] == 'your_node'

    # Verificar que se llamó a verify_account
    mock_verify_account.assert_called_once_with('test_id')


@patch('itti_academy.agents.nodos.sub_router.nodo_sub_router.verify_account')
@patch('itti_academy.agents.nodos.sub_router.nodo_sub_router.load_prompt', return_value='PROMPT')
@patch(
    'itti_academy.agents.nodos.sub_router.nodo_sub_router.generar_bloque_intenciones',
    return_value='INTENTIONS',
)
def test_process_valid_intent(mock_gen, mock_load, mock_verify_account):
    mock_verify_account.return_value = {'account': 'test_account'}
    llm = MockLLM(return_value=IntencionUsuarioDemo(intencion="demo"))
    nodo = NodoSubRouter(llm_model=llm)

    state = {
        'id_user': 'test_id',
        'input_usuario': 'test message',
        'mensajes_previos': [],
    }
    result = nodo.process(state)

    assert result['next_node_sub'] == 'demo'
    assert isinstance(result['mensajes_previos'], list)
    assert len(result['mensajes_previos']) == 1

    # Verificar que se llamó a verify_account
    mock_verify_account.assert_called_once_with('test_id')


@patch('itti_academy.agents.nodos.sub_router.nodo_sub_router.verify_account')
@patch('itti_academy.agents.nodos.sub_router.nodo_sub_router.load_prompt', return_value='PROMPT')
def test_process_exception(mock_load, mock_verify_account):
    mock_verify_account.return_value = {'account': 'test_account'}
    llm = MockLLM(side_effect=Exception("test error"))
    nodo = NodoSubRouter(llm_model=llm)

    state = {
        'id_user': 'test_id',
        'input_usuario': 'test message',
        'mensajes_previos': [],
    }
    result = nodo.process(state)

    assert result['next_node_sub'] == 'fallback_answer'
    assert 'error' in result
    assert result['error'] == 'test error'

    # Verificar que se llamó a verify_account
    mock_verify_account.assert_called_once_with('test_id')


@patch('itti_academy.agents.nodos.sub_router.nodo_sub_router.verify_account')
@patch('itti_academy.agents.nodos.sub_router.nodo_sub_router.load_prompt', return_value='PROMPT')
def test_process_llm_none(mock_load, mock_verify_account):
    mock_verify_account.return_value = {'account': 'test_account'}
    nodo = NodoSubRouter(llm_model=None)

    state = {
        'id_user': 'test_id',
        'input_usuario': 'test message',
        'mensajes_previos': [],
    }
    result = nodo.process(state)

    assert result['next_node_sub'] == 'error_llm_model'

    # Verificar que se llamó a verify_account
    mock_verify_account.assert_called_once_with('test_id')
