/**
 * SplashTimeline.ts
 * Unified animation timeline, easing curves, and phase choreography for OMNIACT.
 *
 * Cinematic Sequence:
 * Phase 0: NEURAL AWAKENING    (0.00s - 1.50s) — Living 3D brain, breathing pulse, crystal shimmer
 * Phase 1: CRYSTAL FRACTURE    (1.50s - 2.70s) — Camera plunges forward, core shatters into shards
 * Phase 2: PARTICLE REASSEMBLY (2.70s - 4.20s) — Shards reverse, sequential OMNIACT letter assembly
 * Phase 3: WORDMARK HOLD       (4.20s - 4.90s) — Razor-sharp wordmark holds, tagline revealed
 * Phase 4: DISSOLUTION & EXIT  (4.90s - 5.50s) — Delicately dissolves forward, revealing application
 */

export const TIMELINE = {
  TOTAL_DURATION_SEC: 5.5,
  PHASE_0_BRAIN_END: 1.5,
  PHASE_1_SHATTER_END: 2.7,
  PHASE_2_WORDMARK_END: 4.2,
  PHASE_3_HOLD_END: 4.9,
  PHASE_4_EXIT_END: 5.5,

  // Letter emergence timeline within Phase 2 (2.70s to 4.20s)
  // O arrives first, then M, N, I, A, C, T. All fully settled before 4.2s.
  LETTER_STAGGER_SEC: 0.12,
  LETTER_DURATION_SEC: 0.50,
  NUM_LETTERS: 7, // O-M-N-I-A-C-T
} as const;

export type SplashPhase = 'awakening' | 'shatter' | 'wordmark' | 'hold' | 'dissolution' | 'complete';

/**
 * Standard Hermite and cubic easing functions.
 */
export function easeInOutCubic(t: number): number {
  return t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2;
}

export function easeOutCubic(t: number): number {
  return 1 - Math.pow(1 - t, 3);
}

export function easeInCubic(t: number): number {
  return t * t * t;
}

export function clamp(val: number, min: number, max: number): number {
  return Math.max(min, Math.min(max, val));
}

/**
 * Returns current phase, linear normalized progress (0.0 to 1.0) within phase,
 * and linear per-letter progress (0.0 to 1.0).
 * Easing is applied consistently on the GPU to prevent double-smoothing stalls.
 */
export function getTimelineState(timeSec: number): {
  phase: SplashPhase;
  phaseProgress: number; // Linear 0.0 to 1.0 within phase
  letterProgress: number[]; // Linear 0.0 to 1.0 for each letter [O, M, N, I, A, C, T]
} {
  const t = timeSec;
  const letterProgress = [0, 0, 0, 0, 0, 0, 0];

  // Linear per-letter progress calculation
  for (let i = 0; i < TIMELINE.NUM_LETTERS; i++) {
    const letterStart = TIMELINE.PHASE_1_SHATTER_END + i * TIMELINE.LETTER_STAGGER_SEC;
    const progress = clamp((t - letterStart) / TIMELINE.LETTER_DURATION_SEC, 0, 1);
    letterProgress[i] = progress;
  }

  if (t < TIMELINE.PHASE_0_BRAIN_END) {
    const p = clamp(t / TIMELINE.PHASE_0_BRAIN_END, 0, 1);
    return { phase: 'awakening', phaseProgress: p, letterProgress };
  }

  if (t < TIMELINE.PHASE_1_SHATTER_END) {
    const p = clamp((t - TIMELINE.PHASE_0_BRAIN_END) / (TIMELINE.PHASE_1_SHATTER_END - TIMELINE.PHASE_0_BRAIN_END), 0, 1);
    return { phase: 'shatter', phaseProgress: p, letterProgress };
  }

  if (t < TIMELINE.PHASE_2_WORDMARK_END) {
    const p = clamp((t - TIMELINE.PHASE_1_SHATTER_END) / (TIMELINE.PHASE_2_WORDMARK_END - TIMELINE.PHASE_1_SHATTER_END), 0, 1);
    return { phase: 'wordmark', phaseProgress: p, letterProgress };
  }

  if (t < TIMELINE.PHASE_3_HOLD_END) {
    const p = clamp((t - TIMELINE.PHASE_2_WORDMARK_END) / (TIMELINE.PHASE_3_HOLD_END - TIMELINE.PHASE_2_WORDMARK_END), 0, 1);
    return { phase: 'hold', phaseProgress: p, letterProgress };
  }

  if (t < TIMELINE.PHASE_4_EXIT_END) {
    const p = clamp((t - TIMELINE.PHASE_3_HOLD_END) / (TIMELINE.PHASE_4_EXIT_END - TIMELINE.PHASE_3_HOLD_END), 0, 1);
    return { phase: 'dissolution', phaseProgress: p, letterProgress };
  }

  return { phase: 'complete', phaseProgress: 1.0, letterProgress: [1, 1, 1, 1, 1, 1, 1] };
}
