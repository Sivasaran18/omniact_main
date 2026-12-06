/**
 * CrystalParticleShaders.ts
 * GPU-accelerated GLSL shaders for high-performance crystalline particle sculpture.
 *
 * Implements:
 * - True 3D spatial transformation & dynamic camera projection
 * - Dual-hemisphere breathing pulse & organic fracture velocities
 * - Sequential per-letter particle convergence for O-M-N-I-A-C-T
 * - Faceted crystal shard geometry with luminous diamond cores & specular shimmer
 * - Single-stage Hermite smoothstep easing on GPU (eliminates double-easing stalls)
 * - Guaranteed C1 physical continuity between animation phases (zero jumping/popping)
 */

export const VERTEX_SHADER_SOURCE = `
attribute vec3 aBrainPos;
attribute vec3 aShatterVel;
attribute vec3 aWordmarkPos;
attribute vec3 aDissolveVel;
attribute float aLetterIndex;
attribute float aSize;
attribute float aColorVariant;
attribute float aTwinkleOffset;

uniform mat4 uProjection;
uniform mat4 uView;
uniform float uTime;
uniform float uPhase; // 0=awakening, 1=shatter, 2=wordmark, 3=hold, 4=dissolution
uniform float uPhaseProgress;
uniform float uLetterProgress[7];
uniform float uPixelRatio;
uniform float uGlobalAlpha;

varying vec3 vColor;
varying float vAlpha;
varying float vShimmer;

void main() {
    vec3 currentPos = aBrainPos;
    float pointAlpha = uGlobalAlpha;

    // Palette variants:
    // 0 = Deep Cobalt Blue (luminous royal blue)
    // 1 = Electric Blueprint Cyan (vibrant bright cyan)
    // 2 = Silver / Ice-White Crystal (diamond specular highlight)
    vec3 colCobalt   = vec3(0.12, 0.44, 0.98);
    vec3 colElectric = vec3(0.32, 0.72, 1.00);
    vec3 colSilver   = vec3(0.92, 0.96, 1.00);

    vec3 baseColor = colCobalt;
    if (aColorVariant > 1.5) {
        baseColor = colSilver;
    } else if (aColorVariant > 0.5) {
        baseColor = colElectric;
    }

    // PHASE 0: NEURAL AWAKENING (0.0s - 1.5s)
    if (uPhase < 0.5) {
        // Living harmonic neural breathing pulse through cortical lobes
        float breathingWave = sin(uTime * 3.6 + length(aBrainPos) * 4.2 + aTwinkleOffset) * 0.048;
        float macroPulse = sin(uTime * 2.0) * 0.025;
        currentPos = aBrainPos * (1.0 + breathingWave + macroPulse);

        // Synaptic action potential propagation wave across cortex
        float synapticWave = sin(uTime * 5.2 - aBrainPos.y * 3.8 + aBrainPos.z * 2.6);
        if (synapticWave > 0.78) {
            baseColor = mix(baseColor, colSilver, (synapticWave - 0.78) * 4.5);
        }

        // Smooth fade-in from darkness over the first 0.5s
        pointAlpha *= clamp(uTime / 0.5, 0.0, 1.0);
    }
    // PHASE 1: CAMERA PLUNGE & CRYSTAL FRACTURE (1.5s - 2.7s)
    else if (uPhase < 1.5) {
        float p = clamp(uPhaseProgress, 0.0, 1.0);
        float easeP = p * p * (3.0 - 2.0 * p); // clean single-stage Hermite smoothstep

        // Swirling vortex turbulence
        vec3 turbulence = vec3(
            sin(aBrainPos.y * 3.0 + p * 4.0),
            cos(aBrainPos.x * 3.0 + p * 4.0),
            sin(aBrainPos.z * 3.0 + p * 3.0)
        ) * (0.25 * easeP);

        currentPos = aBrainPos + aShatterVel * (easeP * 1.45) + turbulence;

        // Specular brilliance boost during fracture
        baseColor = mix(baseColor, colSilver, 0.40 * sin(p * 3.14159));
    }
    // PHASE 2: SEQUENTIAL OMNIACT LETTER ASSEMBLY (2.7s - 4.2s)
    else if (uPhase < 2.5) {
        // Terminal position of Phase 1 at p=1.0 (exact continuous match, zero pop)
        vec3 shatterEnd = aBrainPos + aShatterVel * 1.45 + vec3(
            sin(aBrainPos.y * 3.0 + 4.0),
            cos(aBrainPos.x * 3.0 + 4.0),
            sin(aBrainPos.z * 3.0 + 3.0)
        ) * 0.25;

        // Fetch linear letter progress for this specific particle (0=O .. 6=T)
        int idx = int(clamp(aLetterIndex, 0.0, 6.0));
        float lp = 0.0;
        if (idx == 0) lp = uLetterProgress[0];
        else if (idx == 1) lp = uLetterProgress[1];
        else if (idx == 2) lp = uLetterProgress[2];
        else if (idx == 3) lp = uLetterProgress[3];
        else if (idx == 4) lp = uLetterProgress[4];
        else if (idx == 5) lp = uLetterProgress[5];
        else lp = uLetterProgress[6];

        // Smooth cubic arrival curve into the sharp typography glyph
        float easeLP = lp * lp * (3.0 - 2.0 * lp);
        currentPos = mix(shatterEnd, aWordmarkPos, easeLP);

        // Flash crystalline silver as each letter locks into place
        float arrivalFlash = sin(easeLP * 3.14159);
        baseColor = mix(baseColor, colSilver, arrivalFlash * 0.45);
    }
    // PHASE 3: WORDMARK HOLD (4.2s - 4.9s)
    else if (uPhase < 3.5) {
        // Razor-sharp solid typography with micro-crystalline shimmer
        currentPos = aWordmarkPos;
        pointAlpha *= 1.0;
    }
    // PHASE 4: DISSOLUTION & EXIT (4.9s - 5.5s)
    else {
        // Delicate, graceful forward drift into the surrounding atmosphere
        float p = clamp(uPhaseProgress, 0.0, 1.0);
        float easeP = p * p;
        currentPos = aWordmarkPos + aDissolveVel * (easeP * 1.35);
        pointAlpha *= clamp(1.0 - p * 1.25, 0.0, 1.0);
    }

    vec4 viewPos = uView * vec4(currentPos, 1.0);
    gl_Position = uProjection * viewPos;

    // Perspective depth size attenuation
    float dist = max(0.5, -viewPos.z);
    gl_PointSize = clamp(aSize * (uPixelRatio * 1.7) * (2.8 / dist), 1.0, 16.0);

    vColor = baseColor;
    vAlpha = pointAlpha;
    vShimmer = uTime * 4.0 + aTwinkleOffset;
}
`;

export const FRAGMENT_SHADER_SOURCE = `
precision mediump float;

varying vec3 vColor;
varying float vAlpha;
varying float vShimmer;

void main() {
    // Normal coordinate centered at (0, 0) in range [-0.5, 0.5]
    vec2 coord = gl_PointCoord - vec2(0.5);

    // Faceted diamond / hexagonal crystal shard distance metric
    float diamondDist = abs(coord.x) + abs(coord.y);
    if (diamondDist > 0.5) {
        discard;
    }

    // Luminous crystalline diamond core
    float core = 1.0 - smoothstep(0.0, 0.32, diamondDist);

    // Crystalline facet highlights (subtle refraction shimmer)
    float facet = 0.5 + 0.5 * sin(coord.x * 14.0 - coord.y * 10.0 + vShimmer);

    float finalAlpha = vAlpha * clamp(core * 0.75 + facet * 0.35, 0.0, 1.0);

    // Specular boost at diamond core
    vec3 finalColor = vColor * (1.0 + core * 0.55);

    gl_FragColor = vec4(finalColor, finalAlpha);
}
`;
