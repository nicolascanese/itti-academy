from unittest.mock import MagicMock, patch

import pytest

from itti_academy.agents.nodos.demo.nodo_demo import NodoDemo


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


@patch('itti_academy.agents.nodos.demo.nodo_demo.load_prompt', return_value='PROMPT')
def test_process_normal(mock_prompt, mock_llm, mock_logger):
    nodo = NodoDemo(llm_model=mock_llm)
    nodo.logger = mock_logger

    # Mock chain.invoke
    class DummyChain:
        def invoke(self, d):
            return 'Respuesta Demo'

        def __or__(self, other):
            return self

    with patch(
        'itti_academy.agents.nodos.demo.nodo_demo.ChatPromptTemplate.from_messages',
        return_value=DummyChain(),
    ):
        with patch(
            'itti_academy.agents.nodos.demo.nodo_demo.StrOutputParser', return_value=DummyChain()
        ):
            nodo.llm = DummyChain()
            state = {'input_usuario': 'demo', 'mensajes_previos': []}
            result = nodo.process(state)
            assert result['next_node'] == 'welcome'
            assert result['mensajes_previos'][-1]['content'] == 'Respuesta Demo'


def test_init_sets_attributes(mock_llm):
    nodo = NodoDemo(llm_model=mock_llm)
    assert nodo.nombre == 'demo'
    assert nodo.prompt == 'prompt_demo'
    assert nodo.llm == mock_llm


@patch('itti_academy.agents.nodos.demo.nodo_demo.load_prompt', return_value='PROMPT')
def test_process_exception(mock_prompt, mock_llm, mock_logger):
    nodo = NodoDemo(llm_model=mock_llm)
    nodo.logger = mock_logger

    class DummyChain:
        def invoke(self, d):
            raise Exception('fail')

        def __or__(self, other):
            return self

    with patch(
        'itti_academy.agents.nodos.demo.nodo_demo.ChatPromptTemplate.from_messages',
        return_value=DummyChain(),
    ):
        with patch(
            'itti_academy.agents.nodos.demo.nodo_demo.StrOutputParser', return_value=DummyChain()
        ):
            nodo.llm = DummyChain()
            state = {'input_usuario': 'demo', 'mensajes_previos': []}
            result = nodo.process(state)
            assert 'mensajes_previos' in result
            assert any(
                'Tuvimos un problema' in str(m['content'])
                for m in result['mensajes_previos']
            )


@patch('itti_academy.agents.nodos.demo.nodo_demo.load_prompt', return_value='PROMPT')
def test_process_llm_none(mock_prompt, mock_logger):
    nodo = NodoDemo(llm_model=None)
    nodo.logger = mock_logger
    state = {'input_usuario': 'demo', 'mensajes_previos': []}
    result = nodo.process(state)
    assert 'mensajes_previos' in result
    assert any(
        'Tuvimos un problema' in str(m['content']) for m in result['mensajes_previos']
    )
