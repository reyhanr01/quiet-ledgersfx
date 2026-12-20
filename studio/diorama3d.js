// Quiet Ledger Studio — Reusable Three.js 0.160.0 Blocky 3D Diorama Kit
// Inspired by clean beveled toy/Roblox-style 3D storytelling: soft PBR matte shading,
// warm golden practical lighting, floating dust orbs, and deterministic rigs.

import * as THREE from './node_modules/three/build/three.module.js';
import { RoundedBoxGeometry } from './node_modules/three/examples/jsm/geometries/RoundedBoxGeometry.js';
import { hash01, blinkAmount } from './motion.js';

export const PALETTE = {
  charcoal: 0x0d0c0b,
  roomWall: 0x1a1c24,
  roomWallWarm: 0x261f19,
  woodDark: 0x422d1f,
  woodMid: 0x6b4831,
  woodLight: 0x8a5f42,
  midnight: 0x13264a,
  midnightLight: 0x203a6a,
  cream: 0xf3efe6,
  gold: 0xe5be67,
  goldBright: 0xffe094,
  hoodie: 0x2a2c32,
  jacket: 0x202630,
  pants: 0x161920,
  skin: 0xf1c79c,
  hair: 0x2c2017,
  sedanBlue: 0x4b5b6b,
  suvBlack: 0x252930,
  houseWall: 0x7c7265,
  houseTrim: 0xc8bfa8,
  roof: 0x25282f,
};

// ── Procedural Canvas Textures (Tactile Polish, Zero External Assets) ─────────
function makeWoodTexture(baseHex = '#4b3322', grainHex = '#372417') {
  const c = document.createElement('canvas');
  c.width = 512; c.height = 512;
  const ctx = c.getContext('2d');
  ctx.fillStyle = baseHex;
  ctx.fillRect(0, 0, 512, 512);
  for (let i = 0; i < 95; i++) {
    const y = (i / 95) * 512;
    ctx.strokeStyle = i % 3 === 0 ? 'rgba(255,220,175,0.06)' : grainHex;
    ctx.globalAlpha = 0.22 + hash01(i * 7) * 0.28;
    ctx.lineWidth = 1.5 + hash01(i * 13) * 3.5;
    ctx.beginPath();
    ctx.moveTo(0, y);
    for (let x = 0; x <= 512; x += 64) {
      ctx.lineTo(x, y + Math.sin(x * 0.015 + i * 0.8) * 3.5);
    }
    ctx.stroke();
  }
  ctx.globalAlpha = 1;
  const tex = new THREE.CanvasTexture(c);
  tex.wrapS = THREE.RepeatWrapping;
  tex.wrapT = THREE.RepeatWrapping;
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

function makeAsphaltTexture() {
  const c = document.createElement('canvas');
  c.width = 512; c.height = 512;
  const ctx = c.getContext('2d');
  ctx.fillStyle = '#181c24';
  ctx.fillRect(0, 0, 512, 512);
  for (let i = 0; i < 4200; i++) {
    const x = hash01(i * 17 + 1) * 512;
    const y = hash01(i * 23 + 3) * 512;
    const lum = 20 + Math.floor(hash01(i * 31) * 28);
    ctx.fillStyle = `rgba(${lum},${lum + 2},${lum + 7},0.45)`;
    ctx.fillRect(x, y, 2, 2);
  }
  const tex = new THREE.CanvasTexture(c);
  tex.wrapS = THREE.RepeatWrapping;
  tex.wrapT = THREE.RepeatWrapping;
  tex.repeat.set(6, 6);
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

function makeSoftGlowCanvas(innerCol, midCol, outerCol) {
  const c = document.createElement('canvas');
  c.width = 256; c.height = 256;
  const ctx = c.getContext('2d');
  const g = ctx.createRadialGradient(128, 128, 0, 128, 128, 128);
  g.addColorStop(0.0, innerCol);
  g.addColorStop(0.28, midCol);
  g.addColorStop(0.65, outerCol);
  g.addColorStop(1.0, 'rgba(0,0,0,0)');
  ctx.fillStyle = g;
  ctx.fillRect(0, 0, 256, 256);
  return new THREE.CanvasTexture(c);
}

let _woodTexDark = null;
let _woodTexMid = null;
let _asphaltTex = null;
let _softBokehTex = null;
let _softSteamTex = null;
let _lampGlowTex = null;

export function getAsphaltMaterial() {
  if (!_asphaltTex) _asphaltTex = makeAsphaltTexture();
  return new THREE.MeshStandardMaterial({ map: _asphaltTex, roughness: 0.48, metalness: 0.14 });
}

export function mat(color, opts = {}) {
  return new THREE.MeshStandardMaterial({
    color,
    roughness: opts.roughness ?? 0.68,
    metalness: opts.metalness ?? 0.05,
    emissive: opts.emissive ?? 0x000000,
    emissiveIntensity: opts.emissiveIntensity ?? 0,
    transparent: opts.transparent ?? false,
    opacity: opts.opacity ?? 1,
    side: opts.side ?? THREE.FrontSide,
    map: opts.map ?? null,
  });
}

export function rbox(w, h, d, r = 0.06, material, segs = 3) {
  const geo = new RoundedBoxGeometry(w, h, d, segs, Math.min(r, Math.min(w, h, d) * 0.45));
  const mesh = new THREE.Mesh(geo, material);
  mesh.castShadow = true;
  mesh.receiveShadow = true;
  return mesh;
}

// ── Articulated Blocky Character Rig ──────────────────────────────────────────
export function createBlockyCharacter(opts = {}) {
  const isHoodie = opts.hoodie ?? true;
  const shirtColor = opts.shirtColor ?? (isHoodie ? PALETTE.hoodie : PALETTE.jacket);
  const pantsColor = opts.pantsColor ?? PALETTE.pants;
  const hairColor = opts.hairColor ?? PALETTE.hair;

  const root = new THREE.Group();
  const bodyPivot = new THREE.Group();
  root.add(bodyPivot);

  const skinMat = mat(PALETTE.skin, { roughness: 0.55 });
  const shirtMat = mat(shirtColor, { roughness: 0.78 });
  const pantsMat = mat(pantsColor, { roughness: 0.82 });
  const shoeMat = mat(0x1b1c20, { roughness: 0.72 });
  const hairMat = mat(hairColor, { roughness: 0.72 });
  const eyeMat = mat(0x151210, { roughness: 0.25 });
  const browMat = mat(hairColor, { roughness: 0.65 });

  // Torso (origin at hips y=0.72 inside bodyPivot)
  const torso = rbox(0.76, 0.84, 0.42, 0.08, shirtMat);
  torso.position.set(0, 1.14, 0);
  bodyPivot.add(torso);

  if (!isHoodie) {
    // Inner subtle t-shirt strip for smart casual jacket character
    const inner = rbox(0.24, 0.72, 0.06, 0.02, mat(0x3a404a, { roughness: 0.8 }));
    inner.position.set(0, 1.14, 0.205);
    bodyPivot.add(inner);
  } else {
    // Hoodie drawstring hints
    const sL = rbox(0.035, 0.24, 0.035, 0.015, mat(0x555962, { roughness: 0.75 }));
    sL.position.set(-0.11, 1.32, 0.215);
    const sR = sL.clone();
    sR.position.x = 0.11;
    bodyPivot.add(sL, sR);
  }

  // Head pivot
  const headPivot = new THREE.Group();
  headPivot.position.set(0, 1.60, 0);
  bodyPivot.add(headPivot);

  const head = rbox(0.66, 0.62, 0.62, 0.13, skinMat);
  head.position.set(0, 0.31, 0);
  headPivot.add(head);

  // Face features on +Z front (upgraded expressive rig: glints, eyelids, nose, curved mouth!)
  const scleraMat = mat(0xf6f6f8, { roughness: 0.25 });
  const pupilMat = mat(0x111012, { roughness: 0.18 });
  const glintMat = new THREE.MeshBasicMaterial({ color: 0xffffff });
  const lidMat = mat(PALETTE.skin, { roughness: 0.52 });
  const noseMat = mat(0xe3b184, { roughness: 0.58 });

  // Left eye (white sclera + dark pupil + bright specular glint + drooping eyelid)
  const eyeLGroup = new THREE.Group();
  eyeLGroup.position.set(-0.145, 0.315, 0.304);
  const scleraL = rbox(0.135, 0.135, 0.025, 0.022, scleraMat);
  const pupilL = rbox(0.082, 0.095, 0.028, 0.018, pupilMat);
  pupilL.position.set(0.0, -0.008, 0.008);
  const glintL = new THREE.Mesh(new THREE.BoxGeometry(0.028, 0.028, 0.012), glintMat);
  glintL.position.set(0.022, 0.024, 0.024);
  const lidL = rbox(0.148, 0.075, 0.045, 0.016, lidMat);
  lidL.position.set(0.0, 0.068, 0.014);
  lidL.scale.y = 0.08;
  eyeLGroup.add(scleraL, pupilL, glintL, lidL);

  const eyeRGroup = new THREE.Group();
  eyeRGroup.position.set(0.145, 0.315, 0.304);
  const scleraR = rbox(0.135, 0.135, 0.025, 0.022, scleraMat);
  const pupilR = rbox(0.082, 0.095, 0.028, 0.018, pupilMat);
  pupilR.position.set(0.0, -0.008, 0.008);
  const glintR = new THREE.Mesh(new THREE.BoxGeometry(0.028, 0.028, 0.012), glintMat);
  glintR.position.set(0.022, 0.024, 0.024);
  const lidR = rbox(0.148, 0.075, 0.045, 0.016, lidMat);
  lidR.position.set(0.0, 0.068, 0.014);
  lidR.scale.y = 0.08;
  eyeRGroup.add(scleraR, pupilR, glintR, lidR);
  headPivot.add(eyeLGroup, eyeRGroup);

  // Subtle beveled 3D nose for directional shadow depth in close-ups
  const nose = rbox(0.078, 0.082, 0.055, 0.025, noseMat);
  nose.position.set(0, 0.255, 0.316);
  headPivot.add(nose);

  // Thicker expressive beveled eyebrows
  const browL = rbox(0.175, 0.058, 0.048, 0.02, browMat);
  browL.position.set(-0.145, 0.435, 0.314);
  const browR = browL.clone();
  browR.position.x = 0.145;
  headPivot.add(browL, browR);

  // Articulated 3-segment curved mouth (flat / smile / frown!)
  const mouthMat = mat(0x2e1f18, { roughness: 0.48 });
  const mouthGroup = new THREE.Group();
  mouthGroup.position.set(0, 0.155, 0.314);
  const mMid = rbox(0.118, 0.032, 0.028, 0.012, mouthMat);
  const mLeft = rbox(0.072, 0.030, 0.026, 0.012, mouthMat);
  mLeft.position.set(-0.068, 0.0, 0.0);
  const mRight = rbox(0.072, 0.030, 0.026, 0.012, mouthMat);
  mRight.position.set(0.068, 0.0, 0.0);
  mouthGroup.add(mMid, mLeft, mRight);
  headPivot.add(mouthGroup);

  // Compatibility refs
  const eyeL = eyeLGroup;
  const eyeR = eyeRGroup;
  const mouth = mouthGroup;

  if (isHoodie) {
    // Cozy sculpted blocky hood framing the face
    const hoodTop = rbox(0.78, 0.18, 0.74, 0.08, shirtMat);
    hoodTop.position.set(0, 0.62, -0.04);
    const hoodBack = rbox(0.78, 0.72, 0.24, 0.08, shirtMat);
    hoodBack.position.set(0, 0.34, -0.28);
    const hoodL = rbox(0.16, 0.68, 0.66, 0.07, shirtMat);
    hoodL.position.set(-0.35, 0.34, -0.04);
    const hoodR = hoodL.clone();
    hoodR.position.x = 0.35;
    const bangs = rbox(0.50, 0.13, 0.16, 0.05, hairMat);
    bangs.position.set(0, 0.54, 0.24);
    headPivot.add(hoodTop, hoodBack, hoodL, hoodR, bangs);
  } else {
    // Neat styled blocky hair
    const hairTop = rbox(0.70, 0.19, 0.68, 0.06, hairMat);
    hairTop.position.set(0, 0.60, -0.02);
    const hairBack = rbox(0.70, 0.44, 0.18, 0.05, hairMat);
    hairBack.position.set(0, 0.36, -0.27);
    const sideL = rbox(0.10, 0.28, 0.40, 0.04, hairMat);
    sideL.position.set(-0.32, 0.42, -0.08);
    const sideR = sideL.clone();
    sideR.position.x = 0.32;
    const quiff = rbox(0.50, 0.16, 0.22, 0.05, hairMat);
    quiff.position.set(0.03, 0.65, 0.19);
    quiff.rotation.x = -0.18;
    headPivot.add(hairTop, hairBack, sideL, sideR, quiff);
  }

  // Arms
  const armLPivot = new THREE.Group();
  armLPivot.position.set(-0.50, 1.48, 0);
  bodyPivot.add(armLPivot);
  const armL = rbox(0.26, 0.66, 0.28, 0.06, shirtMat);
  armL.position.set(0, -0.28, 0);
  const handL = rbox(0.22, 0.19, 0.22, 0.06, skinMat);
  handL.position.set(0, -0.64, 0);
  armLPivot.add(armL, handL);

  const armRPivot = new THREE.Group();
  armRPivot.position.set(0.50, 1.48, 0);
  bodyPivot.add(armRPivot);
  const armR = rbox(0.26, 0.66, 0.28, 0.06, shirtMat);
  armR.position.set(0, -0.28, 0);
  const handR = rbox(0.22, 0.19, 0.22, 0.06, skinMat);
  handR.position.set(0, -0.64, 0);
  armRPivot.add(armR, handR);

  // Legs
  const legLPivot = new THREE.Group();
  legLPivot.position.set(-0.19, 0.72, 0);
  bodyPivot.add(legLPivot);
  const legL = rbox(0.32, 0.62, 0.34, 0.06, pantsMat);
  legL.position.set(0, -0.31, 0);
  const shoeL = rbox(0.33, 0.16, 0.44, 0.05, shoeMat);
  shoeL.position.set(0, -0.64, 0.06);
  legLPivot.add(legL, shoeL);

  const legRPivot = new THREE.Group();
  legRPivot.position.set(0.19, 0.72, 0);
  bodyPivot.add(legRPivot);
  const legR = rbox(0.32, 0.62, 0.34, 0.06, pantsMat);
  legR.position.set(0, -0.31, 0);
  const shoeR = rbox(0.33, 0.16, 0.44, 0.05, shoeMat);
  shoeR.position.set(0, -0.64, 0.06);
  legRPivot.add(legR, shoeR);

  return {
    root,
    bodyPivot,
    headPivot,
    armLPivot,
    armRPivot,
    legLPivot,
    legRPivot,
    handL,
    handR,
    eyeL,
    eyeR,
    lidL,
    lidR,
    pupilL,
    pupilR,
    browL,
    browR,
    mouth,
    mouthL: mLeft,
    mouthR: mRight,
    mouthMid: mMid,
  };
}

export function setExpression(rig, mood, t = 0, seed = 1) {
  const b = blinkAmount(t, seed);

  // Natural eyelids: slight droop for tired/stressed, fully closed on blink
  const baseDroop = (mood === 'stressed' || mood === 'tired') ? 0.62 : (mood === 'happy' || mood === 'proud') ? 0.10 : 0.18;
  const lidAmt = Math.min(1.85, baseDroop + b * 1.65);
  if (rig.lidL && rig.lidR) {
    const showLid = lidAmt > 0.14;
    rig.lidL.visible = showLid;
    rig.lidR.visible = showLid;
    rig.lidL.scale.y = Math.max(0.06, lidAmt);
    rig.lidL.position.y = 0.068 - (lidAmt - 0.1) * 0.032;
    rig.lidR.scale.y = Math.max(0.06, lidAmt);
    rig.lidR.position.y = 0.068 - (lidAmt - 0.1) * 0.032;
  }

  if (mood === 'stressed' || mood === 'tired') {
    rig.browL.rotation.z = 0.28;
    rig.browR.rotation.z = -0.28;
    rig.browL.position.y = 0.43;
    rig.browR.position.y = 0.43;
    if (rig.mouthL && rig.mouthR) {
      rig.mouth.position.y = 0.155;
      rig.mouthL.position.y = -0.022;
      rig.mouthL.rotation.z = 0.46;
      rig.mouthR.position.y = -0.022;
      rig.mouthR.rotation.z = -0.46;
      rig.mouthMid.position.y = 0.008;
    }
  } else if (mood === 'happy' || mood === 'proud') {
    rig.browL.rotation.z = -0.10;
    rig.browR.rotation.z = 0.10;
    rig.browL.position.y = 0.46;
    rig.browR.position.y = 0.46;
    if (rig.mouthL && rig.mouthR) {
      rig.mouth.position.y = 0.165;
      rig.mouthL.position.y = 0.020;
      rig.mouthL.rotation.z = -0.42;
      rig.mouthR.position.y = 0.020;
      rig.mouthR.rotation.z = 0.42;
      rig.mouthMid.position.y = -0.006;
    }
  } else {
    rig.browL.rotation.z = 0.0;
    rig.browR.rotation.z = 0.0;
    rig.browL.position.y = 0.44;
    rig.browR.position.y = 0.44;
    if (rig.mouthL && rig.mouthR) {
      rig.mouth.position.y = 0.158;
      rig.mouthL.position.y = 0.0;
      rig.mouthL.rotation.z = 0.0;
      rig.mouthR.position.y = 0.0;
      rig.mouthR.rotation.z = 0.0;
      rig.mouthMid.position.y = 0.0;
    }
  }
}

export function poseCharacter(rig, pose, t = 0, seed = 1) {
  const breathe = Math.sin(t * 2.1 + seed) * 0.02;
  rig.bodyPivot.position.y = breathe;
  rig.bodyPivot.rotation.set(0, 0, 0);
  rig.headPivot.rotation.set(0, 0, 0);
  rig.armLPivot.rotation.set(0, 0, 0);
  rig.armRPivot.rotation.set(0, 0, 0);
  rig.legLPivot.rotation.set(0, 0, 0);
  rig.legRPivot.rotation.set(0, 0, 0);

  if (pose === 'idle') {
    rig.armLPivot.rotation.z = 0.08 + Math.sin(t * 1.4) * 0.03;
    rig.armRPivot.rotation.z = -0.08 - Math.sin(t * 1.4) * 0.03;
    rig.headPivot.rotation.y = Math.sin(t * 0.8 + seed) * 0.09;
    setExpression(rig, 'calm', t, seed);
  } else if (pose === 'proud') {
    rig.armLPivot.rotation.set(-0.18, 0, 0.14);
    rig.armRPivot.rotation.set(-0.18, 0, -0.14);
    rig.headPivot.rotation.y = Math.sin(t * 0.9) * 0.14;
    rig.headPivot.rotation.x = -0.06;
    setExpression(rig, 'proud', t, seed);
  } else if (pose === 'walk') {
    const cycle = t * 5.2;
    const sw = Math.sin(cycle);
    rig.legLPivot.rotation.x = sw * 0.52;
    rig.legRPivot.rotation.x = -sw * 0.52;
    rig.armLPivot.rotation.x = -sw * 0.42;
    rig.armRPivot.rotation.x = sw * 0.30 - 0.35; // right hand holds envelope
    rig.bodyPivot.position.y = Math.abs(Math.cos(cycle)) * 0.06;
    rig.headPivot.rotation.x = Math.sin(cycle * 2) * 0.03;
    setExpression(rig, 'calm', t, seed);
  } else if (pose === 'climb') {
    const cycle = t * 4.1;
    const sw = Math.sin(cycle);
    rig.legLPivot.rotation.x = sw * 0.55 - 0.15;
    rig.legRPivot.rotation.x = -sw * 0.55 - 0.15;
    rig.armLPivot.rotation.x = -sw * 0.38;
    rig.armRPivot.rotation.x = sw * 0.38;
    rig.bodyPivot.rotation.x = 0.10;
    rig.headPivot.rotation.x = -0.22; // looking up the infinite stairs
    setExpression(rig, 'calm', t, seed);
  } else if (pose === 'desk_calm') {
    rig.legLPivot.rotation.x = -1.45;
    rig.legRPivot.rotation.x = -1.45;
    rig.bodyPivot.position.y = -0.18 + breathe;
    rig.armLPivot.rotation.set(-0.98 + Math.sin(t * 1.6) * 0.03, 0.12, 0);
    rig.armRPivot.rotation.set(-0.98 - Math.sin(t * 1.6) * 0.03, -0.12, 0);
    rig.headPivot.rotation.x = 0.18 + Math.sin(t * 0.7) * 0.04;
    rig.headPivot.rotation.y = Math.sin(t * 0.55) * 0.10;
    setExpression(rig, 'calm', t, seed);
  } else if (pose === 'desk_happy') {
    rig.legLPivot.rotation.x = -1.45;
    rig.legRPivot.rotation.x = -1.45;
    rig.bodyPivot.position.y = -0.18 + breathe;
    rig.armLPivot.rotation.set(-0.95, 0.10, 0);
    rig.armRPivot.rotation.set(-0.95, -0.10, 0);
    rig.headPivot.rotation.x = 0.04 + Math.sin(t * 1.1) * 0.04;
    rig.headPivot.rotation.y = Math.sin(t * 0.65) * 0.12;
    setExpression(rig, 'happy', t, seed);
  } else if (pose === 'desk_stressed') {
    rig.legLPivot.rotation.x = -1.45;
    rig.legRPivot.rotation.x = -1.45;
    rig.bodyPivot.position.y = -0.22 + breathe * 1.6;
    rig.bodyPivot.rotation.x = 0.22 + Math.sin(t * 1.8) * 0.03;
    // Left arm resting on desk, right arm raised to forehead in worry
    rig.armLPivot.rotation.set(-1.12, 0.22, 0);
    rig.armRPivot.rotation.set(-2.35 + Math.sin(t * 1.5) * 0.05, -0.35, -0.25);
    rig.headPivot.rotation.x = 0.28 + Math.sin(t * 1.3) * 0.05;
    rig.headPivot.rotation.z = Math.sin(t * 0.9) * 0.06;
    setExpression(rig, 'stressed', t, seed);
  } else if (pose === 'desk_panic') {
    rig.legLPivot.rotation.x = -1.45;
    rig.legRPivot.rotation.x = -1.45;
    rig.bodyPivot.position.y = -0.24 + breathe * 1.8;
    rig.bodyPivot.rotation.x = 0.28;
    rig.armLPivot.rotation.set(-2.35, 0.35, 0.28);
    rig.armRPivot.rotation.set(-2.35, -0.35, -0.28);
    rig.headPivot.rotation.x = 0.35 + Math.sin(t * 2.2) * 0.05;
    setExpression(rig, 'stressed', t, seed);
  // Subtle cozy smile mouth when happy
  } else if (pose === 'sit_mug') {
    rig.legLPivot.rotation.x = -1.42;
    rig.legRPivot.rotation.x = -1.42;
    rig.bodyPivot.position.y = -0.14 + breathe;
    rig.armLPivot.rotation.set(-0.98, 0.42, -0.18);
    rig.armRPivot.rotation.set(-0.98, -0.42, 0.18);
    rig.headPivot.rotation.x = -0.04 + Math.sin(t * 0.8) * 0.04;
    rig.headPivot.rotation.y = Math.sin(t * 0.45) * 0.12;
    setExpression(rig, 'happy', t, seed);
  }
}

// ── Iconic Quiet Ledger Wooden Articulated Desk Lamp ─────────────────────────
export function createDeskLamp(scale = 1, castLight = true) {
  if (!_woodTexMid) _woodTexMid = makeWoodTexture('#724c34', '#4d3120');
  if (!_lampGlowTex) _lampGlowTex = makeSoftGlowCanvas('rgba(255,232,168,0.48)', 'rgba(229,185,92,0.20)', 'rgba(190,135,48,0.04)');

  const g = new THREE.Group();
  const wood = mat(0xffffff, { roughness: 0.62, map: _woodTexMid });
  const darkMetal = mat(0x2a2622, { roughness: 0.48, metalness: 0.45 });
  const bulbMat = mat(PALETTE.goldBright, {
    roughness: 0.12,
    emissive: PALETTE.gold,
    emissiveIntensity: 3.4,
  });

  const base = new THREE.Mesh(new THREE.CylinderGeometry(0.32, 0.36, 0.10, 12), wood);
  base.position.y = 0.05;
  base.castShadow = true;
  base.receiveShadow = true;
  g.add(base);

  const arm1 = rbox(0.08, 0.85, 0.08, 0.02, wood);
  arm1.position.set(0.08, 0.46, 0);
  arm1.rotation.z = -0.28;
  g.add(arm1);

  const arm2 = rbox(0.075, 0.72, 0.075, 0.02, wood);
  arm2.position.set(-0.08, 1.05, 0);
  arm2.rotation.z = 0.58;
  g.add(arm2);

  const joint = rbox(0.14, 0.14, 0.14, 0.04, darkMetal);
  joint.position.set(0.20, 0.82, 0);
  g.add(joint);

  const shadeGroup = new THREE.Group();
  shadeGroup.position.set(-0.34, 1.24, 0);
  shadeGroup.rotation.z = -0.58;
  const shade = new THREE.Mesh(new THREE.CylinderGeometry(0.13, 0.34, 0.36, 12, 1, true), wood);
  shade.material.side = THREE.DoubleSide;
  shade.castShadow = true;
  const shadeCap = new THREE.Mesh(new THREE.CylinderGeometry(0.10, 0.13, 0.08, 12), darkMetal);
  shadeCap.position.y = 0.21;
  const bulb = new THREE.Mesh(new THREE.SphereGeometry(0.10, 12, 12), bulbMat);
  bulb.position.y = -0.05;
  shadeGroup.add(shade, shadeCap, bulb);

  // Soft feathered radial glow sprite under the bulb (replaces harsh polygon cone!)
  const cone = new THREE.Sprite(
    new THREE.SpriteMaterial({
      map: _lampGlowTex,
      transparent: true,
      blending: THREE.AdditiveBlending,
      depthWrite: false,
    })
  );
  cone.scale.set(2.35, 2.35, 1);
  cone.position.y = -0.62;
  shadeGroup.add(cone);

  g.add(shadeGroup);

  let light = null;
  if (castLight) {
    light = new THREE.PointLight(PALETTE.goldBright, 11.5, 12.0, 1.4);
    light.position.set(-0.42, 1.08, 0.32);
    light.castShadow = true;
    light.shadow.mapSize.set(1024, 1024);
    light.shadow.bias = -0.0015;
    light.shadow.normalBias = 0.035;
    g.add(light);
  }

  g.scale.setScalar(scale);
  return { group: g, light, bulb, cone };
}

// ── Props & Furniture ─────────────────────────────────────────────────────────
export function createDesk(w = 3.2, d = 1.6, h = 1.12, woodColor = PALETTE.woodDark) {
  if (!_woodTexDark) _woodTexDark = makeWoodTexture('#4a3323', '#312015');
  const g = new THREE.Group();
  const useTex = woodColor === PALETTE.woodDark || woodColor === PALETTE.woodMid;
  const m = mat(useTex ? 0xffffff : woodColor, {
    roughness: 0.64,
    map: useTex ? (woodColor === PALETTE.woodMid ? (_woodTexMid ||= makeWoodTexture('#724c34', '#4d3120')) : _woodTexDark) : null,
  });
  const top = rbox(w, 0.14, d, 0.04, m);
  top.position.y = h;
  g.add(top);

  const legPositions = [
    [-w / 2 + 0.18, -d / 2 + 0.18],
    [w / 2 - 0.18, -d / 2 + 0.18],
    [-w / 2 + 0.18, d / 2 - 0.18],
    [w / 2 - 0.18, d / 2 - 0.18],
  ];
  for (const [lx, lz] of legPositions) {
    const leg = rbox(0.16, h, 0.16, 0.03, m);
    leg.position.set(lx, h / 2, lz);
    g.add(leg);
  }
  const panel = rbox(w - 0.36, h * 0.62, 0.08, 0.02, mat(woodColor - 0x0a0705, { roughness: 0.78 }));
  panel.position.set(0, h * 0.60, d / 2 - 0.18);
  g.add(panel);
  return g;
}

export function createChair(woodColor = PALETTE.woodDark) {
  const g = new THREE.Group();
  const m = mat(woodColor, { roughness: 0.75 });
  const seat = rbox(0.95, 0.12, 0.90, 0.04, m);
  seat.position.y = 0.68;
  g.add(seat);
  const back = rbox(0.95, 0.98, 0.12, 0.04, m);
  back.position.set(0, 1.18, -0.40);
  g.add(back);
  for (const [lx, lz] of [[-0.38, -0.35], [0.38, -0.35], [-0.38, 0.35], [0.38, 0.35]]) {
    const leg = rbox(0.12, 0.68, 0.12, 0.02, m);
    leg.position.set(lx, 0.34, lz);
    g.add(leg);
  }
  return g;
}

export function createNotebook(scale = 1) {
  const g = new THREE.Group();
  const cover = rbox(1.18, 0.045, 0.78, 0.015, mat(0x2d241e, { roughness: 0.8 }));
  cover.position.y = 0.022;
  const pageL = rbox(0.54, 0.055, 0.70, 0.015, mat(PALETTE.cream, { roughness: 0.85 }));
  pageL.position.set(-0.28, 0.055, 0);
  pageL.rotation.z = 0.04;
  const pageR = rbox(0.54, 0.055, 0.70, 0.015, mat(PALETTE.cream, { roughness: 0.85 }));
  pageR.position.set(0.28, 0.055, 0);
  pageR.rotation.z = -0.04;
  const ribbon = rbox(0.05, 0.02, 0.42, 0.008, mat(PALETTE.gold, { roughness: 0.45, metalness: 0.35 }));
  ribbon.position.set(0.14, 0.06, 0.32);
  g.add(cover, pageL, pageR, ribbon);
  g.scale.setScalar(scale);
  return g;
}

export function createCoin(radius = 0.24, height = 0.075) {
  const m = mat(PALETTE.gold, {
    roughness: 0.28,
    metalness: 0.78,
    emissive: 0x5c4310,
    emissiveIntensity: 0.22,
  });
  const coin = new THREE.Mesh(new THREE.CylinderGeometry(radius, radius, height, 10), m);
  coin.castShadow = true;
  coin.receiveShadow = true;
  return coin;
}

export function createEnvelope(scale = 1) {
  const m = mat(PALETTE.cream, { roughness: 0.86 });
  const env = rbox(0.56, 0.035, 0.34, 0.01, m);
  env.scale.setScalar(scale);
  return env;
}

export function createEnvelopeStack(count = 10, seed = 1) {
  const g = new THREE.Group();
  for (let i = 0; i < count; i++) {
    const e = createEnvelope(1.0 + (hash01(i + seed) - 0.5) * 0.12);
    e.position.set(
      (hash01(i * 3 + seed) - 0.5) * 0.09,
      i * 0.038 + 0.02,
      (hash01(i * 7 + seed) - 0.5) * 0.09
    );
    e.rotation.y = (hash01(i * 13 + seed) - 0.5) * 0.32;
    g.add(e);
  }
  return g;
}

export function createCar(type = 'suv') {
  const g = new THREE.Group();
  const isSuv = type === 'suv';
  const bodyColor = isSuv ? PALETTE.suvBlack : PALETTE.sedanBlue;
  const bodyMat = mat(bodyColor, { roughness: isSuv ? 0.26 : 0.55, metalness: isSuv ? 0.55 : 0.25 });
  const glassMat = mat(0x1a2638, { roughness: 0.15, metalness: 0.7 });
  const tireMat = mat(0x121214, { roughness: 0.92 });
  const rimMat = mat(0x7c8089, { roughness: 0.35, metalness: 0.75 });
  const headMat = mat(0xfff1c9, { emissive: 0xffe4a0, emissiveIntensity: 1.8 });
  const tailMat = mat(0xc43b31, { emissive: 0x99261d, emissiveIntensity: 1.2 });

  const w = isSuv ? 1.82 : 1.56;
  const len = isSuv ? 3.85 : 3.25;
  const baseH = isSuv ? 0.86 : 0.62;
  const cabH = isSuv ? 0.78 : 0.58;
  const cabLen = isSuv ? 2.55 : 1.72;

  const base = rbox(w, baseH, len, 0.12, bodyMat);
  base.position.y = 0.42 + baseH / 2;
  g.add(base);

  const cabin = rbox(w * 0.88, cabH, cabLen, 0.12, bodyMat);
  cabin.position.set(0, 0.42 + baseH + cabH / 2 - 0.08, isSuv ? -0.32 : -0.18);
  g.add(cabin);

  // Windshield & windows
  const ws = rbox(w * 0.82, cabH * 0.68, cabLen * 1.02, 0.06, glassMat);
  ws.position.set(0, cabin.position.y + 0.04, cabin.position.z);
  g.add(ws);

  // Wheels
  const wheelR = isSuv ? 0.44 : 0.34;
  const wheelX = w / 2 - 0.04;
  const wheelZ = len * 0.32;
  for (const sx of [-1, 1]) {
    for (const sz of [-1, 1]) {
      const tire = new THREE.Mesh(new THREE.CylinderGeometry(wheelR, wheelR, 0.28, 16), tireMat);
      tire.rotation.z = Math.PI / 2;
      tire.position.set(sx * wheelX, wheelR, sz * wheelZ);
      tire.castShadow = true;
      const rim = new THREE.Mesh(new THREE.CylinderGeometry(wheelR * 0.54, wheelR * 0.54, 0.30, 10), rimMat);
      rim.rotation.z = Math.PI / 2;
      rim.position.copy(tire.position);
      g.add(tire, rim);
    }
  }

  // Headlights & taillights
  for (const sx of [-1, 1]) {
    const hl = rbox(0.32, 0.14, 0.06, 0.02, headMat);
    hl.position.set(sx * (w * 0.32), 0.42 + baseH * 0.62, len / 2 + 0.01);
    const tl = rbox(0.28, 0.13, 0.06, 0.02, tailMat);
    tl.position.set(sx * (w * 0.32), 0.42 + baseH * 0.62, -len / 2 - 0.01);
    g.add(hl, tl);
  }
  return g;
}

export function createStarryWindow(w = 3.2, h = 2.8, rainMode = false) {
  const g = new THREE.Group();
  const frameMat = mat(0x231b15, { roughness: 0.78 });

  // Rich twilight-to-midnight vertical gradient sky canvas (zero flat blue!)
  const sc = document.createElement('canvas');
  sc.width = 256; sc.height = 256;
  const sctx = sc.getContext('2d');
  const sg = sctx.createLinearGradient(0, 0, 0, 256);
  sg.addColorStop(0.0, rainMode ? '#0b1220' : '#0b1730');
  sg.addColorStop(0.65, rainMode ? '#142034' : '#182c54');
  sg.addColorStop(1.0, rainMode ? '#1d2738' : '#2a334d');
  sctx.fillStyle = sg;
  sctx.fillRect(0, 0, 256, 256);
  const skyTex = new THREE.CanvasTexture(sc);
  skyTex.colorSpace = THREE.SRGBColorSpace;

  const sky = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ map: skyTex }));
  sky.position.z = -0.15;
  g.add(sky);

  // Subtle glowing crescent/full moon in non-rain scenes
  if (!rainMode) {
    const moon = new THREE.Sprite(
      new THREE.SpriteMaterial({
        map: makeSoftGlowCanvas('rgba(255,246,214,0.95)', 'rgba(235,212,155,0.40)', 'rgba(180,175,140,0.05)'),
        transparent: true,
        blending: THREE.AdditiveBlending,
        depthWrite: false,
      })
    );
    moon.scale.set(1.0, 1.0, 1);
    moon.position.set(w * 0.24, h * 0.27, -0.13);
    g.add(moon);
  }

  // Faint distant city skyline silhouettes + glowing windows
  for (let i = 0; i < 8; i++) {
    const bw = 0.28 + hash01(i * 3) * 0.25;
    const bh = 0.5 + hash01(i * 7) * 0.9;
    const b = new THREE.Mesh(
      new THREE.PlaneGeometry(bw, bh),
      new THREE.MeshBasicMaterial({ color: 0x162238 })
    );
    b.position.set(-w / 2 + 0.25 + i * (w / 8.2), -h / 2 + bh / 2, -0.12);
    g.add(b);
    // warm distant lit window dots
    for (let j = 0; j < 3; j++) {
      if (hash01(i * 17 + j * 5) > 0.42) {
        const dot = new THREE.Mesh(
          new THREE.PlaneGeometry(0.06, 0.06),
          new THREE.MeshBasicMaterial({ color: j === 0 ? PALETTE.goldBright : 0xe0b563 })
        );
        dot.position.set(
          b.position.x + (hash01(i + j * 9) - 0.5) * bw * 0.5,
          b.position.y + (hash01(i * 2 + j * 11) - 0.5) * bh * 0.5,
          -0.11
        );
        g.add(dot);
      }
    }
  }

  // Stars
  if (!rainMode) {
    for (let i = 0; i < 24; i++) {
      const s = new THREE.Mesh(
        new THREE.SphereGeometry(0.02 + hash01(i * 23) * 0.022, 6, 6),
        new THREE.MeshBasicMaterial({ color: 0xfff3cf })
      );
      s.position.set(
        (hash01(i * 13 + 2) - 0.5) * (w - 0.4),
        hash01(i * 19 + 3) * (h * 0.55) - 0.05,
        -0.10
      );
      g.add(s);
    }
  }

  // Window frame + mullions
  const barT = 0.14;
  const topB = rbox(w + barT * 2, barT, 0.22, 0.02, frameMat);
  topB.position.set(0, h / 2 + barT / 2, 0);
  const botB = rbox(w + barT * 2 + 0.12, barT * 1.15, 0.30, 0.02, frameMat);
  botB.position.set(0, -h / 2 - barT / 2, 0.04);
  const leftB = rbox(barT, h, 0.22, 0.02, frameMat);
  leftB.position.set(-w / 2 - barT / 2, 0, 0);
  const rightB = leftB.clone();
  rightB.position.x = w / 2 + barT / 2;
  const vMid = rbox(0.075, h, 0.14, 0.015, frameMat);
  vMid.position.set(0, 0, 0);
  const hMid = rbox(w, 0.065, 0.12, 0.015, frameMat);
  hMid.position.set(0, 0.12, 0);
  g.add(topB, botB, leftB, rightB, vMid, hMid);

  return g;
}

// Clean minimal ambient — NO soap-bubble spheres! Only whisper-faint warm bokeh specks if requested.
export function createFloatingOrbs(count = 10, spreadX = 4, spreadY = 3, spreadZ = 3, _color = PALETTE.goldBright) {
  if (!_softBokehTex) _softBokehTex = makeSoftGlowCanvas('rgba(255,232,168,0.22)', 'rgba(229,190,103,0.07)', 'rgba(0,0,0,0)');
  const g = new THREE.Group();
  const specks = [];
  for (let i = 0; i < Math.min(count, 10); i++) {
    const sp = new THREE.Sprite(
      new THREE.SpriteMaterial({
        map: _softBokehTex,
        transparent: true,
        blending: THREE.AdditiveBlending,
        depthWrite: false,
      })
    );
    const sz = 0.08 + hash01(i * 11) * 0.09;
    sp.scale.set(sz, sz, 1);
    const base = {
      x: (hash01(i * 11 + 3) - 0.5) * spreadX,
      y: (hash01(i * 17 + 5) - 0.5) * spreadY,
      z: (hash01(i * 23 + 7) - 0.5) * spreadZ,
      speed: 0.08 + hash01(i * 29 + 9) * 0.14,
      sway: 0.06 + hash01(i * 31 + 11) * 0.12,
      phase: hash01(i * 37 + 13) * Math.PI * 2,
    };
    sp.position.set(base.x, base.y, base.z);
    g.add(sp);
    specks.push({ mesh: sp, base });
  }
  return {
    group: g,
    update(t) {
      for (const o of specks) {
        const yRange = spreadY;
        const yOff = ((t * o.base.speed + o.base.phase) % yRange) - yRange / 2;
        o.mesh.position.set(
          o.base.x + Math.sin(t * 0.6 + o.base.phase) * o.base.sway,
          yOff,
          o.base.z + Math.cos(t * 0.5 + o.base.phase) * o.base.sway * 0.5
        );
      }
    },
  };
}

export function createRainStreaks(count = 42, w = 3.0, h = 2.6) {
  const g = new THREE.Group();
  const drops = [];
  const dropMat = new THREE.MeshBasicMaterial({
    color: 0xaec8e8,
    transparent: true,
    opacity: 0.42,
    depthWrite: false,
  });
  for (let i = 0; i < count; i++) {
    const len = 0.22 + hash01(i * 5) * 0.24;
    const mesh = new THREE.Mesh(new THREE.BoxGeometry(0.016, len, 0.016), dropMat);
    const meta = {
      x: (hash01(i * 13 + 2) - 0.5) * (w - 0.15),
      speed: 3.4 + hash01(i * 17 + 1) * 1.9,
      phase: hash01(i * 23 + 3) * h,
    };
    g.add(mesh);
    drops.push({ mesh, meta });
  }
  return {
    group: g,
    update(t) {
      for (const d of drops) {
        const y = h / 2 - ((t * d.meta.speed + d.meta.phase) % h);
        d.mesh.position.set(d.meta.x, y, -0.04);
      }
    },
  };
}

export function createSteamPuffs(count = 6) {
  if (!_softSteamTex) _softSteamTex = makeSoftGlowCanvas('rgba(244,238,226,0.34)', 'rgba(235,228,215,0.14)', 'rgba(0,0,0,0)');
  const g = new THREE.Group();
  const puffs = [];
  for (let i = 0; i < count; i++) {
    const m = new THREE.SpriteMaterial({
      map: _softSteamTex,
      transparent: true,
      opacity: 0.4,
      depthWrite: false,
    });
    const sp = new THREE.Sprite(m);
    g.add(sp);
    puffs.push({ mesh: sp, mat: m, phase: i / count });
  }
  return {
    group: g,
    update(t) {
      for (const p of puffs) {
        const u = (t * 0.38 + p.phase) % 1.0;
        p.mesh.position.set(
          Math.sin(u * 5 + p.phase * 12) * 0.05,
          u * 0.56,
          0
        );
        const s = 0.24 + u * 0.38;
        p.mesh.scale.set(s, s, 1);
        p.mat.opacity = Math.sin(u * Math.PI) * 0.55;
      }
    },
  };
}

export function createGlassJarWithCoins(coinCount = 7) {
  const g = new THREE.Group();
  const jarMat = new THREE.MeshPhysicalMaterial({
    color: 0xe6f0ff,
    transparent: true,
    opacity: 0.24,
    roughness: 0.12,
    metalness: 0.05,
    depthWrite: false,
  });
  const glass = new THREE.Mesh(new THREE.CylinderGeometry(0.30, 0.30, 0.76, 16), jarMat);
  glass.position.y = 0.38;
  const lid = new THREE.Mesh(
    new THREE.CylinderGeometry(0.28, 0.29, 0.09, 16),
    mat(PALETTE.woodLight, { roughness: 0.6 })
  );
  lid.position.y = 0.79;
  g.add(glass, lid);

  const coins = [];
  for (let i = 0; i < coinCount; i++) {
    const c = createCoin(0.21, 0.065);
    c.position.y = 0.05 + i * 0.072;
    g.add(c);
    coins.push(c);
  }
  const glow = new THREE.PointLight(PALETTE.goldBright, 2.2, 3.0);
  glow.position.set(0, 0.35, 0.2);
  g.add(glow);
  return { group: g, coins };
}

export function createArmchair() {
  const g = new THREE.Group();
  const m = mat(0x282d38, { roughness: 0.88 });
  const cushion = rbox(1.42, 0.34, 1.30, 0.12, m);
  cushion.position.y = 0.56;
  const base = rbox(1.48, 0.36, 1.34, 0.08, mat(0x1f232c, { roughness: 0.9 }));
  base.position.y = 0.28;
  const back = rbox(1.46, 1.25, 0.32, 0.12, m);
  back.position.set(0, 1.08, -0.52);
  const armL = rbox(0.28, 0.72, 1.32, 0.10, m);
  armL.position.set(-0.72, 0.76, -0.02);
  const armR = armL.clone();
  armR.position.x = 0.72;
  g.add(base, cushion, back, armL, armR);
  return g;
}

export function createSuburbanHouse() {
  const g = new THREE.Group();
  const wallMat = mat(PALETTE.houseWall, { roughness: 0.85 });
  const roofMat = mat(PALETTE.roof, { roughness: 0.88 });
  const woodMat = mat(PALETTE.woodMid, { roughness: 0.78 });
  const litWinMat = mat(0xffe1a0, { emissive: PALETTE.gold, emissiveIntensity: 1.8 });
  const darkWinMat = mat(0x1b2638, { roughness: 0.3 });

  const main = rbox(5.6, 3.8, 3.8, 0.06, wallMat);
  main.position.set(0, 1.9, 0);
  g.add(main);

  // Gable roof prism
  const roofGeo = new THREE.ConeGeometry(4.2, 2.0, 4);
  const roof = new THREE.Mesh(roofGeo, roofMat);
  roof.rotation.y = Math.PI / 4;
  roof.scale.set(1.18, 1.0, 0.86);
  roof.position.set(0, 4.75, 0);
  roof.castShadow = true;
  g.add(roof);

  // Front porch & door
  const porchFloor = rbox(2.5, 0.22, 1.4, 0.03, mat(0x5b5046, { roughness: 0.86 }));
  porchFloor.position.set(0.6, 0.11, 2.55);
  const porchRoof = rbox(2.7, 0.18, 1.5, 0.04, roofMat);
  porchRoof.position.set(0.6, 2.15, 2.55);
  const postL = rbox(0.14, 2.0, 0.14, 0.02, mat(PALETTE.houseTrim, { roughness: 0.8 }));
  postL.position.set(-0.55, 1.15, 3.12);
  const postR = postL.clone();
  postR.position.x = 1.75;
  const door = rbox(0.92, 1.82, 0.12, 0.03, woodMat);
  door.position.set(0.6, 1.12, 1.91);
  g.add(porchFloor, porchRoof, postL, postR, door);

  // Warm porch lantern
  const porchBulb = new THREE.Mesh(new THREE.SphereGeometry(0.10, 10, 10), litWinMat);
  porchBulb.position.set(-0.08, 1.65, 2.04);
  const porchLight = new THREE.PointLight(PALETTE.goldBright, 9.0, 10.0, 1.5);
  porchLight.position.set(0.25, 1.65, 2.45);
  g.add(porchBulb, porchLight);

  // Windows
  const winUp = rbox(1.1, 0.92, 0.10, 0.02, litWinMat);
  winUp.position.set(0.6, 2.95, 1.92);
  const winLeft = rbox(1.0, 0.86, 0.10, 0.02, darkWinMat);
  winLeft.position.set(-1.6, 1.55, 1.92);
  const winRight = rbox(0.92, 0.86, 0.10, 0.02, litWinMat);
  winRight.position.set(1.9, 1.55, 1.92);
  g.add(winUp, winLeft, winRight);

  return g;
}

export function createKeyFob() {
  const g = new THREE.Group();
  const body = rbox(0.22, 0.07, 0.40, 0.03, mat(0x191b1f, { roughness: 0.4, metalness: 0.35 }));
  const btn = rbox(0.08, 0.02, 0.08, 0.01, mat(0x555b66, { roughness: 0.4 }));
  btn.position.set(0, 0.04, 0.06);
  const ring = new THREE.Mesh(new THREE.TorusGeometry(0.09, 0.015, 8, 16), mat(0x9ca0aa, { roughness: 0.25, metalness: 0.85 }));
  ring.rotation.x = Math.PI / 2;
  ring.position.set(0, 0, -0.26);
  g.add(body, btn, ring);
  return g;
}
