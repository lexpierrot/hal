"""Tests for the voice pipeline state machine."""

from __future__ import annotations

import pytest

from hal.constants import LISTENING, WAKE_DETECTED, TRANSCRIBING, THINKING, SPEAKING


class TestVoicePipelineStates:
    """Test that pipeline state constants are defined correctly."""

    def test_states_are_strings(self) -> None:
        for state in [LISTENING, WAKE_DETECTED, TRANSCRIBING, THINKING, SPEAKING]:
            assert isinstance(state, str)

    def test_states_are_unique(self) -> None:
        states = [LISTENING, WAKE_DETECTED, TRANSCRIBING, THINKING, SPEAKING]
        assert len(states) == len(set(states))
