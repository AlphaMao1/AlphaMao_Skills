import * as THREE from 'three';

// ============================================================================
// REUSABLE GOLD-STANDARD 4x MSAA 6-LAYER TRUE-3D HOLOGRAPHIC CARD ENGINE
//   - Zero-blur native WebGL2 MSAA + Stencil Portal (ZERO EffectComposer fog!)
//   - Sleek thin brushed champagne-gold beveled metallic rim (ZERO deep walls!)
//   - 6 separated physical Z-planes:
//       L1 Sky (-1.65) -> L2 Hard-Edged Landmarks (-0.92) -> L3 Cloud/Aura (-0.40/-0.24)
//       -> Luxury Restrained Prism Ribbon + Pinpoint 4-Point Cross-Stars (-0.05)
//       -> L4 5-Frame Crisp Lenticular Real Pet (+0.18)
//       -> L5 Pop-Out Foreground Elements (+0.46/+0.52)
//   - Optional Crystal-Clear Magnetic Acrylic Grading Slab (GEM MT 10)
// ============================================================================

const CARD_W = 6.0;
const CARD_H = 8.0;
const CARD_R = 0.28;
const BORDER_T = 0.14;
const INNER_W = CARD_W - BORDER_T * 2;
const INNER_H = CARD_H - BORDER_T * 2;
const INNER_R = CARD_R - 0.07;

const Z_BASE = {
  sky: -1.65,
  shrine: -0.92,
  cushion: -0.40,
  lightning: -0.24,
  foil: -0.05,
  shadow: -0.02,
  arText: 0.06,
  clearcoat: 0.08,
  cat: 0.18,
  sakura: 0.46,
  rocks: 0.46,
  breath: 0.52,
};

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

function makeMetallicBezelFrame() {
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
  const goldMat = new THREE.MeshStandardMaterial({
    color: 0xe7c882,
    metalness: 0.90,
    roughness: 0.22,
  });
  const bezelMesh = new THREE.Mesh(frameGeom, goldMat);
  bezelMesh.renderOrder = 8;
  group.add(bezelMesh);

  const backCoreGeom = makeRoundedPlaneGeom(CARD_W - 0.03, CARD_H - 0.03, CARD_R - 0.02);
  const coreMesh = new THREE.Mesh(
    backCoreGeom,
    new THREE.MeshStandardMaterial({ color: 0x141320, metalness: 0.45, roughness: 0.55, side: THREE.BackSide })
  );
  coreMesh.position.z = -0.078;
  group.add(coreMesh);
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
      color: 0xeef6ff,
      transparent: true,
      opacity: 0.24,
      roughness: 0.07,
      metalness: 0.05,
      reflectivity: 1.0,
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
    new THREE.LineBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0.44 })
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

  // Clean restrained grading header (zero noisy marketing clutter!)
  const c = document.createElement('canvas');
  c.width = 1024;
  c.height = 188;
  const ctx = c.getContext('2d');
  ctx.fillStyle = '#13121d';
  ctx.fillRect(0, 0, 1024, 188);
  ctx.strokeStyle = '#e7c67c';
  ctx.lineWidth = 5;
  ctx.strokeRect(10, 10, 1004, 168);

  ctx.fillStyle = '#fff9ee';
  ctx.font = '700 58px "Noto Serif SC", "Microsoft YaHei", serif';
  ctx.fillText(cardName || '哈欠惊雷', 46, 118);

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

  const glassMesh = new THREE.Mesh(
    makeRoundedPlaneGeom(sw - 0.14, sh - 0.14, sr - 0.04),
    new THREE.ShaderMaterial({
      uniforms: { uViewDir: sharedU.uViewDir },
      transparent: true,
      depthWrite: false,
      blending: THREE.AdditiveBlending,
      vertexShader: `varying vec2 vUv; void main() { vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }`,
      fragmentShader: `
        precision highp float;
        varying vec2 vUv;
        uniform vec3 uViewDir;
        void main() {
          float d = vUv.x * 0.85 - vUv.y * 0.55 + uViewDir.x * 1.15;
          float b1 = exp(-pow((d - 0.16) * 16.0, 2.0)) * 0.045;
          float b2 = exp(-pow((d + 0.24) * 28.0, 2.0)) * 0.022;
          vec3 col = vec3(0.92, 0.96, 1.0) * (b1 + b2);
          float a = clamp(max(col.r, max(col.g, col.b)) * 3.0, 0.0, 1.0);
          if (a < 0.008) discard;
          gl_FragColor = vec4(col, a);
        }
      `,
    })
  );
  glassMesh.position.set(0, offsetY, 0.50);
  glassMesh.renderOrder = 30;
  g.add(glassMesh);

  g.visible = false;
  return g;
}

const BASE_VERT = /* glsl */ `
varying vec2 vUv;
varying vec3 vLocalPos;
void main() {
  vUv = uv;
  vLocalPos = position;
  gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
}
`;

const SKY_FRAG = /* glsl */ `
precision highp float;
varying vec2 vUv;
uniform sampler2D tSun;
uniform sampler2D tStorm;
uniform float uProgress;
void main() {
  float w = smoothstep(0.18, 0.82, uProgress);
  vec3 col = mix(texture2D(tSun, vUv).rgb, texture2D(tStorm, vUv).rgb, w);
  gl_FragColor = vec4(col, 1.0);
  #include <colorspace_fragment>
}
`;

const SHRINE_FRAG = /* glsl */ `
precision highp float;
varying vec2 vUv;
varying vec3 vLocalPos;
uniform sampler2D tSun;
uniform sampler2D tStorm;
uniform sampler2D tNormal;
uniform float uProgress;
uniform float uTime;
uniform float uFoil;
uniform vec3 uViewDir;
uniform vec3 uLightPos;

vec3 spectrum(float t) { return 0.54 + 0.46 * cos(6.28318 * (t + vec3(0.0, 0.33, 0.67))); }

void main() {
  float w = smoothstep(0.20, 0.80, uProgress);
  vec4 cSun = texture2D(tSun, vUv);
  vec4 cSt = texture2D(tStorm, vUv);
  float a = mix(cSun.a, cSt.a, w);
  if (a < 0.025) discard;
  vec3 premul = mix(cSun.rgb * cSun.a, cSt.rgb * cSt.a, w);
  vec3 col = premul / max(a, 0.001);

  // Decode 1:1 NB3 Tangent-Space Normal Map for real-time 3D relief lighting on Torii, Pagoda & floating rocks!
  vec3 nTex = texture2D(tNormal, vUv).rgb * 2.0 - 1.0;
  vec3 N = normalize(vec3(nTex.x * 1.45, nTex.y * 1.45, max(nTex.z, 0.25)));
  float bevelSlope = clamp(length(N.xy) * 1.5, 0.0, 1.0);

  vec3 L = normalize(uLightPos - vLocalPos);
  vec3 V = normalize(uViewDir);
  vec3 H = normalize(L + V);
  float cone = exp(-pow(length(uLightPos.xy - vLocalPos.xy) / 3.8, 2.0));
  float NdotL = max(dot(N, L), 0.0);
  float NdotH = max(dot(N, H), 0.0);

  vec3 sunAtmo = vec3(1.00, 0.84, 0.66);
  vec3 stormAtmo = vec3(0.20, 0.16, 0.36);
  float lowerMist = smoothstep(0.76, 0.56, vUv.y) * 0.22;
  col = mix(col, mix(sunAtmo, stormAtmo, w), 0.10 + lowerMist * (1.0 - w * 0.45));

  // Directional normal-mapped relief lighting (warm golden sunset in Sun <-> electric crimson-violet in Storm!)
  col *= 0.84 + 0.30 * NdotL * (0.45 + 0.75 * cone);
  vec3 specCol = mix(vec3(1.0, 0.90, 0.58), vec3(1.0, 0.46, 0.78), w);
  vec3 prism = spectrum(vUv.x * 1.4 - vUv.y * 0.9 + uViewDir.x * 2.6 + bevelSlope * 0.6);
  col += mix(specCol, prism, 0.42) * pow(NdotH, 26.0) * (0.35 + 0.95 * bevelSlope) * (0.40 + 0.85 * cone) * uFoil;

  float glowMask = smoothstep(0.68, 0.96, max(cSt.r, max(cSt.g, cSt.b))) * w;
  col += vec3(1.0, 0.78, 0.34) * glowMask * (0.18 + 0.16 * sin(uTime * 5.2 + vUv.x * 12.0));

  gl_FragColor = vec4(col, a);
  #include <colorspace_fragment>
}
`;

const CUSHION_FRAG = /* glsl */ `
precision highp float;
varying vec2 vUv;
uniform sampler2D tSun;
uniform sampler2D tStorm;
uniform float uProgress;
void main() {
  float w = smoothstep(0.18, 0.82, uProgress);
  vec4 c = mix(texture2D(tSun, vUv), texture2D(tStorm, vUv), w);
  if (c.a < 0.02) discard;
  gl_FragColor = c;
  #include <colorspace_fragment>
}
`;

const LIGHTNING_FRAG = /* glsl */ `
precision highp float;
varying vec2 vUv;
uniform sampler2D tMid;
uniform float uProgress;
uniform float uTime;
uniform float uFoil;
void main() {
  float vis = smoothstep(0.38, 0.86, uProgress);
  if (vis < 0.01) discard;
  vec3 tex = texture2D(tMid, vUv).rgb;
  if (max(tex.r, max(tex.g, tex.b)) < 0.025) discard;
  float flicker = 0.92 + 0.14 * sin(uTime * 7.5 + vUv.y * 9.0) * sin(uTime * 3.3);
  vec3 col = tex * (1.02 * flicker + 0.12 * uFoil) * vis;
  float a = clamp(max(col.r, max(col.g, col.b)) * 1.6, 0.0, 1.0);
  gl_FragColor = vec4(col, a);
  #include <colorspace_fragment>
}
`;

// === FULL POKEMON SECRET-RARE / COSMOS / RADIANT MULTI-PATTERN HOLOGRAPHY (SUN <-> STORM DUAL-PALETTE!) ===
const FOIL_AND_STARS_FRAG = /* glsl */ `
precision highp float;
varying vec2 vUv;
varying vec3 vLocalPos;
uniform float uProgress;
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
  float stW = smoothstep(0.25, 0.80, uProgress);
  float flashSpot = exp(-pow(length(uLightPos.xy - vLocalPos.xy) / 3.9, 2.0));

  // 1. Dual-Wave Prismatic Rainbow Sweep + 45° Diamond-Weave Etched Foil + Sunburst Micro-Lines
  float n = noise(vUv * 2.2 + uViewDir.xy * 1.9);
  float phaseA = (vUv.x * 0.90 - vUv.y * 0.65 + uViewDir.x * 2.4 + uViewDir.y * 0.85) * 2.5 + n * 1.7;
  float phaseB = (vUv.x * 0.58 + vUv.y * 0.94 - uViewDir.x * 2.0 + uViewDir.y * 1.0) * 2.1 - n * 1.3;
  float bandA = pow(0.5 + 0.5 * sin(phaseA * 3.14159), 5.0);
  float bandB = pow(0.5 + 0.5 * sin(phaseB * 3.14159), 6.5) * 0.68;

  vec2 dUv = vUv * vec2(26.0, 35.0);
  float diag1 = abs(fract(dUv.x + dUv.y) - 0.5);
  float diag2 = abs(fract(dUv.x - dUv.y) - 0.5);
  float diamondEtch = smoothstep(0.08, 0.0, min(diag1, diag2)) * 0.62 + 0.38;
  float microLine = 0.68 + 0.32 * sin((vUv.x * 1.1 - vUv.y * 0.8) * 240.0 + uViewDir.x * 18.0);

  vec3 sunTint = mix(vec3(1.0, 0.84, 0.52), spectrum(phaseA * 0.55 + uViewDir.x * 0.5), 0.72);
  vec3 stormTint = mix(vec3(0.85, 0.32, 1.0), spectrum(phaseA * 0.62 + uViewDir.x * 0.6 + 0.35), 0.80);
  vec3 prismA = mix(sunTint, stormTint, stW);
  vec3 prismB = spectrum(phaseB * 0.60 - uViewDir.y * 0.5 + 0.45);
  // Subtle lower gain on bright sunlit clouds, blazing rich contrast on dark storm clouds!
  float moodGain = mix(0.075, 0.145, stW);
  vec3 rainbowSweep = (prismA * bandA + prismB * bandB) * diamondEtch * microLine * (moodGain + 0.10 * flashSpot);

  // 2. Multi-Scale Pokemon Cosmos Holo Orbs, Concentric Rainbow Rings & Crisp 4/8-Point Diamond Cross-Flares
  vec3 cosmosCol = vec3(0.0);
  vec2 g1 = vUv * vec2(7.5, 10.0);
  vec2 id1 = floor(g1), f1 = fract(g1) - 0.5;
  vec2 rnd1 = hash2(id1);
  float d1 = length(f1 - (rnd1 - 0.5) * 0.52);
  float blink1 = pow(0.5 + 0.5 * sin(uViewDir.x * 11.0 + uViewDir.y * 8.0 + rnd1.x * 28.0 + uTime * 1.1), 3.8);
  float orb1 = smoothstep(0.25, 0.04, d1) * 0.30;
  float ring1 = exp(-pow((d1 - 0.21) * 24.0, 2.0)) * 0.48;
  cosmosCol += spectrum(rnd1.y + uViewDir.x * 0.9 + d1 * 1.3) * (orb1 + ring1) * blink1 * step(0.48, rnd1.x) * mix(0.28, 0.52, stW);

  vec2 g2 = vUv * vec2(17.0, 23.0);
  vec2 id2 = floor(g2), f2 = fract(g2) - 0.5;
  vec2 rnd2 = hash2(id2 + 13.7);
  vec2 p2 = f2 - (rnd2 - 0.5) * 0.45;
  float d2 = length(p2);
  float blink2 = pow(0.5 + 0.5 * sin(uViewDir.x * 18.0 - uViewDir.y * 12.0 + rnd2.x * 41.0 + uTime * 1.6), 5.0);
  float core2 = 1.0 - smoothstep(0.02, 0.14, d2);
  float cross2 = (1.0 - smoothstep(0.008, 0.036, min(abs(p2.x), abs(p2.y))))
               * (1.0 - smoothstep(0.08, 0.34, max(abs(p2.x), abs(p2.y))));
  float flare2 = max(core2, cross2 * 0.95) * blink2 * step(0.68, rnd2.x);
  vec3 flareTint2 = mix(vec3(1.0, 0.95, 0.82), spectrum(rnd2.y + uViewDir.x * 1.1), 0.72);
  cosmosCol += flareTint2 * flare2 * mix(0.38, 0.68, stW);

  vec3 total = (rainbowSweep + cosmosCol) * uFoil;
  float mx = max(total.r, max(total.g, total.b));
  if (mx < 0.003) discard;
  gl_FragColor = vec4(total, clamp(mx * 2.5, 0.0, 1.0));
  #include <colorspace_fragment>
}
`;

const CAT_5FRAME_FRAG = /* glsl */ `
precision highp float;
varying vec2 vUv;
uniform sampler2D tF1, tF2, tF3, tF4, tF5;
uniform float uProgress;
uniform float uFoil;

vec4 sampleFrame(int idx, vec2 uv) {
  if (idx == 0) return texture2D(tF1, uv);
  if (idx == 1) return texture2D(tF2, uv);
  if (idx == 2) return texture2D(tF3, uv);
  if (idx == 3) return texture2D(tF4, uv);
  return texture2D(tF5, uv);
}

void main() {
  float p = clamp(uProgress, 0.0, 1.0) * 4.0;
  int i0 = int(floor(p));
  int i1 = min(i0 + 1, 4);
  float t = smoothstep(0.42, 0.58, fract(p));

  vec4 c0 = sampleFrame(i0, vUv);
  vec4 c1 = sampleFrame(i1, vUv);
  float outA = mix(c0.a, c1.a, t);
  if (outA < 0.025) discard;
  vec3 col = mix(c0.rgb * c0.a, c1.rgb * c1.a, t) / max(outA, 0.001);

  float stormK = smoothstep(0.78, 1.0, uProgress);
  float rimEdge = smoothstep(0.05, 0.40, outA) * (1.0 - smoothstep(0.40, 0.95, outA));
  col += vec3(0.68, 0.88, 1.35) * rimEdge * 0.28 * stormK * uFoil;
  gl_FragColor = vec4(col, outA);
  #include <colorspace_fragment>
}
`;

const SAKURA_FRAG = /* glsl */ `
precision highp float;
varying vec2 vUv;
uniform sampler2D tSakura;
uniform float uProgress;
void main() {
  float vis = 1.0 - smoothstep(0.24, 0.54, uProgress);
  if (vis < 0.01) discard;
  vec4 c = texture2D(tSakura, vUv);
  float a = c.a * vis;
  if (a < 0.025) discard;
  gl_FragColor = vec4(c.rgb, a);
  #include <colorspace_fragment>
}
`;

const ROCKS_FRAG = /* glsl */ `
precision highp float;
varying vec2 vUv;
uniform sampler2D tRocks;
uniform float uProgress;
uniform float uTime;
void main() {
  float vis = smoothstep(0.56, 0.86, uProgress);
  if (vis < 0.01) discard;
  vec4 c = texture2D(tRocks, vUv);
  float a = c.a * vis;
  if (a < 0.025) discard;
  float bright = smoothstep(0.62, 0.95, max(c.r, max(c.g, c.b)));
  float pulse = 1.0 + 0.22 * sin(uTime * 6.5 + vUv.y * 8.0) * bright;
  gl_FragColor = vec4(c.rgb * pulse, a);
  #include <colorspace_fragment>
}
`;

const BREATH_FRAG = /* glsl */ `
precision highp float;
varying vec2 vUv;
uniform sampler2D tBreath;
uniform float uProgress;
uniform float uTime;
uniform float uFoil;
void main() {
  float tb = smoothstep(0.76, 1.0, uProgress);
  if (tb < 0.01) discard;
  vec3 tex = texture2D(tBreath, vUv).rgb;
  vec3 clean = max(tex - vec3(0.035), vec3(0.0)) / 0.965;
  float peak = max(clean.r, max(clean.g, clean.b));
  if (peak < 0.012) discard;

  float reachU = 0.64 + tb * 0.44;
  float shootMask = smoothstep(reachU + 0.08, reachU - 0.08, vUv.x);
  float rightFade = pow(smoothstep(0.996, 0.86, vUv.x), 1.6);
  float vertFade = smoothstep(0.02, 0.12, vUv.y) * smoothstep(0.98, 0.88, vUv.y);
  float flow = 0.92 + 0.16 * sin(vUv.x * 26.0 - uTime * 12.0);

  vec3 col = clean * (0.42 * flow + 0.08 * uFoil) * tb * shootMask * rightFade * vertFade;
  float a = clamp(max(col.r, max(col.g, col.b)) * 1.5, 0.0, 1.0);
  if (a < 0.015) discard;
  gl_FragColor = vec4(col, a);
  #include <colorspace_fragment>
}
`;

const AR_OVERLAY_FRAG = /* glsl */ `
precision highp float;
varying vec2 vUv;
uniform sampler2D tOverlay;
uniform float uFoil;
uniform vec3 uViewDir;
void main() {
  vec4 tex = texture2D(tOverlay, vUv);
  if (tex.a < 0.02) discard;
  float sweep = pow(max(0.0, sin((vUv.x * 1.1 - vUv.y * 0.6 + uViewDir.x * 2.2) * 6.28318)), 10.0);
  vec3 col = tex.rgb + vec3(0.98, 0.86, 0.56) * sweep * 0.36 * uFoil;
  gl_FragColor = vec4(col, tex.a);
  #include <colorspace_fragment>
}
`;

// UNCLIPPED BREAK-FRAME DRAGON-BREATH THUNDER BLAST (BLASTS RIGHT OUT PAST THE GOLDEN CARD BEZEL!)
const THUNDER_POPOUT_FRAG = /* glsl */ `
precision highp float;
varying vec2 vUv;
uniform sampler2D tPop;
uniform float uProgress;
uniform float uTime;
uniform float uFoil;
void main() {
  float tb = smoothstep(0.72, 0.99, uProgress);
  if (tb < 0.01) discard;
  vec3 tex = texture2D(tPop, vUv).rgb;
  vec3 clean = max(tex - vec3(0.03), vec3(0.0)) / 0.97;
  float peak = max(clean.r, max(clean.g, clean.b));
  if (peak < 0.012) discard;

  // Dynamic roaring outward strike sweep from cat's mouth (u=0.22) blasting right past card frame (u=0.95)!
  float reach = 0.25 + tb * 0.82;
  float strike = smoothstep(reach + 0.14, reach - 0.12, vUv.x);
  float crackle = 0.90 + 0.18 * sin(vUv.x * 32.0 - uTime * 16.0) * sin(vUv.y * 18.0 + uTime * 11.0);

  vec3 col = clean * (1.06 * crackle + 0.14 * uFoil) * tb * strike;
  float a = clamp(max(col.r, max(col.g, col.b)) * 1.7, 0.0, 1.0);
  if (a < 0.015) discard;
  gl_FragColor = vec4(col, a);
  #include <colorspace_fragment>
}
`;

// SCULPTED 4-CORNER 24K GOLD CLOUD-DRAGON & THUNDER-FRET BREAK-FRAME BRACKETS (SUN <-> ELECTRIFIED STORM!)
const CORNERS_PBR_FRAG = /* glsl */ `
precision highp float;
varying vec2 vUv;
varying vec3 vLocalPos;
uniform sampler2D tAlbedo;
uniform sampler2D tNormal;
uniform vec3 uLightPos;
uniform vec3 uViewDir;
uniform float uProgress;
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

  float stW = smoothstep(0.35, 0.85, uProgress);
  float cone = exp(-pow(length(uLightPos.xy - vLocalPos.xy) / 4.2, 2.0));
  float NdotL = max(dot(N, L), 0.0);
  float NdotH = max(dot(N, H), 0.0);
  float spec = pow(NdotH, 30.0);

  // Detect ruby-amethyst cabochon gems (high R & B relative to G) -> ignite in storm mode!
  float gemMask = smoothstep(0.10, 0.35, albedo.r - albedo.g) * smoothstep(0.08, 0.35, albedo.b + 0.15 - albedo.g);
  vec3 prism = spectrum(vUv.x * 1.2 - vUv.y * 0.9 + uViewDir.x * 2.6 + N.x);

  vec3 col = albedo * (0.76 + 0.48 * NdotL * (0.45 + 0.80 * cone));
  col += mix(vec3(1.0, 0.90, 0.56), prism, 0.45) * spec * (0.50 + 1.05 * cone) * (0.8 + 0.3 * uFoil);
  // Electrified crimson-violet storm pulse on ruby cabochons & thunder-fret edges!
  float pulse = 0.80 + 0.25 * sin(uTime * 6.5 + vUv.y * 10.0);
  col += vec3(1.0, 0.22, 0.48) * gemMask * stW * 0.65 * pulse;
  col += vec3(0.75, 0.35, 1.0) * pow(1.0 - max(dot(N, V), 0.0), 2.5) * stW * 0.30;

  gl_FragColor = vec4(col, base.a);
  #include <colorspace_fragment>
}
`;

// === AUTHENTIC POKEMON FULL-CARD LAMINATED HOLO OVERLAY (SWEEPS CLEANLY OVER CAT TOO, STENCILED INSIDE BEZEL!) ===
const CLEARCOAT_FRAG = /* glsl */ `
precision highp float;
varying vec2 vUv;
varying vec3 vLocalPos;
uniform float uTime;
uniform float uProgress;
uniform float uFoil;
uniform vec3 uViewDir;
uniform vec3 uLightPos;

float hash(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453123); }
vec2 hash2(vec2 p) { return vec2(hash(p), hash(p + vec2(37.1, 17.9))); }
vec3 spectrum(float t) { return 0.54 + 0.46 * cos(6.28318 * (t + vec3(0.0, 0.33, 0.67))); }

void main() {
  if (uFoil < 0.01) discard;
  float stW = smoothstep(0.25, 0.80, uProgress);

  float diag = vUv.x * 0.82 - vUv.y * 0.56 + uViewDir.x * 1.55 + uViewDir.y * 0.52;
  float beamMain = exp(-pow((diag - 0.08) * 5.4, 2.0));
  float beamSub  = exp(-pow((diag + 0.34) * 8.8, 2.0)) * 0.52;
  float flashCone = exp(-pow(length(uLightPos.xy - vLocalPos.xy) / 3.2, 2.0));

  float fineLinesA = 0.55 + 0.45 * sin((vUv.x * 0.95 + vUv.y * 1.15) * 195.0 + uViewDir.x * 16.0);
  float fineLinesB = 0.55 + 0.45 * sin((vUv.x * 0.95 - vUv.y * 1.15) * 195.0 - uViewDir.y * 16.0);
  float foilGrain = mix(fineLinesA, fineLinesB, 0.5);

  vec3 prism = spectrum(diag * 1.65 + uViewDir.x * 0.75 + vUv.y * 0.35 + stW * 0.25);
  float overGain = mix(0.115, 0.155, stW);
  vec3 holoSheet = prism * (beamMain * overGain + beamSub * overGain * 0.65) * foilGrain;
  vec3 flashHolo = spectrum(length(uLightPos.xy - vLocalPos.xy) * 0.45 + uViewDir.x * 1.1)
                 * flashCone * foilGrain * 0.055;

  float glossSharp = exp(-pow((diag - 0.10) * 17.0, 2.0)) * 0.088
                   + exp(-pow((diag + 0.32) * 28.0, 2.0)) * 0.042;
  vec3 glossCol = vec3(1.0, 0.98, 0.94) * glossSharp;

  vec2 g = vUv * vec2(12.0, 16.0);
  vec2 id = floor(g), f = fract(g) - 0.5;
  vec2 rnd = hash2(id + 5.3);
  vec2 p = f - (rnd - 0.5) * 0.44;
  float d = length(p);
  float sweepGate = clamp(beamMain * 1.2 + beamSub + flashCone * 0.85, 0.16, 1.0);
  float blink = pow(0.5 + 0.5 * sin(uViewDir.x * 16.0 + uViewDir.y * 10.0 + rnd.x * 37.0 + uTime * 1.5), 5.5);
  float ring = exp(-pow((d - 0.19) * 26.0, 2.0)) * 0.28 * step(0.70, rnd.y);
  float star = (1.0 - smoothstep(0.008, 0.030, min(abs(p.x), abs(p.y))))
             * (1.0 - smoothstep(0.07, 0.28, max(abs(p.x), abs(p.y)))) * step(0.78, rnd.x);
  vec3 overSpark = mix(vec3(1.0, 0.98, 0.90), spectrum(rnd.y + uViewDir.x * 1.1), 0.72)
                 * (ring + star) * blink * sweepGate * 0.38;

  vec3 col = (holoSheet + flashHolo + glossCol + overSpark) * uFoil;
  float mx = max(col.r, max(col.g, col.b));
  if (mx < 0.004) discard;
  gl_FragColor = vec4(col, clamp(mx * 2.6, 0.0, 1.0));
  #include <colorspace_fragment>
}
`;

const BACK_FRAG = /* glsl */ `
precision highp float;
varying vec2 vUv;
uniform sampler2D tBack;
uniform float uFoil;
uniform vec3 uViewDir;
void main() {
  vec3 col = texture2D(tBack, vUv).rgb;
  float goldMask = smoothstep(0.32, 0.70, col.r + col.g * 0.5 - col.b * 0.8);
  float sweep = pow(max(0.0, sin((vUv.x * 1.0 - vUv.y * 0.6 + uViewDir.x * 2.0) * 6.28318)), 10.0);
  col += vec3(0.96, 0.84, 0.50) * goldMask * sweep * 0.50 * uFoil;
  gl_FragColor = vec4(col, 1.0);
  #include <colorspace_fragment>
}
`;

export class HoloCardStage {
  constructor(container, assetBase, cardName = '哈欠惊雷') {
    this.container = container;
    this.assetBase = assetBase.endsWith('/') ? assetBase : assetBase + '/';
    this.cardName = cardName;
    this.ready = false;
    this.visible = false;

    this.autoPlay = true;
    this.slabEnabled = false;
    this.flipped = false;
    this.dragging = false;
    this.hoverActive = false;
    this.lastPtr = { x: 0, y: 0 };

    this.targetAngleDeg = -20;
    this.angleDeg = -20;
    this.targetPitchDeg = 4;
    this.pitchDeg = 4;
    this.targetFlipRad = 0;
    this.flipRad = 0;
    this.spinIntroRad = 0;
    this.autoPhase = -Math.PI * 0.5;
    this.depthScale = 1.0;
    this.targetLight = new THREE.Vector3(-1.2, 1.6, 3.2);
    this.curLight = new THREE.Vector3(-1.2, 1.6, 3.2);

    this.sharedU = {
      uTime: { value: 0 },
      uProgress: { value: 0 },
      uFoil: { value: 0.90 },
      uViewDir: { value: new THREE.Vector3(0, 0, 1) },
      uLightPos: { value: new THREE.Vector3(-1.2, 1.6, 3.2) },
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

    this.scene.add(new THREE.AmbientLight(0xfff5e8, 0.98));
    const key = new THREE.DirectionalLight(0xfff6e5, 2.3);
    key.position.set(6, 9, 13);
    this.scene.add(key);
    const rim = new THREE.DirectionalLight(0xa0b8ff, 1.25);
    rim.position.set(-8, -5, 9);
    this.scene.add(rim);

    this.cardRoot = new THREE.Group();
    this.scene.add(this.cardRoot);

    const loader = new THREE.TextureLoader();
    const maxAniso = Math.min(this.renderer.capabilities.getMaxAnisotropy(), 16);
    const loadTex = async (name) => {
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

    const [
      f1T, f2T, f3T, f4T, f5T,
      skySunT, skyStormT, shrineSunT, shrineStormT, shrineNormT,
      cushSunT, cushStormT, lightningT, shadowT,
      sakuraT, rocksT, breathT, thunderPopT,
      cornersT, cornersNormT, arOverlayT, cardBackT,
    ] = await Promise.all([
      loadTex('cat_f1.webp'), loadTex('cat_f2.webp'), loadTex('cat_f3.webp'),
      loadTex('cat_f4.webp'), loadTex('cat_f5.webp'),
      loadTex('l1_sky_sun.webp'), loadTex('l1_sky_storm.webp'),
      loadTex('l2_shrine_sun.webp'), loadTex('l2_shrine_storm.webp'), loadData('l2_shrine_normal.webp'),
      loadTex('l3_cushion_sun.webp'), loadTex('l3_cushion_storm.webp'),
      loadTex('l3_lightning_halo.webp'), loadTex('cat_shadow.webp'),
      loadTex('l5_fg_sakura.webp'), loadTex('l5_fg_rocks.webp'),
      loadTex('l5_plasma_breath.webp'), loadTex('l5_thunder_popout.webp'),
      loadTex('l5_corners.webp'), loadData('l5_corners_normal.webp'),
      loadTex('ar_overlay.webp'), loadTex('card_back.webp'),
    ]);

    const portalStencil = {
      stencilWrite: true,
      stencilRef: 1,
      stencilFunc: THREE.EqualStencilFunc,
      stencilFail: THREE.KeepStencilOp,
      stencilZFail: THREE.KeepStencilOp,
      stencilZPass: THREE.KeepStencilOp,
    };

    this.frontLayers = [];
    const planeGeom = new THREE.PlaneGeometry(CARD_W, CARD_H);

    const addFront = (mesh) => { this.cardRoot.add(mesh); this.frontLayers.push(mesh); return mesh; };

    const portalMask = addFront(new THREE.Mesh(
      makeRoundedPlaneGeom(INNER_W, INNER_H, INNER_R),
      new THREE.MeshBasicMaterial({
        colorWrite: false, depthWrite: false, stencilWrite: true, stencilRef: 1,
        stencilFunc: THREE.AlwaysStencilFunc, stencilZPass: THREE.ReplaceStencilOp,
      })
    ));
    portalMask.position.z = 0.02;
    portalMask.renderOrder = 1;

    this.skyMesh = addFront(new THREE.Mesh(
      planeGeom,
      new THREE.ShaderMaterial({
        uniforms: { ...this.sharedU, tSun: { value: skySunT }, tStorm: { value: skyStormT } },
        vertexShader: BASE_VERT, fragmentShader: SKY_FRAG, depthWrite: false, ...portalStencil,
      })
    ));
    this.skyMesh.position.z = Z_BASE.sky;
    this.skyMesh.scale.setScalar(1.56);
    this.skyMesh.renderOrder = 2;

    this.shrineMesh = addFront(new THREE.Mesh(
      planeGeom,
      new THREE.ShaderMaterial({
        uniforms: { ...this.sharedU, tSun: { value: shrineSunT }, tStorm: { value: shrineStormT }, tNormal: { value: shrineNormT } },
        vertexShader: BASE_VERT, fragmentShader: SHRINE_FRAG, transparent: true, depthWrite: false, ...portalStencil,
      })
    ));
    this.shrineMesh.position.set(0, 0.24, Z_BASE.shrine);
    this.shrineMesh.scale.setScalar(1.09);
    this.shrineMesh.renderOrder = 3;

    this.cushionMesh = addFront(new THREE.Mesh(
      planeGeom,
      new THREE.ShaderMaterial({
        uniforms: { ...this.sharedU, tSun: { value: cushSunT }, tStorm: { value: cushStormT } },
        vertexShader: BASE_VERT, fragmentShader: CUSHION_FRAG, transparent: true, depthWrite: false, ...portalStencil,
      })
    ));
    this.cushionMesh.position.z = Z_BASE.cushion;
    this.cushionMesh.scale.setScalar(1.10);
    this.cushionMesh.renderOrder = 4;

    this.lightningMesh = addFront(new THREE.Mesh(
      planeGeom,
      new THREE.ShaderMaterial({
        uniforms: { ...this.sharedU, tMid: { value: lightningT } },
        vertexShader: BASE_VERT, fragmentShader: LIGHTNING_FRAG, transparent: true, depthWrite: false,
        blending: THREE.AdditiveBlending, ...portalStencil,
      })
    ));
    this.lightningMesh.position.z = Z_BASE.lightning;
    this.lightningMesh.scale.setScalar(1.06);
    this.lightningMesh.renderOrder = 5;

    const foilMesh = addFront(new THREE.Mesh(
      makeRoundedPlaneGeom(INNER_W, INNER_H, INNER_R),
      new THREE.ShaderMaterial({
        uniforms: { ...this.sharedU },
        vertexShader: BASE_VERT, fragmentShader: FOIL_AND_STARS_FRAG, transparent: true, depthWrite: false,
        blending: THREE.AdditiveBlending, ...portalStencil,
      })
    ));
    foilMesh.position.z = Z_BASE.foil;
    foilMesh.renderOrder = 6;

    const shadowMesh = addFront(new THREE.Mesh(
      planeGeom,
      new THREE.MeshBasicMaterial({ map: shadowT, transparent: true, depthWrite: false, ...portalStencil })
    ));
    shadowMesh.position.z = Z_BASE.shadow;
    shadowMesh.renderOrder = 7;

    this.cardRoot.add(makeMetallicBezelFrame());

    const arMesh = addFront(new THREE.Mesh(
      makeRoundedPlaneGeom(CARD_W, CARD_H, CARD_R),
      new THREE.ShaderMaterial({
        uniforms: { ...this.sharedU, tOverlay: { value: arOverlayT } },
        vertexShader: BASE_VERT, fragmentShader: AR_OVERLAY_FRAG, transparent: true, depthWrite: false,
      })
    ));
    arMesh.position.z = Z_BASE.arText;
    arMesh.renderOrder = 17;

    const clearcoatMesh = addFront(new THREE.Mesh(
      makeRoundedPlaneGeom(CARD_W, CARD_H, CARD_R),
      new THREE.ShaderMaterial({
        uniforms: { ...this.sharedU },
        vertexShader: BASE_VERT, fragmentShader: CLEARCOAT_FRAG, transparent: true, depthWrite: false,
        blending: THREE.AdditiveBlending, ...portalStencil,
      })
    ));
    clearcoatMesh.position.z = 0.28;
    clearcoatMesh.renderOrder = 16;

    this.catMesh = addFront(new THREE.Mesh(
      planeGeom,
      new THREE.ShaderMaterial({
        uniforms: {
          ...this.sharedU,
          tF1: { value: f1T }, tF2: { value: f2T }, tF3: { value: f3T }, tF4: { value: f4T }, tF5: { value: f5T },
        },
        vertexShader: BASE_VERT, fragmentShader: CAT_5FRAME_FRAG, transparent: true, depthWrite: false,
      })
    ));
    this.catMesh.position.z = Z_BASE.cat;
    this.catMesh.renderOrder = 11;

    this.sakuraMesh = addFront(new THREE.Mesh(
      planeGeom,
      new THREE.ShaderMaterial({
        uniforms: { ...this.sharedU, tSakura: { value: sakuraT } },
        vertexShader: BASE_VERT, fragmentShader: SAKURA_FRAG, transparent: true, depthWrite: false,
      })
    ));
    this.sakuraMesh.position.set(-0.08, 0.04, Z_BASE.sakura);
    this.sakuraMesh.scale.setScalar(1.07);
    this.sakuraMesh.renderOrder = 13;

    this.rocksMesh = addFront(new THREE.Mesh(
      planeGeom,
      new THREE.ShaderMaterial({
        uniforms: { ...this.sharedU, tRocks: { value: rocksT } },
        vertexShader: BASE_VERT, fragmentShader: ROCKS_FRAG, transparent: true, depthWrite: false,
      })
    ));
    this.rocksMesh.position.set(0, 0, Z_BASE.rocks);
    this.rocksMesh.scale.setScalar(1.07);
    this.rocksMesh.renderOrder = 14;

    this.breathMesh = addFront(new THREE.Mesh(
      planeGeom,
      new THREE.ShaderMaterial({
        uniforms: { ...this.sharedU, tBreath: { value: breathT } },
        vertexShader: BASE_VERT, fragmentShader: BREATH_FRAG, transparent: true, depthWrite: false,
        blending: THREE.AdditiveBlending,
      })
    ));
    this.breathMesh.position.set(0.10, 0, Z_BASE.breath);
    this.breathMesh.scale.setScalar(1.06);
    this.breathMesh.renderOrder = 15;

    // 4-Corner Sculpted 24K Gold Cloud-Dragon & Thunder-Fret Break-Frame Mounts (matches 干饭四天王 series DNA!)
    this.cornersMesh = addFront(new THREE.Mesh(
      makeRoundedPlaneGeom(CARD_W, CARD_H, CARD_R * 1.08),
      new THREE.ShaderMaterial({
        uniforms: { ...this.sharedU, tAlbedo: { value: cornersT }, tNormal: { value: cornersNormT } },
        vertexShader: BASE_VERT, fragmentShader: CORNERS_PBR_FRAG, transparent: true, depthWrite: false,
      })
    ));
    this.cornersMesh.position.z = 0.46;
    this.cornersMesh.scale.setScalar(1.045);
    this.cornersMesh.renderOrder = 21;

    // UNCLIPPED BREAK-FRAME DRAGON-BREATH THUNDER BLAST (pivot locked directly at cat's roaring mouth!)
    // Blasts 2+ full world units OUT PAST the right golden card bezel into dark air at F4->F5!
    const popGeom = new THREE.PlaneGeometry(5.5, 3.1);
    popGeom.translate(1.48, -0.24, 0);
    this.thunderPopMesh = addFront(new THREE.Mesh(
      popGeom,
      new THREE.ShaderMaterial({
        uniforms: { ...this.sharedU, tPop: { value: thunderPopT } },
        vertexShader: BASE_VERT, fragmentShader: THUNDER_POPOUT_FRAG, transparent: true, depthWrite: false,
        blending: THREE.AdditiveBlending,
      })
    ));
    this.thunderPopMesh.position.set(1.34, 0.18, 0.56);
    this.thunderPopMesh.rotation.z = 0.14;
    this.thunderPopMesh.renderOrder = 22;

    const backMesh = new THREE.Mesh(
      makeRoundedPlaneGeom(CARD_W - 0.04, CARD_H - 0.04, CARD_R - 0.02),
      new THREE.ShaderMaterial({
        uniforms: { ...this.sharedU, tBack: { value: cardBackT } },
        vertexShader: BASE_VERT, fragmentShader: BACK_FRAG,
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
      this.targetLight.set(nx * 3.2, ny * 4.0, 3.2);

      if (this.dragging) {
        this.targetAngleDeg = THREE.MathUtils.clamp(this.targetAngleDeg + (e.clientX - this.lastPtr.x) * 0.24, -26, 26);
        this.targetPitchDeg = THREE.MathUtils.clamp(this.targetPitchDeg + (e.clientY - this.lastPtr.y) * 0.14, -16, 16);
        this.lastPtr.x = e.clientX;
        this.lastPtr.y = e.clientY;
      } else if (!this.autoPlay && this.hoverActive) {
        this.targetAngleDeg = THREE.MathUtils.clamp(nx * 24.0, -25, 25);
        this.targetPitchDeg = THREE.MathUtils.clamp(-ny * 12.0, -14, 14);
      }
    });
    el.addEventListener('pointerup', () => { this.dragging = false; });
    el.addEventListener('pointercancel', () => { this.dragging = false; });
    el.addEventListener('pointerenter', () => { this.hoverActive = true; });
    el.addEventListener('pointerleave', () => { this.hoverActive = false; });
  }

  applyDepth() {
    const s = this.depthScale;
    this.skyMesh.position.z = Z_BASE.sky * s;
    this.shrineMesh.position.z = Z_BASE.shrine * s;
    this.cushionMesh.position.z = Z_BASE.cushion * s;
    this.lightningMesh.position.z = Z_BASE.lightning * s;
    this.catMesh.position.z = 0.09 + (Z_BASE.cat - 0.09) * s;
    if (this.slabEnabled) {
      this.sakuraMesh.position.z = 0.24;
      this.sakuraMesh.scale.setScalar(0.94);
      this.rocksMesh.position.z = 0.24;
      this.rocksMesh.scale.setScalar(0.95);
      this.breathMesh.position.set(0.0, 0.0, 0.28);
      this.breathMesh.scale.setScalar(0.96);
      this.cornersMesh.position.z = 0.28;
      this.cornersMesh.scale.setScalar(0.95);
      this.thunderPopMesh.position.set(1.22, 0.18, 0.30);
      this.thunderPopMesh.scale.setScalar(0.42);
    } else {
      this.sakuraMesh.position.z = 0.12 + (Z_BASE.sakura - 0.12) * s;
      this.sakuraMesh.scale.setScalar(1.07);
      this.rocksMesh.position.z = 0.12 + (Z_BASE.rocks - 0.12) * s;
      this.rocksMesh.scale.setScalar(1.07);
      this.breathMesh.position.set(0.10, 0.0, 0.14 + (Z_BASE.breath - 0.14) * s);
      this.breathMesh.scale.setScalar(1.06);
      this.cornersMesh.position.z = 0.46;
      this.cornersMesh.scale.setScalar(1.045);
      this.thunderPopMesh.position.set(1.34, 0.18, 0.56);
      this.thunderPopMesh.scale.setScalar(1.0);
    }
  }

  resize() {
    if (!this.renderer) return;
    const w = this.container.clientWidth || window.innerWidth;
    const h = this.container.clientHeight || window.innerHeight;
    if (w < 10 || h < 10) return;
    this.renderer.setSize(w, h);
    this.camera.aspect = w / h;
    // Generous bold hero framing with clean margin above bottom pill even when Magnetic Slab is ON!
    const targetVisH = this.slabEnabled ? 12.5 : 10.1;
    const targetVisW = this.slabEnabled ? 8.8 : 7.4;
    const distH = (targetVisH / 2) / Math.tan(THREE.MathUtils.degToRad(this.camera.fov / 2));
    const distW = (targetVisW / 2) / (Math.tan(THREE.MathUtils.degToRad(this.camera.fov / 2)) * this.camera.aspect);
    this.camera.position.z = Math.max(distH, distW);
    this.camera.position.y = this.slabEnabled ? 0.32 : 0.04;
    this.camera.updateProjectionMatrix();
  }

  setSlab(on) {
    this.slabEnabled = Boolean(on);
    this.slabGroup.visible = this.slabEnabled;
    this.applyDepth();
    this.resize();
  }

  setFlip(on) {
    this.flipped = Boolean(on);
    this.autoPlay = false;
    this.targetFlipRad = this.flipped ? Math.PI : 0;
  }

  setTilt(angleDeg, pitchDeg = 3, instant = false) {
    this.autoPlay = false;
    this.targetAngleDeg = angleDeg;
    this.targetPitchDeg = pitchDeg;
    if (instant) {
      this.angleDeg = angleDeg;
      this.pitchDeg = pitchDeg;
    }
  }

  triggerExtractSpin() {
    this.spinIntroRad = -Math.PI * 2.0; // Dramatic 360° poke-holo spin-flip on extraction!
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
        this.autoPhase += dt * 0.65;
        this.targetAngleDeg = Math.sin(this.autoPhase) * 22.0;
        this.targetPitchDeg = Math.cos(this.autoPhase * 0.85) * 6.0;
        this.targetLight.set(
          Math.cos(this.autoPhase * 1.05) * 2.6,
          Math.sin(this.autoPhase * 0.90) * 3.0,
          3.2
        );
      }

      const k = 1.0 - Math.exp(-dt * 9.5);
      this.angleDeg = THREE.MathUtils.lerp(this.angleDeg, this.targetAngleDeg, k);
      this.pitchDeg = THREE.MathUtils.lerp(this.pitchDeg, this.targetPitchDeg, k);
      this.curLight.lerp(this.targetLight, 1.0 - Math.exp(-dt * 11.0));
      this.sharedU.uLightPos.value.copy(this.curLight);
      this.flipRad = THREE.MathUtils.lerp(this.flipRad, this.targetFlipRad, 1.0 - Math.exp(-dt * 7.5));
      this.spinIntroRad = THREE.MathUtils.lerp(this.spinIntroRad, 0, 1.0 - Math.exp(-dt * 6.2));
      if (Math.abs(this.spinIntroRad) < 0.002) this.spinIntroRad = 0;

      const prog = THREE.MathUtils.clamp((this.angleDeg + 20.0) / 40.0, 0.0, 1.0);
      this.sharedU.uProgress.value = prog;

      const baseSakX = this.slabEnabled ? 0.0 : -0.08;
      const baseSakY = this.slabEnabled ? -0.04 : 0.04;
      this.sakuraMesh.position.x = baseSakX + Math.sin(tSec * 1.1) * 0.025;
      this.sakuraMesh.position.y = baseSakY + Math.cos(tSec * 0.9) * 0.022;
      this.rocksMesh.position.y = Math.sin(tSec * 1.6) * (this.slabEnabled ? 0.025 : 0.055);

      const totalY = THREE.MathUtils.degToRad(this.angleDeg) + this.flipRad + this.spinIntroRad;
      this.cardRoot.rotation.set(THREE.MathUtils.degToRad(this.pitchDeg), totalY, 0);
      this.cardRoot.updateMatrixWorld(true);

      // Hide front layers whenever back face is facing camera
      const normY = ((totalY % (Math.PI * 2)) + Math.PI * 2) % (Math.PI * 2);
      const showingBack = normY > Math.PI * 0.5 && normY < Math.PI * 1.5;
      this.frontLayers.forEach((m) => { m.visible = !showingBack; });

      invMat.copy(this.cardRoot.matrixWorld).invert();
      camLocal.copy(this.camera.position).applyMatrix4(invMat).normalize();
      this.sharedU.uViewDir.value.copy(camLocal);

      this.renderer.render(this.scene, this.camera);
    });
  }
}
