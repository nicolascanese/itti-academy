"""Tests for the UserState value object."""

import pytest

from itti_academy.domain.value_objects.agent_state import UserState


def test_user_state_creation():
    """Test that a UserState dictionary can be created."""
    state: UserState = {
        "id_user": "123",
        "id_conversacion": "456",
        "input_usuario": "Hola",
    }
    assert state["id_user"] == "123"
    assert state["id_conversacion"] == "456"
    assert state["input_usuario"] == "Hola"


def test_user_state_optional_fields():
    """Test that optional fields can be added to the UserState."""
    state: UserState = {
        "id_user": "123",
        "id_conversacion": "456",
        "input_usuario": "Hola",
        "intencion": "saludo",
        "next_node": "Siguiente",
    }
    assert state["intencion"] == "saludo"
    assert state["next_node"] == "Siguiente"
