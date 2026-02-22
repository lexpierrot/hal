# HAL — AI Home Automation System

## Project Overview
HAL is an AI-first home automation system with voice as the primary interface. An intent router splits work between a local LLM (Ollama) for fast device commands and Claude API for complex reasoning.

## Architecture
- **hal-core** runs natively (Python venv) for direct audio hardware access
- **Mosquitto** + **Ollama** run in Docker Compose
- **MQTT** is the external event bus; internal events use asyncio EventBus
- **FastAPI** serves REST + WebSocket APIs
- **React Three Fiber** dashboard (hal-eye/) for the HAL eye visualization

## Tech Stack
- Python 3.11+, FastAPI, Pydantic v2, structlog
- Voice: sounddevice, openWakeWord, faster-whisper (CUDA), Piper TTS
- LLM: Ollama (llama3.1:8b-instruct-q4_K_M) + Anthropic SDK (Claude)
- Devices: aiohue, govee UDP, aiowebostv, Home Assistant REST
- Frontend: React, TypeScript, Three.js (React Three Fiber), Vite

## Commands
```bash
# Start Docker services
docker-compose up -d

# Pull the Ollama model
docker exec -it hal-ollama-1 ollama pull llama3.1:8b-instruct-q4_K_M

# Install Python dependencies
pip install -e ".[voice,devices,dev]"

# Run HAL server
python -m hal

# Run CLI chat
hal chat

# Run device dashboard
hal dashboard

# Run tests
pytest

# Lint
ruff check hal/ tests/

# Build hal-eye dashboard
cd hal-eye && npm install && npm run build
```

## Project Structure
```
hal/              — Python package (core, voice, brain, devices, API)
hal-eye/          — React dashboard (separate npm package)
mosquitto/        — Mosquitto config (Docker volume mount)
tests/            — pytest test suite
```

## Conventions
- All async, all the way down (asyncio)
- structlog JSON logging everywhere — `log = structlog.stdlib.get_logger()`
- Pydantic v2 models for all data structures
- Plugin architecture for device integrations
- Graceful degradation: every external dependency has a defined failure mode
- Config via `config.yaml` + env vars (env takes precedence)
- Device commands go through DeviceRegistry.execute()
- Events flow through EventBus (internal) and MQTT (external)

## Environment Variables
- `ANTHROPIC_API_KEY` — Claude API key
- `OLLAMA_HOST` — Ollama URL (default: http://localhost:11434)
- `MQTT_HOST` / `MQTT_PORT` — Mosquitto connection
- `HUE_BRIDGE_IP` / `HUE_USERNAME` — Philips Hue
- `GOVEE_DEVICES` — Govee device list (ip:name:room,...)
- `LG_TV_IP` — LG webOS TV IP
- `HA_URL` / `HA_TOKEN` — Home Assistant bridge
