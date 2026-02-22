/**
 * REST API client for hal-core.
 *
 * All endpoints hit the same origin (proxied through Vite in dev,
 * served directly when running on the Pi).
 */

const BASE_URL =
  (typeof window !== "undefined" && window.location.origin) ||
  "http://localhost:8000";

/* ------------------------------------------------------------------ */
/*  Types                                                              */
/* ------------------------------------------------------------------ */

export interface Device {
  id: string;
  name: string;
  type: string;
  online: boolean;
  state: Record<string, unknown>;
}

export interface CommandPayload {
  device_id: string;
  action: string;
  params?: Record<string, unknown>;
}

export interface ChatPayload {
  message: string;
}

export interface ChatResponse {
  reply: string;
}

/* ------------------------------------------------------------------ */
/*  Helpers                                                            */
/* ------------------------------------------------------------------ */

async function request<T>(
  path: string,
  options?: RequestInit
): Promise<T> {
  const url = `${BASE_URL}${path}`;
  const res = await fetch(url, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  if (!res.ok) {
    const text = await res.text().catch(() => "");
    throw new Error(`API ${res.status}: ${text || res.statusText}`);
  }
  return res.json() as Promise<T>;
}

/* ------------------------------------------------------------------ */
/*  Public API                                                         */
/* ------------------------------------------------------------------ */

/** Fetch the full device list. */
export function getDevices(): Promise<Device[]> {
  return request<Device[]>("/api/devices");
}

/** Fetch a single device's current state. */
export function getDeviceState(
  deviceId: string
): Promise<Device> {
  return request<Device>(`/api/devices/${encodeURIComponent(deviceId)}`);
}

/** Send a command to a device. */
export function sendCommand(payload: CommandPayload): Promise<void> {
  return request<void>("/api/command", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

/** Send a chat message and receive HAL's reply. */
export function sendChat(payload: ChatPayload): Promise<ChatResponse> {
  return request<ChatResponse>("/api/chat", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}
