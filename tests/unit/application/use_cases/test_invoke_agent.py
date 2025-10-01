from unittest.mock import MagicMock, patch

import pytest

from itti_academy.application.use_cases.invoke_agent import InvokeAgentUseCase


@pytest.fixture
def invoke_agent():
    """Fixture to create an InvokeAgentUseCase instance."""
    return InvokeAgentUseCase()


def test_invoke_agent_success(invoke_agent):
    """Test successful agent invocation."""
    with patch('itti_academy.application.use_cases.invoke_agent.app') as mock_app:
        mock_app.invoke.return_value = {"response": "Agent response"}

        user_id = "test_user"
        conversation_id = "test_conv"
        message = "Hello"

        response, state = invoke_agent.invoke(user_id, conversation_id, message)

        assert response is not None
        mock_app.invoke.assert_called_once()


def test_invoke_agent_exception(invoke_agent):
    """Test agent invocation that raises an exception."""
    with patch('itti_academy.application.use_cases.invoke_agent.app') as mock_app:
        mock_app.invoke.side_effect = Exception("Test exception")

        user_id = "test_user"
        conversation_id = "test_conv"
        message = "Hello"

        with pytest.raises(Exception) as excinfo:  # noqa: PT011
            invoke_agent.invoke(user_id, conversation_id, message)

        assert "Test exception" in str(excinfo.value)
        mock_app.invoke.assert_called_once()
