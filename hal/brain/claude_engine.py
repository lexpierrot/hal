"""Cloud LLM engine backed by Anthropic's Claude API.

Uses the official ``anthropic`` Python SDK with an async client.
Supports the full agentic tool-use loop: the model may return
``tool_use`` content blocks which are executed and fed back until
the model produces a final text response.
"""

from __future__ import annotations

import json
import os
import time
from typing import Any

import structlog

from hal.config import ClaudeConfig
from hal.exceptions import ClaudeError

log = structlog.stdlib.get_logger()

# Guard the import — the anthropic SDK is optional at import time so the
# rest of the application can still load if it is not installed.
try:
    import anthropic

    _ANTHROPIC_AVAILABLE = True
except ImportError:
    anthropic = None  # type: ignore[assignment]
    _ANTHROPIC_AVAILABLE = False


class ClaudeEngine:
    """Async client for Anthropic Claude chat completions with tool use.

    Parameters
    ----------
    config:
        ``ClaudeConfig`` with model, max_tokens, and timeout.
    tool_handlers:
        Optional async callable ``(name, arguments) -> dict`` invoked
        when the model returns a ``tool_use`` block.  If ``None``, tool
        use blocks are skipped and only text is returned.
    """

    def __init__(
        self,
        config: ClaudeConfig | None = None,
        tool_handlers: Any | None = None,
    ) -> None:
        self._config = config or ClaudeConfig()
        self._tool_handlers = tool_handlers
        self._client: Any | None = None

    # ------------------------------------------------------------------
    # Lifecycle helpers
    # ------------------------------------------------------------------

    def _get_client(self) -> Any:
        """Lazily instantiate the async Anthropic client."""
        if not _ANTHROPIC_AVAILABLE:
            raise ClaudeError(
                "The 'anthropic' package is not installed. "
                "Install it with: pip install anthropic"
            )
        if self._client is None:
            self._client = anthropic.AsyncAnthropic(
                timeout=self._config.timeout,
            )
        return self._client

    async def close(self) -> None:
        """Close the underlying HTTP client."""
        if self._client is not None:
            await self._client.close()
            self._client = None

    # ------------------------------------------------------------------
    # Health check
    # ------------------------------------------------------------------

    async def is_available(self) -> bool:
        """Return ``True`` if the Claude API is likely reachable.

        Checks for the presence of an API key first (cheap), then
        optionally attempts a lightweight API call.
        """
        if not _ANTHROPIC_AVAILABLE:
            log.debug("claude.health_check.sdk_missing")
            return False

        api_key = os.getenv("ANTHROPIC_API_KEY", "")
        if not api_key:
            log.debug("claude.health_check.no_api_key")
            return False

        # Attempt a minimal request to verify connectivity.
        try:
            client = self._get_client()
            resp = await client.messages.create(
                model=self._config.model,
                max_tokens=10,
                messages=[{"role": "user", "content": "ping"}],
            )
            return True
        except Exception as exc:
            log.debug("claude.health_check.failed", error=str(exc))
            return False

    # ------------------------------------------------------------------
    # Chat completion
    # ------------------------------------------------------------------

    async def chat(
        self,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]] | None = None,
        system: str | None = None,
    ) -> str:
        """Send a chat request and return the assistant's text response.

        Implements the full agentic tool-use loop: if the model returns
        ``tool_use`` content blocks, they are executed via
        ``tool_handlers`` and the results fed back as ``tool_result``
        blocks.  The loop continues until the model emits a text-only
        response (``stop_reason == "end_turn"``).

        Parameters
        ----------
        messages:
            Conversation messages in Anthropic format
            (``[{"role": "user", "content": "..."}, ...]``).
        tools:
            Tool definitions in Anthropic format (list of dicts with
            ``name``, ``description``, ``input_schema``).
        system:
            Optional system prompt.  If provided it is sent as the
            ``system`` parameter to the API.

        Returns
        -------
        str
            The final assistant text.

        Raises
        ------
        ClaudeError
            On API errors, timeouts, or malformed responses.
        """
        start = time.monotonic()
        client = self._get_client()

        # Build kwargs for the API call.
        kwargs: dict[str, Any] = {
            "model": self._config.model,
            "max_tokens": self._config.max_tokens,
            "messages": list(messages),  # shallow copy — we'll mutate
        }
        if system:
            kwargs["system"] = system
        if tools:
            kwargs["tools"] = tools

        max_tool_rounds = 15
        for _round in range(max_tool_rounds):
            try:
                response = await client.messages.create(**kwargs)
            except Exception as exc:
                raise ClaudeError(f"Claude API error: {exc}") from exc

            # Collect text and tool-use blocks from the response.
            text_parts: list[str] = []
            tool_use_blocks: list[Any] = []

            for block in response.content:
                if block.type == "text":
                    text_parts.append(block.text)
                elif block.type == "tool_use":
                    tool_use_blocks.append(block)

            # If no tool use or no handler, return accumulated text.
            if not tool_use_blocks or self._tool_handlers is None:
                elapsed = time.monotonic() - start
                log.info(
                    "claude.chat.complete",
                    model=self._config.model,
                    elapsed_s=round(elapsed, 2),
                    tool_rounds=_round,
                    stop_reason=response.stop_reason,
                )
                return "\n".join(text_parts).strip()

            # The model wants to call tools — execute them.
            # First, append the assistant message exactly as received.
            # Anthropic expects the content blocks verbatim.
            assistant_content: list[dict[str, Any]] = []
            for block in response.content:
                if block.type == "text":
                    assistant_content.append({"type": "text", "text": block.text})
                elif block.type == "tool_use":
                    assistant_content.append(
                        {
                            "type": "tool_use",
                            "id": block.id,
                            "name": block.name,
                            "input": block.input,
                        }
                    )

            kwargs["messages"].append({"role": "assistant", "content": assistant_content})

            # Build tool results.
            tool_results: list[dict[str, Any]] = []
            for block in tool_use_blocks:
                tool_name = block.name
                tool_input = block.input
                tool_use_id = block.id

                log.info(
                    "claude.tool_call",
                    tool=tool_name,
                    tool_use_id=tool_use_id,
                    round=_round,
                )

                try:
                    result = await self._tool_handlers(tool_name, tool_input)
                except Exception as exc:
                    log.error(
                        "claude.tool_call.handler_error",
                        tool=tool_name,
                        error=str(exc),
                    )
                    result = {"error": str(exc)}

                tool_results.append(
                    {
                        "type": "tool_result",
                        "tool_use_id": tool_use_id,
                        "content": json.dumps(result, default=str),
                    }
                )

            kwargs["messages"].append({"role": "user", "content": tool_results})

        # Exhausted tool rounds.
        elapsed = time.monotonic() - start
        log.warning(
            "claude.chat.max_tool_rounds",
            model=self._config.model,
            elapsed_s=round(elapsed, 2),
        )
        return "\n".join(text_parts).strip() if text_parts else ""
