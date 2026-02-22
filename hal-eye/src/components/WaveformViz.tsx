import React, { useRef, useEffect, useMemo } from "react";
import type { HalPipelineState } from "../hooks/useHalState";

/* ------------------------------------------------------------------ */
/*  Props                                                              */
/* ------------------------------------------------------------------ */

interface WaveformVizProps {
  /** 0-1 audio amplitude. */
  intensity: number;
  /** Current HAL state — determines bar colour. */
  state: HalPipelineState;
  /** Eye colour as CSS-ready rgb string, kept in sync with the Eye. */
  color: [number, number, number];
}

/* ------------------------------------------------------------------ */
/*  Constants                                                          */
/* ------------------------------------------------------------------ */

const BAR_COUNT = 32;
const BAR_WIDTH = 3;
const BAR_GAP = 2;
const MAX_BAR_HEIGHT = 36;
const MIN_BAR_HEIGHT = 2;

/* ------------------------------------------------------------------ */
/*  Component                                                          */
/* ------------------------------------------------------------------ */

const WaveformViz: React.FC<WaveformVizProps> = ({
  intensity,
  state,
  color,
}) => {
  const barsRef = useRef<(HTMLDivElement | null)[]>([]);
  const frameRef = useRef(0);
  const phasesRef = useRef<number[]>([]);

  // Generate stable random phases for each bar
  const phases = useMemo(() => {
    const p: number[] = [];
    for (let i = 0; i < BAR_COUNT; i++) {
      p.push(Math.random() * Math.PI * 2);
    }
    return p;
  }, []);
  phasesRef.current = phases;

  // CSS colour from the RGB tuple
  const cssColor = useMemo(() => {
    const r = Math.round(color[0] * 255);
    const g = Math.round(color[1] * 255);
    const b = Math.round(color[2] * 255);
    return `rgb(${r},${g},${b})`;
  }, [color]);

  // Animation loop via rAF (not Three.js — this is a DOM overlay)
  useEffect(() => {
    let running = true;

    const animate = () => {
      if (!running) return;
      const t = performance.now() / 1000;
      const bars = barsRef.current;
      const ph = phasesRef.current;

      for (let i = 0; i < BAR_COUNT; i++) {
        const el = bars[i];
        if (!el) continue;

        // Wave-like height: combination of sine waves + intensity
        const wave =
          Math.sin(t * 4 + ph[i]) * 0.3 +
          Math.sin(t * 7 + ph[i] * 1.5) * 0.2 +
          Math.sin(t * 11 + i * 0.4) * 0.15;

        const normalized = (wave + 0.65) * 0.5; // roughly 0-1
        const h =
          MIN_BAR_HEIGHT +
          normalized * intensity * (MAX_BAR_HEIGHT - MIN_BAR_HEIGHT);

        el.style.height = `${h}px`;
      }

      frameRef.current = requestAnimationFrame(animate);
    };

    frameRef.current = requestAnimationFrame(animate);
    return () => {
      running = false;
      cancelAnimationFrame(frameRef.current);
    };
  }, [intensity]);

  // Only show when speaking (or faintly during listening)
  const showWaveform = state === "speaking" || state === "listening";
  const opacity =
    state === "speaking"
      ? 0.9
      : state === "listening"
        ? 0.25
        : 0;

  return (
    <div
      style={{
        position: "absolute",
        bottom: 20,
        left: "50%",
        transform: "translateX(-50%)",
        zIndex: 10,
        display: "flex",
        alignItems: "flex-end",
        justifyContent: "center",
        gap: BAR_GAP,
        height: MAX_BAR_HEIGHT + 4,
        opacity,
        transition: "opacity 0.4s ease",
        pointerEvents: "none",
      }}
    >
      {showWaveform &&
        Array.from({ length: BAR_COUNT }).map((_, i) => (
          <div
            key={i}
            ref={(el) => {
              barsRef.current[i] = el;
            }}
            style={{
              width: BAR_WIDTH,
              minHeight: MIN_BAR_HEIGHT,
              backgroundColor: cssColor,
              borderRadius: 1,
              boxShadow: `0 0 4px ${cssColor}`,
              transition: "background-color 0.6s ease, box-shadow 0.6s ease",
            }}
          />
        ))}
    </div>
  );
};

export default WaveformViz;
