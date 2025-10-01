from unittest.mock import MagicMock, patch

import pytest

from itti_academy.agents.nodos.finalizar.nodo_finalizar import NodoFinish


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


@patch('itti_academy.agents.nodos.finalizar.nodo_finalizar.load_prompt', return_value='PROMPT')
def test_process_normal(mock_prompt, mock_llm, mock_logger):
    nodo = NodoFinish(llm_model=mock_llm)
    nodo.logger = mock_logger

    # Mock chain.invoke
    class DummyChain:
        def invoke(self, d):
            return 'Adiós!'

        def __or__(self, other):
            return self

    with patch(
        'itti_academy.agents.nodos.finalizar.nodo_finalizar.ChatPromptTemplate.from_messages',
        return_value=DummyChain(),
    ):
        with patch(
            'itti_academy.agents.nodos.finalizar.nodo_finalizar.StrOutputParser',
            return_value=DummyChain(),
        ):
            nodo.llm = DummyChain()
            state = {'input_usuario': 'bye', 'mensajes_previos': []}
            result = nodo.process(state)
            assert result['conversation_status'] == 'finished'
            assert result['next_node'] == 'memory'
            assert result['mensajes_previos'][-1]['content'] == 'Adiós!'


@patch('itti_academy.agents.nodos.finalizar.nodo_finalizar.load_prompt', return_value='PROMPT')
def test_process_no_input_usuario(mock_prompt, mock_llm, mock_logger):
    nodo = NodoFinish(llm_model=mock_llm)
    nodo.logger = mock_logger
    state = {'mensajes_previos': []}
    result = nodo.process(state)
    assert 'mensajes_previos' in result
    assert any(
        'Tuvimos un problema' in str(m['content']) for m in result['mensajes_previos']
    )


def test_init_sets_attributes(mock_llm):
    nodo = NodoFinish(llm_model=mock_llm)
    assert nodo.nombre == 'finish'
    assert nodo.prompt == 'prompt_finish'
    assert nodo.llm == mock_llm


@patch('itti_academy.agents.nodos.finalizar.nodo_finalizar.load_prompt', return_value='PROMPT')
def test_process_exception(mock_prompt, mock_llm, mock_logger):
    nodo = NodoFinish(llm_model=mock_llm)
    nodo.logger = mock_logger

    class DummyChain:
        def invoke(self, d):
            raise Exception('fail')

        def __or__(self, other):
            return self

    with patch(
        'itti_academy.agents.nodos.finalizar.nodo_finalizar.ChatPromptTemplate.from_messages',
        return_value=DummyChain(),
    ):
        with patch(
            'itti_academy.agents.nodos.finalizar.nodo_finalizar.StrOutputParser',
            return_value=DummyChain(),
        ):
            nodo.llm = DummyChain()
            state = {'input_usuario': 'bye', 'mensajes_previos': []}
            result = nodo.process(state)
            assert 'mensajes_previos' in result
            assert any(
                'Tuvimos un problema' in str(m['content'])
                for m in result['mensajes_previos']
            )


@patch('itti_academy.agents.nodos.finalizar.nodo_finalizar.load_prompt', return_value='PROMPT')
def test_process_llm_none(mock_prompt, mock_logger):
    nodo = NodoFinish(llm_model=None)
    nodo.logger = mock_logger
    state = {'input_usuario': 'bye', 'mensajes_previos': []}
    result = nodo.process(state)
    assert 'mensajes_previos' in result
    assert any(
        'Tuvimos un problema' in str(m['content']) for m in result['mensajes_previos']
    )
