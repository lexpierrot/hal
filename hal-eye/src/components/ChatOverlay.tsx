import React, { useRef, useEffect, useState } from "react";
import type { ChatMessage } from "../hooks/useHalState";

/* ------------------------------------------------------------------ */
/*  Props                                                              */
/* ------------------------------------------------------------------ */

interface ChatOverlayProps {
  messages: ChatMessage[];
}

/* ------------------------------------------------------------------ */
/*  Styles                                                             */
/* ------------------------------------------------------------------ */

const styles: Record<string, React.CSSProperties> = {
  container: {
    position: "absolute",
    bottom: 80,
    right: 20,
    width: 360,
    maxHeight: 280,
    overflowY: "auto",
    zIndex: 10,
    pointerEvents: "none",
    display: "flex",
    flexDirection: "column",
    gap: 6,
    fontFamily: "inherit",
    fontSize: 12,
    lineHeight: 1.5,
    transition: "opacity 0.6s ease",
  },
  message: {
    padding: "4px 8px",
    borderRadius: 2,
    background: "rgba(0, 0, 0, 0.45)",
    backdropFilter: "blur(4px)",
    WebkitBackdropFilter: "blur(4px)",
  },
  roleUser: {
    color: "#888",
    borderLeft: "2px solid #555",
    paddingLeft: 8,
  },
  roleAssistant: {
    color: "#aaa",
    borderLeft: "2px solid #cc3333",
    paddingLeft: 8,
  },
  roleSystem: {
    color: "#555",
    fontStyle: "italic",
  },
  label: {
    fontSize: 9,
    letterSpacing: "0.08em",
    textTransform: "uppercase" as const,
    marginBottom: 2,
    opacity: 0.5,
  },
};

/* ------------------------------------------------------------------ */
/*  Helpers                                                            */
/* ------------------------------------------------------------------ */

const VISIBLE_MESSAGES = 6;
const FADE_TIMEOUT_MS = 8000;

function roleStyle(role: ChatMessage["role"]): React.CSSProperties {
  switch (role) {
    case "user":
      return styles.roleUser;
    case "assistant":
      return styles.roleAssistant;
    case "system":
      return styles.roleSystem;
  }
}

function roleLabel(role: ChatMessage["role"]): string {
  switch (role) {
    case "user":
      return "You";
    case "assistant":
      return "HAL";
    case "system":
      return "System";
  }
}

/* ------------------------------------------------------------------ */
/*  Component                                                          */
/* ------------------------------------------------------------------ */

const ChatOverlay: React.FC<ChatOverlayProps> = ({ messages }) => {
  const scrollRef = useRef<HTMLDivElement>(null);
  const [visible, setVisible] = useState(false);
  const timerRef = useRef<ReturnType<typeof setTimeout> | null>(null);

  // Show overlay when new messages arrive, then fade out after timeout
  useEffect(() => {
    if (messages.length === 0) return;
    setVisible(true);
    if (timerRef.current) clearTimeout(timerRef.current);
    timerRef.current = setTimeout(() => setVisible(false), FADE_TIMEOUT_MS);
    return () => {
      if (timerRef.current) clearTimeout(timerRef.current);
    };
  }, [messages.length]);

  // Auto-scroll to bottom
  useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
    }
  }, [messages.length]);

  const tail = messages.slice(-VISIBLE_MESSAGES);

  return (
    <div
      ref={scrollRef}
      style={{ ...styles.container, opacity: visible ? 1 : 0 }}
    >
      {tail.map((m) => (
        <div key={m.id} style={{ ...styles.message, ...roleStyle(m.role) }}>
          <div style={styles.label}>{roleLabel(m.role)}</div>
          {m.content}
        </div>
      ))}
    </div>
  );
};

export default ChatOverlay;
