"""Local LLM engine backed by Ollama.

Connects to an Ollama instance (typically running in a Docker container)
via its REST API using ``httpx``.  Supports streaming-disabled chat
completions with optional tool (function) calling.
"""

from __future__ import annotations

import json
import time
from typing import Any

import httpx
import structlog

from hal.config import OllamaConfig
from hal.exceptions import OllamaError

log = structlog.stdlib.get_logger()

# Default model to use when config is not supplied.
_DEFAULT_MODEL = "llama3.1:8b-instruct-q4_K_M"


class OllamaEngine:
    """Async client for Ollama chat completions with tool-use support.

    Parameters
    ----------
    config:
        ``OllamaConfig`` with host, model, and timeout settings.
    tool_handlers:
        Optional async callable ``(name, arguments) -> dict`` used to
        execute tool calls returned by the model.  If ``None``, tool
        calls in the response are ignored and the raw assistant text
        (if any) is returned.
    """

    def __init__(
        self,
        config: OllamaConfig | None = None,
        tool_handlers: Any | None = None,
    ) -> None:
        self._config = config or OllamaConfig()
        self._base_url = self._config.host.rstrip("/")
        self._model = self._config.model or _DEFAULT_MODEL
        self._timeout = self._config.timeout
        self._tool_handlers = tool_handlers
        self._client: httpx.AsyncClient | None = None

    # ------------------------------------------------------------------
    # Lifecycle helpers
    # ------------------------------------------------------------------

    def _get_client(self) -> httpx.AsyncClient:
        if self._client is None or self._client.is_closed:
            self._client = httpx.AsyncClient(
                base_url=self._base_url,
                timeout=httpx.Timeout(self._timeout, connect=10.0),
            )
        return self._client

    async def close(self) -> None:
        """Close the underlying HTTP client."""
        if self._client and not self._client.is_closed:
            await self._client.aclose()
            self._client = None

    # ------------------------------------------------------------------
    # Health check
    # ------------------------------------------------------------------

    async def is_available(self) -> bool:
        """Return ``True`` if the Ollama server is reachable."""
        try:
            client = self._get_client()
            resp = await client.get("/api/tags", timeout=5.0)
            return resp.status_code == 200
        except Exception:
            log.debug("ollama.health_check.failed", host=self._base_url)
            return False

    # ------------------------------------------------------------------
    # Chat completion
    # ------------------------------------------------------------------

    async def chat(
        self,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]] | None = None,
    ) -> str:
        """Send a chat completion request and return the assistant's text.

        If the model responds with one or more tool calls *and* a
        ``tool_handlers`` callable was provided at construction time,
        tool calls are executed and results fed back into the
        conversation automatically.  This loop continues until the model
        produces a plain text response.

        Parameters
        ----------
        messages:
            Conversation history in OpenAI-style format
            (``[{"role": ..., "content": ...}, ...]``).
        tools:
            Tool definitions in Ollama / OpenAI function-calling format.

        Returns
        -------
        str
            The assistant's final text response.

        Raises
        ------
        OllamaError
            On HTTP errors, timeouts, or malformed responses.
        """
        start = time.monotonic()
        client = self._get_client()

        # Build the request payload.
        payload: dict[str, Any] = {
            "model": self._model,
            "messages": messages,
            "stream": False,
        }
        if tools:
            payload["tools"] = tools

        # Tool-use loop — iterate until we get a text-only reply.
        max_tool_rounds = 10
        for _round in range(max_tool_rounds):
            try:
                resp = await client.post("/api/chat", json=payload)
                resp.raise_for_status()
            except httpx.TimeoutException as exc:
                raise OllamaError(f"Ollama request timed out: {exc}") from exc
            except httpx.HTTPStatusError as exc:
                raise OllamaError(
                    f"Ollama HTTP {exc.response.status_code}: {exc.response.text}"
                ) from exc
            except httpx.HTTPError as exc:
                raise OllamaError(f"Ollama connection error: {exc}") from exc

            data = resp.json()
            message = data.get("message", {})
            tool_calls = message.get("tool_calls")

            # If no tool calls, we're done.
            if not tool_calls or self._tool_handlers is None:
                content = message.get("content", "")
                elapsed = time.monotonic() - start
                log.info(
                    "ollama.chat.complete",
                    model=self._model,
                    elapsed_s=round(elapsed, 2),
                    tool_rounds=_round,
                )
                return content.strip()

            # Execute each tool call and append results.
            # First, append the assistant message with its tool_calls.
            payload["messages"].append(message)

            for tc in tool_calls:
                func = tc.get("function", {})
                tool_name = func.get("name", "")
                tool_args = func.get("arguments", {})
                if isinstance(tool_args, str):
                    try:
                        tool_args = json.loads(tool_args)
                    except json.JSONDecodeError:
                        tool_args = {}

                log.info(
                    "ollama.tool_call",
                    tool=tool_name,
                    arguments=tool_args,
                    round=_round,
                )

                try:
                    result = await self._tool_handlers(tool_name, tool_args)
                except Exception as exc:
                    log.error(
                        "ollama.tool_call.handler_error",
                        tool=tool_name,
                        error=str(exc),
                    )
                    result = {"error": str(exc)}

                # Append tool result as a tool-role message.
                payload["messages"].append(
                    {
                        "role": "tool",
                        "content": json.dumps(result, default=str),
                    }
                )

        # Exhausted tool rounds — return whatever we have.
        elapsed = time.monotonic() - start
        log.warning(
            "ollama.chat.max_tool_rounds",
            model=self._model,
            elapsed_s=round(elapsed, 2),
        )
        return message.get("content", "").strip() if message else ""
