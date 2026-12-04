// 两种模式：
//   ?render=1&w=1080&h=1920           逐帧抓图（scripts/render.mjs 驱动；封面就是抓第一帧）
//   （什么都不带）                     浏览器里跟着音乐实时预览
import { attach } from './level.js';
import { Stage } from './scene.js';

const q = new URLSearchParams(location.search);
const base = q.get('base') || 'p/';
const $ = (id) => document.getElementById(id);
const canvas = $('stage'), wrap = $('wrap');
const level = attach(await (await fetch(`${base}work/level.json`, { cache: 'no-store' })).json());

if (q.has('render')) await capture(); else await preview();

async function capture() {
  document.body.classList.add('capture');
  const w = +q.get('w') || 1080, h = +q.get('h') || 1920;
  const stage = new Stage(canvas, { capture: true, shadowSize: 4096 });
  await stage.setLevel(level, base);
  stage.resize(w, h, 1);
  wrap.style.width = canvas.style.width = w + 'px';
  wrap.style.height = canvas.style.height = h + 'px';
  for (const k of ['yaw', 'pitch', 'zoom', 'dx', 'dy']) if (q.has(k)) stage.view[k] = +q.get(k);
  const api = {
    T0: level.T0, T1: level.T1, meta: level.meta,
    secs: level.secs.map(s => ({ name: s.name, t0: s.t0, n: s.n })),
    draw(t) { stage.render(t); },
    frame(t, quality = 0.95) { stage.render(t); return canvas.toDataURL('image/jpeg', quality); },
    png(t) { stage.render(t); return canvas.toDataURL('image/png'); },
  };
  stage.render(level.T0);
  window.__mb = api;
}

async function preview() {
  const stage = new Stage(canvas, { shadowSize: 2048 });
  await stage.setLevel(level, base);
  const ratio = (q.get('ratio') || '9:16').split(':').map(Number);
  const fit = () => {
    const H = innerHeight, W = Math.min(innerWidth, H * ratio[0] / ratio[1]);
    const h = W * ratio[1] / ratio[0];
    wrap.style.width = W + 'px'; wrap.style.height = h + 'px'; wrap.style.marginTop = (H - h) / 2 + 'px';
    canvas.style.width = W + 'px'; canvas.style.height = h + 'px';
    stage.resize(W, h, Math.min(devicePixelRatio, 2));
  };
  addEventListener('resize', fit);
  fit();
  stage.render(level.T0);
  const audio = new Audio(`${base}${level.meta.audio}`);
  let t0 = null, playing = false, clickOn = false, lastHit = -1, actx = null;
  const playClick = (vocal) => {
    if (!clickOn) return;
    if (!actx) actx = new (window.AudioContext || window.webkitAudioContext)();
    const nowT = actx.currentTime, osc = actx.createOscillator(), g = actx.createGain();
    osc.type = 'triangle';
    osc.frequency.setValueAtTime(vocal ? 1280 : 660, nowT);
    osc.frequency.exponentialRampToValueAtTime(vocal ? 760 : 340, nowT + 0.035);
    g.gain.setValueAtTime(0.28, nowT);
    g.gain.exponentialRampToValueAtTime(0.001, nowT + 0.045);
    osc.connect(g).connect(actx.destination);
    osc.start(nowT); osc.stop(nowT + 0.05);
  };
  const now = () => (!playing ? level.T0 : audio.paused && audio.currentTime === 0 ? level.T0 + (performance.now() - t0) / 1000 : audio.currentTime);
  $('go').onclick = () => {
    $('go').style.display = 'none';
    playing = true; t0 = performance.now(); audio.currentTime = 0; lastHit = -1;
    setTimeout(() => audio.play(), -level.T0 * 1000);
  };
  if (level.meta.loop) {      // 循环片：音乐放完接着走到 T1，再从第一帧重新来
    audio.addEventListener('ended', () => {
      const tEnd = audio.duration;
      audio.currentTime = 0; lastHit = -1;
      t0 = performance.now() - (tEnd - level.T0) * 1000;
      setTimeout(() => { t0 = performance.now(); setTimeout(() => audio.play(), -level.T0 * 1000); }, Math.max(0, level.T1 - tEnd) * 1000);
    });
  }
  addEventListener('keydown', (e) => {
    if (e.key === 'ArrowRight') { audio.currentTime += 5; lastHit = -1; }
    if (e.key === 'ArrowLeft') { audio.currentTime = Math.max(0.01, audio.currentTime - 5); lastHit = -1; }
    if (e.key === ' ') audio.paused ? audio.play() : audio.pause();
    if (e.key === 'c' || e.key === 'C') clickOn = !clickOn;
  });
  const loop = () => {
    const t = now();
    stage.render(t);
    const hi = level.hitBefore(t);
    if (playing && !audio.paused && hi > lastHit && lastHit >= -1) {
      if (lastHit >= 0 && hi - lastHit <= 2) playClick(level.hits[hi]?.vocal);
      lastHit = hi;
    }
    const sec = level.secs[level.secAt(t)];
    $('hud').textContent = `${t.toFixed(1)}s · ${sec.name} · [${level.meta.style}/${level.meta.hero}] · 空格暂停 ←→ 跳转 · C 键${clickOn ? '关' : '开'}卡点音效`;
    requestAnimationFrame(loop);
  };
  loop();
}
