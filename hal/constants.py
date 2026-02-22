"""Global constants."""

from __future__ import annotations

APP_NAME = "HAL"
DEFAULT_CONFIG_PATH = "config.yaml"
DEFAULT_DB_PATH = "hal.db"
MQTT_TOPIC_PREFIX = "hal"

# Voice pipeline states
LISTENING = "listening"
WAKE_DETECTED = "wake_detected"
TRANSCRIBING = "transcribing"
THINKING = "thinking"
SPEAKING = "speaking"

# Device states
DEVICE_ONLINE = "online"
DEVICE_OFFLINE = "offline"

# Eye colors (for dashboard)
EYE_COLOR_IDLE = "#ff0000"       # Red - canonical HAL
EYE_COLOR_LISTENING = "#0066ff"  # Blue
EYE_COLOR_PROCESSING = "#00cccc" # Cyan
EYE_COLOR_SPEAKING = "#00cc66"   # Green
EYE_COLOR_ERROR = "#ffaa00"      # Amber
