import React from "react";
import type { DeviceState } from "../hooks/useHalState";

/* ------------------------------------------------------------------ */
/*  Props                                                              */
/* ------------------------------------------------------------------ */

interface StatusBarProps {
  connected: boolean;
  devices: DeviceState[];
  pipelineState: string;
}

/* ------------------------------------------------------------------ */
/*  Styles (inline to avoid extra CSS files)                           */
/* ------------------------------------------------------------------ */

const styles: Record<string, React.CSSProperties> = {
  bar: {
    position: "absolute",
    top: 0,
    left: 0,
    right: 0,
    padding: "10px 20px",
    display: "flex",
    alignItems: "center",
    gap: 16,
    background:
      "linear-gradient(to bottom, rgba(0,0,0,0.65) 0%, rgba(0,0,0,0) 100%)",
    zIndex: 10,
    pointerEvents: "none",
    fontFamily: "inherit",
    fontSize: 11,
    letterSpacing: "0.06em",
    textTransform: "uppercase" as const,
    color: "#666",
  },
  dot: {
    width: 6,
    height: 6,
    borderRadius: "50%",
    display: "inline-block",
    flexShrink: 0,
  },
  deviceGroup: {
    display: "flex",
    alignItems: "center",
    gap: 6,
  },
  spacer: {
    flex: 1,
  },
  stateLabel: {
    color: "#555",
  },
};

/* ------------------------------------------------------------------ */
/*  Component                                                          */
/* ------------------------------------------------------------------ */

const StatusBar: React.FC<StatusBarProps> = ({
  connected,
  devices,
  pipelineState,
}) => {
  return (
    <div style={styles.bar}>
      {/* Connection indicator */}
      <span
        style={{
          ...styles.dot,
          backgroundColor: connected ? "#00cc66" : "#ff3333",
          boxShadow: connected
            ? "0 0 6px #00cc66"
            : "0 0 6px #ff3333",
        }}
        title={connected ? "Connected" : "Disconnected"}
      />
      <span style={{ color: connected ? "#4a4a4a" : "#663333" }}>
        {connected ? "ONLINE" : "OFFLINE"}
      </span>

      {/* Device indicators */}
      {devices.map((d) => (
        <span key={d.id} style={styles.deviceGroup} title={d.name}>
          <span
            style={{
              ...styles.dot,
              backgroundColor: d.online ? "#336633" : "#333",
            }}
          />
          <span>{d.name}</span>
        </span>
      ))}

      <span style={styles.spacer} />

      {/* Pipeline state */}
      <span style={styles.stateLabel}>
        {pipelineState.toUpperCase()}
      </span>
    </div>
  );
};

export default StatusBar;
