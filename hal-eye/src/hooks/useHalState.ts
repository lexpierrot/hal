import { useState, useCallback, useMemo } from "react";

/* ------------------------------------------------------------------ */
/*  Types                                                              */
/* ------------------------------------------------------------------ */

export type HalPipelineState =
  | "idle"
  | "listening"
  | "processing"
  | "speaking"
  | "error";

export interface DeviceState {
  id: string;
  name: string;
  type: string;
  online: boolean;
  state: Record<string, unknown>;
}

export interface ChatMessage {
  id: string;
  role: "user" | "assistant" | "system";
  content: string;
  timestamp: number;
}

export interface HalState {
  pipelineState: HalPipelineState;
  devices: DeviceState[];
  messages: ChatMessage[];
  audioIntensity: number;
  /** Derived eye colour as [r, g, b] (0-1 range) */
  eyeColor: [number, number, number];
  /** Numeric state code for shader uniform */
  stateCode: number;
}

export interface HalStateActions {
  setPipelineState: (s: HalPipelineState) => void;
  setDevices: (d: DeviceState[]) => void;
  updateDevice: (d: DeviceState) => void;
  addMessage: (m: ChatMessage) => void;
  setAudioIntensity: (v: number) => void;
}

/* ------------------------------------------------------------------ */
/*  Colour mapping                                                     */
/* ------------------------------------------------------------------ */

/** Map pipeline state to an RGB colour (0-1 range). */
function colorForState(state: HalPipelineState): [number, number, number] {
  switch (state) {
    case "idle":
      return [1.0, 0.0, 0.0]; // warm red  #ff0000
    case "listening":
      return [0.0, 0.4, 1.0]; // blue      #0066ff
    case "processing":
      return [0.0, 0.8, 0.8]; // cyan      #00cccc
    case "speaking":
      return [0.0, 0.8, 0.4]; // green     #00cc66
    case "error":
      return [1.0, 0.667, 0.0]; // amber   #ffaa00
    default:
      return [1.0, 0.0, 0.0];
  }
}

function stateToCode(state: HalPipelineState): number {
  switch (state) {
    case "idle":
      return 0;
    case "listening":
      return 1;
    case "processing":
      return 2;
    case "speaking":
      return 3;
    case "error":
      return 4;
    default:
      return 0;
  }
}

/* ------------------------------------------------------------------ */
/*  Hook                                                               */
/* ------------------------------------------------------------------ */

const MAX_MESSAGES = 50;

export function useHalState(): HalState & HalStateActions {
  const [pipelineState, setPipelineState] =
    useState<HalPipelineState>("idle");
  const [devices, setDevices] = useState<DeviceState[]>([]);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [audioIntensity, setAudioIntensity] = useState(0);

  const updateDevice = useCallback((device: DeviceState) => {
    setDevices((prev) => {
      const idx = prev.findIndex((d) => d.id === device.id);
      if (idx === -1) return [...prev, device];
      const next = [...prev];
      next[idx] = device;
      return next;
    });
  }, []);

  const addMessage = useCallback((msg: ChatMessage) => {
    setMessages((prev) => {
      const next = [...prev, msg];
      if (next.length > MAX_MESSAGES) return next.slice(-MAX_MESSAGES);
      return next;
    });
  }, []);

  const eyeColor = useMemo(
    () => colorForState(pipelineState),
    [pipelineState]
  );

  const stateCode = useMemo(
    () => stateToCode(pipelineState),
    [pipelineState]
  );

  return {
    pipelineState,
    devices,
    messages,
    audioIntensity,
    eyeColor,
    stateCode,
    setPipelineState,
    setDevices,
    updateDevice,
    addMessage,
    setAudioIntensity,
  };
}
