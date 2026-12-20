// Quiet Ledger Studio — Deterministic Motion & Timing Helpers
// Every function is a pure function of time `t` (no live clocks or Math.random()).

export function clamp(v, a = 0, b = 1) {
  return Math.max(a, Math.min(b, v));
}

export function lerp(a, b, t) {
  return a + (b - a) * t;
}

export function smoothstep(a, b, x) {
  const t = clamp((x - a) / Math.max(1e-6, b - a));
  return t * t * (3 - 2 * t);
}

export function easeInOutCubic(t) {
  t = clamp(t);
  return t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2;
}

export function easeOutCubic(t) {
  t = clamp(t);
  return 1 - Math.pow(1 - t, 3);
}

export function easeInOutQuad(t) {
  t = clamp(t);
  return t < 0.5 ? 2 * t * t : 1 - Math.pow(-2 * t + 2, 2) / 2;
}

export function easeOutBack(t, overshoot = 1.45) {
  t = clamp(t);
  const c1 = overshoot;
  const c3 = c1 + 1;
  return 1 + c3 * Math.pow(t - 1, 3) + c1 * Math.pow(t - 1, 2);
}

export function easeOutBounce(t) {
  t = clamp(t);
  const n1 = 7.5625;
  const d1 = 2.75;
  if (t < 1 / d1) return n1 * t * t;
  if (t < 2 / d1) return n1 * (t -= 1.5 / d1) * t + 0.75;
  if (t < 2.5 / d1) return n1 * (t -= 2.25 / d1) * t + 0.9375;
  return n1 * (t -= 2.625 / d1) * t + 0.984375;
}

// Deterministic pseudo-random seeded hash (0..1)
export function hash01(n) {
  const s = Math.sin(n * 127.1 + 311.7) * 43758.5453123;
  return s - Math.floor(s);
}

// Periodic blink pulse (0 = open, 1 = closed)
export function blinkAmount(t, seed = 0) {
  const period = 3.2 + hash01(seed + 5) * 1.4;
  const phase = (t + hash01(seed + 11) * period) % period;
  if (phase > 0.16) return 0;
  return Math.sin((phase / 0.16) * Math.PI);
}

// Smooth camera move between two poses { pos: [x,y,z], look: [x,y,z] }
export function applyCameraMove(camera, from, to, progress, easeFn = easeInOutCubic) {
  const p = easeFn(clamp(progress));
  camera.position.set(
    lerp(from.pos[0], to.pos[0], p),
    lerp(from.pos[1], to.pos[1], p),
    lerp(from.pos[2], to.pos[2], p)
  );
  camera.lookAt(
    lerp(from.look[0], to.look[0], p),
    lerp(from.look[1], to.look[1], p),
    lerp(from.look[2], to.look[2], p)
  );
}

// Whip-pan transition strength (0..1 peak at cut boundaries)
export function whipPanAmount(t, cutTimes, halfWindow = 0.22) {
  let maxVal = 0;
  for (const ct of cutTimes) {
    const d = Math.abs(t - ct);
    if (d < halfWindow) {
      const v = Math.cos((d / halfWindow) * Math.PI * 0.5);
      if (v > maxVal) maxVal = v;
    }
  }
  return maxVal * maxVal;
}
