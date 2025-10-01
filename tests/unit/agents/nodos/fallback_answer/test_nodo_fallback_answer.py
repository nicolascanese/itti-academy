from unittest.mock import MagicMock, patch

import pytest

from itti_academy.agents.nodos.fallback_answer.nodo_fallback_answer import NodoFallbackAnswer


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


@patch(
    'itti_academy.agents.nodos.fallback_answer.nodo_fallback_answer.load_prompt',
    return_value='PROMPT',
)
@patch(
    'itti_academy.agents.nodos.fallback_answer.nodo_fallback_answer.VALID_INTENTIONS',
    {"nodos": "opciones"},
)
def test_process_normal(mock_prompt, mock_llm, mock_logger):
    nodo = NodoFallbackAnswer(llm_model=mock_llm)
    nodo.logger = mock_logger

    class DummyChain:
        def invoke(self, d):
            return 'Respuesta Fallback'

        def __or__(self, other):
            return self

    with patch(
        'itti_academy.agents.nodos.fallback_answer.nodo_fallback_answer.ChatPromptTemplate.from_messages',
        return_value=DummyChain(),
    ):
        with patch(
            'itti_academy.agents.nodos.fallback_answer.nodo_fallback_answer.StrOutputParser',
            return_value=DummyChain(),
        ):
            nodo.llm = DummyChain()
            state = {'input_usuario': 'fallback', 'mensajes_previos': []}
            result = nodo.process(state)
            assert result['next_node'] == 'nodo_router'
            assert result['mensajes_previos'][-1]['content'] == 'Respuesta Fallback'


@patch(
    'itti_academy.agents.nodos.fallback_answer.nodo_fallback_answer.load_prompt',
    return_value='PROMPT',
)
@patch(
    'itti_academy.agents.nodos.fallback_answer.nodo_fallback_answer.VALID_INTENTIONS',
    {"nodos": "opciones"},
)
def test_process_mensajes_previos_not_list(mock_prompt, mock_llm, mock_logger):
    nodo = NodoFallbackAnswer(llm_model=mock_llm)
    nodo.logger = mock_logger

    class DummyChain:
        def invoke(self, d):
            return 'Respuesta Fallback'

        def __or__(self, other):
            return self

    with patch(
        'itti_academy.agents.nodos.fallback_answer.nodo_fallback_answer.ChatPromptTemplate.from_messages',
        return_value=DummyChain(),
    ):
        with patch(
            'itti_academy.agents.nodos.fallback_answer.nodo_fallback_answer.StrOutputParser',
            return_value=DummyChain(),
        ):
            nodo.llm = DummyChain()
            state = {'input_usuario': 'fallback', 'mensajes_previos': None}
            result = nodo.process(state)
            assert result['mensajes_previos'][-1]['content'] == 'Respuesta Fallback'


@patch(
    'itti_academy.agents.nodos.fallback_answer.nodo_fallback_answer.load_prompt',
    return_value='PROMPT',
)
@patch(
    'itti_academy.agents.nodos.fallback_answer.nodo_fallback_answer.VALID_INTENTIONS',
    {"nodos": "opciones"},
)
def test_process_exception(mock_prompt, mock_llm, mock_logger):
    nodo = NodoFallbackAnswer(llm_model=mock_llm)
    nodo.logger = mock_logger

    class DummyChain:
        def invoke(self, d):
            raise Exception('fail')

        def __or__(self, other):
            return self

    with patch(
        'itti_academy.agents.nodos.fallback_answer.nodo_fallback_answer.ChatPromptTemplate.from_messages',
        return_value=DummyChain(),
    ):
        with patch(
            'itti_academy.agents.nodos.fallback_answer.nodo_fallback_answer.StrOutputParser',
            return_value=DummyChain(),
        ):
            nodo.llm = DummyChain()
            state = {'input_usuario': 'fallback', 'mensajes_previos': []}
            result = nodo.process(state)
            assert 'Tuvimos un problema' in result['mensajes_previos'][-1]['content']


@patch(
    'itti_academy.agents.nodos.fallback_answer.nodo_fallback_answer.load_prompt',
    return_value='PROMPT',
)
@patch(
    'itti_academy.agents.nodos.fallback_answer.nodo_fallback_answer.VALID_INTENTIONS',
    {"nodos": "opciones"},
)
def test_process_llm_none(mock_prompt, mock_logger):
    nodo = NodoFallbackAnswer(llm_model=None)
    nodo.logger = mock_logger
    state = {'input_usuario': 'fallback', 'mensajes_previos': []}
    result = nodo.process(state)
    assert 'Tuvimos un problema' in result['mensajes_previos'][-1]['content']


def test_init_sets_attributes(mock_llm):
    nodo = NodoFallbackAnswer(llm_model=mock_llm)
    assert nodo.nombre == 'fallback_answer'
    assert nodo.prompt == 'prompt_fallback_answer'
    assert nodo.llm == mock_llm
