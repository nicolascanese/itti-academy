"""Tests for conversation-related value objects."""

import pytest

from itti_academy.domain.value_objects.conversation import (
    Conversation,
    ConversationStatus,
    Message,
    MessageRole,
)


def test_message_creation():
    """Test that a Message object can be created."""
    message = Message(role="user", content="Hello")
    assert message.role == "user"
    assert message.content == "Hello"


def test_conversation_creation():
    """Test that a Conversation object can be created."""
    messages = [Message(role="user", content="Hello")]
    conversation = Conversation(messages=messages)
    assert len(conversation.messages) == 1
    assert conversation.messages[0].role == "user"


def test_conversation_status_enum():
    """Test the values of the ConversationStatus enum."""
    assert ConversationStatus.ACTIVE.value == "active"
    assert ConversationStatus.COMPLETED.value == "completed"
    assert ConversationStatus.ABANDONED.value == "abandoned"
    assert ConversationStatus.ERROR.value == "error"


def test_message_role_enum():
    """Test the values of the MessageRole enum."""
    assert MessageRole.USER.value == "user"
    assert MessageRole.ASSISTANT.value == "assistant"
    assert MessageRole.SYSTEM.value == "system"
