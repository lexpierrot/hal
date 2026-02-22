"""Voice pipeline orchestrator — wake → STT → brain → TTS loop."""

from __future__ import annotations

import asyncio
from typing import TYPE_CHECKING

import structlog

from hal.constants import LISTENING, WAKE_DETECTED, TRANSCRIBING, THINKING, SPEAKING
from hal.voice.audio import AudioInput
from hal.voice.wake import WakeWordDetector
from hal.voice.stt import SpeechToText
from hal.voice.tts import TextToSpeech

if TYPE_CHECKING:
    from hal.core.context import AppContext

log = structlog.stdlib.get_logger()


class VoicePipeline:
    """Orchestrates the full voice loop: wake → STT → brain → TTS."""

    def __init__(self, ctx: AppContext) -> None:
        self._ctx = ctx
        self._config = ctx.config.voice
        self._event_bus = ctx.event_bus
        self._state = LISTENING
        self._running = False
        self._task: asyncio.Task[None] | None = None

        # Components
        self._audio_input = AudioInput()
        self._wake = WakeWordDetector(
            wake_word=self._config.wake_word,
        )
        self._stt = SpeechToText(
            model_size=self._config.stt_model,
            device=self._config.stt_device,
            compute_type=self._config.stt_compute_type,
        )
        self._tts = TextToSpeech(model=self._config.tts_model)

        # Wake word fires this event
        self._wake_event = asyncio.Event()

    async def start(self) -> None:
        """Initialize all components and start the pipeline loop."""
        log.info("pipeline.starting")

        # Initialize components (failures are non-fatal)
        self._wake.initialize()
        self._stt.initialize()
        self._tts.initialize()

        # Wire wake word detection
        self._wake.set_loop(asyncio.get_event_loop())

        async def _on_wake() -> None:
            self._wake_event.set()

        self._wake.on_wake(_on_wake)

        # Wire audio input to wake word detector
        self._audio_input.on_audio(self._wake.process_audio)

        # Start audio capture
        self._audio_input.start()

        # Start main loop
        self._running = True
        self._task = asyncio.create_task(self._run(), name="voice-pipeline")
        log.info("pipeline.started")

    async def stop(self) -> None:
        """Stop the pipeline and clean up."""
        self._running = False
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
        self._audio_input.stop()
        await self._tts.stop()
        log.info("pipeline.stopped")

    async def speak(self, text: str) -> None:
        """Directly speak text (for use by automations, etc.)."""
        await self._set_state(SPEAKING)
        await self._tts.speak(text)
        await self._set_state(LISTENING)

    async def _run(self) -> None:
        """Main pipeline loop."""
        await self._set_state(LISTENING)

        while self._running:
            try:
                # Wait for wake word
                self._wake_event.clear()
                self._wake.enable()
                await self._set_state(LISTENING)

                try:
                    await asyncio.wait_for(self._wake_event.wait(), timeout=None)
                except asyncio.CancelledError:
                    break

                await self._set_state(WAKE_DETECTED)
                self._wake.disable()  # Don't listen for wake word while processing

                # STT: record and transcribe
                await self._set_state(TRANSCRIBING)
                text = await self._stt.record_and_transcribe(
                    self._audio_input,
                    max_seconds=self._config.max_record_seconds,
                    silence_threshold=self._config.silence_threshold,
                )

                if not text:
                    # False positive or no speech detected — silently return to listening
                    log.debug("pipeline.no_speech")
                    continue

                log.info("pipeline.transcribed", text=text)

                # Think: route to brain
                await self._set_state(THINKING)
                response = await self._get_brain_response(text)

                if not response:
                    response = "I didn't catch that. Could you say it again?"

                # Speak response
                await self._set_state(SPEAKING)
                await self._tts.speak(response)

            except asyncio.CancelledError:
                break
            except Exception:
                log.error("pipeline.error", exc_info=True)
                await asyncio.sleep(1)

    async def _get_brain_response(self, text: str) -> str:
        """Send text to the brain router and get a response."""
        brain_router = self._ctx.get("brain_router")
        if brain_router:
            try:
                return await brain_router.process(text)
            except Exception:
                log.error("pipeline.brain.error", exc_info=True)
                return "I'm having trouble thinking right now. Please try again."

        return f"I heard you say: {text}. My brain isn't connected yet."

    async def _set_state(self, state: str) -> None:
        """Update pipeline state and emit event."""
        if self._state == state:
            return
        old_state = self._state
        self._state = state
        log.debug("pipeline.state", old=old_state, new=state)

        if self._event_bus:
            await self._event_bus.emit(
                "voice.state_changed",
                state=state,
                previous_state=old_state,
            )

    @property
    def state(self) -> str:
        return self._state
