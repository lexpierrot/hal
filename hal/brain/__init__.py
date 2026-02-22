"""HAL brain — LLM routing, engines, tools, and conversation management."""

from hal.brain.claude_engine import ClaudeEngine
from hal.brain.conversation import ConversationManager
from hal.brain.ollama_engine import OllamaEngine
from hal.brain.personality import HAL_SYSTEM_PROMPT, build_system_prompt
from hal.brain.router import IntentRouter
from hal.brain.tool_handlers import handle_tool_call
from hal.brain.tools import get_tools_for_claude, get_tools_for_ollama

__all__ = [
    "ClaudeEngine",
    "ConversationManager",
    "HAL_SYSTEM_PROMPT",
    "IntentRouter",
    "OllamaEngine",
    "build_system_prompt",
    "get_tools_for_claude",
    "get_tools_for_ollama",
    "handle_tool_call",
]
