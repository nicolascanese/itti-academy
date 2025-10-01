"""Tests for the prompt_manager module."""

from unittest.mock import mock_open, patch

import pytest

from itti_academy.agents.nodos.prompt_manager import load_prompt


def test_load_prompt_successfully():
    """Test that a prompt is loaded successfully from a file."""
    # Mock the Path.read_text method to return a dummy prompt content
    mock_file_content = "This is a test prompt."
    with patch(
        "pathlib.Path.read_text", return_value=mock_file_content
    ) as mock_read_text:
        # Call the function with a dummy prompt name
        prompt_content = load_prompt("dummy_prompt")

        # Assert that the prompt content is what we expect
        assert prompt_content == mock_file_content
        # Assert that read_text was called once
        mock_read_text.assert_called_once()


def test_load_prompt_file_not_found():
    """Test that FileNotFoundError is raised when the prompt file does not exist."""
    # Mock Path.read_text to raise FileNotFoundError
    with patch("pathlib.Path.read_text", side_effect=FileNotFoundError):
        # Assert that FileNotFoundError is raised when calling the function
        with pytest.raises(FileNotFoundError):
            load_prompt("non_existent_prompt")
