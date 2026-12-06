/**
 * WordmarkGlyphSampler.ts
 * High-precision typographic glyph sampler for the OMNIACT wordmark: O M N I A C T.
 *
 * Requirements:
 * - Exactly seven letters: O, M, N, I, A, C, T.
 * - Non-overlapping letter bounding boxes with intentional typographical kerning.
 * - Perfectly centered horizontally (X = 0) and vertically (Y = 0).
 * - Maximum wordmark footprint 70–75% of viewport width on desktop.
 * - Generous breathing room and comfortable margins on both sides.
 * - Length-weighted segment sampling for perfectly uniform particle density.
 * - Razor-sharp crystalline particle distribution with minimal stray noise.
 */

export interface WordmarkParticleData {
  wordmarkPositions: Float32Array; // [x0, y0, z0, ...]
  letterIndices: Float32Array; // [0..6 for O-M-N-I-A-C-T]
}

interface StrokeSegment {
  type: 'line' | 'arc';
  x1: number;
  y1: number;
  x2: number;
  y2: number;
  length: number;
  // Arc parameters
  cx?: number;
  cy?: number;
  rx?: number;
  ry?: number;
  startAngle?: number;
  endAngle?: number;
}

/**
 * Creates a line segment with precomputed length.
 */
function lineSeg(x1: number, y1: number, x2: number, y2: number): StrokeSegment {
  const dx = x2 - x1;
  const dy = y2 - y1;
  return {
    type: 'line',
    x1,
    y1,
    x2,
    y2,
    length: Math.sqrt(dx * dx + dy * dy) || 0.001,
  };
}

/**
 * Creates an arc segment with precomputed perimeter length.
 */
function arcSeg(cx: number, cy: number, rx: number, ry: number, startAngle: number, endAngle: number): StrokeSegment {
  const span = Math.abs(endAngle - startAngle);
  // Ramanujan approximation for ellipse perimeter fraction
  const avgR = (rx + ry) / 2.0;
  const length = avgR * span;
  return {
    type: 'arc',
    x1: 0,
    y1: 0,
    x2: 0,
    y2: 0,
    cx,
    cy,
    rx,
    ry,
    startAngle,
    endAngle,
    length,
  };
}

/**
 * Canonical typography definitions for each glyph in O-M-N-I-A-C-T.
 * Glyph local height: -0.48 to +0.48 (height = 0.96 units).
 */
const GLYPH_SEGMENTS: StrokeSegment[][] = [
  // 0: 'O' — Modern stadium oval (half-width: 0.21, total width: 0.42)
  [
    lineSeg(-0.21, -0.20, -0.21, 0.20),
    lineSeg(0.21, -0.20, 0.21, 0.20),
    arcSeg(0, 0.20, 0.21, 0.28, 0, Math.PI),
    arcSeg(0, -0.20, 0.21, 0.28, Math.PI, 2 * Math.PI),
  ],

  // 1: 'M' — Bold architectural sans-serif (half-width: 0.26, total width: 0.52)
  [
    lineSeg(-0.26, -0.48, -0.26, 0.48),
    lineSeg(0.26, -0.48, 0.26, 0.48),
    lineSeg(-0.26, 0.48, 0.0, -0.28),
    lineSeg(0.0, -0.28, 0.26, 0.48),
  ],

  // 2: 'N' — Classic geometric sans-serif (half-width: 0.21, total width: 0.42)
  [
    lineSeg(-0.21, -0.48, -0.21, 0.48),
    lineSeg(0.21, -0.48, 0.21, 0.48),
    lineSeg(-0.21, 0.48, 0.21, -0.48),
  ],

  // 3: 'I' — Refined vertical pillar with solid crystalline body (half-width: 0.04)
  [
    lineSeg(0.0, -0.48, 0.0, 0.48),
    lineSeg(-0.016, -0.48, -0.016, 0.48),
    lineSeg(0.016, -0.48, 0.016, 0.48),
  ],

  // 4: 'A' — Proportioned apex and crossbar (half-width: 0.23, total width: 0.46)
  [
    lineSeg(0.0, 0.48, -0.23, -0.48),
    lineSeg(0.0, 0.48, 0.23, -0.48),
    lineSeg(-0.13, -0.12, 0.13, -0.12),
  ],

  // 5: 'C' — Pure curved aperture without burrs (half-width: 0.21, total width: 0.42)
  [
    lineSeg(-0.21, -0.18, -0.21, 0.18),
    arcSeg(0, 0.18, 0.21, 0.30, 0.25, Math.PI),
    arcSeg(0, -0.18, 0.21, 0.30, Math.PI, 2 * Math.PI - 0.25),
  ],

  // 6: 'T' — Broad crossbar and centered stem (half-width: 0.23, total width: 0.46)
  [
    lineSeg(-0.23, 0.48, 0.23, 0.48),
    lineSeg(0.0, -0.48, 0.0, 0.48),
  ],
];

/**
 * Kerning centers for O-M-N-I-A-C-T.
 *
 * Letter bounding half-widths:
 * O: 0.21 | M: 0.26 | N: 0.21 | I: 0.04 | A: 0.23 | C: 0.21 | T: 0.23
 *
 * Spacing:
 * O to M: 0.21 + 0.26 + 0.16 = 0.63 -> Gap = 0.16
 * M to N: 0.26 + 0.21 + 0.16 = 0.63 -> Gap = 0.16
 * N to I: 0.21 + 0.04 + 0.22 = 0.47 -> Optical Gap = 0.22
 * I to A: 0.04 + 0.23 + 0.22 = 0.49 -> Optical Gap = 0.22
 * A to C: 0.23 + 0.21 + 0.16 = 0.60 -> Gap = 0.16
 * C to T: 0.21 + 0.23 + 0.16 = 0.60 -> Gap = 0.16
 *
 * Centers centered at X = 0:
 * Midpoint = 1.72
 * Centers: [-1.72, -1.09, -0.46, +0.01, +0.50, +1.10, +1.70]
 * Total width: [-1.93, +1.93] = 3.86 units.
 */
export const LETTER_CENTERS_X = [-1.72, -1.09, -0.46, 0.01, 0.50, 1.10, 1.70];

// Tight, crisp stroke thickness for razor-sharp crystalline definition
const STROKE_THICKNESS = 0.028;

/**
 * Samples a random point along a segment with controlled stroke thickness.
 */
function sampleSegment(seg: StrokeSegment, prng: () => number): [number, number] {
  let px = 0;
  let py = 0;

  if (seg.type === 'line') {
    const t = prng();
    px = seg.x1 + t * (seg.x2 - seg.x1);
    py = seg.y1 + t * (seg.y2 - seg.y1);

    // Perpendicular stroke expansion
    const dx = seg.x2 - seg.x1;
    const dy = seg.y2 - seg.y1;
    const len = Math.sqrt(dx * dx + dy * dy) || 1.0;
    const perpX = -dy / len;
    const perpY = dx / len;

    const offset = (prng() - 0.5) * STROKE_THICKNESS;
    px += perpX * offset;
    py += perpY * offset;
  } else if (seg.type === 'arc') {
    const s = seg.startAngle || 0;
    const e = seg.endAngle || 2 * Math.PI;
    const angle = s + prng() * (e - s);

    const rx = (seg.rx || 0.21) + (prng() - 0.5) * STROKE_THICKNESS;
    const ry = (seg.ry || 0.28) + (prng() - 0.5) * STROKE_THICKNESS;

    px = (seg.cx || 0) + rx * Math.cos(angle);
    py = (seg.cy || 0) + ry * Math.sin(angle);
  }

  return [px, py];
}

export function sampleWordmarkPositions(count: number): WordmarkParticleData {
  let s = 98127;
  const prng = () => {
    s = (s * 16807) % 2147483647;
    return (s - 1) / 2147483646;
  };

  const wordmarkPositions = new Float32Array(count * 3);
  const letterIndices = new Float32Array(count);

  const particlesPerLetter = Math.floor(count / 7);

  // Precompute cumulative length arrays for each letter for exact uniform density sampling
  const letterSegmentLengths: number[][] = [];
  const letterTotalLengths: number[] = [];

  for (let l = 0; l < 7; l++) {
    const segs = GLYPH_SEGMENTS[l];
    let total = 0;
    const cumLengths: number[] = [];
    for (const seg of segs) {
      total += seg.length;
      cumLengths.push(total);
    }
    letterSegmentLengths.push(cumLengths);
    letterTotalLengths.push(total);
  }

  let pIdx = 0;

  for (let i = 0; i < count; i++) {
    // Determine letter index (0=O, 1=M, 2=N, 3=I, 4=A, 5=C, 6=T)
    const letterIdx = Math.min(6, Math.floor(i / particlesPerLetter));
    const segments = GLYPH_SEGMENTS[letterIdx];
    const cumLengths = letterSegmentLengths[letterIdx];
    const totalLen = letterTotalLengths[letterIdx];

    // Select segment weighted by length for uniform particle density
    const targetDist = prng() * totalLen;
    let chosenSeg = segments[0];
    for (let sIdx = 0; sIdx < segments.length; sIdx++) {
      if (targetDist <= cumLengths[sIdx]) {
        chosenSeg = segments[sIdx];
        break;
      }
    }

    const [localX, localY] = sampleSegment(chosenSeg, prng);

    // Apply exact typography center offset
    const worldX = LETTER_CENTERS_X[letterIdx] + localX;
    const worldY = localY;

    // Subtle 3D crystal relief depth (keeps typography crisp without depth blur)
    const worldZ = (prng() - 0.5) * 0.04;

    wordmarkPositions[pIdx] = worldX;
    wordmarkPositions[pIdx + 1] = worldY;
    wordmarkPositions[pIdx + 2] = worldZ;

    letterIndices[i] = letterIdx;
    pIdx += 3;
  }

  return {
    wordmarkPositions,
    letterIndices,
  };
}
