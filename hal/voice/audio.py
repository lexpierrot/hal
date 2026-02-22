"""Audio I/O — microphone capture and speaker output using sounddevice."""

from __future__ import annotations

import asyncio
import collections
import threading
from typing import Callable

import numpy as np
import structlog

log = structlog.stdlib.get_logger()

SAMPLE_RATE = 16000
CHANNELS = 1
DTYPE = "int16"
BLOCK_SIZE = 1600  # 100ms at 16kHz


class AudioInput:
    """Continuous microphone capture with circular buffer."""

    def __init__(
        self,
        sample_rate: int = SAMPLE_RATE,
        channels: int = CHANNELS,
        buffer_seconds: int = 30,
    ) -> None:
        self._sample_rate = sample_rate
        self._channels = channels
        self._buffer_size = sample_rate * buffer_seconds
        self._buffer: collections.deque[np.ndarray] = collections.deque(
            maxlen=self._buffer_size // BLOCK_SIZE
        )
        self._stream = None
        self._callbacks: list[Callable[[np.ndarray], None]] = []
        self._running = False

    def on_audio(self, callback: Callable[[np.ndarray], None]) -> None:
        """Register a callback for each audio block."""
        self._callbacks.append(callback)

    def start(self) -> None:
        """Start capturing audio from the default microphone."""
        try:
            import sounddevice as sd
        except ImportError:
            log.error("audio.import_error", msg="sounddevice not installed")
            return

        def _callback(indata: np.ndarray, frames: int, time_info: object, status: object) -> None:
            if status:
                log.warning("audio.status", status=str(status))
            chunk = indata[:, 0].copy() if indata.ndim > 1 else indata.copy()
            self._buffer.append(chunk)
            for cb in self._callbacks:
                try:
                    cb(chunk)
                except Exception:
                    pass

        self._stream = sd.InputStream(
            samplerate=self._sample_rate,
            channels=self._channels,
            dtype=DTYPE,
            blocksize=BLOCK_SIZE,
            callback=_callback,
        )
        self._stream.start()
        self._running = True
        log.info("audio.input.started", sample_rate=self._sample_rate)

    def stop(self) -> None:
        if self._stream:
            self._stream.stop()
            self._stream.close()
            self._stream = None
            self._running = False
            log.info("audio.input.stopped")

    def get_recent_audio(self, seconds: float = 5.0) -> np.ndarray:
        """Get the most recent N seconds of audio from the buffer."""
        blocks_needed = int(seconds * self._sample_rate / BLOCK_SIZE)
        recent = list(self._buffer)[-blocks_needed:]
        if not recent:
            return np.array([], dtype=DTYPE)
        return np.concatenate(recent)

    @property
    def is_running(self) -> bool:
        return self._running


class AudioOutput:
    """Speaker output for TTS playback."""

    def __init__(self, sample_rate: int = SAMPLE_RATE) -> None:
        self._sample_rate = sample_rate
        self._lock = threading.Lock()

    async def play(self, audio_data: np.ndarray, sample_rate: int | None = None) -> None:
        """Play audio data asynchronously."""
        rate = sample_rate or self._sample_rate
        loop = asyncio.get_event_loop()
        await loop.run_in_executor(None, self._play_sync, audio_data, rate)

    def _play_sync(self, audio_data: np.ndarray, sample_rate: int) -> None:
        try:
            import sounddevice as sd
        except ImportError:
            log.error("audio.import_error", msg="sounddevice not installed")
            return

        with self._lock:
            try:
                sd.play(audio_data, samplerate=sample_rate)
                sd.wait()
            except Exception:
                log.error("audio.play.failed", exc_info=True)


def compute_energy(audio: np.ndarray) -> float:
    """Compute RMS energy of an audio chunk."""
    if len(audio) == 0:
        return 0.0
    return float(np.sqrt(np.mean(audio.astype(np.float32) ** 2)))


def detect_silence(audio: np.ndarray, threshold: float = 500.0) -> bool:
    """Return True if audio energy is below threshold."""
    return compute_energy(audio) < threshold
