"""Configuration loading from YAML + environment variables."""

from __future__ import annotations

import os
from pathlib import Path

import yaml
from dotenv import load_dotenv
from pydantic import BaseModel, Field

from hal.constants import DEFAULT_CONFIG_PATH


class VoiceConfig(BaseModel):
    enabled: bool = True
    wake_word: str = "hey_jarvis"
    stt_model: str = "large-v3"
    stt_device: str = "cuda"
    stt_compute_type: str = "float16"
    tts_model: str = "en_US-lessac-medium"
    silence_threshold: float = 0.5
    max_record_seconds: float = 15


class OllamaConfig(BaseModel):
    host: str = "http://localhost:11434"
    model: str = "llama3.1:8b-instruct-q4_K_M"
    timeout: int = 30


class ClaudeConfig(BaseModel):
    model: str = "claude-sonnet-4-20250514"
    max_tokens: int = 4096
    timeout: int = 60


class RouterConfig(BaseModel):
    strategy: str = "keyword"


class BrainConfig(BaseModel):
    ollama: OllamaConfig = Field(default_factory=OllamaConfig)
    claude: ClaudeConfig = Field(default_factory=ClaudeConfig)
    router: RouterConfig = Field(default_factory=RouterConfig)


class MqttConfig(BaseModel):
    host: str = "localhost"
    port: int = 1883
    topic_prefix: str = "hal"


class DevicesConfig(BaseModel):
    discovery_interval: int = 300


class PluginsConfig(BaseModel):
    enabled: list[str] = Field(default_factory=lambda: ["simulated"])


class ApiConfig(BaseModel):
    host: str = "0.0.0.0"
    port: int = 8000


class DatabaseConfig(BaseModel):
    path: str = "hal.db"


class HalConfig(BaseModel):
    name: str = "HAL"
    log_level: str = "INFO"
    log_format: str = "json"
    voice: VoiceConfig = Field(default_factory=VoiceConfig)
    brain: BrainConfig = Field(default_factory=BrainConfig)
    mqtt: MqttConfig = Field(default_factory=MqttConfig)
    devices: DevicesConfig = Field(default_factory=DevicesConfig)
    plugins: PluginsConfig = Field(default_factory=PluginsConfig)
    api: ApiConfig = Field(default_factory=ApiConfig)
    database: DatabaseConfig = Field(default_factory=DatabaseConfig)


def load_config(config_path: str | Path | None = None) -> HalConfig:
    """Load configuration from YAML file with env var overrides."""
    load_dotenv()

    path = Path(config_path or os.getenv("HAL_CONFIG", DEFAULT_CONFIG_PATH))
    if path.exists():
        with open(path) as f:
            raw = yaml.safe_load(f) or {}
    else:
        raw = {}

    # Flatten: config.yaml has a top-level 'hal' key
    data = raw.get("hal", raw)

    # Env var overrides
    if api_key := os.getenv("ANTHROPIC_API_KEY"):
        data.setdefault("brain", {}).setdefault("claude", {})
        # API key is passed to Anthropic SDK via env, not config

    if ollama_host := os.getenv("OLLAMA_HOST"):
        data.setdefault("brain", {}).setdefault("ollama", {})["host"] = ollama_host

    if mqtt_host := os.getenv("MQTT_HOST"):
        data.setdefault("mqtt", {})["host"] = mqtt_host

    if mqtt_port := os.getenv("MQTT_PORT"):
        data.setdefault("mqtt", {})["port"] = int(mqtt_port)

    if log_level := os.getenv("HAL_LOG_LEVEL"):
        data["log_level"] = log_level

    if log_format := os.getenv("HAL_LOG_FORMAT"):
        data["log_format"] = log_format

    return HalConfig(**data)
