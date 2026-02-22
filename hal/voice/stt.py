"""Speech-to-text using faster-whisper with CUDA acceleration."""

from __future__ import annotations

import asyncio
import time
from typing import Any

import numpy as np
import structlog

from hal.voice.audio import SAMPLE_RATE, detect_silence

log = structlog.stdlib.get_logger()


class SpeechToText:
    """Transcribes audio using faster-whisper."""

    def __init__(
        self,
        model_size: str = "large-v3",
        device: str = "cuda",
        compute_type: str = "float16",
    ) -> None:
        self._model_size = model_size
        self._device = device
        self._compute_type = compute_type
        self._model: Any = None

    def initialize(self) -> bool:
        """Load the Whisper model. Returns True on success."""
        try:
            from faster_whisper import WhisperModel

            log.info(
                "stt.loading",
                model=self._model_size,
                device=self._device,
                compute_type=self._compute_type,
            )
            self._model = WhisperModel(
                self._model_size,
                device=self._device,
                compute_type=self._compute_type,
            )
            log.info("stt.initialized")
            return True
        except ImportError:
            log.error("stt.import_error", msg="faster-whisper not installed")
            return False
        except Exception:
            log.error("stt.init_failed", exc_info=True)
            return False

    async def transcribe(self, audio: np.ndarray) -> str | None:
        """Transcribe audio data. Returns text or None on failure."""
        if not self._model:
            return None

        loop = asyncio.get_event_loop()
        try:
            result = await loop.run_in_executor(None, self._transcribe_sync, audio)
            return result
        except Exception:
            log.error("stt.transcribe.failed", exc_info=True)
            return None

    def _transcribe_sync(self, audio: np.ndarray) -> str | None:
        """Synchronous transcription."""
        start = time.monotonic()

        # Convert int16 to float32 normalized
        audio_float = audio.astype(np.float32) / 32768.0

        segments, info = self._model.transcribe(
            audio_float,
            beam_size=5,
            language="en",
            vad_filter=True,
        )

        text_parts: list[str] = []
        for segment in segments:
            text_parts.append(segment.text.strip())

        text = " ".join(text_parts).strip()
        elapsed = time.monotonic() - start

        if text:
            log.info("stt.result", text=text, duration_ms=round(elapsed * 1000))
        else:
            log.debug("stt.empty", duration_ms=round(elapsed * 1000))

        return text if text else None

    async def record_and_transcribe(
        self,
        audio_source: Any,
        max_seconds: float = 15.0,
        silence_threshold: float = 0.5,
    ) -> str | None:
        """Record from audio source until silence, then transcribe."""
        recorded_chunks: list[np.ndarray] = []
        silence_duration = 0.0
        total_duration = 0.0
        chunk_duration = 0.1  # 100ms chunks

        # Wait a beat for speech to start
        await asyncio.sleep(0.2)

        while total_duration < max_seconds:
            audio = audio_source.get_recent_audio(seconds=chunk_duration)
            if len(audio) == 0:
                await asyncio.sleep(chunk_duration)
                total_duration += chunk_duration
                continue

            recorded_chunks.append(audio)

            if detect_silence(audio):
                silence_duration += chunk_duration
                if silence_duration >= silence_threshold and total_duration > 1.0:
                    log.debug("stt.silence_detected", after_seconds=total_duration)
                    break
            else:
                silence_duration = 0.0

            total_duration += chunk_duration
            await asyncio.sleep(chunk_duration)

        if not recorded_chunks:
            return None

        full_audio = np.concatenate(recorded_chunks)
        log.debug("stt.recording.done", duration_s=round(total_duration, 1), samples=len(full_audio))
        return await self.transcribe(full_audio)
