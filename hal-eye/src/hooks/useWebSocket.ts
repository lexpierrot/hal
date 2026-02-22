import { useEffect, useRef, useCallback, useState } from "react";
import type {
  HalPipelineState,
  DeviceState,
  ChatMessage,
  HalStateActions,
} from "./useHalState";

/* ------------------------------------------------------------------ */
/*  Types                                                              */
/* ------------------------------------------------------------------ */

interface WsMessage {
  type: string;
  [key: string]: unknown;
}

interface UseWebSocketOptions {
  /** Actions from useHalState to dispatch incoming data. */
  actions: HalStateActions;
}

interface UseWebSocketResult {
  connected: boolean;
  sendCommand: (command: string, payload?: Record<string, unknown>) => void;
}

/* ------------------------------------------------------------------ */
/*  Constants                                                          */
/* ------------------------------------------------------------------ */

const BASE_DELAY_MS = 1000;
const MAX_DELAY_MS = 30000;
const BACKOFF_FACTOR = 2;

function wsUrl(): string {
  const proto = window.location.protocol === "https:" ? "wss" : "ws";
  return `${proto}://${window.location.host}/ws`;
}

/* ------------------------------------------------------------------ */
/*  Hook                                                               */
/* ------------------------------------------------------------------ */

export function useWebSocket({
  actions,
}: UseWebSocketOptions): UseWebSocketResult {
  const [connected, setConnected] = useState(false);
  const wsRef = useRef<WebSocket | null>(null);
  const retryDelay = useRef(BASE_DELAY_MS);
  const retryTimer = useRef<ReturnType<typeof setTimeout> | null>(null);
  const unmounted = useRef(false);

  // Stable reference to actions so we don't re-open sockets on every render.
  const actionsRef = useRef(actions);
  actionsRef.current = actions;

  /* ---------- connect / reconnect ---------- */

  const connect = useCallback(() => {
    if (unmounted.current) return;
    if (wsRef.current) {
      wsRef.current.close();
    }

    const ws = new WebSocket(wsUrl());
    wsRef.current = ws;

    ws.onopen = () => {
      setConnected(true);
      retryDelay.current = BASE_DELAY_MS;
    };

    ws.onclose = () => {
      setConnected(false);
      scheduleReconnect();
    };

    ws.onerror = () => {
      // onclose will fire after this — reconnect handled there.
      ws.close();
    };

    ws.onmessage = (event) => {
      try {
        const msg: WsMessage = JSON.parse(event.data);
        handleMessage(msg);
      } catch {
        // Ignore non-JSON messages.
      }
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  function scheduleReconnect() {
    if (unmounted.current) return;
    const delay = retryDelay.current;
    retryDelay.current = Math.min(delay * BACKOFF_FACTOR, MAX_DELAY_MS);
    retryTimer.current = setTimeout(connect, delay);
  }

  /* ---------- message handler ---------- */

  function handleMessage(msg: WsMessage) {
    const a = actionsRef.current;
    switch (msg.type) {
      case "state_change":
        if (typeof msg.state === "string") {
          a.setPipelineState(msg.state as HalPipelineState);
        }
        break;

      case "device_update":
        if (msg.device) {
          a.updateDevice(msg.device as DeviceState);
        }
        break;

      case "devices":
        if (Array.isArray(msg.devices)) {
          a.setDevices(msg.devices as DeviceState[]);
        }
        break;

      case "chat_message":
        if (msg.message) {
          a.addMessage(msg.message as ChatMessage);
        }
        break;

      case "audio_intensity":
        if (typeof msg.value === "number") {
          a.setAudioIntensity(msg.value as number);
        }
        break;

      default:
        break;
    }
  }

  /* ---------- lifecycle ---------- */

  useEffect(() => {
    unmounted.current = false;
    connect();
    return () => {
      unmounted.current = true;
      if (retryTimer.current) clearTimeout(retryTimer.current);
      if (wsRef.current) wsRef.current.close();
    };
  }, [connect]);

  /* ---------- sendCommand ---------- */

  const sendCommand = useCallback(
    (command: string, payload?: Record<string, unknown>) => {
      if (wsRef.current?.readyState === WebSocket.OPEN) {
        wsRef.current.send(
          JSON.stringify({ type: "command", command, ...payload })
        );
      }
    },
    []
  );

  return { connected, sendCommand };
}
