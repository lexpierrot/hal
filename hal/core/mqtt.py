"""MQTT client wrapper using aiomqtt for the external event bus."""

from __future__ import annotations

import asyncio
import json
from typing import Any

import structlog

from hal.config import MqttConfig
from hal.core.events import EventBus

log = structlog.stdlib.get_logger()


class MqttClient:
    """Async MQTT client that bridges external MQTT to internal EventBus."""

    def __init__(self, config: MqttConfig, event_bus: EventBus) -> None:
        self._config = config
        self._event_bus = event_bus
        self._client: Any = None
        self._task: asyncio.Task[None] | None = None
        self._queue: list[tuple[str, Any]] = []  # Queue for when disconnected
        self._connected = False

    async def start(self) -> None:
        """Start the MQTT client and subscribe to hal/# topics."""
        self._task = asyncio.create_task(self._run(), name="mqtt-client")

    async def stop(self) -> None:
        """Stop the MQTT client."""
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
            self._task = None

    async def publish(self, topic: str, payload: Any) -> None:
        """Publish a message. Queues if disconnected."""
        full_topic = f"{self._config.topic_prefix}/{topic}"
        data = json.dumps(payload) if not isinstance(payload, str) else payload

        if self._connected and self._client:
            try:
                await self._client.publish(full_topic, data)
                log.debug("mqtt.published", topic=full_topic)
                return
            except Exception:
                log.warning("mqtt.publish.failed", topic=full_topic)

        # Queue for later
        self._queue.append((full_topic, data))
        log.debug("mqtt.queued", topic=full_topic, queue_size=len(self._queue))

    async def _run(self) -> None:
        """Main MQTT loop with reconnection."""
        while True:
            try:
                import aiomqtt

                async with aiomqtt.Client(
                    hostname=self._config.host,
                    port=self._config.port,
                ) as client:
                    self._client = client
                    self._connected = True
                    log.info("mqtt.connected", host=self._config.host, port=self._config.port)

                    # Flush queued messages
                    await self._flush_queue()

                    # Subscribe to all hal/ topics
                    await client.subscribe(f"{self._config.topic_prefix}/#")

                    async for message in client.messages:
                        topic = str(message.topic)
                        try:
                            payload = json.loads(message.payload)
                        except (json.JSONDecodeError, TypeError):
                            payload = message.payload.decode() if message.payload else ""

                        log.debug("mqtt.received", topic=topic, payload=payload)
                        await self._event_bus.emit(
                            "mqtt.message",
                            topic=topic,
                            payload=payload,
                        )

            except asyncio.CancelledError:
                break
            except Exception:
                self._connected = False
                self._client = None
                log.warning("mqtt.disconnected", exc_info=True)
                await asyncio.sleep(5)  # Reconnect delay

    async def _flush_queue(self) -> None:
        """Flush queued messages after reconnection."""
        if not self._queue or not self._client:
            return

        queued = self._queue.copy()
        self._queue.clear()
        for topic, data in queued:
            try:
                await self._client.publish(topic, data)
                log.debug("mqtt.flushed", topic=topic)
            except Exception:
                self._queue.append((topic, data))
