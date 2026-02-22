"""Wake word detection using openWakeWord."""

from __future__ import annotations

import asyncio
from typing import Callable, Coroutine, Any

import numpy as np
import structlog

log = structlog.stdlib.get_logger()

WakeCallback = Callable[[], Coroutine[Any, Any, None]]


class WakeWordDetector:
    """Detects wake words in audio stream using openWakeWord."""

    def __init__(
        self,
        wake_word: str = "hey_jarvis",
        threshold: float = 0.5,
    ) -> None:
        self._wake_word = wake_word
        self._threshold = threshold
        self._model = None
        self._callbacks: list[WakeCallback] = []
        self._loop: asyncio.AbstractEventLoop | None = None
        self._enabled = True

    def on_wake(self, callback: WakeCallback) -> None:
        """Register a callback for wake word detection."""
        self._callbacks.append(callback)

    def initialize(self) -> bool:
        """Load the wake word model. Returns True on success."""
        try:
            import openwakeword
            from openwakeword.model import Model

            self._model = Model(
                wakeword_models=[self._wake_word],
                inference_framework="onnx",
            )
            log.info("wake.initialized", wake_word=self._wake_word)
            return True
        except ImportError:
            log.error("wake.import_error", msg="openwakeword not installed")
            return False
        except Exception:
            log.error("wake.init_failed", exc_info=True)
            return False

    def process_audio(self, audio: np.ndarray) -> None:
        """Process an audio chunk for wake word detection. Called from audio callback."""
        if not self._model or not self._enabled:
            return

        # openWakeWord expects 16-bit int16 audio at 16kHz
        prediction = self._model.predict(audio)

        for key, score in prediction.items():
            if score >= self._threshold:
                log.info("wake.detected", wake_word=key, score=score)
                self._model.reset()
                # Fire callbacks via event loop
                if self._loop and self._callbacks:
                    for cb in self._callbacks:
                        self._loop.call_soon_threadsafe(
                            asyncio.ensure_future, cb()
                        )

    def set_loop(self, loop: asyncio.AbstractEventLoop) -> None:
        """Set the asyncio event loop for callback dispatch."""
        self._loop = loop

    def enable(self) -> None:
        self._enabled = True

    def disable(self) -> None:
        self._enabled = False

    @property
    def is_enabled(self) -> bool:
        return self._enabled
