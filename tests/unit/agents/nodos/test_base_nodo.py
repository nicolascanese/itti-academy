from unittest.mock import MagicMock

import pytest

from itti_academy.agents.nodos.base_nodo import NodoBase


class DummyNodo(NodoBase):
    def process(self, state):
        # Simplemente retorna el estado actualizado
        state['procesado'] = True
        return state


def test_init_sets_attributes():
    logger = MagicMock()
    nodo = DummyNodo('test', prompt='p', tools=['t'], llm='llm', logger=logger)
    assert nodo.nombre == 'test'
    assert nodo.prompt == 'p'
    assert nodo.tools == ['t']
    assert nodo.llm == 'llm'
    assert nodo.logger == logger


def test_get_prompt_tools_llm():
    nodo = DummyNodo('n', prompt='p', tools=['t'], llm='llm')
    assert nodo.get_prompt() == 'p'
    assert nodo.get_tools() == ['t']
    assert nodo.get_llm() == 'llm'


def test_run_calls_process():
    nodo = DummyNodo('n')
    state = {'a': 1}
    result = nodo.run(state)
    assert result['procesado'] is True


def test_run_handles_exception():
    class FailingNodo(NodoBase):
        def process(self, state):
            raise ValueError('fail')

    nodo = FailingNodo('fail')
    state = {'mensajes_previos': []}
    result = nodo.run(state)
    assert 'mensajes_previos' in result
    assert any(
        'Tuvimos un problema' in str(m['content']) for m in result['mensajes_previos']
    )


def test_handle_error_adds_message_to_list():
    nodo = DummyNodo('n')
    state = {'mensajes_previos': []}
    result = nodo.handle_error(Exception('err'), state)
    assert len(result['mensajes_previos']) == 1
    assert 'Tuvimos un problema' in result['mensajes_previos'][0]['content']


def test_handle_error_adds_message_to_conversation():
    class FakeConversation:
        def __init__(self):
            self.messages = []

    nodo = DummyNodo('n')
    conv = FakeConversation()
    state = {'mensajes_previos': conv}
    result = nodo.handle_error(Exception('err'), state)
    assert hasattr(result['mensajes_previos'], 'messages')
    assert len(result['mensajes_previos'].messages) == 1
    assert 'Tuvimos un problema' in result['mensajes_previos'].messages[0].content


def test_log_calls_logger():
    class CustomLogger:
        def __init__(self):
            self.info_calls = []
            self.error_calls = []

        def info(self, msg):
            self.info_calls.append(msg)

        def error(self, msg):
            self.error_calls.append(msg)

    logger = CustomLogger()
    nodo = DummyNodo('n', logger=logger)
    nodo.log('msg', level='info')
    nodo.log('msg2', level='error')
    nodo.log('msg3', level='notalevel')  # fallback to info
    assert 'msg' in logger.info_calls
    assert 'msg3' in logger.info_calls
    assert 'msg2' in logger.error_calls


# Cobertura de branch: handle_error cuando mensajes_previos no es lista ni Conversation
class DummyObj:
    pass


def test_handle_error_creates_new_list():
    nodo = DummyNodo('n')
    state = {'mensajes_previos': DummyObj()}
    result = nodo.handle_error(Exception('err'), state)
    assert isinstance(result['mensajes_previos'], list)
    assert 'Tuvimos un problema' in result['mensajes_previos'][0]['content']
