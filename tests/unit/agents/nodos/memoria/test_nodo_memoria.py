from unittest.mock import MagicMock, patch

import pytest

from itti_academy.agents.nodos.memoria.nodo_memoria import NodoMemory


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


@patch('itti_academy.agents.nodos.memoria.nodo_memoria.load_prompt', return_value='PROMPT')
@patch('itti_academy.agents.nodos.memoria.nodo_memoria.SaveConversation')
@patch('itti_academy.agents.nodos.memoria.nodo_memoria.SaveSumary')
def test_process_normal(
    mock_save_sum, mock_save_conv, mock_prompt, mock_llm, mock_logger
):
    nodo = NodoMemory(llm_model=mock_llm)
    nodo.logger = mock_logger

    class DummyChain:
        def invoke(self, d):
            return 'Resumen'

        def __or__(self, other):
            return self

    with patch(
        'itti_academy.agents.nodos.memoria.nodo_memoria.ChatPromptTemplate.from_messages',
        return_value=DummyChain(),
    ):
        with patch(
            'itti_academy.agents.nodos.memoria.nodo_memoria.StrOutputParser',
            return_value=DummyChain(),
        ):
            nodo.llm = DummyChain()
            state = {'mensajes_previos': []}
            result = nodo.process(state)
            assert result['next_node'] == 'welcome'
            assert result['conversation_status'] == 'finished'
            mock_save_conv.assert_called_once()
            mock_save_sum.assert_called_once_with('Resumen', dict(state))


@patch('itti_academy.agents.nodos.memoria.nodo_memoria.load_prompt', return_value='PROMPT')
def test_process_llm_none(mock_prompt, mock_logger):
    nodo = NodoMemory(llm_model=None)
    nodo.logger = mock_logger
    state = {'mensajes_previos': []}
    result = nodo.process(state)
    assert 'Tuvimos un problema' in result['mensajes_previos'][0]['content']


@patch('itti_academy.agents.nodos.memoria.nodo_memoria.load_prompt', return_value='PROMPT')
def test_process_exception(mock_prompt, mock_llm, mock_logger):
    nodo = NodoMemory(llm_model=mock_llm)
    nodo.logger = mock_logger

    class DummyChain:
        def invoke(self, d):
            raise Exception('fail')

        def __or__(self, other):
            return self

    with patch(
        'itti_academy.agents.nodos.memoria.nodo_memoria.ChatPromptTemplate.from_messages',
        return_value=DummyChain(),
    ):
        with patch(
            'itti_academy.agents.nodos.memoria.nodo_memoria.StrOutputParser',
            return_value=DummyChain(),
        ):
            nodo.llm = DummyChain()
            state = {'mensajes_previos': []}
            result = nodo.process(state)
            assert 'Tuvimos un problema' in result['mensajes_previos'][0]['content']


def test_init_sets_attributes(mock_llm):
    nodo = NodoMemory(llm_model=mock_llm)
    assert nodo.nombre == 'memory'
    assert nodo.prompt == 'prompt_memory'
    assert nodo.llm == mock_llm
