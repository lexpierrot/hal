import React, { useRef, useMemo } from "react";
import { useFrame } from "@react-three/fiber";
import { EffectComposer, Bloom } from "@react-three/postprocessing";
import * as THREE from "three";
import { vertexShader, fragmentShader } from "./EyeShader";
import type { HalPipelineState } from "../hooks/useHalState";

/* ------------------------------------------------------------------ */
/*  Props                                                              */
/* ------------------------------------------------------------------ */

interface EyeProps {
  /** Current pipeline state name. */
  state: HalPipelineState;
  /** Target eye colour [r,g,b] in 0-1 range. */
  color: [number, number, number];
  /** Numeric state code for the shader. */
  stateCode: number;
  /** Audio intensity (0-1), used when speaking. */
  audioIntensity: number;
}

/* ------------------------------------------------------------------ */
/*  Iris radius per state                                              */
/* ------------------------------------------------------------------ */

function irisRadiusForState(state: HalPipelineState): number {
  switch (state) {
    case "idle":
      return 0.38;
    case "listening":
      return 0.48; // expand
    case "processing":
      return 0.40;
    case "speaking":
      return 0.42;
    case "error":
      return 0.35;
    default:
      return 0.38;
  }
}

function intensityForState(state: HalPipelineState): number {
  switch (state) {
    case "idle":
      return 0.85;
    case "listening":
      return 1.0;
    case "processing":
      return 0.95;
    case "speaking":
      return 1.0;
    case "error":
      return 0.9;
    default:
      return 0.85;
  }
}

/* ------------------------------------------------------------------ */
/*  Component                                                          */
/* ------------------------------------------------------------------ */

const Eye: React.FC<EyeProps> = ({
  state,
  color,
  stateCode,
  audioIntensity,
}) => {
  const matRef = useRef<THREE.ShaderMaterial>(null!);

  // Build uniforms once; we mutate .value each frame.
  const uniforms = useMemo(
    () => ({
      uTime: { value: 0 },
      uColor: { value: new THREE.Vector3(color[0], color[1], color[2]) },
      uIntensity: { value: intensityForState(state) },
      uState: { value: stateCode },
      uIrisRadius: { value: irisRadiusForState(state) },
    }),
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [] // intentionally empty — we drive changes via useFrame
  );

  // Targets for smooth lerp
  const targets = useRef({
    color: new THREE.Vector3(color[0], color[1], color[2]),
    intensity: intensityForState(state),
    stateCode: stateCode as number,
    irisRadius: irisRadiusForState(state),
  });

  // Keep targets in sync with props (runs every render, cheap)
  targets.current.color.set(color[0], color[1], color[2]);
  targets.current.intensity =
    state === "speaking"
      ? 0.7 + audioIntensity * 0.3
      : intensityForState(state);
  targets.current.stateCode = stateCode;
  targets.current.irisRadius = irisRadiusForState(state);

  /* ---------- per-frame animation ---------- */

  useFrame((_rootState, delta) => {
    const mat = matRef.current;
    if (!mat) return;

    // Advance time
    mat.uniforms.uTime.value += delta;

    // Smooth colour transition
    (mat.uniforms.uColor.value as THREE.Vector3).lerp(
      targets.current.color,
      1 - Math.pow(0.001, delta) // fast-ish blend
    );

    // Smooth intensity
    mat.uniforms.uIntensity.value = THREE.MathUtils.lerp(
      mat.uniforms.uIntensity.value as number,
      targets.current.intensity,
      1 - Math.pow(0.01, delta)
    );

    // Snap state code (drives shader branching — no lerp)
    mat.uniforms.uState.value = targets.current.stateCode;

    // Smooth iris radius
    mat.uniforms.uIrisRadius.value = THREE.MathUtils.lerp(
      mat.uniforms.uIrisRadius.value as number,
      targets.current.irisRadius,
      1 - Math.pow(0.005, delta)
    );
  });

  return (
    <>
      {/* Eye mesh — a flat circle facing the camera */}
      <mesh>
        <planeGeometry args={[4, 4, 1, 1]} />
        <shaderMaterial
          ref={matRef}
          vertexShader={vertexShader}
          fragmentShader={fragmentShader}
          uniforms={uniforms}
          transparent
          depthWrite={false}
          blending={THREE.AdditiveBlending}
        />
      </mesh>

      {/* Faint outer housing ring (dark metallic look) */}
      <mesh position={[0, 0, -0.01]}>
        <ringGeometry args={[1.82, 2.0, 64]} />
        <meshBasicMaterial color="#111111" transparent opacity={0.6} />
      </mesh>

      {/* Post-processing bloom — makes the glow feel real */}
      <EffectComposer>
        <Bloom
          luminanceThreshold={0.15}
          luminanceSmoothing={0.9}
          intensity={1.6}
          mipmapBlur
        />
      </EffectComposer>
    </>
  );
};

export default Eye;
