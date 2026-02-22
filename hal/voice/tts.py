"""Text-to-speech using Piper TTS (ONNX)."""

from __future__ import annotations

import asyncio
import io
import wave
from typing import Any

import numpy as np
import structlog

from hal.voice.audio import AudioOutput

log = structlog.stdlib.get_logger()


class TextToSpeech:
    """Synthesizes speech from text using Piper TTS."""

    def __init__(self, model: str = "en_US-lessac-medium") -> None:
        self._model_name = model
        self._piper: Any = None
        self._audio_output = AudioOutput()
        self._queue: asyncio.Queue[str] = asyncio.Queue()
        self._task: asyncio.Task[None] | None = None
        self._speaking = False

    def initialize(self) -> bool:
        """Load the Piper TTS model. Returns True on success."""
        try:
            from piper import PiperVoice

            self._piper = PiperVoice.load(self._model_name)
            log.info("tts.initialized", model=self._model_name)
            return True
        except ImportError:
            log.warning("tts.import_error", msg="piper-tts not installed, using stub")
            return False
        except Exception:
            log.warning("tts.init_failed", exc_info=True)
            return False

    async def speak(self, text: str) -> None:
        """Synthesize and play text. Queues if already speaking."""
        if not text.strip():
            return

        await self._queue.put(text)

        # Start worker if not running
        if not self._task or self._task.done():
            self._task = asyncio.create_task(self._worker())

    async def _worker(self) -> None:
        """Process TTS queue."""
        while not self._queue.empty():
            text = await self._queue.get()
            self._speaking = True
            log.info("tts.speaking", text=text[:80])

            try:
                audio = await self._synthesize(text)
                if audio is not None:
                    await self._audio_output.play(audio)
            except Exception:
                log.error("tts.speak.failed", exc_info=True)
            finally:
                self._speaking = False

    async def _synthesize(self, text: str) -> np.ndarray | None:
        """Synthesize text to audio data."""
        if self._piper:
            loop = asyncio.get_event_loop()
            return await loop.run_in_executor(None, self._synthesize_sync, text)

        # Stub: log the text when Piper isn't available
        log.info("tts.stub", text=text)
        return None

    def _synthesize_sync(self, text: str) -> np.ndarray:
        """Synchronous synthesis using Piper."""
        buf = io.BytesIO()
        with wave.open(buf, "wb") as wav:
            wav.setnchannels(1)
            wav.setsampwidth(2)
            wav.setframerate(22050)
            self._piper.synthesize(text, wav)

        buf.seek(0)
        with wave.open(buf, "rb") as wav:
            frames = wav.readframes(wav.getnframes())
            return np.frombuffer(frames, dtype=np.int16)

    @property
    def is_speaking(self) -> bool:
        return self._speaking

    async def stop(self) -> None:
        """Stop any ongoing speech."""
        while not self._queue.empty():
            try:
                self._queue.get_nowait()
            except asyncio.QueueEmpty:
                break
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
