/**
 * Custom GLSL shaders for the HAL 9000 eye.
 *
 * Uniforms:
 *   uTime       - elapsed time in seconds (drives animation)
 *   uColor      - current eye color as vec3 (derived from HAL state)
 *   uIntensity  - 0..1 brightness / pulse amplitude
 *   uState      - encoded state: 0=IDLE, 1=LISTENING, 2=PROCESSING, 3=SPEAKING, 4=ERROR
 *   uIrisRadius - animated iris radius (expands when listening)
 */

export const vertexShader = /* glsl */ `
  varying vec2 vUv;
  varying vec3 vPosition;

  void main() {
    vUv = uv;
    vPosition = position;
    gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
  }
`;

export const fragmentShader = /* glsl */ `
  precision highp float;

  uniform float uTime;
  uniform vec3  uColor;
  uniform float uIntensity;
  uniform float uState;
  uniform float uIrisRadius;

  varying vec2 vUv;
  varying vec3 vPosition;

  /* ---- helpers ---- */

  // Simple pseudo-random hash
  float hash(vec2 p) {
    return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453123);
  }

  // Value noise
  float noise(vec2 p) {
    vec2 i = floor(p);
    vec2 f = fract(p);
    float a = hash(i);
    float b = hash(i + vec2(1.0, 0.0));
    float c = hash(i + vec2(0.0, 1.0));
    float d = hash(i + vec2(1.0, 1.0));
    vec2 u = f * f * (3.0 - 2.0 * f);
    return mix(a, b, u.x) + (c - a) * u.y * (1.0 - u.x) + (d - b) * u.x * u.y;
  }

  // Fractal Brownian Motion (3 octaves, cheap for RPi)
  float fbm(vec2 p) {
    float v = 0.0;
    float a = 0.5;
    vec2 shift = vec2(100.0);
    for (int i = 0; i < 3; i++) {
      v += a * noise(p);
      p = p * 2.0 + shift;
      a *= 0.5;
    }
    return v;
  }

  /* ---- main ---- */

  void main() {
    // Centre UV so (0,0) is the middle of the quad
    vec2 uv = vUv * 2.0 - 1.0;
    float dist = length(uv);

    // ---- State-driven animation modifiers ----
    float time = uTime;

    // IDLE: slow gentle pulse
    float idlePulse = 0.04 * sin(time * 1.2);

    // LISTENING: nothing extra — iris radius change handled via uniform
    // PROCESSING: rotate inner pattern
    float processingAngle = 0.0;
    if (uState > 1.5 && uState < 2.5) {
      processingAngle = time * 0.8;
    }

    // SPEAKING: rhythmic pulse driven by intensity
    float speakPulse = 0.0;
    if (uState > 2.5 && uState < 3.5) {
      speakPulse = uIntensity * 0.12 * sin(time * 12.0);
    }

    // ERROR: flicker
    float errorFlicker = 1.0;
    if (uState > 3.5) {
      errorFlicker = 0.5 + 0.5 * step(0.5, fract(time * 6.0));
    }

    // ---- Construct the eye pattern ----

    float irisR = uIrisRadius + idlePulse + speakPulse;

    // Apply processing rotation to UV for the noise layer
    float ca = cos(processingAngle);
    float sa = sin(processingAngle);
    vec2 rotUv = vec2(ca * uv.x - sa * uv.y, sa * uv.x + ca * uv.y);

    // --- Outer dark ring (lens housing) ---
    float outerEdge = smoothstep(0.95, 0.90, dist);

    // --- Iris glow ring ---
    // Ring shape centred on irisR
    float ring = exp(-pow((dist - irisR) * 6.0, 2.0));

    // --- Inner core bright spot ---
    float core = exp(-dist * dist * 18.0);

    // --- Subtle noise texture on the iris ---
    float n = fbm(rotUv * 4.0 + time * 0.15) * 0.35;

    // --- Radial rays (subtle, like a real camera iris) ---
    float angle = atan(uv.y, uv.x);
    float rays = 0.5 + 0.5 * sin(angle * 12.0 + time * 0.5);
    rays = pow(rays, 3.0) * 0.2;
    // Fade rays based on distance from iris ring
    rays *= exp(-pow((dist - irisR) * 4.0, 2.0));

    // --- Combine layers ---
    float glow = core * 1.4 + ring * 0.9 + rays + n * ring;
    glow *= outerEdge;
    glow *= uIntensity;
    glow *= errorFlicker;

    // Outer soft falloff for bloom interaction
    float outerGlow = exp(-dist * dist * 3.0) * 0.15 * uIntensity;

    // Final color
    vec3 col = uColor * (glow + outerGlow);

    // Add a very faint white-hot centre
    col += vec3(1.0) * core * core * uIntensity * 0.35;

    // Clamp to avoid NaN with bloom
    col = clamp(col, 0.0, 4.0);

    // Alpha: fully transparent outside the outer ring
    float alpha = outerEdge * clamp(glow + outerGlow + 0.01, 0.0, 1.0);

    gl_FragColor = vec4(col, alpha);
  }
`;
