import React from "react";
import { Canvas } from "@react-three/fiber";
import Eye from "./components/Eye";
import StatusBar from "./components/StatusBar";
import ChatOverlay from "./components/ChatOverlay";
import WaveformViz from "./components/WaveformViz";
import { useHalState } from "./hooks/useHalState";
import { useWebSocket } from "./hooks/useWebSocket";

/* ------------------------------------------------------------------ */
/*  App                                                                */
/* ------------------------------------------------------------------ */

const App: React.FC = () => {
  const hal = useHalState();

  const { connected } = useWebSocket({
    actions: {
      setPipelineState: hal.setPipelineState,
      setDevices: hal.setDevices,
      updateDevice: hal.updateDevice,
      addMessage: hal.addMessage,
      setAudioIntensity: hal.setAudioIntensity,
    },
  });

  return (
    <div
      style={{
        width: "100vw",
        height: "100vh",
        background: "#000",
        position: "relative",
        overflow: "hidden",
      }}
    >
      {/* ---- Three.js Canvas (full-screen, behind overlays) ---- */}
      <Canvas
        camera={{ position: [0, 0, 3], fov: 50 }}
        dpr={[1, 1.5]} // limit pixel ratio for RPi perf
        gl={{
          antialias: false,
          alpha: false,
          powerPreference: "high-performance",
        }}
        style={{
          position: "absolute",
          top: 0,
          left: 0,
          width: "100%",
          height: "100%",
        }}
      >
        {/* Pitch-black scene */}
        <color attach="background" args={["#000000"]} />

        <Eye
          state={hal.pipelineState}
          color={hal.eyeColor}
          stateCode={hal.stateCode}
          audioIntensity={hal.audioIntensity}
        />
      </Canvas>

      {/* ---- DOM Overlays ---- */}
      <StatusBar
        connected={connected}
        devices={hal.devices}
        pipelineState={hal.pipelineState}
      />

      <ChatOverlay messages={hal.messages} />

      <WaveformViz
        intensity={hal.audioIntensity}
        state={hal.pipelineState}
        color={hal.eyeColor}
      />
    </div>
  );
};

export default App;
