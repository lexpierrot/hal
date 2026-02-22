"""Intent router — classifies user utterances and dispatches to the
appropriate LLM engine (local Ollama or cloud Claude).

Classification strategy (``keyword``):
    * Simple / direct home-control intents (turn on, turn off, set
      brightness, temperature, TV input, volume, list devices) are
      routed to Ollama for low-latency local processing.
    * Complex intents (multi-step instructions, scheduling, reasoning,
      ambiguous queries, general knowledge) are routed to Claude.

Degradation policy:
    * Ollama unreachable  -> all traffic goes to Claude.
    * Claude unreachable  -> all traffic goes to Ollama.
    * Both unreachable    -> return a static error message.
"""

from __future__ import annotations

import re
from typing import Any

import structlog

from hal.brain.claude_engine import ClaudeEngine
from hal.brain.conversation import ConversationManager
from hal.brain.ollama_engine import OllamaEngine
from hal.brain.personality import build_system_prompt
from hal.brain.tool_handlers import handle_tool_call
from hal.brain.tools import get_tools_for_claude, get_tools_for_ollama
from hal.config import BrainConfig
from hal.core.context import AppContext
from hal.exceptions import BrainError

log = structlog.stdlib.get_logger()

# ---------------------------------------------------------------------------
# Keyword / heuristic patterns for the "keyword" classification strategy
# ---------------------------------------------------------------------------

# Patterns that indicate a *simple* device-control intent best served by
# the fast local model.
_SIMPLE_PATTERNS: list[re.Pattern[str]] = [
    # on / off
    re.compile(r"\b(turn|switch|shut)\s+(on|off)\b", re.IGNORECASE),
    re.compile(r"\b(lights?\s+(on|off))\b", re.IGNORECASE),
    re.compile(r"\b(on|off)\s+the\s+\w+", re.IGNORECASE),

    # brightness / dim
    re.compile(r"\b(set|change|adjust)\s+(the\s+)?brightness\b", re.IGNORECASE),
    re.compile(r"\b(dim|brighten)\b", re.IGNORECASE),
    re.compile(r"\bbrightness\s*(to|at)\s*\d+", re.IGNORECASE),

    # color / color temperature
    re.compile(r"\b(set|change)\s+(the\s+)?(color|colour)\b", re.IGNORECASE),

    # temperature / thermostat (simple set)
    re.compile(r"\b(set|change|adjust)\s+(the\s+)?temp(erature)?\b", re.IGNORECASE),
    re.compile(r"\btemp(erature)?\s*(to|at)\s*\d+", re.IGNORECASE),
    re.compile(r"\bthermostat\s*(to|at)\s*\d+", re.IGNORECASE),

    # volume
    re.compile(r"\b(set|change|adjust|turn)\s+(the\s+)?volume\b", re.IGNORECASE),
    re.compile(r"\bvolume\s*(to|at|up|down)\b", re.IGNORECASE),
    re.compile(r"\b(mute|unmute)\b", re.IGNORECASE),

    # TV input
    re.compile(r"\b(set|change|switch)\s+(the\s+)?(input|source|hdmi)\b", re.IGNORECASE),
    re.compile(r"\bhdmi\s*\d", re.IGNORECASE),

    # device listing / state queries (single-step)
    re.compile(r"\b(list|show|what)\s+(all\s+)?(devices?|lights?|sensors?)\b", re.IGNORECASE),
    re.compile(r"\b(is|are)\s+(the\s+)?[\w\s]+\b(on|off|open|closed|locked)\b", re.IGNORECASE),
    re.compile(r"\bwhat('?s| is)\s+the\s+(temperature|temp|brightness|volume)\b", re.IGNORECASE),

    # lock / unlock
    re.compile(r"\b(lock|unlock)\b", re.IGNORECASE),
]

# Patterns that indicate a *complex* intent better suited for Claude.
_COMPLEX_PATTERNS: list[re.Pattern[str]] = [
    # Scheduling / time-based automation
    re.compile(r"\b(every\s+(day|morning|evening|night|hour|minute))\b", re.IGNORECASE),
    re.compile(r"\b(schedule|automat(e|ion)|routine|at\s+\d{1,2}(:\d{2})?\s*(am|pm)?)\b", re.IGNORECASE),
    re.compile(r"\b(in\s+\d+\s+(minutes?|hours?|seconds?))\b", re.IGNORECASE),
    re.compile(r"\bremind(er)?\s+me\b", re.IGNORECASE),

    # Multi-step / compound instructions
    re.compile(r"\b(and\s+then|after\s+that|also|first\s+.+then)\b", re.IGNORECASE),
    re.compile(r"\b(if\s+.+then)\b", re.IGNORECASE),
    re.compile(r"\b(when(ever)?\s+.+(turn|set|change|switch))\b", re.IGNORECASE),

    # Reasoning / explanation
    re.compile(r"\b(why|how\s+does|explain|what\s+should|recommend|suggest)\b", re.IGNORECASE),
    re.compile(r"\b(compare|difference|better|best|optimal)\b", re.IGNORECASE),

    # General knowledge / chitchat
    # "who is/was ..." is almost always general knowledge.
    re.compile(r"\bwho\s+(is|was|are)\b", re.IGNORECASE),
    # "tell me about ..." is a knowledge query.
    re.compile(r"\btell\s+me\s+about\b", re.IGNORECASE),
    re.compile(r"\b(meaning\s+of|definition|history|recipe|weather)\b", re.IGNORECASE),

    # Ambiguity — very short or vague
    re.compile(r"^(help|what can you do|hey|hi|hello|good (morning|afternoon|evening|night))\s*[?!.]?$", re.IGNORECASE),
]


class IntentRouter:
    """Classifies intent from transcribed text and dispatches to the
    appropriate LLM engine.

    Parameters
    ----------
    config:
        ``BrainConfig`` containing Ollama, Claude, and router settings.
    ctx:
        Application context for tool execution.
    """

    def __init__(self, config: BrainConfig, ctx: AppContext) -> None:
        self._config = config
        self._ctx = ctx

        # Build a tool handler closure bound to context.
        async def _tool_dispatch(name: str, arguments: dict[str, Any]) -> dict[str, Any]:
            return await handle_tool_call(name, arguments, ctx)

        self._ollama = OllamaEngine(
            config=config.ollama,
            tool_handlers=_tool_dispatch,
        )
        self._claude = ClaudeEngine(
            config=config.claude,
            tool_handlers=_tool_dispatch,
        )
        self._conversation = ConversationManager(max_messages=20)

    # ------------------------------------------------------------------
    # Properties
    # ------------------------------------------------------------------

    @property
    def conversation(self) -> ConversationManager:
        return self._conversation

    @property
    def ollama(self) -> OllamaEngine:
        return self._ollama

    @property
    def claude(self) -> ClaudeEngine:
        return self._claude

    # ------------------------------------------------------------------
    # Classification
    # ------------------------------------------------------------------

    def route(self, text: str) -> str:
        """Classify *text* and return the target engine name.

        Returns
        -------
        str
            ``"ollama"`` for simple device-control intents,
            ``"claude"`` for complex / reasoning intents.
        """
        text_stripped = text.strip()

        # Check both pattern sets.
        simple_match = False
        for pattern in _SIMPLE_PATTERNS:
            if pattern.search(text_stripped):
                simple_match = True
                break

        complex_match = False
        for pattern in _COMPLEX_PATTERNS:
            if pattern.search(text_stripped):
                complex_match = True
                break

        # If both match, complex wins (e.g. "turn on the lights and
        # then set a reminder" has both device-control and multi-step
        # signals — the compound intent needs Claude).
        if complex_match and simple_match:
            log.debug("router.classified", target="claude", reason="both_matched_complex_wins")
            return "claude"
        if complex_match:
            log.debug("router.classified", target="claude", reason="complex_pattern")
            return "claude"
        if simple_match:
            log.debug("router.classified", target="ollama", reason="simple_pattern")
            return "ollama"

        # Default: anything unrecognised goes to Claude (better at
        # handling the unexpected).
        log.debug("router.classified", target="claude", reason="no_pattern_match")
        return "claude"

    # ------------------------------------------------------------------
    # Process
    # ------------------------------------------------------------------

    async def process(
        self,
        text: str,
        conversation_history: list[dict[str, Any]] | None = None,
    ) -> str:
        """Route *text* to the appropriate engine and return the response.

        Handles degradation transparently:
        * If the preferred engine is down, falls back to the other.
        * If both are down, returns a static error message.

        Parameters
        ----------
        text:
            User's transcribed utterance.
        conversation_history:
            Optional pre-existing conversation messages.  If ``None``,
            the router's internal ``ConversationManager`` is used.

        Returns
        -------
        str
            The assistant's text response.
        """
        target = self.route(text)

        # Resolve conversation history.
        if conversation_history is not None:
            messages = list(conversation_history)
        else:
            messages = self._conversation.get_messages()

        # Append the new user message.
        messages.append({"role": "user", "content": text})

        # Build system prompt with device context.
        device_states: list[dict[str, Any]] = []
        if self._ctx.device_registry is not None:
            device_states = [
                s.model_dump(mode="json")
                for s in self._ctx.device_registry.list_states()
            ]
        system_prompt = build_system_prompt(device_states=device_states)

        # Determine engine availability.
        ollama_ok = await self._ollama.is_available()
        claude_ok = await self._claude.is_available()

        log.info(
            "router.processing",
            target=target,
            ollama_available=ollama_ok,
            claude_available=claude_ok,
            text_length=len(text),
        )

        # Build the ordered list of engines to try.
        if target == "ollama":
            engines = self._try_order(ollama_ok, claude_ok, prefer_ollama=True)
        else:
            engines = self._try_order(ollama_ok, claude_ok, prefer_ollama=False)

        if not engines:
            log.error("router.all_engines_down")
            return "I'm having trouble thinking right now."

        last_error: Exception | None = None
        for engine_name in engines:
            try:
                response = await self._call_engine(
                    engine_name, messages, system_prompt
                )
                # Persist to conversation manager.
                self._conversation.add_message("user", text)
                self._conversation.add_message("assistant", response)
                return response
            except Exception as exc:
                log.warning(
                    "router.engine_failed",
                    engine=engine_name,
                    error=str(exc),
                )
                last_error = exc

        # Both engines tried and failed.
        log.error("router.all_engines_failed", error=str(last_error))
        return "I'm having trouble thinking right now."

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _try_order(
        ollama_ok: bool, claude_ok: bool, prefer_ollama: bool
    ) -> list[str]:
        """Return an ordered list of engine names to attempt."""
        if prefer_ollama:
            primary, secondary = "ollama", "claude"
            p_ok, s_ok = ollama_ok, claude_ok
        else:
            primary, secondary = "claude", "ollama"
            p_ok, s_ok = claude_ok, ollama_ok

        order: list[str] = []
        if p_ok:
            order.append(primary)
        if s_ok:
            order.append(secondary)
        return order

    async def _call_engine(
        self,
        engine_name: str,
        messages: list[dict[str, Any]],
        system_prompt: str,
    ) -> str:
        """Dispatch a chat call to the named engine."""
        if engine_name == "ollama":
            # Ollama expects the system prompt as the first message.
            ollama_messages = [
                {"role": "system", "content": system_prompt},
                *messages,
            ]
            tools = get_tools_for_ollama()
            return await self._ollama.chat(ollama_messages, tools=tools)
        else:
            # Claude accepts a `system` kwarg.
            tools = get_tools_for_claude()
            return await self._claude.chat(
                messages, tools=tools, system=system_prompt
            )

    # ------------------------------------------------------------------
    # Cleanup
    # ------------------------------------------------------------------

    async def shutdown(self) -> None:
        """Release resources held by both engines."""
        await self._ollama.close()
        await self._claude.close()
        log.info("router.shutdown")
