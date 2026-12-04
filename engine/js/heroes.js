// 可替换主角系统：marble（多材质风格弹珠）、stickman（线条小人跑酷）、pudding-dog（Q弹布丁小狗）
// 所有姿态、表情、形变和拖尾都是时间 t 与 level.stateAt(t) 的纯函数，确保多进程跳帧渲染与首尾无缝循环 100% 精确。
import * as THREE from 'three';
import { R, ZB } from './level.js';

const clamp = (v, a, b) => Math.max(a, Math.min(b, v));

function canvasTex(w, h, paint) {
  const c = document.createElement('canvas');
  c.width = w; c.height = h;
  paint(c.getContext('2d'), w, h);
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  t.anisotropy = 4;
  return t;
}

function marbleTextures(hex, finish = 'glass') {
  const base = new THREE.Color(hex);
  const dark = base.clone().multiplyScalar(finish === 'neon' ? 0.25 : 0.38);
  const light = base.clone().lerp(new THREE.Color('#ffffff'), finish === 'gold' ? 0.72 : 0.55);
  const css = (c) => '#' + c.getHexString(THREE.SRGBColorSpace);
  const W = 512, H = 256;
  const bands = (g, width, color, amp = 1) => {
    g.strokeStyle = color; g.lineWidth = width; g.lineCap = 'butt';
    for (let i = -3; i < 8; i++) {
      g.beginPath();
      g.moveTo(i * 128 + 20, -10);
      g.bezierCurveTo(i * 128 + 60 * amp, 90, i * 128 + 110, 170, i * 128 + 148, H + 10);
      g.stroke();
    }
  };
  const map = canvasTex(W, H, (g) => {
    const grad = g.createLinearGradient(0, 0, 0, H);
    grad.addColorStop(0, css(base.clone().lerp(new THREE.Color('#fff'), finish === 'jade' ? 0.28 : 0.14)));
    grad.addColorStop(1, css(base.clone().multiplyScalar(finish === 'jade' ? 0.65 : 0.8)));
    g.fillStyle = grad; g.fillRect(0, 0, W, H);
    if (finish === 'jade') {
      // 玉石云纹
      bands(g, 52, 'rgba(255,255,255,0.22)', 1.2);
      bands(g, 24, css(dark), 0.9);
      bands(g, 8, 'rgba(245,250,242,0.75)', 1.1);
    } else if (finish === 'neon') {
      bands(g, 42, '#18102c');
      bands(g, 18, '#ff2e93');
      bands(g, 8, '#ffffff');
    } else {
      bands(g, 44, css(dark));
      bands(g, 18, css(light));
      bands(g, 7, '#ffffff');
    }
  });
  const emissive = canvasTex(W, H, (g) => {
    g.fillStyle = css(base.clone().multiplyScalar(finish === 'neon' ? 0.55 : 0.18));
    g.fillRect(0, 0, W, H);
    if (finish === 'neon') {
      bands(g, 42, '#000');
      bands(g, 18, '#ff2e93');
      bands(g, 9, '#ffffff');
    } else {
      bands(g, 44, '#000');
      bands(g, 18, css(base.clone().lerp(new THREE.Color('#fff'), 0.35)));
      bands(g, 7, '#ffffff');
    }
  });
  map.wrapS = emissive.wrapS = THREE.RepeatWrapping;
  return { map, emissive };
}

// 纯函数拖尾：采样过去 14 个时刻的轨迹位置，静止时自动收起（保证首尾无缝循环）
function makeTrail(scene, dotTex, color, enabled) {
  if (!enabled) return { update() {} };
  const N = 14;
  const plane = new THREE.PlaneGeometry(1, 1);
  const beads = Array.from({ length: N }, (_, i) => {
    const f = 1 - i / N;
    const m = new THREE.Mesh(
      plane,
      new THREE.MeshBasicMaterial({
        map: dotTex, color, transparent: true, depthWrite: false, opacity: 0,
      }),
    );
    m.visible = false;
    m.renderOrder = 4;
    scene.add(m);
    return { m, f };
  });
  return {
    update(lv, t, st) {
      const speed = Math.hypot(st.vel[0], st.vel[1]);
      const active = !st.resting && speed > 0.8 && t > lv.T0 + 0.08 && t < lv.T1 - 0.12;
      for (let i = 0; i < N; i++) {
        const b = beads[i];
        const tt = t - (i + 1) * 0.013;
        if (!active || tt <= lv.T0) { b.m.visible = false; continue; }
        const [x, y] = lv.posAt(tt);
        b.m.visible = true;
        b.m.position.set(x, y, ZB - 0.08 - i * 0.004);
        const sz = R * 1.45 * b.f * clamp(speed / 6, 0.45, 1.15);
        b.m.scale.set(sz, sz, 1);
        b.m.material.opacity = 0.42 * b.f * b.f * clamp(speed / 5, 0, 1);
      }
    },
  };
}

// ------------------------------------------------------------------ 1. 风格化弹珠

function createMarbleHero(scene, pack, meta, dotTex) {
  const def = pack.heroDefaults.marble;
  const color = meta.ball?.color || def.color;
  const finish = meta.ball?.finish || def.finish || 'glass';
  const tex = marbleTextures(color, finish);

  const root = new THREE.Group();
  const spin = new THREE.Group();
  const isMetal = finish === 'gold';
  const isNeon = finish === 'neon';
  const mat = new THREE.MeshPhysicalMaterial({
    map: tex.map,
    emissiveMap: tex.emissive,
    emissive: 0xffffff,
    emissiveIntensity: isNeon ? 1.15 : isMetal ? 0.35 : 0.55,
    roughness: isMetal ? 0.14 : finish === 'jade' ? 0.12 : 0.16,
    metalness: isMetal ? 0.85 : 0.1,
    clearcoat: 1,
    clearcoatRoughness: 0.06,
    envMapIntensity: isMetal ? 2.6 : 3,
  });
  const mesh = new THREE.Mesh(new THREE.SphereGeometry(R, 48, 32), mat);
  mesh.rotation.set(1.1, 0, 0.5);
  mesh.castShadow = true;
  spin.add(mesh);
  root.add(spin);

  const light = new THREE.PointLight(new THREE.Color(color), isNeon ? 1.3 : 0.55, 3.0, 1.8);
  light.position.set(0, 0, -0.25);
  root.add(light);
  scene.add(root);

  const useTrail = meta.ball?.trail ?? def.trail ?? false;
  const trail = makeTrail(scene, dotTex, meta.ball?.trailColor || def.trailColor || color, useTrail);

  return {
    root,
    update(lv, t, bx, by, st) {
      root.position.set(bx, by, ZB);
      spin.rotation.z = lv.spinAt(t);
      // 碰撞瞬间轻微果冻微弹，提升打击感
      const sq = st.ageSinceHit < 0.14 ? 0.11 * Math.exp(-st.ageSinceHit * 20) * Math.cos(st.ageSinceHit * 45) : 0;
      spin.scale.set(1 + sq, 1 - sq, 1 + sq * 0.5);
      trail.update(lv, t, st);
    },
  };
}

// ------------------------------------------------------------------ 2. 线条小人（火柴人跑酷）

function limb(mat, len, rad = 0.036) {
  const g = new THREE.Group();
  const cyl = new THREE.Mesh(new THREE.CylinderGeometry(rad, rad * 0.92, len, 12), mat);
  cyl.position.y = -len / 2;
  cyl.castShadow = true;
  const joint = new THREE.Mesh(new THREE.SphereGeometry(rad * 1.08, 12, 10), mat);
  joint.position.y = -len;
  joint.castShadow = true;
  g.add(cyl, joint);
  return g;
}

function createStickmanHero(scene, pack, meta, dotTex) {
  const def = pack.heroDefaults.stickman;
  const inkColor = meta.ball?.color || def.color;
  const accentColor = meta.ball?.accent || def.accent;
  const glow = def.glow;

  const inkMat = new THREE.MeshStandardMaterial({
    color: inkColor,
    roughness: glow ? 0.25 : 0.72,
    metalness: glow ? 0.2 : 0.02,
    emissive: glow ? inkColor : '#000000',
    emissiveIntensity: glow ? 0.95 : 0,
  });
  const headFillMat = new THREE.MeshStandardMaterial({
    color: pack.dark ? '#181826' : '#fffdf9',
    roughness: 0.7,
    emissive: glow ? inkColor : '#000000',
    emissiveIntensity: glow ? 0.15 : 0,
  });
  const accentMat = new THREE.MeshStandardMaterial({
    color: accentColor,
    roughness: 0.45,
    emissive: glow ? accentColor : '#000000',
    emissiveIntensity: glow ? 0.85 : 0,
  });

  const root = new THREE.Group();
  const body = new THREE.Group(); // 原点放在重心，站立时脚底正好落在 y = -R
  root.add(body);

  // 躯干枢纽（臀部在 y = 0.04，双腿向下约 0.34 → 脚底在 y = -0.30 = -R）
  const pelvis = new THREE.Group();
  pelvis.position.set(0, 0.04, 0);
  body.add(pelvis);

  const spineLen = 0.27;
  const spine = new THREE.Mesh(new THREE.CylinderGeometry(0.038, 0.036, spineLen, 12), inkMat);
  spine.position.y = spineLen / 2;
  spine.castShadow = true;
  pelvis.add(spine);

  const shoulder = new THREE.Group();
  shoulder.position.y = spineLen;
  pelvis.add(shoulder);

  // 头部：手绘圆圈感（浅色实心圆盘 + 粗墨环描边 + 可爱双豆眼）
  const head = new THREE.Group();
  head.position.set(0, 0.20, 0);
  shoulder.add(head);

  const headR = 0.175;
  const faceDisc = new THREE.Mesh(new THREE.SphereGeometry(headR * 0.92, 24, 18), headFillMat);
  faceDisc.scale.set(1, 1, 0.65);
  faceDisc.castShadow = true;
  const headRing = new THREE.Mesh(new THREE.TorusGeometry(headR, 0.034, 12, 32), inkMat);
  headRing.castShadow = true;
  head.add(faceDisc, headRing);

  // 豆豆眼（随朝向偏到脸前侧）
  const eyes = new THREE.Group();
  eyes.position.set(0.045, 0.02, headR * 0.62);
  const eyeGeo = new THREE.SphereGeometry(0.026, 10, 8);
  const eyeL = new THREE.Mesh(eyeGeo, inkMat); eyeL.position.set(-0.04, 0, 0);
  const eyeR = new THREE.Mesh(eyeGeo, inkMat); eyeR.position.set(0.04, 0, 0);
  eyes.add(eyeL, eyeR);
  // 踩点时的开心弯弯眼（平时隐藏）
  const happyEyes = new THREE.Group();
  happyEyes.position.set(0.045, 0.02, headR * 0.64);
  const arcGeo = new THREE.TorusGeometry(0.028, 0.011, 8, 16, Math.PI);
  const hL = new THREE.Mesh(arcGeo, inkMat); hL.position.set(-0.045, -0.008, 0);
  const hR = new THREE.Mesh(arcGeo, inkMat); hR.position.set(0.045, -0.008, 0);
  happyEyes.add(hL, hR);
  happyEyes.visible = false;
  head.add(eyes, happyEyes);

  // 灵动小围巾/飘带（让跑酷方向、速度和空翻极具张力！）
  const scarf = new THREE.Group();
  scarf.position.set(0, -0.01, 0.02);
  const knot = new THREE.Mesh(new THREE.TorusGeometry(0.055, 0.028, 8, 16), accentMat);
  knot.rotation.x = Math.PI / 2;
  const tail1 = new THREE.Mesh(new THREE.BoxGeometry(0.24, 0.055, 0.024), accentMat);
  tail1.position.set(-0.13, -0.02, -0.02);
  const tail2 = new THREE.Mesh(new THREE.BoxGeometry(0.18, 0.044, 0.02), accentMat);
  tail2.position.set(-0.28, -0.04, -0.02);
  scarf.add(knot, tail1, tail2);
  shoulder.add(scarf);

  // 双臂（上臂 + 前臂）
  const armL = limb(inkMat, 0.16, 0.032), foreL = limb(inkMat, 0.15, 0.028);
  foreL.position.y = -0.16; armL.add(foreL); armL.position.set(0, -0.02, 0.03);
  const armR = limb(inkMat, 0.16, 0.032), foreR = limb(inkMat, 0.15, 0.028);
  foreR.position.y = -0.16; armR.add(foreR); armR.position.set(0, -0.02, -0.03);
  shoulder.add(armL, armR);

  // 双腿（大腿 + 小腿）
  const legL = limb(inkMat, 0.18, 0.036), shinL = limb(inkMat, 0.17, 0.032);
  shinL.position.y = -0.18; legL.add(shinL); legL.position.set(0, 0, 0.035);
  const legR = limb(inkMat, 0.18, 0.036), shinR = limb(inkMat, 0.17, 0.032);
  shinR.position.y = -0.18; legR.add(shinR); legR.position.set(0, 0, -0.035);
  pelvis.add(legL, legR);

  if (glow) {
    const pt = new THREE.PointLight(new THREE.Color(inkColor), 1.1, 3.2, 1.8);
    pt.position.set(0, 0.2, 0.2);
    root.add(pt);
  }
  scene.add(root);

  const trail = makeTrail(scene, dotTex, accentColor, glow || pack.id === 'guofeng');

  return {
    root,
    update(lv, t, bx, by, st) {
      root.position.set(bx, by, ZB);
      const dir = st.dir || 1;
      const [vx, vy] = st.vel;

      // 左右镜像朝向：通过 X 缩放翻转角色正面朝向行进方向
      body.scale.set(dir, 1, 1);
      body.position.set(0, 0, 0);
      body.rotation.set(0, 0, 0);
      pelvis.rotation.set(0, 0, 0);
      pelvis.position.set(0, 0.04, 0);
      head.rotation.set(0, 0, 0);

      // 手绘微抖（仅运动时生效，静止时归零以保证循环首尾帧像素完全一致）
      const boil = (!st.resting && def.boil) ? Math.sin(Math.floor(t * 12) * 19.7) * def.boil : 0;
      const happy = !st.resting && st.ageSinceHit < 0.2;
      eyes.visible = !happy;
      happyEyes.visible = happy;

      if (st.resting) {
        // 开场/收尾蓄势待发站姿（首尾完全一致）
        pelvis.rotation.z = -0.14;
        legL.rotation.z = 0.28; shinL.rotation.z = -0.35;
        legR.rotation.z = -0.22; shinR.rotation.z = -0.22;
        armL.rotation.z = 0.45; foreL.rotation.z = 0.55;
        armR.rotation.z = -0.45; foreR.rotation.z = 0.45;
        tail1.rotation.z = 0.08; tail2.rotation.z = -0.1;
      } else if (st.onRail) {
        // 轨道滑板冲刺姿势：身体顺坡倾斜，双膝微蹲，双臂张开保持平衡，围巾向后狂飘
        const slope = st.railSlope * dir;
        body.rotation.z = clamp(slope * 0.7, -0.65, 0.65);
        pelvis.position.y = -0.02;
        pelvis.rotation.z = -0.28;
        legL.rotation.z = 0.58; shinL.rotation.z = -0.92;
        legR.rotation.z = -0.35; shinR.rotation.z = -0.68;
        armL.rotation.z = 1.1 + 0.16 * Math.sin(t * 10); foreL.rotation.z = 0.35;
        armR.rotation.z = -1.05 - 0.16 * Math.sin(t * 10); foreR.rotation.z = 0.4;
        head.rotation.z = 0.15 + boil * 2;
        tail1.rotation.z = 0.25 + 0.18 * Math.sin(t * 18);
        tail2.rotation.z = -0.15 + 0.25 * Math.cos(t * 18);
      } else {
        // 腾空跑酷 + 落地压扁弹跳 + 大跨度前空翻！
        const age = st.ageSinceHit;
        const dur = clamp(st.flightDur, 0.15, 1.5);
        const u = clamp(age / dur, 0, 1);

        // 碰撞瞬间下蹲挤压（Squash）
        const hitSquash = age < 0.16 ? Math.exp(-age * 16) * Math.cos(age * 32) : 0;
        const landAnticipate = st.timeToNext < 0.09 ? (1 - st.timeToNext / 0.09) * 0.35 : 0;

        // 长时间大跳跃做帅气 360° 前空翻！
        const doFlip = dur >= 0.56 && !st.softBounce && age >= 0 && age <= dur;
        if (doFlip) {
          const fu = clamp((u - 0.08) / 0.82, 0, 1);
          const ease = fu * fu * (3 - 2 * fu);
          body.rotation.z = -ease * Math.PI * 2;
          // 空翻时团身抱膝
          const tuck = Math.sin(fu * Math.PI);
          pelvis.rotation.z = -0.25 - 0.45 * tuck;
          legL.rotation.z = 0.4 + 1.15 * tuck; shinL.rotation.z = -0.5 - 1.35 * tuck;
          legR.rotation.z = -0.1 + 1.1 * tuck; shinR.rotation.z = -0.4 - 1.3 * tuck;
          armL.rotation.z = 0.9 + 0.4 * tuck; foreL.rotation.z = 0.6 + 0.7 * tuck;
          armR.rotation.z = -0.6 + 1.2 * tuck; foreR.rotation.z = 0.5 + 0.7 * tuck;
        } else {
          // 灵动跃步：按碰撞奇偶切换前后腿，更有奔跑感
          const stride = (st.hitIdx % 2 === 0 ? 1 : -1);
          const airLean = clamp(-vy * 0.045, -0.35, 0.42);
          pelvis.rotation.z = -0.18 + airLean + boil * 2;
          if (hitSquash > 0.18) {
            // 刚踩中道具：敏捷屈膝蓄力
            pelvis.position.y = 0.04 - hitSquash * 0.14;
            legL.rotation.z = 0.75 * hitSquash + 0.2; shinL.rotation.z = -1.35 * hitSquash - 0.2;
            legR.rotation.z = 0.55 * hitSquash - 0.1; shinR.rotation.z = -1.15 * hitSquash - 0.2;
            armL.rotation.z = -0.7; foreL.rotation.z = 0.9;
            armR.rotation.z = 0.9; foreR.rotation.z = 0.8;
          } else {
            // 空中舒展跨步
            const lift = clamp(vy / 8, -1, 1);
            legL.rotation.z = stride * (0.68 + 0.25 * lift) + landAnticipate * 0.3;
            shinL.rotation.z = -0.55 - 0.45 * Math.max(0, lift);
            legR.rotation.z = -stride * (0.58 - 0.15 * lift) - landAnticipate * 0.1;
            shinR.rotation.z = -0.45 - 0.3 * Math.max(0, -lift);
            armL.rotation.z = -stride * 0.85 + 0.35 * lift; foreL.rotation.z = 0.65;
            armR.rotation.z = stride * 0.95 + 0.35 * lift; foreR.rotation.z = 0.55;
          }
        }
        // 落地瞬间的弹性缩放
        const sx = 1 + hitSquash * 0.16;
        const sy = 1 - hitSquash * 0.18;
        body.scale.set(dir * sx, sy, 1);
        body.position.y = -(1 - sy) * R;
        // 围巾随垂直速度反向飞扬
        const scarfWave = clamp(-vy * 0.09, -0.75, 0.85);
        tail1.rotation.z = scarfWave + 0.16 * Math.sin(t * 16);
        tail2.rotation.z = scarfWave * 0.5 + 0.24 * Math.cos(t * 16);
      }

      trail.update(lv, t, st);
    },
  };
}

// ------------------------------------------------------------------ 3. 布丁小狗（Q 弹焦糖布丁萌宠）

function createPuddingDogHero(scene, pack, meta, dotTex) {
  const def = pack.heroDefaults['pudding-dog'];
  const bodyCol = meta.ball?.color || def.body;
  const caramelCol = meta.ball?.caramel || def.caramel;
  const cheekCol = def.cheek;

  const custardMat = new THREE.MeshPhysicalMaterial({
    color: bodyCol,
    roughness: 0.24,
    metalness: 0.02,
    clearcoat: 0.85,
    clearcoatRoughness: 0.14,
    emissive: bodyCol,
    emissiveIntensity: pack.dark ? 0.28 : 0.08,
  });
  const caramelMat = new THREE.MeshPhysicalMaterial({
    color: caramelCol,
    roughness: 0.18,
    metalness: 0.04,
    clearcoat: 1.0,
    clearcoatRoughness: 0.08,
    emissive: caramelCol,
    emissiveIntensity: pack.dark ? 0.22 : 0.04,
  });
  const darkMat = new THREE.MeshStandardMaterial({ color: '#2b1810', roughness: 0.28 });
  const cheekMat = new THREE.MeshStandardMaterial({ color: cheekCol, roughness: 0.6, emissive: cheekCol, emissiveIntensity: 0.15 });
  const pawMat = new THREE.MeshStandardMaterial({ color: '#f5dfa6', roughness: 0.45 });

  const root = new THREE.Group();
  const squashPivot = new THREE.Group();
  // 把锚点定在底部 y = -R，这样压扁和拉长时小狗屁股/爪子始终紧贴道具表面！
  squashPivot.position.set(0, -R, 0);
  root.add(squashPivot);

  const dog = new THREE.Group();
  squashPivot.add(dog);

  // Q 弹布丁梯形圆顶躯干（底宽顶圆，高约 0.64）
  const pts = [
    [0.0, 0.0], [0.29, 0.0], [0.35, 0.06], [0.36, 0.18],
    [0.33, 0.36], [0.27, 0.52], [0.17, 0.61], [0.0, 0.635],
  ].map(([x, y]) => new THREE.Vector2(x, y));
  const bodyMesh = new THREE.Mesh(new THREE.LatheGeometry(pts, 36), custardMat);
  bodyMesh.castShadow = true;
  bodyMesh.receiveShadow = true;
  dog.add(bodyMesh);

  // 焦糖布丁顶帽（点序自下而上，保证 LatheGeometry 法线朝外）+ 自然垂流焦糖边
  const capPts = [
    [0.295, 0.43], [0.328, 0.448], [0.322, 0.50], [0.272, 0.585], [0.168, 0.646], [0.0, 0.66],
  ].map(([x, y]) => new THREE.Vector2(x, y));
  const capMesh = new THREE.Mesh(new THREE.LatheGeometry(capPts, 36), caramelMat);
  capMesh.castShadow = true;
  dog.add(capMesh);

  const dripGeo = new THREE.SphereGeometry(0.068, 14, 12);
  for (let i = 0; i < 10; i++) {
    const a = (i / 10) * Math.PI * 2 + 0.15;
    const drop = new THREE.Mesh(dripGeo, caramelMat);
    const len = i % 2 ? 1.25 : 0.85;
    drop.position.set(Math.cos(a) * 0.285, 0.44 - (len - 1) * 0.028, Math.sin(a) * 0.285);
    drop.scale.set(1.2, len, 1.2);
    dog.add(drop);
  }

  // 一对超萌焦糖垂耳（挂载在左右旋转枢轴上，随重力与速度甩动！）
  const earGeo = new THREE.SphereGeometry(0.11, 18, 14);
  const makeEar = (side) => {
    const piv = new THREE.Group();
    piv.position.set(side * 0.28, 0.44, 0.04);
    const m = new THREE.Mesh(earGeo, caramelMat);
    m.scale.set(0.68, 1.38, 0.58);
    m.position.set(side * 0.05, -0.11, 0);
    m.rotation.z = side * 0.18;
    m.castShadow = true;
    piv.add(m);
    dog.add(piv);
    return piv;
  };
  const earL = makeEar(-1);
  const earR = makeEar(1);

  // 表情组（面向镜头略偏正面，超级好认！）
  const face = new THREE.Group();
  face.position.set(0, 0.29, 0.31);
  dog.add(face);

  // 普通豆豆眼（带白色小高光点）
  const normalEyes = new THREE.Group();
  const eyeGeo = new THREE.SphereGeometry(0.04, 14, 12);
  const hiGeo = new THREE.SphereGeometry(0.015, 8, 8);
  const whiteMat = new THREE.MeshBasicMaterial({ color: '#ffffff' });
  for (const s of [-1, 1]) {
    const e = new THREE.Mesh(eyeGeo, darkMat);
    e.position.set(s * 0.11, 0.03, 0);
    const hi = new THREE.Mesh(hiGeo, whiteMat);
    hi.position.set(s * 0.11 + 0.013, 0.046, 0.034);
    normalEyes.add(e, hi);
  }
  face.add(normalEyes);

  // 踩点开心眯眯眼 ^ ^
  const happyEyes = new THREE.Group();
  const arcGeo = new THREE.TorusGeometry(0.042, 0.015, 10, 18, Math.PI);
  for (const s of [-1, 1]) {
    const a = new THREE.Mesh(arcGeo, darkMat);
    a.position.set(s * 0.11, 0.018, 0.01);
    happyEyes.add(a);
  }
  happyEyes.visible = false;
  face.add(happyEyes);

  // 小黑鼻头 + 软萌小嘴 + 腮红
  const nose = new THREE.Mesh(new THREE.SphereGeometry(0.034, 14, 10), darkMat);
  nose.scale.set(1.25, 0.85, 0.9);
  nose.position.set(0, -0.015, 0.025);
  face.add(nose);

  const mouthGeo = new THREE.TorusGeometry(0.032, 0.011, 8, 16, Math.PI);
  for (const s of [-1, 1]) {
    const m = new THREE.Mesh(mouthGeo, darkMat);
    m.rotation.z = Math.PI;
    m.position.set(s * 0.031, -0.048, 0.018);
    face.add(m);
  }

  const cheekGeo = new THREE.SphereGeometry(0.046, 12, 10);
  for (const s of [-1, 1]) {
    const ch = new THREE.Mesh(cheekGeo, cheekMat);
    ch.scale.set(1.25, 0.72, 0.45);
    ch.position.set(s * 0.165, -0.025, -0.02);
    face.add(ch);
  }

  // 两只小短手 + 两只小肉脚 + 小摇尾巴
  const pawGeo = new THREE.SphereGeometry(0.062, 12, 10);
  const pawL = new THREE.Mesh(pawGeo, pawMat); pawL.position.set(-0.18, 0.055, 0.22); pawL.scale.set(0.9, 0.75, 1.1);
  const pawR = new THREE.Mesh(pawGeo, pawMat); pawR.position.set(0.18, 0.055, 0.22); pawR.scale.set(0.9, 0.75, 1.1);
  dog.add(pawL, pawR);

  const tailPivot = new THREE.Group();
  tailPivot.position.set(0, 0.14, -0.32);
  const tailMesh = new THREE.Mesh(new THREE.SphereGeometry(0.068, 12, 10), caramelMat);
  tailMesh.scale.set(0.85, 1.35, 0.85);
  tailMesh.position.set(0, 0.05, -0.03);
  tailPivot.add(tailMesh);
  dog.add(tailPivot);

  const light = new THREE.PointLight(new THREE.Color(bodyCol), pack.dark ? 1.0 : 0.45, 2.8, 1.8);
  light.position.set(0, 0.3, 0.35);
  root.add(light);
  scene.add(root);

  const trail = makeTrail(scene, dotTex, pack.dark ? bodyCol : cheekCol, pack.dark);

  return {
    root,
    update(lv, t, bx, by, st) {
      root.position.set(bx, by, ZB);
      const [vx, vy] = st.vel;
      const dir = st.dir || 1;
      dog.rotation.y = dir * 0.24;
      if (st.resting) {
        squashPivot.scale.set(1, 1, 1); squashPivot.rotation.z = 0;
        earL.rotation.z = 0; earR.rotation.z = 0; tailPivot.rotation.z = 0;
        normalEyes.visible = true; happyEyes.visible = false;
      } else if (st.onRail) {
        squashPivot.scale.set(1.12, 0.86, 1.05); squashPivot.rotation.z = clamp(st.railSlope * 0.65, -0.55, 0.55);
        earL.rotation.z = -0.55 - 0.18 * Math.sin(t * 20); earR.rotation.z = 0.55 + 0.18 * Math.sin(t * 20);
        tailPivot.rotation.z = 0.55 * Math.sin(t * 26);
        normalEyes.visible = false; happyEyes.visible = true;
      } else {
        const age = st.ageSinceHit;
        const hitJiggle = age < 0.42 ? Math.exp(-age * 9.5) * Math.cos(age * 26) : 0;
        const airStretch = clamp(Math.abs(vy) * 0.015, 0, 0.14) * (vy > 0 ? 1 : 0.65);
        const sy = clamp(1 - 0.32 * hitJiggle + airStretch, 0.64, 1.24);
        const sxz = 1 / Math.sqrt(sy);
        squashPivot.scale.set(sxz, sy, sxz);
        squashPivot.rotation.z = clamp(-vx * 0.042, -0.28, 0.28);
        const flop = clamp(-vy * 0.085, -0.42, 0.95) + hitJiggle * 0.38;
        earL.rotation.z = -flop; earR.rotation.z = flop;
        pawL.position.y = 0.055 + clamp(vy * 0.008, -0.03, 0.05);
        pawR.position.y = 0.055 + clamp(vy * 0.008, -0.03, 0.05);
        tailPivot.rotation.z = 0.35 * Math.sin(t * 18);
        const happy = age < 0.24;
        normalEyes.visible = !happy; happyEyes.visible = happy;
      }
      trail.update(lv, t, st);
    },
  };
}

// ------------------------------------------------------------------ 4. 立体厚卡卡通精灵主角（专属宠物布丁柴犬 / 自定义角色）

async function loadSpritePose(loader, url, dark) {
  const tex = await loader.loadAsync(url).catch(() => null);
  if (!tex) return null;
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.anisotropy = 8;
  const im = tex.image;
  const cv = document.createElement('canvas');
  cv.width = im.width; cv.height = im.height;
  const g = cv.getContext('2d');
  g.drawImage(im, 0, 0);
  g.globalCompositeOperation = 'source-in';
  g.fillStyle = '#fffdf8';
  g.fillRect(0, 0, cv.width, cv.height);
  const sil = new THREE.CanvasTexture(cv);
  sil.colorSpace = THREE.SRGBColorSpace;

  const frontMat = new THREE.MeshStandardMaterial({
    map: tex,
    alphaTest: 0.42,
    alphaToCoverage: true,
    roughness: 0.42,
    metalness: 0.02,
    emissive: 0xffffff,
    emissiveMap: tex,
    emissiveIntensity: dark ? 0.38 : 0.14,
  });
  const edgeMat = new THREE.MeshStandardMaterial({
    map: sil,
    alphaTest: 0.42,
    color: dark ? 0xf5ebd8 : 0xfbf7ee,
    roughness: 0.68,
    side: THREE.DoubleSide,
  });
  return { ar: im.width / im.height, frontMat, edgeMat };
}

async function createSpriteHero(scene, pack, meta, dotTex, urls) {
  const loader = new THREE.TextureLoader();
  const poseNames = ['idle', 'jump', 'happy', 'slide'];
  const loaded = {};
  await Promise.all(poseNames.map(async (p) => {
    if (urls[p]) loaded[p] = await loadSpritePose(loader, urls[p], pack.dark);
  }));
  const fallback = loaded.idle || loaded.jump || loaded.happy || loaded.slide;
  if (!fallback) return null;

  const root = new THREE.Group();
  const squashPivot = new THREE.Group();
  // 锚点落在底部 y = -R，保证布丁的爪子精准踩在每一个道具表面与轨道上
  squashPivot.position.set(0, -R, 0);
  root.add(squashPivot);

  const facing = new THREE.Group();
  squashPivot.add(facing);

  const plane = new THREE.PlaneGeometry(1, 1);
  const H_WORLD = meta.ball?.size || 1.02; // 在 9:16 竖屏里醒目又可爱的卡通立绘高度
  const cards = {};

  for (const p of poseNames) {
    const info = loaded[p] || fallback;
    const g = new THREE.Group();
    const h = H_WORLD, w = H_WORLD * info.ar;
    // 正面（朝右）+ 背面镜像（朝左，通过 facing.rotation.y = PI 翻转，光照与法线 100% 正确）+ 4 层厚卡夹心
    // 略微下沉贴图锚点（h * 0.43），抵消贴纸外圈白边与透明边距，让布丁的肉垫紧贴道具表面！
    const f1 = new THREE.Mesh(plane, info.frontMat);
    f1.scale.set(w, h, 1); f1.position.set(0, h * 0.43, 0.045); f1.castShadow = true; f1.receiveShadow = false;
    const f2 = new THREE.Mesh(plane, info.frontMat);
    f2.scale.set(w, h, 1); f2.position.set(0, h * 0.43, -0.045); f2.rotation.y = Math.PI; f2.castShadow = true; f2.receiveShadow = false;
    g.add(f1, f2);
    for (const z of [-0.03, -0.01, 0.01, 0.03]) {
      const mid = new THREE.Mesh(plane, info.edgeMat);
      mid.scale.set(w, h, 1); mid.position.set(0, h * 0.43, z); mid.castShadow = true;
      g.add(mid);
    }
    g.visible = p === 'idle';
    facing.add(g);
    cards[p] = g;
  }

  const pt = new THREE.PointLight(new THREE.Color('#ffd8a8'), pack.dark ? 1.15 : 0.35, 3.0, 1.8);
  pt.position.set(0, 0.4, 0.45);
  root.add(pt);
  scene.add(root);

  const trail = makeTrail(scene, dotTex, pack.dark ? '#ffcf86' : '#f28b66', pack.dark || pack.id === 'guofeng');
  let activePose = 'idle';
  const showPose = (name) => {
    if (name === activePose) return;
    cards[activePose].visible = false;
    cards[name].visible = true;
    activePose = name;
  };

  return {
    root,
    update(lv, t, bx, by, st) {
      root.position.set(bx, by, ZB);
      const [vx, vy] = st.vel;
      const dir = st.dir || 1;
      // 朝向：向右 0，向左翻转 180°（带微倾立体感）
      facing.rotation.y = dir >= 0 ? 0.06 : Math.PI - 0.06;

      if (st.resting) {
        showPose('idle');
        squashPivot.scale.set(1, 1, 1);
        squashPivot.rotation.z = 0;
      } else if (st.onRail) {
        showPose('slide');
        const slope = clamp(st.railSlope, -0.58, 0.58);
        squashPivot.rotation.z = slope * 0.72;
        squashPivot.scale.set(1.06, 0.94, 1);
      } else {
        const age = st.ageSinceHit;
        const happy = age < 0.25;
        showPose(happy ? 'happy' : 'jump');
        // 踩点 Q 弹果冻压扁 + 空中舒展伸长
        const hitJiggle = age < 0.38 ? Math.exp(-age * 10) * Math.cos(age * 26) : 0;
        const airStretch = clamp(Math.abs(vy) * 0.012, 0, 0.11);
        const sy = clamp(1 - 0.24 * hitJiggle + airStretch, 0.72, 1.18);
        const sx = 1 / Math.sqrt(sy);
        squashPivot.scale.set(sx, sy, 1);
        // 空中随飞行弧线俏皮倾斜（上升微微抬头，下落微微前扑）
        const pitchTilt = clamp(vy * 0.028 * dir, -0.26, 0.3);
        squashPivot.rotation.z = pitchTilt;
      }

      trail.update(lv, t, st);
    },
  };
}

export async function createHero(heroType, scene, pack, meta, dotTex, base = 'p/') {
  if (heroType === 'stickman') return createStickmanHero(scene, pack, meta, dotTex);
  if (heroType === 'pudding-dog' || heroType === 'pudding' || heroType === 'dog') {
    const urls = meta.heroSprites || {
      idle: 'lib/heroes/pudding-dog/idle.png',
      jump: 'lib/heroes/pudding-dog/jump.png',
      happy: 'lib/heroes/pudding-dog/happy.png',
      slide: 'lib/heroes/pudding-dog/slide.png',
    };
    const sp = await createSpriteHero(scene, pack, meta, dotTex, urls);
    if (sp) return sp;
    return createPuddingDogHero(scene, pack, meta, dotTex);
  }
  if (heroType === 'custom' || heroType === 'sprite') {
    const urls = meta.heroSprites || {
      idle: `${base}hero/idle.png`,
      jump: `${base}hero/jump.png`,
      happy: `${base}hero/happy.png`,
      slide: `${base}hero/slide.png`,
    };
    const sp = await createSpriteHero(scene, pack, meta, dotTex, urls);
    if (sp) return sp;
  }
  if (heroType && heroType !== 'marble') {
    const urls = meta.heroSprites || {
      idle: `lib/heroes/${heroType}/idle.png`,
      jump: `lib/heroes/${heroType}/jump.png`,
      happy: `lib/heroes/${heroType}/happy.png`,
      slide: `lib/heroes/${heroType}/slide.png`,
    };
    const sp = await createSpriteHero(scene, pack, meta, dotTex, urls);
    if (sp) return sp;
  }
  return createMarbleHero(scene, pack, meta, dotTex);
}
