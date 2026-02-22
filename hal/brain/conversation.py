"""Conversation history management.

Maintains a sliding-window buffer of messages per session so the LLM
always receives recent context without unbounded memory growth.
"""

from __future__ import annotations

import uuid
from typing import Any

import structlog

log = structlog.stdlib.get_logger()


class ConversationManager:
    """Manages a rolling conversation history for one session at a time.

    Parameters
    ----------
    max_messages:
        Maximum number of messages to retain in the sliding window.
        Older messages beyond this limit are silently dropped.
        Defaults to 20.
    """

    def __init__(self, max_messages: int = 20) -> None:
        self._max_messages = max_messages
        self._session_id: str = self._generate_session_id()
        self._messages: list[dict[str, Any]] = []
        log.debug(
            "conversation.init",
            session_id=self._session_id,
            max_messages=self._max_messages,
        )

    # ------------------------------------------------------------------
    # Properties
    # ------------------------------------------------------------------

    @property
    def session_id(self) -> str:
        """Current session identifier."""
        return self._session_id

    @property
    def message_count(self) -> int:
        """Number of messages currently held."""
        return len(self._messages)

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def add_message(self, role: str, content: str) -> None:
        """Append a message and trim to the sliding window.

        Parameters
        ----------
        role:
            Message role — typically ``"user"``, ``"assistant"``, or
            ``"system"``.
        content:
            The text content of the message.
        """
        self._messages.append({"role": role, "content": content})
        self._trim()
        log.debug(
            "conversation.message_added",
            session_id=self._session_id,
            role=role,
            total=len(self._messages),
        )

    def get_messages(self) -> list[dict[str, Any]]:
        """Return a *copy* of the current message list.

        Returns
        -------
        list[dict[str, Any]]
            List of ``{"role": ..., "content": ...}`` dicts, oldest first.
        """
        return list(self._messages)

    def clear(self) -> None:
        """Clear all messages in the current session without starting a
        new session."""
        self._messages.clear()
        log.debug("conversation.cleared", session_id=self._session_id)

    def new_session(self) -> str:
        """Start a fresh session: clear history and generate a new
        session ID.

        Returns
        -------
        str
            The new session ID.
        """
        self._messages.clear()
        self._session_id = self._generate_session_id()
        log.info("conversation.new_session", session_id=self._session_id)
        return self._session_id

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _trim(self) -> None:
        """Enforce the sliding window by dropping the oldest messages."""
        overflow = len(self._messages) - self._max_messages
        if overflow > 0:
            self._messages = self._messages[overflow:]
            log.debug(
                "conversation.trimmed",
                session_id=self._session_id,
                dropped=overflow,
                remaining=len(self._messages),
            )

    @staticmethod
    def _generate_session_id() -> str:
        """Create a unique session identifier."""
        return uuid.uuid4().hex[:12]
