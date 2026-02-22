"""HAL exception hierarchy."""

from __future__ import annotations


class HalError(Exception):
    """Base exception for HAL."""


class ConfigError(HalError):
    """Configuration loading or validation error."""


class DeviceError(HalError):
    """Device communication or control error."""


class DeviceOfflineError(DeviceError):
    """Device is unreachable."""


class PluginError(HalError):
    """Plugin lifecycle error."""


class BrainError(HalError):
    """LLM engine error."""


class OllamaError(BrainError):
    """Ollama-specific error."""


class ClaudeError(BrainError):
    """Claude API-specific error."""


class VoiceError(HalError):
    """Voice pipeline error."""


class MqttError(HalError):
    """MQTT communication error."""
