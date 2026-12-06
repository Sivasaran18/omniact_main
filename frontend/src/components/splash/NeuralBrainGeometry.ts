/**
 * NeuralBrainGeometry.ts
 * Generates an anatomically structured, volumetric 3D human brain particle sculpture.
 *
 * Anatomical Features:
 * - Dual Left & Right Cerebral Hemispheres separated by Longitudinal Fissure
 * - Distinct Cortical Lobes (Frontal, Parietal, Occipital, Temporal)
 * - Inferior-Posterior Cerebellum with dense transverse laminar folds
 * - Central Brainstem / Pons
 * - Multi-octave harmonic Gyri & Sulci convolutions across the cerebral cortex
 * - Layered volumetric depth (cortical surface + subcortical white matter density)
 */

export interface BrainParticleData {
  // Base 3D coordinates in brain structure
  brainPositions: Float32Array; // [x0, y0, z0, x1, y1, z1, ...]
  // Directed shatter velocities for Phase 2 explosion
  shatterVelocities: Float32Array; // [vx0, vy0, vz0, ...]
  // Dissolution velocities for Phase 4 gentle exit
  dissolveVelocities: Float32Array;
  // Crystalline point size variation (1.5px to 4.2px)
  sizes: Float32Array;
  // Color palette variant: 0=deep cobalt blue, 1=electric blueprint, 2=silver/ice-white
  colorVariants: Float32Array;
  // Phase offset for individual crystalline facet shimmering
  twinkleOffsets: Float32Array;
  count: number;
}

/**
 * Deterministic pseudo-random generator with seed for reproducible particle distribution.
 */
function createPrng(seed: number) {
  let s = seed % 2147483647;
  if (s <= 0) s += 2147483646;
  return () => {
    s = (s * 16807) % 2147483647;
    return (s - 1) / 2147483646;
  };
}

export function generateBrainParticles(count: number = 16500): BrainParticleData {
  const prng = createPrng(42071);

  const brainPositions = new Float32Array(count * 3);
  const shatterVelocities = new Float32Array(count * 3);
  const dissolveVelocities = new Float32Array(count * 3);
  const sizes = new Float32Array(count);
  const colorVariants = new Float32Array(count);
  const twinkleOffsets = new Float32Array(count);

  let pIdx = 0;

  for (let i = 0; i < count; i++) {
    // Determine anatomical zone:
    // 72% Cerebral Hemispheres (Cortex + White Matter)
    // 20% Cerebellum (Dual posterior-inferior lobes)
    // 8%  Brainstem & Neural Core
    const zoneRoll = prng();

    let x = 0;
    let y = 0;
    let z = 0;

    // Pick hemisphere: -1 for left, +1 for right
    const hemi = prng() < 0.5 ? -1 : 1;

    if (zoneRoll < 0.72) {
      // --- CEREBRAL HEMISPHERES ---
      // Spherical coordinates with anatomical stretching
      const u = prng();
      const v = prng();
      const theta = u * 2.0 * Math.PI; // azimuthal angle
      const phi = Math.acos(2.0 * v - 1.0); // polar angle

      // Base anatomical brain envelope:
      // Frontal pole (anterior, z > 0): rounded and slightly wider
      // Occipital pole (posterior, z < 0): tapered downward
      // Temporal lobe: lateral bulging near base
      const rx = 0.88; // lateral width
      const ry = 0.75; // vertical height
      const rz = 1.05; // anteroposterior length

      // Surface Gyri & Sulci folds via multi-harmonic perturbation
      const gyriFreq1 = Math.sin(theta * 5.0) * Math.cos(phi * 7.0);
      const gyriFreq2 = Math.sin(theta * 11.0 + phi * 3.0) * Math.cos(phi * 13.0);
      const gyriFreq3 = Math.cos(theta * 18.0) * Math.sin(phi * 21.0);
      const gyriOffset = 0.055 * gyriFreq1 + 0.032 * gyriFreq2 + 0.018 * gyriFreq3;

      // Volumetric distribution: 65% on cortical surface, 35% in subcortical depth
      const depthFactor = prng() < 0.65 ? (0.86 + 0.14 * prng()) : (0.35 + 0.51 * prng());

      const rad = (1.0 + gyriOffset) * depthFactor;

      // Parametric ellipsoid coordinates
      let px = rad * rx * Math.sin(phi) * Math.cos(theta);
      let py = rad * ry * Math.cos(phi);
      let pz = rad * rz * Math.sin(phi) * Math.sin(theta);

      // Anatomical shaping:
      // 1. Shift brain center so occipital pole sits slightly lower
      if (pz < 0) {
        py -= 0.12 * Math.abs(pz);
      }
      // 2. Temporal lobe indentation (Sylvian fissure lateral crevice)
      if (pz > -0.2 && pz < 0.4 && py < -0.05) {
        px *= 1.15; // lateral temporal bulge
      }

      // 3. Longitudinal Fissure (Medial separation gap between hemispheres)
      const fissureGap = 0.045;
      px = hemi * (Math.abs(px) * 0.94 + fissureGap);

      x = px;
      y = py;
      z = pz;
    } else if (zoneRoll < 0.92) {
      // --- CEREBELLUM (Posterior-Inferior Dual Lobes) ---
      // Two compact cauliflower-shaped lobes beneath occipital cortex
      const cerU = prng();
      const cerV = prng();
      const cerTheta = cerU * 2.0 * Math.PI;
      const cerPhi = Math.acos(2.0 * cerV - 1.0);

      // Fine transverse cerebellar folia folds
      const folia = 0.035 * Math.sin(cerPhi * 24.0);
      const cerRad = (0.28 + folia) * (0.6 + 0.4 * prng());

      const cerHemi = prng() < 0.5 ? -1 : 1;
      const cerCenterX = cerHemi * 0.32;
      const cerCenterY = -0.42;
      const cerCenterZ = -0.68;

      x = cerCenterX + cerRad * 1.1 * Math.sin(cerPhi) * Math.cos(cerTheta);
      y = cerCenterY + cerRad * 0.75 * Math.cos(cerPhi);
      z = cerCenterZ + cerRad * 0.95 * Math.sin(cerPhi) * Math.sin(cerTheta);
    } else {
      // --- BRAIN STEM / PONS / NEURAL CORE ---
      // Cylindrical vertical stalk extending downwards
      const stemHeight = prng();
      const stemAngle = prng() * 2.0 * Math.PI;
      const stemRadius = (0.08 + 0.06 * prng()) * (1.0 - 0.25 * stemHeight);

      x = stemRadius * Math.cos(stemAngle);
      y = -0.32 - stemHeight * 0.38;
      z = -0.22 - stemHeight * 0.18;
    }

    // Scale brain to comfortable viewport units (~2.0 wide, ~1.6 high, ~2.2 deep)
    const scale = 1.15;
    x *= scale;
    y *= scale;
    z *= scale;

    // Slight three-quarter tilt for elegant aesthetic presentation
    const tiltAngle = 0.12; // rad
    const rotY = y * Math.cos(tiltAngle) - z * Math.sin(tiltAngle);
    const rotZ = y * Math.sin(tiltAngle) + z * Math.cos(tiltAngle);
    y = rotY;
    z = rotZ;

    brainPositions[pIdx] = x;
    brainPositions[pIdx + 1] = y;
    brainPositions[pIdx + 2] = z;

    // --- PHASE 2 SHATTER VELOCITY (Directional, turbulent crystalline shard burst) ---
    // Radial direction from center + tangential swirl + depth burst past camera
    const len = Math.sqrt(x * x + y * y + z * z) || 1.0;
    const nx = x / len;
    const ny = y / len;
    const nz = z / len;

    // Outward expansion speed with organic variance
    const speed = 1.8 + 2.4 * prng();
    const swirl = 0.65 * (prng() - 0.5);

    // Tangential vector for vortex curl
    const tx = -nz * swirl;
    const ty = (prng() - 0.5) * 0.4;
    const tz = nx * swirl;

    // Forward momentum pushing shards toward and past camera (Z > 0)
    const forwardBurst = 0.8 + 1.2 * prng();

    shatterVelocities[pIdx] = nx * speed + tx;
    shatterVelocities[pIdx + 1] = ny * speed + ty;
    shatterVelocities[pIdx + 2] = nz * speed + tz + forwardBurst;

    // --- PHASE 4 DISSOLUTION VELOCITY (Gentle upward/forward drift) ---
    dissolveVelocities[pIdx] = (prng() - 0.5) * 0.6;
    dissolveVelocities[pIdx + 1] = 0.2 + prng() * 0.5; // upward drift
    dissolveVelocities[pIdx + 2] = 0.4 + prng() * 0.8; // forward drift into atmosphere

    // Crystalline point sizes: fine crystalline fragments (1.5px to 4.2px)
    sizes[i] = 1.6 + prng() * 2.4;

    // Color distribution:
    // 50% Deep Cobalt Blue (rgb: 0.12, 0.42, 0.98)
    // 35% Electric Blueprint Cyan (rgb: 0.32, 0.68, 1.00)
    // 15% Silver / Ice-White facet highlights (rgb: 0.88, 0.94, 1.00)
    const cRoll = prng();
    colorVariants[i] = cRoll < 0.5 ? 0.0 : cRoll < 0.85 ? 1.0 : 2.0;

    twinkleOffsets[i] = prng() * 2.0 * Math.PI;

    pIdx += 3;
  }

  return {
    brainPositions,
    shatterVelocities,
    dissolveVelocities,
    sizes,
    colorVariants,
    twinkleOffsets,
    count,
  };
}

