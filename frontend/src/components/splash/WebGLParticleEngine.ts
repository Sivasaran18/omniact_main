/**
 * WebGLParticleEngine.ts
 * High-performance WebGL 3D particle renderer and spatial camera animator.
 *
 * Capabilities:
 * - Native WebGL/WebGL2 zero-dependency GPU pipeline
 * - Dual-matrix camera transformations (dynamic 3D perspective + look-at)
 * - Continuous, unbroken 3D camera trajectory through all 5 phases
 * - High-speed 60 FPS requestAnimationFrame render loop with zero React re-render overhead
 * - Responsive aspect-ratio compensation ensuring wordmark occupies 65–75% viewport width
 * - Robust cleanup and GPU resource deallocation
 */

import { generateBrainParticles } from './NeuralBrainGeometry';
import { sampleWordmarkPositions } from './WordmarkGlyphSampler';
import { VERTEX_SHADER_SOURCE, FRAGMENT_SHADER_SOURCE } from './CrystalParticleShaders';
import { TIMELINE, getTimelineState, easeInOutCubic, easeOutCubic, easeInCubic } from './SplashTimeline';

// --- Pure 4x4 Matrix Mathematics (Column-major Float32Array) ---

function createMat4(): Float32Array {
  const out = new Float32Array(16);
  out[0] = 1;
  out[5] = 1;
  out[10] = 1;
  out[15] = 1;
  return out;
}

function mat4Perspective(out: Float32Array, fovRad: number, aspect: number, near: number, far: number): void {
  const f = 1.0 / Math.tan(fovRad / 2);
  const nf = 1 / (near - far);

  out[0] = f / aspect;
  out[1] = 0;
  out[2] = 0;
  out[3] = 0;

  out[4] = 0;
  out[5] = f;
  out[6] = 0;
  out[7] = 0;

  out[8] = 0;
  out[9] = 0;
  out[10] = (far + near) * nf;
  out[11] = -1;

  out[12] = 0;
  out[13] = 0;
  out[14] = 2 * far * near * nf;
  out[15] = 0;
}

function mat4LookAt(
  out: Float32Array,
  eyeX: number, eyeY: number, eyeZ: number,
  centerX: number, centerY: number, centerZ: number,
  upX: number, upY: number, upZ: number
): void {
  let z0 = eyeX - centerX;
  let z1 = eyeY - centerY;
  let z2 = eyeZ - centerZ;

  let len = Math.sqrt(z0 * z0 + z1 * z1 + z2 * z2);
  if (len === 0) {
    z2 = 1;
  } else {
    z0 /= len;
    z1 /= len;
    z2 /= len;
  }

  let x0 = upY * z2 - upZ * z1;
  let x1 = upZ * z0 - upX * z2;
  let x2 = upX * z1 - upY * z0;
  len = Math.sqrt(x0 * x0 + x1 * x1 + x2 * x2);
  if (len === 0) {
    x0 = 0;
    x1 = 0;
    x2 = 0;
  } else {
    x0 /= len;
    x1 /= len;
    x2 /= len;
  }

  const y0 = z1 * x2 - z2 * x1;
  const y1 = z2 * x0 - z0 * x2;
  const y2 = z0 * x1 - z1 * x0;

  out[0] = x0;
  out[1] = y0;
  out[2] = z0;
  out[3] = 0;

  out[4] = x1;
  out[5] = y1;
  out[6] = z1;
  out[7] = 0;

  out[8] = x2;
  out[9] = y2;
  out[10] = z2;
  out[11] = 0;

  out[12] = -(x0 * eyeX + x1 * eyeY + x2 * eyeZ);
  out[13] = -(y0 * eyeX + y1 * eyeY + y2 * eyeZ);
  out[14] = -(z0 * eyeX + z1 * eyeY + z2 * eyeZ);
  out[15] = 1;
}

export class WebGLParticleEngine {
  private canvas: HTMLCanvasElement;
  private gl: WebGLRenderingContext | null = null;
  private program: WebGLProgram | null = null;

  private buffers: WebGLBuffer[] = [];
  private animFrameId: number | null = null;
  private startTime: number = 0;
  private isDestroyed: boolean = false;

  private onCompleteCallback: (() => void) | null = null;
  private onPhaseChangeCallback: ((phase: string) => void) | null = null;
  private currentPhaseName: string = '';

  private count: number = 16500;
  private projectionMatrix: Float32Array = createMat4();
  private viewMatrix: Float32Array = createMat4();
  private aspect: number = 1.777;

  // Uniform locations
  private uProjLoc: WebGLUniformLocation | null = null;
  private uViewLoc: WebGLUniformLocation | null = null;
  private uTimeLoc: WebGLUniformLocation | null = null;
  private uPhaseLoc: WebGLUniformLocation | null = null;
  private uPhaseProgressLoc: WebGLUniformLocation | null = null;
  private uLetterProgressLoc: WebGLUniformLocation | null = null;
  private uPixelRatioLoc: WebGLUniformLocation | null = null;
  private uGlobalAlphaLoc: WebGLUniformLocation | null = null;

  constructor(
    canvas: HTMLCanvasElement,
    options?: {
      onComplete?: () => void;
      onPhaseChange?: (phase: string) => void;
      particleCount?: number;
    }
  ) {
    this.canvas = canvas;
    this.onCompleteCallback = options?.onComplete || null;
    this.onPhaseChangeCallback = options?.onPhaseChange || null;
    if (options?.particleCount) {
      this.count = options.particleCount;
    }
  }

  public init(): boolean {
    const gl = (
      this.canvas.getContext('webgl2', { alpha: true, antialias: true, depth: false }) ||
      this.canvas.getContext('webgl', { alpha: true, antialias: true, depth: false })
    ) as WebGLRenderingContext | null;

    if (!gl) {
      return false;
    }
    this.gl = gl;

    // Enable additive/smooth alpha blending for crystalline brilliance
    gl.enable(gl.BLEND);
    gl.blendFunc(gl.SRC_ALPHA, gl.ONE); // Additive blending for jewel-like crystalline luminescence

    // Compile shaders
    const vs = this.compileShader(gl.VERTEX_SHADER, VERTEX_SHADER_SOURCE);
    const fs = this.compileShader(gl.FRAGMENT_SHADER, FRAGMENT_SHADER_SOURCE);
    if (!vs || !fs) return false;

    const prog = gl.createProgram();
    if (!prog) return false;
    gl.attachShader(prog, vs);
    gl.attachShader(prog, fs);
    gl.linkProgram(prog);

    if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) {
      console.error('WebGL link error:', gl.getProgramInfoLog(prog));
      return false;
    }
    this.program = prog;
    gl.useProgram(prog);

    // Fetch uniform locations
    this.uProjLoc = gl.getUniformLocation(prog, 'uProjection');
    this.uViewLoc = gl.getUniformLocation(prog, 'uView');
    this.uTimeLoc = gl.getUniformLocation(prog, 'uTime');
    this.uPhaseLoc = gl.getUniformLocation(prog, 'uPhase');
    this.uPhaseProgressLoc = gl.getUniformLocation(prog, 'uPhaseProgress');
    this.uLetterProgressLoc = gl.getUniformLocation(prog, 'uLetterProgress');
    this.uPixelRatioLoc = gl.getUniformLocation(prog, 'uPixelRatio');
    this.uGlobalAlphaLoc = gl.getUniformLocation(prog, 'uGlobalAlpha');

    // Generate Particle Data
    const brainData = generateBrainParticles(this.count);
    const wordmarkData = sampleWordmarkPositions(this.count);

    // Bind Attributes
    this.bindAttribute(prog, 'aBrainPos', brainData.brainPositions, 3);
    this.bindAttribute(prog, 'aShatterVel', brainData.shatterVelocities, 3);
    this.bindAttribute(prog, 'aWordmarkPos', wordmarkData.wordmarkPositions, 3);
    this.bindAttribute(prog, 'aDissolveVel', brainData.dissolveVelocities, 3);
    this.bindAttribute(prog, 'aLetterIndex', wordmarkData.letterIndices, 1);
    this.bindAttribute(prog, 'aSize', brainData.sizes, 1);
    this.bindAttribute(prog, 'aColorVariant', brainData.colorVariants, 1);
    this.bindAttribute(prog, 'aTwinkleOffset', brainData.twinkleOffsets, 1);

    this.resize();
    return true;
  }

  private compileShader(type: number, src: string): WebGLShader | null {
    const gl = this.gl!;
    const sh = gl.createShader(type);
    if (!sh) return null;
    gl.shaderSource(sh, src);
    gl.compileShader(sh);
    if (!gl.getShaderParameter(sh, gl.COMPILE_STATUS)) {
      console.error('Shader compile error:', gl.getShaderInfoLog(sh));
      gl.deleteShader(sh);
      return null;
    }
    return sh;
  }

  private bindAttribute(prog: WebGLProgram, name: string, data: Float32Array, size: number): void {
    const gl = this.gl!;
    const loc = gl.getAttribLocation(prog, name);
    if (loc === -1) return;

    const buf = gl.createBuffer();
    if (!buf) return;
    this.buffers.push(buf);

    gl.bindBuffer(gl.ARRAY_BUFFER, buf);
    gl.bufferData(gl.ARRAY_BUFFER, data, gl.STATIC_DRAW);
    gl.enableVertexAttribArray(loc);
    gl.vertexAttribPointer(loc, size, gl.FLOAT, false, 0, 0);
  }

  public resize(): void {
    if (!this.gl || this.isDestroyed) return;
    const gl = this.gl;
    const canvas = this.canvas;

    const dpr = Math.min(window.devicePixelRatio || 1, 2.0);
    const displayWidth = Math.floor(canvas.clientWidth * dpr);
    const displayHeight = Math.floor(canvas.clientHeight * dpr);

    if (canvas.width !== displayWidth || canvas.height !== displayHeight) {
      canvas.width = displayWidth;
      canvas.height = displayHeight;
    }

    gl.viewport(0, 0, canvas.width, canvas.height);

    this.aspect = canvas.width / canvas.height;
    // Perspective field-of-view ~48 deg (0.837 rad)
    mat4Perspective(this.projectionMatrix, 0.837, this.aspect, 0.1, 100.0);
  }

  public start(): void {
    this.startTime = performance.now();
    this.tick();
  }

  /**
   * Scrub the animation directly to a normalized progress (0.0 to 1.0)
   * for scroll-controlled choreography in Room 01 of the Exhibition.
   */
  public scrubTo(progress: number): void {
    if (this.isDestroyed || !this.gl) return;
    const clamped = Math.max(0, Math.min(1, progress));
    const elapsedSec = clamped * TIMELINE.TOTAL_DURATION_SEC;
    const state = getTimelineState(elapsedSec);
    (window as any).__omniact_splash_time = elapsedSec;
    (window as any).__omniact_splash_phase = state.phase;

    if (state.phase !== this.currentPhaseName) {
      this.currentPhaseName = state.phase;
      if (this.onPhaseChangeCallback) {
        this.onPhaseChangeCallback(state.phase);
      }
    }

    this.renderFrame(elapsedSec, state);
  }

  private tick = (): void => {
    if (this.isDestroyed || !this.gl) return;

    const now = performance.now();
    const elapsedSec = (now - this.startTime) / 1000.0;

    // Sequence timeline state
    const state = getTimelineState(elapsedSec);
    (window as any).__omniact_splash_time = elapsedSec;
    (window as any).__omniact_splash_phase = state.phase;

    if (state.phase !== this.currentPhaseName) {
      this.currentPhaseName = state.phase;
      if (this.onPhaseChangeCallback) {
        this.onPhaseChangeCallback(state.phase);
      }
    }

    this.renderFrame(elapsedSec, state);

    if (elapsedSec >= TIMELINE.TOTAL_DURATION_SEC) {
      if (this.onCompleteCallback) {
        this.onCompleteCallback();
      }
      return;
    }

    this.animFrameId = requestAnimationFrame(this.tick);
  };

  private renderFrame(timeSec: number, state: ReturnType<typeof getTimelineState>): void {
    const gl = this.gl!;
    gl.clearColor(0.03137, 0.04314, 0.05882, 1.0); // Cinematic void foundation (#080B0F)
    gl.clear(gl.COLOR_BUFFER_BIT);

    // Responsive camera Z distance adjustment for narrower viewports
    // Ensures wordmark is always bounded to <= 75% screen width
    const aspectCorrection = Math.max(1.0, 1.55 / Math.max(0.6, this.aspect));
    const targetWordmarkZ = 3.85 * aspectCorrection;

    // Compute continuous, unbroken camera coordinates
    let camX = 0;
    let camY = 0;
    let camZ = 4.65;

    // Phase 0: NEURAL AWAKENING (0.0s - 1.5s)
    if (timeSec < TIMELINE.PHASE_0_BRAIN_END) {
      const p = timeSec / TIMELINE.PHASE_0_BRAIN_END;
      // Gentle, continuous orbital rotation around the living brain
      camX = Math.sin(timeSec * 0.65) * 0.42;
      camY = 0.18 + Math.cos(timeSec * 0.55) * 0.12;
      camZ = 4.65 - p * 0.55; // 4.65 -> 4.10
    }
    // Phase 1: CRYSTAL FRACTURE (1.5s - 2.7s)
    else if (timeSec < TIMELINE.PHASE_1_SHATTER_END) {
      const tRel = (timeSec - TIMELINE.PHASE_0_BRAIN_END) / (TIMELINE.PHASE_1_SHATTER_END - TIMELINE.PHASE_0_BRAIN_END);
      const p = easeInOutCubic(tRel);

      // Terminal coordinates of Phase 0 at t=1.5s
      const endCamX = Math.sin(1.5 * 0.65) * 0.42;
      const endCamY = 0.18 + Math.cos(1.5 * 0.55) * 0.12;

      // Camera plunges directly forward through the shattering brain core
      camX = endCamX * (1.0 - p);
      camY = endCamY * (1.0 - p);
      camZ = 4.10 - p * 2.95; // 4.10 -> 1.15
    }
    // Phase 2: SEQUENTIAL WORDMARK ASSEMBLY (2.7s - 4.2s)
    else if (timeSec < TIMELINE.PHASE_2_WORDMARK_END) {
      const tRel = (timeSec - TIMELINE.PHASE_1_SHATTER_END) / (TIMELINE.PHASE_2_WORDMARK_END - TIMELINE.PHASE_1_SHATTER_END);
      const p = easeOutCubic(tRel);

      // Camera glides back smoothly to frame the complete OMNIACT wordmark
      camX = 0;
      camY = 0;
      camZ = 1.15 + p * (targetWordmarkZ - 1.15); // 1.15 -> targetWordmarkZ
    }
    // Phase 3: WORDMARK HOLD (4.2s - 4.9s)
    else if (timeSec < TIMELINE.PHASE_3_HOLD_END) {
      const tRel = (timeSec - TIMELINE.PHASE_2_WORDMARK_END) / (TIMELINE.PHASE_3_HOLD_END - TIMELINE.PHASE_2_WORDMARK_END);
      // Subtle imperceptible forward drift keeping the scene dynamic
      camX = 0;
      camY = 0;
      camZ = targetWordmarkZ - tRel * 0.05;
    }
    // Phase 4: DISSOLUTION & APPLICATION REVEAL (4.9s - 5.5s)
    else {
      const tRel = (timeSec - TIMELINE.PHASE_3_HOLD_END) / (TIMELINE.PHASE_4_EXIT_END - TIMELINE.PHASE_3_HOLD_END);
      const p = easeInCubic(tRel);
      // Gentle forward camera drift carrying momentum into the application
      camX = 0;
      camY = 0;
      camZ = (targetWordmarkZ - 0.05) - p * 0.40;
    }

    mat4LookAt(this.viewMatrix, camX, camY, camZ, 0, 0, 0, 0, 1, 0);

    // Uniforms
    gl.uniformMatrix4fv(this.uProjLoc, false, this.projectionMatrix);
    gl.uniformMatrix4fv(this.uViewLoc, false, this.viewMatrix);
    gl.uniform1f(this.uTimeLoc, timeSec);

    // Phase index: 0=awakening, 1=shatter, 2=wordmark, 3=hold, 4=dissolution
    let phaseIdx = 0;
    if (state.phase === 'shatter') phaseIdx = 1;
    else if (state.phase === 'wordmark') phaseIdx = 2;
    else if (state.phase === 'hold') phaseIdx = 3;
    else if (state.phase === 'dissolution' || state.phase === 'complete') phaseIdx = 4;

    gl.uniform1f(this.uPhaseLoc, phaseIdx);
    gl.uniform1f(this.uPhaseProgressLoc, state.phaseProgress);
    gl.uniform1fv(this.uLetterProgressLoc, new Float32Array(state.letterProgress));
    gl.uniform1f(this.uPixelRatioLoc, Math.min(window.devicePixelRatio || 1, 2.0));

    // Smooth global alpha fade out during the final 0.4s
    let globalAlpha = 1.0;
    if (timeSec >= 5.1) {
      const fadeProgress = (timeSec - 5.1) / 0.4;
      globalAlpha = Math.max(0.0, 1.0 - easeInCubic(fadeProgress));
    }
    gl.uniform1f(this.uGlobalAlphaLoc, globalAlpha);

    // Draw crystalline particles on GPU
    gl.drawArrays(gl.POINTS, 0, this.count);
  }

  public destroy(): void {
    this.isDestroyed = true;
    if (this.animFrameId !== null) {
      cancelAnimationFrame(this.animFrameId);
      this.animFrameId = null;
    }

    if (this.gl && this.program) {
      const gl = this.gl;
      for (const b of this.buffers) {
        gl.deleteBuffer(b);
      }
      this.buffers = [];
      gl.deleteProgram(this.program);
      this.program = null;
    }
  }
}
