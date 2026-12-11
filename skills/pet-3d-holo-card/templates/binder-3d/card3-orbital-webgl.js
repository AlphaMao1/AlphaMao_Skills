import * as THREE from 'three';

// ============================================================================
// MODE 2 BENCHMARK: "干饭四天王 · 暗金星港四联补给坞"
//   - Single-State Multi-Pet Independent Z-Stack (4 real cats at 4 distinct Z planes!)
//   - Real-Time Handheld Flashlight Point-Light + Tangent-Space Normal Map Metallic PBR
//     on Titanium Docking Deck (L2) & Pop-Out Mechanical Scanner Gantry (L5)
//   - Smooth Edge-Tapered Pillowy Body Depth Relief (+0.14) + Directional Fur Rim Light
//     (ZERO plastic sheen on real cat fur!)
//   - True Deep-Space Trench Parallax (L1 z=-1.65 visible through top/bottom trusses!)
// ============================================================================

const CARD_W = 6.0;
const CARD_H = 8.0;
const CARD_R = 0.28;
const BORDER_T = 0.14;
const INNER_W = CARD_W - BORDER_T * 2;
const INNER_H = CARD_H - BORDER_T * 2;
const INNER_R = CARD_R - 0.07;

function makeRoundedShape(w, h, r) {
  const s = new THREE.Shape();
  const x = -w / 2, y = -h / 2;
  s.moveTo(x + r, y);
  s.lineTo(x + w - r, y);
  s.quadraticCurveTo(x + w, y, x + w, y + r);
  s.lineTo(x + w, y + h - r);
  s.quadraticCurveTo(x + w, y + h, x + w - r, y + h);
  s.lineTo(x + r, y + h);
  s.quadraticCurveTo(x, y + h, x, y + h - r);
  s.lineTo(x, y + r);
  s.quadraticCurveTo(x, y, x + r, y);
  return s;
}

function makeRoundedHolePath(w, h, r) {
  const p = new THREE.Path();
  const x = -w / 2, y = -h / 2;
  p.moveTo(x + r, y);
  p.quadraticCurveTo(x, y, x, y + r);
  p.lineTo(x, y + h - r);
  p.quadraticCurveTo(x, y + h, x + r, y + h);
  p.lineTo(x + w - r, y + h);
  p.quadraticCurveTo(x + w, y + h, x + w, y + h - r);
  p.lineTo(x + w, y + r);
  p.quadraticCurveTo(x + w, y, x + w - r, y);
  p.lineTo(x + r, y);
  return p;
}

function makeRoundedPlaneGeom(w, h, r) {
  const g = new THREE.ShapeGeometry(makeRoundedShape(w, h, r), 28);
  const pos = g.attributes.position;
  const uv = new Float32Array(pos.count * 2);
  for (let i = 0; i < pos.count; i++) {
    uv[i * 2] = pos.getX(i) / w + 0.5;
    uv[i * 2 + 1] = pos.getY(i) / h + 0.5;
  }
  g.setAttribute('uv', new THREE.BufferAttribute(uv, 2));
  return g;
}

function makeTitaniumBezelFrame() {
  const group = new THREE.Group();
  const frameShape = makeRoundedShape(CARD_W, CARD_H, CARD_R);
  frameShape.holes.push(makeRoundedHolePath(INNER_W, INNER_H, INNER_R));
  const frameGeom = new THREE.ExtrudeGeometry(frameShape, {
    depth: 0.085,
    bevelEnabled: true,
    bevelThickness: 0.022,
    bevelSize: 0.022,
    bevelSegments: 4,
    curveSegments: 28,
  });
  frameGeom.translate(0, 0, -0.055);
    // 24K Warm Burnished Imperial Gold Metallic Bezel
    const metalMat = new THREE.MeshStandardMaterial({
      color: 0xe6bf68,
      metalness: 0.90,
      roughness: 0.20,
    });
  const bezelMesh = new THREE.Mesh(frameGeom, metalMat);
  bezelMesh.renderOrder = 8;
  group.add(bezelMesh);

  const backCore = new THREE.Mesh(
    makeRoundedPlaneGeom(CARD_W - 0.03, CARD_H - 0.03, CARD_R - 0.02),
    new THREE.MeshStandardMaterial({ color: 0x0e121c, metalness: 0.5, roughness: 0.5, side: THREE.BackSide })
  );
  backCore.position.z = -0.078;
  group.add(backCore);
  return group;
}

function makeAcrylicSlab(cardName, sharedU) {
  const g = new THREE.Group();
  const sw = CARD_W + 0.86;
  const sh = CARD_H + 1.84;
  const sr = 0.34;
  const offsetY = 0.48;

  const outer = makeRoundedShape(sw, sh, sr);
  outer.holes.push(makeRoundedHolePath(CARD_W + 0.14, CARD_H + 0.14, CARD_R + 0.05));
  const bodyGeom = new THREE.ExtrudeGeometry(outer, {
    depth: 0.62,
    bevelEnabled: true,
    bevelThickness: 0.04,
    bevelSize: 0.04,
    bevelSegments: 3,
    curveSegments: 24,
  });
  bodyGeom.translate(0, offsetY, -0.18);
  const bodyMesh = new THREE.Mesh(
    bodyGeom,
    new THREE.MeshPhysicalMaterial({
      color: 0xe6f4ff,
      transparent: true,
      opacity: 0.24,
      roughness: 0.07,
      metalness: 0.05,
      clearcoat: 1.0,
      clearcoatRoughness: 0.05,
      side: THREE.DoubleSide,
      depthWrite: false,
    })
  );
  bodyMesh.renderOrder = 26;
  g.add(bodyMesh);

  const edgePts = makeRoundedShape(sw, sh, sr).getPoints(36);
  const rimLine = new THREE.LineLoop(
    new THREE.BufferGeometry().setFromPoints(edgePts.map((p) => new THREE.Vector3(p.x, p.y + offsetY, 0.48))),
    new THREE.LineBasicMaterial({ color: 0xdff2ff, transparent: true, opacity: 0.44 })
  );
  rimLine.renderOrder = 28;
  g.add(rimLine);

  const magGeom = new THREE.CylinderGeometry(0.13, 0.13, 0.06, 24);
  magGeom.rotateX(Math.PI / 2);
  const magMesh = new THREE.Mesh(
    magGeom,
    new THREE.MeshStandardMaterial({ color: 0xdce2ee, metalness: 0.95, roughness: 0.16 })
  );
  magMesh.position.set(0, CARD_H / 2 + 1.18, 0.46);
  magMesh.renderOrder = 29;
  g.add(magMesh);

  const c = document.createElement('canvas');
  c.width = 1024;
  c.height = 188;
  const ctx = c.getContext('2d');
  ctx.fillStyle = '#0e121e';
  ctx.fillRect(0, 0, 1024, 188);
  ctx.strokeStyle = '#e7c67c';
  ctx.lineWidth = 5;
  ctx.strokeRect(10, 10, 1004, 168);

  ctx.fillStyle = '#fff9ee';
  ctx.font = '700 58px "Noto Serif SC", "Microsoft YaHei", serif';
  ctx.fillText(cardName || '干饭四天王', 46, 118);

  ctx.strokeStyle = 'rgba(231,198,124,0.38)';
  ctx.lineWidth = 2;
  ctx.beginPath();
  ctx.moveTo(748, 30);
  ctx.lineTo(748, 158);
  ctx.stroke();

  ctx.textAlign = 'center';
  ctx.fillStyle = '#e7c67c';
  ctx.font = '700 24px Georgia, serif';
  ctx.fillText('GEM MT', 876, 66);
  ctx.fillStyle = '#fff8ea';
  ctx.font = '700 80px Georgia, serif';
  ctx.fillText('10', 876, 148);

  const labelTex = new THREE.CanvasTexture(c);
  labelTex.colorSpace = THREE.SRGBColorSpace;
  labelTex.anisotropy = 8;
  const labelMesh = new THREE.Mesh(
    new THREE.PlaneGeometry(CARD_W - 0.16, 0.94),
    new THREE.MeshBasicMaterial({ map: labelTex, transparent: true })
  );
  labelMesh.position.set(0, CARD_H / 2 + 0.58, 0.40);
  labelMesh.renderOrder = 27;
  g.add(labelMesh);

  g.visible = false;
  return g;
}

// ============================================================================
// SHADERS (Real-Time Flashlight Point Light + Tangent-Space Normal Map PBR!)
// ============================================================================
const POS_VERT = /* glsl */ `
varying vec2 vUv;
varying vec3 vLocalPos;
void main() {
  vUv = uv;
  vLocalPos = position;
  gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
}
`;

// L1 Sunlit Emerald Koi Pond & Golden Water Caustics (visible through top/bottom balustrades & right glass windows!)
const SPACE_FRAG = /* glsl */ `
precision highp float;
varying vec2 vUv;
uniform sampler2D tSpace;
uniform float uTime;
void main() {
  // Subtle living water refraction drift on the deep koi pond beneath the carved terrace
  vec2 uv = vUv + vec2(sin(uTime * 1.1 + vUv.y * 10.0), cos(uTime * 0.9 + vUv.x * 8.0)) * 0.0025;
  vec3 col = texture2D(tSpace, uv).rgb;
  // Soft sunlit emerald-gold caustic shimmer
  float caustic = pow(0.5 + 0.5 * sin(vUv.x * 26.0 + uTime * 1.8) * sin(vUv.y * 22.0 - uTime * 1.4), 4.0);
  col += vec3(0.18, 0.36, 0.28) * caustic * 0.16;
  gl_FragColor = vec4(col, 1.0);
  #include <colorspace_fragment>
}
`;

// L2 IMPERIAL GILDED VERMILION & JADE TERRACE — REAL-TIME FLASHLIGHT + 1:1 NORMAL RELIEF + POKEMON SECRET-RARE ETCHED FOIL!
const DECK_PBR_FRAG = /* glsl */ `
precision highp float;
varying vec2 vUv;
varying vec3 vLocalPos;
uniform sampler2D tAlbedo;
uniform sampler2D tNormal;
uniform vec3 uLightPos;   // Live moving handheld flashlight position in card local space!
uniform vec3 uViewDir;
uniform float uTime;
uniform float uFoil;

vec3 pokeSpectrum(float t) {
  return 0.54 + 0.46 * cos(6.28318 * (t + vec3(0.0, 0.33, 0.67)));
}

void main() {
  vec4 base = texture2D(tAlbedo, vUv);
  if (base.a < 0.04) discard;
  vec3 albedo = base.rgb;

  // Decode exact OpenGL tangent-space Normal Map from NB3
  vec3 nTex = texture2D(tNormal, vUv).rgb * 2.0 - 1.0;
  vec3 N = normalize(vec3(nTex.x * 1.55, nTex.y * 1.55, max(nTex.z, 0.22)));
  float bevelSlope = clamp(length(N.xy) * 1.65, 0.0, 1.0);

  // Flashlight vector in card-local space
  vec3 toLight = uLightPos - vLocalPos;
  float dist = length(toLight);
  vec3 L = toLight / max(dist, 0.001);
  vec3 V = normalize(uViewDir);
  vec3 H = normalize(L + V);

  float cone = exp(-pow(length(uLightPos.xy - vLocalPos.xy) / 3.45, 2.0));
  float ambient = 0.58;
  float NdotL = max(dot(N, L), 0.0);
  float NdotH = max(dot(N, H), 0.0);

  // Material semantic masks on Imperial Vermilion + 24K Gold + Luminous Jade Terrace:
  // 1) 24K Carved Gold relief (high R & G, much higher than B)
  float goldMask = smoothstep(0.08, 0.28, min(albedo.r, albedo.g * 1.15) - albedo.b) * smoothstep(0.28, 0.72, albedo.r);
  // 2) Luminous Imperial Emerald-Jade inlay (strong G/B relative to R)
  float jadeMask = smoothstep(0.03, 0.22, albedo.g - albedo.r * 0.78) * smoothstep(0.18, 0.55, albedo.g);
  // 3) Warm glowing golden consommé inside the 4 lotus bowls
  float brothGlow = smoothstep(0.45, 0.85, albedo.r) * smoothstep(0.28, 0.70, albedo.g) * (1.0 - smoothstep(0.18, 0.42, albedo.b));

  // Real-time metallic Blinn-Phong relief specular on every carved gold scroll & lacquer groove
  float specSharp = pow(NdotH, 44.0) * (0.35 + 1.35 * goldMask + 0.55 * jadeMask);
  float specBroad = pow(NdotH, 12.0) * (0.08 + 0.26 * goldMask);
  vec3 specTint = mix(vec3(1.0, 0.90, 0.72), vec3(1.0, 0.92, 0.52), goldMask);
  specTint = mix(specTint, vec3(0.65, 1.0, 0.90), jadeMask * 0.7);

  // Combine vibrant warm jewel ambient + flashlight directional diffuse + sculpted gold/jade specular
  vec3 lit = albedo * (ambient + (0.22 + 0.62 * cone) * NdotL);
  lit += specTint * (specSharp + specBroad) * (0.28 + 1.25 * cone);

  // === POKEMON SECRET-RARE / RADIANT ETCHED FOIL ON THE CARVED TERRACE ===
  // 1) Crisp 45° / -45° Radiant Crosshatch Diffraction Grating + Guilloché Sunburst Etch!
  vec2 cUv = vUv - vec2(0.5, 0.5);
  float angle = atan(cUv.y, cUv.x);
  float rad = length(cUv);
  float hatchA = 0.5 + 0.5 * sin((vUv.x * 1.0 + vUv.y * 1.25) * 210.0 + uViewDir.x * 14.0);
  float hatchB = 0.5 + 0.5 * sin((vUv.x * 1.0 - vUv.y * 1.25) * 210.0 - uViewDir.y * 14.0);
  float sunburst = 0.5 + 0.5 * sin(angle * 42.0 + rad * 18.0 - uViewDir.x * 10.0);
  float etchPattern = mix(max(hatchA, hatchB), sunburst, 0.42);
  etchPattern = smoothstep(0.28, 0.92, etchPattern);

  // 2) Normal-Driven Prismatic Bevel Fire: carved gold scrolls & bevel slopes explode with rainbow diffraction!
  float tiltPhase = vUv.x * 1.35 - vUv.y * 0.95 + uViewDir.x * 2.8 + uViewDir.y * 1.1 + dot(N.xy, uViewDir.xy) * 1.8;
  float diffBand = pow(0.5 + 0.5 * sin(tiltPhase * 3.8), 3.2);
  vec3 rainbow = pokeSpectrum(tiltPhase * 0.72 + bevelSlope * 0.55 + rad * 0.35);

  // Apply crisp etched rainbow foil across lacquer, jade & carved gold bevels (strongest inside flashlight & tilt glare!)
  float foilEnergy = (0.24 + 0.76 * diffBand) * (0.45 + 0.85 * cone) * uFoil;
  float reliefBoost = 0.30 + 0.85 * goldMask + 0.75 * jadeMask + 0.95 * bevelSlope;
  lit += rainbow * etchPattern * reliefBoost * foilEnergy * 0.24;

  // Extra razor-sharp iridescent fire right on normal-lit carved bevel ridges!
  lit += rainbow * pow(NdotH, 16.0) * (bevelSlope * 0.85 + goldMask * 0.55) * (0.45 + 0.95 * cone) * 0.42 * uFoil;

  // Warm breathing aura inside the 4 jade-gold consommé bowls
  float pulse = 0.92 + 0.12 * sin(uTime * 2.8 - vUv.y * 7.0);
  lit += vec3(0.45, 0.28, 0.05) * brothGlow * 0.26 * pulse;

  gl_FragColor = vec4(lit, base.a);
  #include <colorspace_fragment>
}
`;

// L3 INDIVIDUAL CAT LAYER — SMOOTH PILLOWY BODY RELIEF + SOFT DIRECTIONAL FUR RIM LIGHT (ZERO PLASTIC!)
const CAT_RELIEF_VERT = /* glsl */ `
varying vec2 vUv;
varying vec3 vLocalPos;
uniform sampler2D tDepth;
uniform float uRelief;
void main() {
  vUv = uv;
  float d = texture2D(tDepth, uv).r;
  vec3 p = position;
  p.z += d * 0.16 * uRelief;
  vLocalPos = p;
  gl_Position = projectionMatrix * modelViewMatrix * vec4(p, 1.0);
}
`;

const CAT_FUR_FRAG = /* glsl */ `
precision highp float;
varying vec2 vUv;
varying vec3 vLocalPos;
uniform sampler2D tCat;
uniform vec3 uLightPos;
uniform float uTime;

void main() {
  vec4 c = texture2D(tCat, vUv);
  if (c.a < 0.03) discard;

  // Flashlight warm-neutral soft diffuse modulation (keeps 100% real fur crispness, ZERO plastic specular!)
  float distXY = length(uLightPos.xy - vLocalPos.xy);
  float spot = exp(-pow(distXY / 3.8, 2.0));
  vec3 col = c.rgb * (0.86 + 0.22 * spot);

  // Delicate fluffy fur rim-light kiss on the silhouette boundary facing the flashlight!
  float rimEdge = smoothstep(0.05, 0.42, c.a) * (1.0 - smoothstep(0.42, 0.96, c.a));
  vec3 rimTint = mix(vec3(0.65, 0.88, 1.0), vec3(1.0, 0.92, 0.76), spot);
  col += rimTint * rimEdge * (0.14 + 0.28 * spot);

  gl_FragColor = vec4(col, c.a);
  #include <colorspace_fragment>
}
`;

// L5 POP-OUT 24K GOLD IMPERIAL CORNER BRACKETS & HOLOGRAPHIC CHARMS (NORMAL-LIT + PRISMATIC RIM!)
const GANTRY_PBR_FRAG = /* glsl */ `
precision highp float;
varying vec2 vUv;
varying vec3 vLocalPos;
uniform sampler2D tAlbedo;
uniform sampler2D tNormal;
uniform vec3 uLightPos;
uniform vec3 uViewDir;
uniform float uTime;
uniform float uFoil;

vec3 spectrum(float t) { return 0.55 + 0.45 * cos(6.28318 * (t + vec3(0.0, 0.33, 0.67))); }

void main() {
  vec4 base = texture2D(tAlbedo, vUv);
  if (base.a < 0.03) discard;
  vec3 albedo = base.rgb;

  vec3 nTex = texture2D(tNormal, vUv).rgb * 2.0 - 1.0;
  vec3 N = normalize(vec3(nTex.x * 1.45, nTex.y * 1.45, max(nTex.z, 0.25)));
  vec3 L = normalize(uLightPos - vLocalPos);
  vec3 V = normalize(uViewDir);
  vec3 H = normalize(L + V);

  float cone = exp(-pow(length(uLightPos.xy - vLocalPos.xy) / 4.0, 2.0));
  float NdotL = max(dot(N, L), 0.0);
  float NdotH = max(dot(N, H), 0.0);
  float spec = pow(NdotH, 32.0);
  vec3 prism = spectrum(vUv.x * 1.2 - vUv.y * 0.9 + uViewDir.x * 2.6 + N.x);

  vec3 col = albedo * (0.72 + 0.52 * NdotL * (0.45 + 0.85 * cone));
  col += mix(vec3(1.0, 0.92, 0.60), prism, 0.48) * spec * (0.55 + 1.15 * cone) * (0.8 + 0.3 * uFoil);

  gl_FragColor = vec4(col, base.a);
  #include <colorspace_fragment>
}
`;

// === POKEMON SECRET-RARE / COSMOS / RADIANT MULTI-PATTERN HOLOGRAPHY (BEHIND CATS, FULL BLAST!) ===
const ORBITAL_FOIL_FRAG = /* glsl */ `
precision highp float;
varying vec2 vUv;
varying vec3 vLocalPos;
uniform float uTime;
uniform float uFoil;
uniform vec3 uViewDir;
uniform vec3 uLightPos;

float hash(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453123); }
vec2 hash2(vec2 p) { return vec2(hash(p), hash(p + vec2(41.7, 19.3))); }
float noise(vec2 p) {
  vec2 i = floor(p), f = fract(p);
  f = f * f * (3.0 - 2.0 * f);
  return mix(
    mix(hash(i), hash(i + vec2(1.0, 0.0)), f.x),
    mix(hash(i + vec2(0.0, 1.0)), hash(i + vec2(1.0, 1.0)), f.x),
    f.y
  );
}
vec3 spectrum(float t) { return 0.54 + 0.46 * cos(6.28318 * (t + vec3(0.0, 0.33, 0.67))); }

void main() {
  if (uFoil < 0.01) discard;

  float flashSpot = exp(-pow(length(uLightPos.xy - vLocalPos.xy) / 3.8, 2.0));

  // 1. BOLD POKEMON VMAX / SECRET-RARE DUAL-WAVE PRISMATIC RAINBOW SWEEP + DIAMOND WEAVE!
  float n = noise(vUv * 2.4 + uViewDir.xy * 1.9);
  float phaseA = (vUv.x * 0.92 - vUv.y * 0.68 + uViewDir.x * 2.4 + uViewDir.y * 0.9) * 2.6 + n * 1.8;
  float phaseB = (vUv.x * 0.62 + vUv.y * 0.95 - uViewDir.x * 2.1 + uViewDir.y * 1.1) * 2.2 - n * 1.4;
  float bandA = pow(0.5 + 0.5 * sin(phaseA * 3.14159), 4.5);
  float bandB = pow(0.5 + 0.5 * sin(phaseB * 3.14159), 6.0) * 0.72;

  // Crisp Geometric Diamond-Foil Etch Pattern (classic Japanese SR/UR foil texture!)
  vec2 dUv = vUv * vec2(28.0, 38.0);
  float diag1 = abs(fract(dUv.x + dUv.y) - 0.5);
  float diag2 = abs(fract(dUv.x - dUv.y) - 0.5);
  float diamondEtch = smoothstep(0.08, 0.0, min(diag1, diag2)) * 0.65 + 0.35;
  // Fine micro-diffraction lines inside the rainbow beams
  float microLine = 0.65 + 0.35 * sin((vUv.x * 1.1 - vUv.y * 0.8) * 260.0 + uViewDir.x * 20.0);

  vec3 prismA = spectrum(phaseA * 0.55 + uViewDir.x * 0.5);
  vec3 prismB = spectrum(phaseB * 0.62 - uViewDir.y * 0.5 + 0.42);
  vec3 rainbowSweep = (prismA * bandA + prismB * bandB) * diamondEtch * microLine * (0.14 + 0.16 * flashSpot);

  // 2. POKEMON COSMOS HOLO: MULTI-SCALE LUMINOUS ORBS, CONCENTRIC RAINBOW RINGS & CRISP CROSS-FLARES!
  vec3 cosmosCol = vec3(0.0);
  // Layer 2a: Large luminous Cosmos Holo Orbs & Rainbow Rings (classic Pokemon Base/Neo Cosmos Holo!)
  vec2 g1 = vUv * vec2(7.5, 10.0);
  vec2 id1 = floor(g1), f1 = fract(g1) - 0.5;
  vec2 rnd1 = hash2(id1);
  vec2 c1 = (rnd1 - 0.5) * 0.52;
  float d1 = length(f1 - c1);
  float blink1 = pow(0.5 + 0.5 * sin(uViewDir.x * 11.0 + uViewDir.y * 8.0 + rnd1.x * 28.0 + uTime * 1.1), 3.6);
  float orb1 = smoothstep(0.26, 0.04, d1) * 0.36;
  float ring1 = exp(-pow((d1 - 0.22) * 24.0, 2.0)) * 0.55;
  vec3 orbTint1 = spectrum(rnd1.y + uViewDir.x * 0.9 + d1 * 1.4);
  cosmosCol += orbTint1 * (orb1 + ring1) * blink1 * step(0.45, rnd1.x) * (0.35 + 0.55 * flashSpot);

  // Layer 2b: Medium Cosmos Bubbles & Radiant 4-Point Diamond Cross-Flares!
  vec2 g2 = vUv * vec2(17.0, 23.0);
  vec2 id2 = floor(g2), f2 = fract(g2) - 0.5;
  vec2 rnd2 = hash2(id2 + 13.7);
  vec2 c2 = (rnd2 - 0.5) * 0.45;
  vec2 p2 = f2 - c2;
  float d2 = length(p2);
  float blink2 = pow(0.5 + 0.5 * sin(uViewDir.x * 18.0 - uViewDir.y * 12.0 + rnd2.x * 41.0 + uTime * 1.6), 5.0);
  float core2 = 1.0 - smoothstep(0.02, 0.14, d2);
  float cross2 = (1.0 - smoothstep(0.008, 0.036, min(abs(p2.x), abs(p2.y))))
               * (1.0 - smoothstep(0.08, 0.34, max(abs(p2.x), abs(p2.y))));
  float diagStar2 = (1.0 - smoothstep(0.008, 0.032, min(abs(p2.x + p2.y), abs(p2.x - p2.y)) * 0.707))
                  * (1.0 - smoothstep(0.06, 0.24, d2));
  float flare2 = max(core2, max(cross2 * 0.95, diagStar2 * 0.65)) * blink2 * step(0.66, rnd2.x);
  vec3 flareTint2 = mix(vec3(1.0, 0.96, 0.85), spectrum(rnd2.y + uViewDir.x * 1.2), 0.72);
  cosmosCol += flareTint2 * flare2 * (0.48 + 0.55 * flashSpot);

  // Layer 2c: Fine glittering holo micro-sparks
  vec2 g3 = vUv * vec2(74.0, 98.0);
  vec2 id3 = floor(g3), f3 = fract(g3) - 0.5;
  float s3 = hash(id3 + 7.1);
  float spark3 = (1.0 - smoothstep(0.02, 0.18, length(f3))) * step(0.935, s3)
               * pow(0.5 + 0.5 * sin(uViewDir.x * 28.0 + s3 * 55.0 + uTime * 2.2), 6.0);
  cosmosCol += spectrum(s3 * 2.5 + uViewDir.x) * spark3 * 0.55;

  vec3 col = (rainbowSweep + cosmosCol) * uFoil;
  float mx = max(col.r, max(col.g, col.b));
  if (mx < 0.003) discard;
  gl_FragColor = vec4(col, clamp(mx * 2.4, 0.0, 1.0));
  #include <colorspace_fragment>
}
`;

// === AUTHENTIC POKEMON FULL-CARD LAMINATED HOLO OVERLAY (SWEEPS CLEANLY OVER THE 4 CATS TOO!) ===
// ZERO static muddy grey noise! Crystal transparent outside the moving glare band, while sweeping
// vibrant translucent Pokemon rainbow foil, fine etched diffraction lines, glossy clearcoat glare,
// and sparse twinkling cosmos holo sparkles smoothly across BOTH the 4 real cats AND the terrace!
const CLEARCOAT_FRAG = /* glsl */ `
precision highp float;
varying vec2 vUv;
varying vec3 vLocalPos;
uniform float uTime;
uniform float uFoil;
uniform vec3 uViewDir;
uniform vec3 uLightPos;

float hash(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453123); }
vec2 hash2(vec2 p) { return vec2(hash(p), hash(p + vec2(37.1, 17.9))); }
vec3 spectrum(float t) { return 0.54 + 0.46 * cos(6.28318 * (t + vec3(0.0, 0.33, 0.67))); }

void main() {
  if (uFoil < 0.01) discard;

  // 1. Classic poke-holo Diagonal Rainbow Foil Glare Sheet sweeping across the ENTIRE card (including cats!)
  float diag = vUv.x * 0.82 - vUv.y * 0.56 + uViewDir.x * 1.55 + uViewDir.y * 0.52;
  float beamMain = exp(-pow((diag - 0.08) * 5.2, 2.0));
  float beamSub  = exp(-pow((diag + 0.34) * 8.5, 2.0)) * 0.55;
  float flashCone = exp(-pow(length(uLightPos.xy - vLocalPos.xy) / 3.0, 2.0));

  // Crisp fine Japanese SAR/UR diagonal holographic diffraction ridges (ONLY visible inside the moving light sweep!)
  float fineLinesA = 0.55 + 0.45 * sin((vUv.x * 0.95 + vUv.y * 1.15) * 195.0 + uViewDir.x * 16.0);
  float fineLinesB = 0.55 + 0.45 * sin((vUv.x * 0.95 - vUv.y * 1.15) * 195.0 - uViewDir.y * 16.0);
  float foilGrain = mix(fineLinesA, fineLinesB, 0.5);

  vec3 prism = spectrum(diag * 1.65 + uViewDir.x * 0.75 + vUv.y * 0.35);
  // Silky translucent rainbow laminate passing right across the cats' fur without EVER muddying or greying it!
  vec3 holoSheet = prism * (beamMain * 0.145 + beamSub * 0.095) * foilGrain;
  // Soft prismatic ring halo tracking the handheld flashlight directly across the card laminate
  vec3 flashHolo = spectrum(length(uLightPos.xy - vLocalPos.xy) * 0.45 + uViewDir.x * 1.1)
                 * flashCone * foilGrain * 0.072;

  // 2. Razor-sharp white-gold physical trading-card laminate gloss reflection
  float glossSharp = exp(-pow((diag - 0.10) * 17.0, 2.0)) * 0.105
                   + exp(-pow((diag + 0.32) * 28.0, 2.0)) * 0.048;
  vec3 glossCol = vec3(1.0, 0.98, 0.94) * glossSharp;

  // 3. Tasteful sparse over-card Cosmos Holo Orbs & Crisp 4-Point Cross-Flares (catching the moving sweep!)
  vec2 g = vUv * vec2(12.0, 16.0);
  vec2 id = floor(g), f = fract(g) - 0.5;
  vec2 rnd = hash2(id + 5.3);
  vec2 p = f - (rnd - 0.5) * 0.44;
  float d = length(p);
  float sweepGate = clamp(beamMain * 1.2 + beamSub + flashCone * 0.85, 0.18, 1.0);
  float blink = pow(0.5 + 0.5 * sin(uViewDir.x * 16.0 + uViewDir.y * 10.0 + rnd.x * 37.0 + uTime * 1.5), 5.5);
  float ring = exp(-pow((d - 0.19) * 26.0, 2.0)) * 0.32 * step(0.68, rnd.y);
  float star = (1.0 - smoothstep(0.008, 0.030, min(abs(p.x), abs(p.y))))
             * (1.0 - smoothstep(0.07, 0.28, max(abs(p.x), abs(p.y)))) * step(0.76, rnd.x);
  vec3 overSpark = mix(vec3(1.0, 0.98, 0.90), spectrum(rnd.y + uViewDir.x * 1.1), 0.72)
                 * (ring + star) * blink * sweepGate * 0.42;

  vec3 col = (holoSheet + flashHolo + glossCol + overSpark) * uFoil;
  float mx = max(col.r, max(col.g, col.b));
  if (mx < 0.004) discard;
  gl_FragColor = vec4(col, clamp(mx * 2.6, 0.0, 1.0));
  #include <colorspace_fragment>
}
`;

const AR_OVERLAY_FRAG = /* glsl */ `
precision highp float;
varying vec2 vUv;
varying vec3 vLocalPos;
uniform sampler2D tOverlay;
uniform vec3 uLightPos;
void main() {
  vec4 tex = texture2D(tOverlay, vUv);
  if (tex.a < 0.02) discard;
  float spot = exp(-pow(length(uLightPos.xy - vLocalPos.xy) / 3.0, 2.0));
  vec3 col = tex.rgb + vec3(1.0, 0.90, 0.62) * spot * 0.35;
  gl_FragColor = vec4(col, tex.a);
  #include <colorspace_fragment>
}
`;

const BACK_FRAG = /* glsl */ `
precision highp float;
varying vec2 vUv;
uniform sampler2D tBack;
uniform vec3 uViewDir;
void main() {
  vec3 col = texture2D(tBack, vUv).rgb;
  float goldMask = smoothstep(0.32, 0.70, col.r + col.g * 0.5 - col.b * 0.8);
  float sweep = pow(max(0.0, sin((vUv.x * 1.0 - vUv.y * 0.6 + uViewDir.x * 2.0) * 6.28318)), 10.0);
  col += vec3(0.96, 0.84, 0.50) * goldMask * sweep * 0.48;
  gl_FragColor = vec4(col, 1.0);
  #include <colorspace_fragment>
}
`;

export class OrbitalCardStage {
  constructor(container, assetBase, cardName = '干饭四天王', options = {}) {
    this.container = container;
    this.assetBase = assetBase.endsWith('/') ? assetBase : assetBase + '/';
    this.cardName = cardName;
    this.catFiles = Array.isArray(options.cats) && options.cats.length
      ? options.cats
      : ['cat1_white', 'cat2_blue1', 'cat3_blue2', 'cat4_tabby'];
    this.deckScale = options.deckScale ?? 1.072;
    this.ready = false;
    this.visible = false;

    this.autoPlay = true;
    this.slabEnabled = false;
    this.dragging = false;
    this.hoverActive = false;
    this.lastPtr = { x: 0, y: 0 };

    this.targetAngleDeg = -14;
    this.angleDeg = -14;
    this.targetPitchDeg = 5;
    this.pitchDeg = 5;
    this.targetLight = new THREE.Vector3(-1.4, 1.8, 3.1);
    this.curLight = new THREE.Vector3(-1.4, 1.8, 3.1);
    this.autoPhase = 0;

    this.sharedU = {
      uTime: { value: 0 },
      uFoil: { value: 0.90 },
      uRelief: { value: 1.0 },
      uViewDir: { value: new THREE.Vector3(0, 0, 1) },
      uLightPos: { value: new THREE.Vector3(-1.4, 1.8, 3.1) },
    };
  }

  async init() {
    this.renderer = new THREE.WebGLRenderer({
      antialias: true,
      alpha: true,
      stencil: true,
      preserveDrawingBuffer: true,
      powerPreference: 'high-performance',
    });
    this.renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    this.renderer.outputColorSpace = THREE.SRGBColorSpace;
    this.renderer.toneMapping = THREE.NoToneMapping;
    this.container.appendChild(this.renderer.domElement);

    this.scene = new THREE.Scene();
    this.camera = new THREE.PerspectiveCamera(36, 1, 0.1, 100);
    this.camera.position.set(0, 0, 14.2);

    this.scene.add(new THREE.AmbientLight(0xdcebff, 0.75));
    this.flashPoint = new THREE.PointLight(0xfff0d2, 24.0, 26.0, 1.6);
    this.flashPoint.position.set(-1.4, 1.8, 4.2);
    this.scene.add(this.flashPoint);
    const coolRim = new THREE.DirectionalLight(0x70b8ff, 1.4);
    coolRim.position.set(-7, -6, 8);
    this.scene.add(coolRim);

    this.cardRoot = new THREE.Group();
    this.scene.add(this.cardRoot);

    const loader = new THREE.TextureLoader();
    const maxAniso = Math.min(this.renderer.capabilities.getMaxAnisotropy(), 16);
    const loadColor = async (name) => {
      const t = await loader.loadAsync(this.assetBase + name);
      t.colorSpace = THREE.SRGBColorSpace;
      t.anisotropy = maxAniso;
      return t;
    };
    const loadData = async (name) => {
      const t = await loader.loadAsync(this.assetBase + name);
      t.colorSpace = THREE.NoColorSpace;
      t.anisotropy = maxAniso;
      return t;
    };

    const baseAssets = await Promise.all([
      loadColor('l1_space.png'),
      loadColor('l2_deck.png'),
      loadData('l2_deck_normal.png'),
      loadColor('l5_fg_gantry.png'),
      loadData('l5_fg_normal.png'),
      loadColor('ar_overlay.png'),
      loadColor('card_back.png'),
    ]);
    const [spaceT, deckT, deckNormT, fgT, fgNormT, arT, backT] = baseAssets;

    const loadedCats = await Promise.all(
      this.catFiles.map(async (stem) => {
        const [tex, depth, shadow] = await Promise.all([
          loadColor(`${stem}.png`),
          loadData(`${stem}_depth.png`),
          loadColor(`${stem}_shadow.png`),
        ]);
        return { tex, depth, shadow };
      })
    );

    const portalStencil = {
      stencilWrite: true,
      stencilRef: 1,
      stencilFunc: THREE.EqualStencilFunc,
      stencilFail: THREE.KeepStencilOp,
      stencilZFail: THREE.KeepStencilOp,
      stencilZPass: THREE.KeepStencilOp,
    };

    const planeGeom = new THREE.PlaneGeometry(CARD_W, CARD_H);
    const catReliefGeom = new THREE.PlaneGeometry(CARD_W, CARD_H, 48, 64);

    // 0. Stencil Portal Window Mask
    const portalMask = new THREE.Mesh(
      makeRoundedPlaneGeom(INNER_W, INNER_H, INNER_R),
      new THREE.MeshBasicMaterial({
        colorWrite: false, depthWrite: false, stencilWrite: true, stencilRef: 1,
        stencilFunc: THREE.AlwaysStencilFunc, stencilZPass: THREE.ReplaceStencilOp,
      })
    );
    portalMask.position.z = 0.02;
    portalMask.renderOrder = 1;
    this.cardRoot.add(portalMask);

    // 1. L1 Deep Space Starfield & Orbital Megastructure (z = -1.65, visible through top/bottom steel trusses!)
    const spaceMesh = new THREE.Mesh(
      planeGeom,
      new THREE.ShaderMaterial({
        uniforms: { ...this.sharedU, tSpace: { value: spaceT } },
        vertexShader: POS_VERT, fragmentShader: SPACE_FRAG, depthWrite: false, ...portalStencil,
      })
    );
    spaceMesh.position.z = -1.65;
    spaceMesh.scale.setScalar(1.55);
    spaceMesh.renderOrder = 2;
    this.cardRoot.add(spaceMesh);

    // 2. L2 Royal Cobalt-Gold 4-Bay Orbital Docking Deck + 1:1 Normal Map Flashlight PBR (z = -0.62)
    // Scale 1.072 matches camera perspective at z=-0.62 so BAY01..BAY04 stay 1:1 locked to the 4 cats' heads!
    const deckMesh = new THREE.Mesh(
      planeGeom,
      new THREE.ShaderMaterial({
        uniforms: { ...this.sharedU, tAlbedo: { value: deckT }, tNormal: { value: deckNormT } },
        vertexShader: POS_VERT, fragmentShader: DECK_PBR_FRAG, transparent: true, depthWrite: false, ...portalStencil,
      })
    );
    deckMesh.position.z = -0.62;
    deckMesh.scale.setScalar(this.deckScale);
    deckMesh.renderOrder = 3;
    this.cardRoot.add(deckMesh);

    // 3. Restrained Starlight Foil behind the cats
    const foilMesh = new THREE.Mesh(
      makeRoundedPlaneGeom(INNER_W, INNER_H, INNER_R),
      new THREE.ShaderMaterial({
        uniforms: { ...this.sharedU },
        vertexShader: POS_VERT, fragmentShader: ORBITAL_FOIL_FRAG, transparent: true, depthWrite: false,
        blending: THREE.AdditiveBlending, ...portalStencil,
      })
    );
    foilMesh.position.z = -0.18;
    foilMesh.renderOrder = 4;
    this.cardRoot.add(foilMesh);

    // 4. INDEPENDENT STAGGERED REAL CAT Z-LAYERS! (Works cleanly for 1-pet hero OR N-pet multi-pet Z-stack!)
    const nCats = loadedCats.length;
    const catDefs = loadedCats.map((c, idx) => ({
      tex: c.tex,
      depth: c.depth,
      shadow: c.shadow,
      zCat: nCats === 1 ? 0.16 : 0.04 + idx * 0.10,
      zSh: nCats === 1 ? -0.20 : -0.26 + idx * 0.04,
      order: 10 + idx * 2,
    }));
    for (const cd of catDefs) {
      const shMesh = new THREE.Mesh(
        planeGeom,
        new THREE.MeshBasicMaterial({ map: cd.shadow, transparent: true, depthWrite: false, ...portalStencil })
      );
      shMesh.position.z = cd.zSh;
      shMesh.renderOrder = 5;
      this.cardRoot.add(shMesh);

      const cMesh = new THREE.Mesh(
        catReliefGeom,
        new THREE.ShaderMaterial({
          uniforms: { ...this.sharedU, tCat: { value: cd.tex }, tDepth: { value: cd.depth } },
          vertexShader: CAT_RELIEF_VERT, fragmentShader: CAT_FUR_FRAG, transparent: true, depthWrite: false,
        })
      );
      cMesh.position.z = cd.zCat;
      cMesh.renderOrder = cd.order;
      this.cardRoot.add(cMesh);
    }

    // 5. Sleek Titanium-Gold Metallic Bezel
    this.cardRoot.add(makeTitaniumBezelFrame());

    // 6. Restrained AR Card Title (`干饭四天王`) + Razor-Thin Glossy Trading-Card Clearcoat Glint
    const arMesh = new THREE.Mesh(
      makeRoundedPlaneGeom(CARD_W, CARD_H, CARD_R),
      new THREE.ShaderMaterial({
        uniforms: { ...this.sharedU, tOverlay: { value: arT } },
        vertexShader: POS_VERT, fragmentShader: AR_OVERLAY_FRAG, transparent: true, depthWrite: false,
      })
    );
    arMesh.position.z = 0.06;
    arMesh.renderOrder = 19;
    this.cardRoot.add(arMesh);

    const clearcoatMesh = new THREE.Mesh(
      makeRoundedPlaneGeom(CARD_W, CARD_H, CARD_R),
      new THREE.ShaderMaterial({
        uniforms: { ...this.sharedU },
        vertexShader: POS_VERT, fragmentShader: CLEARCOAT_FRAG, transparent: true, depthWrite: false,
        blending: THREE.AdditiveBlending, ...portalStencil,
      })
    );
    clearcoatMesh.position.z = 0.36;
    clearcoatMesh.renderOrder = 20;
    this.cardRoot.add(clearcoatMesh);

    // 7. L5 POP-OUT MECHANICAL SCANNER GANTRY ARMS + HOLO FISH TELEMETRY
    // Intentional rounded corner armor break-out past the metallic card rim (zero square photo cutoff!)
    this.fgMesh = new THREE.Mesh(
      makeRoundedPlaneGeom(CARD_W, CARD_H, CARD_R * 1.08),
      new THREE.ShaderMaterial({
        uniforms: { ...this.sharedU, tAlbedo: { value: fgT }, tNormal: { value: fgNormT } },
        vertexShader: POS_VERT, fragmentShader: GANTRY_PBR_FRAG, transparent: true, depthWrite: false,
      })
    );
    this.fgMesh.position.z = 0.48;
    this.fgMesh.scale.setScalar(1.045);
    this.fgMesh.renderOrder = 21;
    this.cardRoot.add(this.fgMesh);

    // 8. Archival Card Back
    const backMesh = new THREE.Mesh(
      makeRoundedPlaneGeom(CARD_W - 0.04, CARD_H - 0.04, CARD_R - 0.02),
      new THREE.ShaderMaterial({
        uniforms: { ...this.sharedU, tBack: { value: backT } },
        vertexShader: POS_VERT, fragmentShader: BACK_FRAG,
      })
    );
    backMesh.position.z = -0.095;
    backMesh.rotation.y = Math.PI;
    backMesh.renderOrder = 8;
    this.cardRoot.add(backMesh);

    this.slabGroup = makeAcrylicSlab(this.cardName, this.sharedU);
    this.cardRoot.add(this.slabGroup);

    this.bindPointer();
    new ResizeObserver(() => this.resize()).observe(this.container);
    this.resize();
    this.ready = true;
    this.startLoop();
  }

  bindPointer() {
    const el = this.renderer.domElement;
    el.addEventListener('pointerdown', (e) => {
      if (e.button !== 0) return;
      this.dragging = true;
      this.autoPlay = false;
      this.lastPtr.x = e.clientX;
      this.lastPtr.y = e.clientY;
      el.setPointerCapture(e.pointerId);
    });
    el.addEventListener('pointermove', (e) => {
      const rect = el.getBoundingClientRect();
      const nx = ((e.clientX - rect.left) / rect.width) * 2 - 1;
      const ny = -(((e.clientY - rect.top) / rect.height) * 2 - 1);
      // Real-time handheld flashlight tracks cursor directly across the titanium deck!
      this.targetLight.set(nx * 3.4, ny * 4.2, 3.0);

      if (this.dragging) {
        this.targetAngleDeg = THREE.MathUtils.clamp(this.targetAngleDeg + (e.clientX - this.lastPtr.x) * 0.24, -26, 26);
        this.targetPitchDeg = THREE.MathUtils.clamp(this.targetPitchDeg + (e.clientY - this.lastPtr.y) * 0.14, -16, 16);
        this.lastPtr.x = e.clientX;
        this.lastPtr.y = e.clientY;
      } else if (!this.autoPlay && this.hoverActive) {
        this.targetAngleDeg = THREE.MathUtils.clamp(nx * 20.0, -24, 24);
        this.targetPitchDeg = THREE.MathUtils.clamp(-ny * 12.0, -15, 15);
      }
    });
    el.addEventListener('pointerup', () => { this.dragging = false; });
    el.addEventListener('pointercancel', () => { this.dragging = false; });
    el.addEventListener('pointerenter', () => { this.hoverActive = true; });
    el.addEventListener('pointerleave', () => { this.hoverActive = false; });
  }

  setSlab(on) {
    this.slabEnabled = Boolean(on);
    this.slabGroup.visible = this.slabEnabled;
    if (this.slabEnabled) {
      this.fgMesh.position.z = 0.28;
      this.fgMesh.scale.setScalar(0.95);
    } else {
      this.fgMesh.position.z = 0.48;
      this.fgMesh.scale.setScalar(1.045);
    }
    this.resize();
  }

  setTilt(angleDeg, pitchDeg = 4, instant = false) {
    this.autoPlay = false;
    this.targetAngleDeg = angleDeg;
    this.targetPitchDeg = pitchDeg;
    if (instant) {
      this.angleDeg = angleDeg;
      this.pitchDeg = pitchDeg;
    }
  }

  setFlashlight(lx, ly, instant = false) {
    this.autoPlay = false;
    this.targetLight.set(lx, ly, 3.0);
    if (instant) this.curLight.set(lx, ly, 3.0);
  }

  resize() {
    if (!this.renderer) return;
    const w = this.container.clientWidth || window.innerWidth;
    const h = this.container.clientHeight || window.innerHeight;
    if (w < 10 || h < 10) return;
    this.renderer.setSize(w, h);
    this.camera.aspect = w / h;
    const targetVisH = this.slabEnabled ? 12.5 : 10.1;
    const targetVisW = this.slabEnabled ? 8.8 : 7.4;
    const distH = (targetVisH / 2) / Math.tan(THREE.MathUtils.degToRad(this.camera.fov / 2));
    const distW = (targetVisW / 2) / (Math.tan(THREE.MathUtils.degToRad(this.camera.fov / 2)) * this.camera.aspect);
    this.camera.position.z = Math.max(distH, distW);
    this.camera.position.y = this.slabEnabled ? 0.32 : 0.04;
    this.camera.updateProjectionMatrix();
  }

  startLoop() {
    const invMat = new THREE.Matrix4();
    const camLocal = new THREE.Vector3();
    let lastTs = performance.now();

    this.renderer.setAnimationLoop((now) => {
      const dt = Math.min(0.05, (now - lastTs) / 1000);
      lastTs = now;
      if (!this.visible) return;

      const tSec = now / 1000;
      this.sharedU.uTime.value = tSec;

      if (this.autoPlay && !this.dragging) {
        this.autoPhase += dt * 0.72;
        this.targetAngleDeg = Math.sin(this.autoPhase) * 19.0;
        this.targetPitchDeg = Math.cos(this.autoPhase * 0.8) * 7.0;
        // Dramatic sweeping flashlight beam gliding across all 4 docking bays & beveled titanium deck!
        this.targetLight.set(
          Math.cos(this.autoPhase * 1.15) * 2.8,
          Math.sin(this.autoPhase * 0.92) * 3.4,
          2.9
        );
      }

      const k = 1.0 - Math.exp(-dt * 9.5);
      this.angleDeg = THREE.MathUtils.lerp(this.angleDeg, this.targetAngleDeg, k);
      this.pitchDeg = THREE.MathUtils.lerp(this.pitchDeg, this.targetPitchDeg, k);
      this.curLight.lerp(this.targetLight, 1.0 - Math.exp(-dt * 12.0));

      this.sharedU.uLightPos.value.copy(this.curLight);
      this.flashPoint.position.set(this.curLight.x, this.curLight.y, 4.2);

      this.cardRoot.rotation.set(
        THREE.MathUtils.degToRad(this.pitchDeg),
        THREE.MathUtils.degToRad(this.angleDeg),
        0
      );
      this.cardRoot.updateMatrixWorld(true);

      invMat.copy(this.cardRoot.matrixWorld).invert();
      camLocal.copy(this.camera.position).applyMatrix4(invMat).normalize();
      this.sharedU.uViewDir.value.copy(camLocal);

      this.renderer.render(this.scene, this.camera);
    });
  }
}
