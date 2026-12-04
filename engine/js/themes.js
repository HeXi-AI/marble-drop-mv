// 视觉风格主题引擎：定义 6 套完整美术语言（classic / guofeng / jazz / campus / western / country）
// 每套风格控制：程序化墙面材质、暗场/暖光/霓虹灯光、轨道造型、歌词字体与排版、道具发光增益、主角默认配色与拖尾。
import * as THREE from 'three';

const DEFAULT_FONT = '"HanziPen SC","Wawati SC","Hannotate SC","BallHand","Kaiti SC","STKaiti","KaiTi","PingFang SC","Microsoft YaHei",sans-serif';

export const STYLE_PACKS = {
  classic: {
    id: 'classic',
    zh: '经典糖果',
    dark: false,
    font: DEFAULT_FONT,
    wallPattern: 'none',
    wallRoughness: 0.96,
    wallTintStrength: 1.0,
    defaultWall: '#e4dcd2',
    sunColor: '#ffffff',
    sunIntensity: 1.9,
    hemiSky: '#ffffff',
    hemiGround: '#e6e6e6',
    hemiIntensity: 0.9,
    envIntensity: 0.3,
    glowBoost: 1.0,
    rail: { style: 'metal', color: '#d4d7db', knobColor: '#d4d7db', metalness: 0.9, roughness: 0.22, emissive: '#000000', emissiveIntensity: 0 },
    decal: { fill: '#3a3633', subFill: '#6b645d', stroke: 'rgba(255,255,255,.9)', brush: 'marker', brushAlpha: 0.62, brushColor: '#ffd43b', stamp: false },
    hud: { fill: '#ffffff', stroke: '#3a312b', accent: '#ffd84a' },
    stickerOpacity: 1.0,
    heroDefaults: {
      marble: { color: '#2f7df6', finish: 'glass', trail: false },
      stickman: { color: '#2b2d42', accent: '#ff5d5d', glow: false, boil: 0.015 },
      'pudding-dog': { body: '#fff3cf', caramel: '#7c3f1d', cheek: '#ff9aa2' },
    },
  },

  guofeng: {
    id: 'guofeng',
    zh: '国风宣纸水墨',
    dark: false,
    font: '"STKaiti","KaiTi","Kaiti SC","FangSong","STSong","BallHand",serif',
    wallPattern: 'xuanpaper',
    wallRoughness: 0.99,
    wallTintStrength: 0.92,
    defaultWall: '#efe6d5',
    sunColor: '#fff6e8',
    sunIntensity: 1.55,
    hemiSky: '#fffdf7',
    hemiGround: '#dfd5c3',
    hemiIntensity: 1.05,
    envIntensity: 0.22,
    glowBoost: 0.85,
    rail: { style: 'bamboo', color: '#4d7c57', knobColor: '#c94a38', metalness: 0.08, roughness: 0.62, emissive: '#000000', emissiveIntensity: 0 },
    decal: { fill: '#221d18', subFill: '#5e5347', stroke: 'rgba(247,240,226,.88)', brush: 'ink', brushAlpha: 0.28, brushColor: '#9fb8a8', stamp: true, stampText: '韵' },
    hud: { fill: '#f7f1e3', stroke: '#231d17', accent: '#d9534f' },
    stickerOpacity: 0.88,
    heroDefaults: {
      marble: { color: '#3b8c75', finish: 'jade', trail: true, trailColor: '#569c84' },
      stickman: { color: '#1c1917', accent: '#c94a38', glow: false, boil: 0.018 },
      'pudding-dog': { body: '#faf0d7', caramel: '#8f4726', cheek: '#e87a7a' },
    },
  },

  jazz: {
    id: 'jazz',
    zh: '爵士暗场黑胶',
    dark: true,
    font: '"Georgia","STSong","Songti SC","Kaiti SC","BallHand",serif',
    wallPattern: 'artdeco',
    wallRoughness: 0.88,
    wallTintStrength: 0.95,
    defaultWall: '#1c1824',
    sunColor: '#ffd79b',
    sunIntensity: 1.65,
    hemiSky: '#ffe3b3',
    hemiGround: '#241c30',
    hemiIntensity: 0.58,
    envIntensity: 0.55,
    glowBoost: 1.65,
    rail: { style: 'brass', color: '#d8a644', knobColor: '#f2cb6d', metalness: 0.92, roughness: 0.24, emissive: '#5a3a08', emissiveIntensity: 0.22 },
    decal: { fill: '#f9ecd2', subFill: '#d4b887', stroke: 'rgba(18,12,26,.92)', brush: 'goldline', brushAlpha: 0.72, brushColor: '#d99b38', stamp: false },
    hud: { fill: '#f7ead2', stroke: '#150f1d', accent: '#f5b841' },
    stickerOpacity: 0.92,
    heroDefaults: {
      marble: { color: '#e8b34a', finish: 'gold', trail: true, trailColor: '#f5c45e' },
      stickman: { color: '#f8e6bd', accent: '#e85d75', glow: true, boil: 0.012 },
      'pudding-dog': { body: '#fce9c0', caramel: '#7c3918', cheek: '#f0828b' },
    },
  },

  campus: {
    id: 'campus',
    zh: '校园作业本手账',
    dark: false,
    font: '"HanziPen SC","BallHand","KaiTi","PingFang SC","Microsoft YaHei",sans-serif',
    wallPattern: 'notebook',
    wallRoughness: 0.96,
    wallTintStrength: 0.94,
    defaultWall: '#f7f4ea',
    sunColor: '#fffdf8',
    sunIntensity: 1.85,
    hemiSky: '#ffffff',
    hemiGround: '#e6ebf2',
    hemiIntensity: 0.95,
    envIntensity: 0.26,
    glowBoost: 0.95,
    rail: { style: 'pencil', color: '#f2b830', knobColor: '#ff7b89', metalness: 0.08, roughness: 0.55, emissive: '#000000', emissiveIntensity: 0 },
    decal: { fill: '#23395d', subFill: '#5a6f8c', stroke: 'rgba(255,255,255,.92)', brush: 'highlighter', brushAlpha: 0.56, brushColor: '#ffe066', stamp: false },
    hud: { fill: '#ffffff', stroke: '#1e3557', accent: '#ffd43b' },
    stickerOpacity: 0.96,
    heroDefaults: {
      marble: { color: '#339af0', finish: 'glass', trail: true, trailColor: '#74c0fc' },
      stickman: { color: '#1e3557', accent: '#ff6b6b', glow: false, boil: 0.02 },
      'pudding-dog': { body: '#fff3cf', caramel: '#8b451c', cheek: '#ff96a5' },
    },
  },

  western: {
    id: 'western',
    zh: '欧美赛博霓虹',
    dark: true,
    font: '"Arial Black","Impact","PingFang SC","Microsoft YaHei","BallHand",sans-serif',
    wallPattern: 'neongrid',
    wallRoughness: 0.82,
    wallTintStrength: 0.96,
    defaultWall: '#121224',
    sunColor: '#e2f4ff',
    sunIntensity: 1.5,
    hemiSky: '#8cecff',
    hemiGround: '#321445',
    hemiIntensity: 0.65,
    envIntensity: 0.65,
    glowBoost: 2.0,
    rail: { style: 'neon', color: '#00f5d4', knobColor: '#ff2e93', metalness: 0.35, roughness: 0.18, emissive: '#00d4ff', emissiveIntensity: 0.85 },
    decal: { fill: '#ffffff', subFill: '#9be8ff', stroke: '#ff2e93', brush: 'neonbar', brushAlpha: 0.85, brushColor: '#00f5d4', stamp: false },
    hud: { fill: '#ffffff', stroke: '#1a0a2e', accent: '#00f5d4' },
    stickerOpacity: 0.94,
    heroDefaults: {
      marble: { color: '#00f5d4', finish: 'neon', trail: true, trailColor: '#ff2e93' },
      stickman: { color: '#00f5d4', accent: '#ff2e93', glow: true, boil: 0.01 },
      'pudding-dog': { body: '#fff4d6', caramel: '#b5386c', cheek: '#ff5ea8' },
    },
  },

  country: {
    id: 'country',
    zh: '乡村复古木屋',
    dark: false,
    font: '"Kaiti SC","STKaiti","KaiTi","Georgia","BallHand",serif',
    wallPattern: 'wood',
    wallRoughness: 0.94,
    wallTintStrength: 0.92,
    defaultWall: '#e7d6be',
    sunColor: '#ffe7c2',
    sunIntensity: 1.8,
    hemiSky: '#fff7e6',
    hemiGround: '#ccb391',
    hemiIntensity: 0.92,
    envIntensity: 0.25,
    glowBoost: 1.0,
    rail: { style: 'wood', color: '#8f5b34', knobColor: '#d9a441', metalness: 0.12, roughness: 0.72, emissive: '#000000', emissiveIntensity: 0 },
    decal: { fill: '#3d2515', subFill: '#6e4c32', stroke: 'rgba(248,238,220,.88)', brush: 'chalk', brushAlpha: 0.55, brushColor: '#e6b85c', stamp: false },
    hud: { fill: '#fff8ec', stroke: '#3d2515', accent: '#f2b84b' },
    stickerOpacity: 0.9,
    heroDefaults: {
      marble: { color: '#c87137', finish: 'amber', trail: true, trailColor: '#e8a855' },
      stickman: { color: '#3b2414', accent: '#c9563c', glow: false, boil: 0.016 },
      'pudding-dog': { body: '#fff1cc', caramel: '#7a3b18', cheek: '#f28b79' },
    },
  },

  rock: {
    id: 'rock',
    zh: '摇滚燃场金属',
    dark: true,
    font: '"Impact","Arial Black","PingFang SC","Microsoft YaHei","BallHand",sans-serif',
    wallPattern: 'concrete',
    wallRoughness: 0.9,
    wallTintStrength: 0.96,
    defaultWall: '#1a1518',
    sunColor: '#ffceb0',
    sunIntensity: 1.65,
    hemiSky: '#ff9671',
    hemiGround: '#24141c',
    hemiIntensity: 0.62,
    envIntensity: 0.58,
    glowBoost: 1.9,
    rail: { style: 'steel', color: '#4c515c', knobColor: '#ff3b30', metalness: 0.92, roughness: 0.3, emissive: '#ff2a1f', emissiveIntensity: 0.35 },
    decal: { fill: '#ffffff', subFill: '#ffb3a7', stroke: '#e02424', brush: 'neonbar', brushAlpha: 0.88, brushColor: '#ff5722', stamp: false },
    hud: { fill: '#ffffff', stroke: '#210b0e', accent: '#ff5722' },
    stickerOpacity: 0.9,
    heroDefaults: {
      marble: { color: '#ff453a', finish: 'neon', trail: true, trailColor: '#ff9f0a' },
      stickman: { color: '#f8fafc', accent: '#ff3b30', glow: true, boil: 0.02 },
      'pudding-dog': { body: '#fff3cf', caramel: '#7c3f1d', cheek: '#ff6b6b' },
    },
  },

  classical: {
    id: 'classical',
    zh: '古典音乐厅',
    dark: false,
    font: '"Georgia","STSong","Songti SC","Kaiti SC","BallHand",serif',
    wallPattern: 'staffpaper',
    wallRoughness: 0.95,
    wallTintStrength: 0.94,
    defaultWall: '#f2ece1',
    sunColor: '#fff6e6',
    sunIntensity: 1.72,
    hemiSky: '#ffffff',
    hemiGround: '#dfd4c0',
    hemiIntensity: 0.98,
    envIntensity: 0.32,
    glowBoost: 0.95,
    rail: { style: 'brass', color: '#d4a644', knobColor: '#fff7e6', metalness: 0.88, roughness: 0.24, emissive: '#3a2504', emissiveIntensity: 0.1 },
    decal: { fill: '#2c2219', subFill: '#6b5a46', stroke: 'rgba(255,250,242,.92)', brush: 'goldline', brushAlpha: 0.68, brushColor: '#cfa144', stamp: false },
    hud: { fill: '#fffcf5', stroke: '#2c2219', accent: '#d9a441' },
    stickerOpacity: 0.9,
    heroDefaults: {
      marble: { color: '#d9a441', finish: 'gold', trail: true, trailColor: '#f2d084' },
      stickman: { color: '#2b221a', accent: '#b8862d', glow: false, boil: 0.01 },
      'pudding-dog': { body: '#fff5dc', caramel: '#8a5022', cheek: '#f29ea6' },
    },
  },

  citypop: {
    id: 'citypop',
    zh: '港风CityPop霓虹',
    dark: true,
    font: '"PingFang SC","Microsoft YaHei","Arial Black","BallHand",sans-serif',
    wallPattern: 'vapor',
    wallRoughness: 0.85,
    wallTintStrength: 0.95,
    defaultWall: '#231638',
    sunColor: '#ffd4eb',
    sunIntensity: 1.58,
    hemiSky: '#ff9de2',
    hemiGround: '#24184a',
    hemiIntensity: 0.68,
    envIntensity: 0.62,
    glowBoost: 1.85,
    rail: { style: 'neon', color: '#ff6ec7', knobColor: '#00e5ff', metalness: 0.4, roughness: 0.18, emissive: '#ff4db8', emissiveIntensity: 0.72 },
    decal: { fill: '#fff6d6', subFill: '#a8f0ff', stroke: '#d63384', brush: 'neonbar', brushAlpha: 0.84, brushColor: '#00e5ff', stamp: false },
    hud: { fill: '#fff6d6', stroke: '#210e3a', accent: '#ff6ec7' },
    stickerOpacity: 0.92,
    heroDefaults: {
      marble: { color: '#ff6ec7', finish: 'neon', trail: true, trailColor: '#00e5ff' },
      stickman: { color: '#fff3c4', accent: '#ff6ec7', glow: true, boil: 0.012 },
      'pudding-dog': { body: '#fff3cf', caramel: '#8f3f58', cheek: '#ff70a6' },
    },
  },

  lofi: {
    id: 'lofi',
    zh: 'Lo-Fi雨夜书房',
    dark: true,
    font: '"HanziPen SC","BallHand","Kaiti SC","PingFang SC","Microsoft YaHei",sans-serif',
    wallPattern: 'windowpane',
    wallRoughness: 0.92,
    wallTintStrength: 0.94,
    defaultWall: '#202536',
    sunColor: '#ffd8a8',
    sunIntensity: 1.48,
    hemiSky: '#ffe3bf',
    hemiGround: '#1a1f2e',
    hemiIntensity: 0.62,
    envIntensity: 0.42,
    glowBoost: 1.45,
    rail: { style: 'warmwire', color: '#c48f52', knobColor: '#ffe8a3', metalness: 0.6, roughness: 0.35, emissive: '#ffbe55', emissiveIntensity: 0.42 },
    decal: { fill: '#f6ecd8', subFill: '#b8c4d9', stroke: 'rgba(18,22,36,.9)', brush: 'chalk', brushAlpha: 0.48, brushColor: '#d99852', stamp: false },
    hud: { fill: '#f6ecd8', stroke: '#161b29', accent: '#f5b85d' },
    stickerOpacity: 0.88,
    heroDefaults: {
      marble: { color: '#f2b866', finish: 'amber', trail: true, trailColor: '#ffe0a3' },
      stickman: { color: '#f5ead6', accent: '#e8985e', glow: true, boil: 0.014 },
      'pudding-dog': { body: '#fff1cc', caramel: '#7c411e', cheek: '#f2958b' },
    },
  },

  anime: {
    id: 'anime',
    zh: '二次元日系晴空',
    dark: false,
    font: '"BallHand","HanziPen SC","PingFang SC","Microsoft YaHei",sans-serif',
    wallPattern: 'manga',
    wallRoughness: 0.94,
    wallTintStrength: 0.94,
    defaultWall: '#e6f3ff',
    sunColor: '#ffffff',
    sunIntensity: 1.98,
    hemiSky: '#ffffff',
    hemiGround: '#d8ecff',
    hemiIntensity: 1.0,
    envIntensity: 0.34,
    glowBoost: 1.15,
    rail: { style: 'manga', color: '#339af0', knobColor: '#ffd43b', metalness: 0.25, roughness: 0.35, emissive: '#1c7ed6', emissiveIntensity: 0.16 },
    decal: { fill: '#183a6e', subFill: '#4a6fa5', stroke: 'rgba(255,255,255,.96)', brush: 'highlighter', brushAlpha: 0.62, brushColor: '#74c0fc', stamp: false },
    hud: { fill: '#ffffff', stroke: '#153462', accent: '#ffd43b' },
    stickerOpacity: 0.98,
    heroDefaults: {
      marble: { color: '#339af0', finish: 'glass', trail: true, trailColor: '#ffd43b' },
      stickman: { color: '#183a6e', accent: '#ff5c8a', glow: false, boil: 0.016 },
      'pudding-dog': { body: '#fff3cf', caramel: '#8b451c', cheek: '#ff8fab' },
    },
  },

  hiphop: {
    id: 'hiphop',
    zh: '说唱街头涂鸦',
    dark: true,
    font: '"Impact","Arial Black","PingFang SC","Microsoft YaHei","BallHand",sans-serif',
    wallPattern: 'brick',
    wallRoughness: 0.92,
    wallTintStrength: 0.95,
    defaultWall: '#251c1d',
    sunColor: '#ffe3b3',
    sunIntensity: 1.68,
    hemiSky: '#ffd97d',
    hemiGround: '#24182b',
    hemiIntensity: 0.62,
    envIntensity: 0.56,
    glowBoost: 1.75,
    rail: { style: 'chrome', color: '#d8dde6', knobColor: '#ffd43b', metalness: 0.95, roughness: 0.16, emissive: '#403010', emissiveIntensity: 0.15 },
    decal: { fill: '#ffe066', subFill: '#ffffff', stroke: '#141418', brush: 'neonbar', brushAlpha: 0.85, brushColor: '#ff3b5c', stamp: false },
    hud: { fill: '#ffffff', stroke: '#141418', accent: '#ffe066' },
    stickerOpacity: 0.92,
    heroDefaults: {
      marble: { color: '#ffd43b', finish: 'gold', trail: true, trailColor: '#ff3b5c' },
      stickman: { color: '#ffe066', accent: '#ff3b5c', glow: true, boil: 0.018 },
      'pudding-dog': { body: '#fff3cf', caramel: '#7c3f1d', cheek: '#ff708d' },
    },
  },
};

export function getStylePack(name) {
  return STYLE_PACKS[name] || STYLE_PACKS.classic;
}

// 伪随机数（保证每次渲染纹理 100% 确定性）
function rng(seed) {
  let a = seed | 0;
  return () => {
    a = (a + 0x6D2B79F5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

/**
 * 程序化生成无缝平铺（tileable）的墙面贴图（偏中性灰度/微妙着色，通过 wallMat.color 乘法跟随段落平滑变色）。
 * 返回 null（classic 纯色）或 THREE.CanvasTexture。
 */
export function makeWallTexture(styleName) {
  const pack = getStylePack(styleName);
  const pat = pack.wallPattern;
  if (!pat || pat === 'none') return null;

  const S = 512;
  const c = document.createElement('canvas');
  c.width = S;
  c.height = S;
  const g = c.getContext('2d');
  const r = rng(pat.length * 997 + pat.charCodeAt(0) * 31);

  if (pat === 'xuanpaper') {
    // 宣纸纤维 + 淡雅云烟水墨晕染（整体接近白色，保留材质乘法空间）
    g.fillStyle = '#fcfaf5';
    g.fillRect(0, 0, S, S);
    // 柔和晕染云气（四角镜像保证无缝平铺）
    for (let i = 0; i < 16; i++) {
      const x = r() * S, y = r() * S, rad = 55 + r() * 110;
      const col = i % 3 === 0 ? 'rgba(130,152,142,0.06)' : 'rgba(140,126,105,0.05)';
      for (const ox of [-S, 0, S]) for (const oy of [-S, 0, S]) {
        const gr = g.createRadialGradient(x + ox, y + oy, 4, x + ox, y + oy, rad);
        gr.addColorStop(0, col);
        gr.addColorStop(1, 'rgba(255,255,255,0)');
        g.fillStyle = gr;
        g.fillRect(0, 0, S, S);
      }
    }
    // 细宣纸纤维丝
    g.lineWidth = 1;
    for (let i = 0; i < 420; i++) {
      const x = r() * S, y = r() * S, len = 8 + r() * 24, a = r() * Math.PI * 2;
      g.strokeStyle = i % 2 ? 'rgba(160,145,120,0.09)' : 'rgba(255,255,255,0.22)';
      g.beginPath();
      g.moveTo(x, y);
      g.lineTo(x + Math.cos(a) * len, y + Math.sin(a) * len);
      g.stroke();
    }
    // 极淡古典回纹竖线（淡淡书卷气息）
    g.strokeStyle = 'rgba(150,130,105,0.09)';
    g.lineWidth = 1.5;
    for (let x = 64; x < S; x += 128) {
      g.beginPath(); g.moveTo(x, 0); g.lineTo(x, S); g.stroke();
    }
  } else if (pat === 'artdeco') {
    // 爵士暗调天鹅绒 + Art Deco 菱形金丝暗纹（基底高亮度灰白，让 wallMat.color 决定深紫/深蓝/酒红）
    g.fillStyle = '#e8e5ec';
    g.fillRect(0, 0, S, S);
    // 柔和天鹅绒颗粒
    for (let i = 0; i < 650; i++) {
      const x = r() * S, y = r() * S;
      g.fillStyle = i % 2 ? 'rgba(255,255,255,0.06)' : 'rgba(0,0,0,0.08)';
      g.fillRect(x, y, 2 + r() * 3, 2 + r() * 3);
    }
    // Art Deco 扇形与菱形细纹（提亮线条，在暗底上泛出温暖金丝光泽）
    g.strokeStyle = 'rgba(255,232,175,0.24)';
    g.lineWidth = 1.5;
    const step = 128;
    for (let y = 0; y <= S; y += step) {
      for (let x = 0; x <= S; x += step) {
        g.beginPath();
        g.moveTo(x, y - step / 2);
        g.lineTo(x + step / 2, y);
        g.lineTo(x, y + step / 2);
        g.lineTo(x - step / 2, y);
        g.closePath();
        g.stroke();
        // 内部装饰圆弧
        g.beginPath();
        g.arc(x, y, step * 0.24, 0, Math.PI * 2);
        g.strokeStyle = 'rgba(255,220,140,0.13)';
        g.stroke();
        g.strokeStyle = 'rgba(255,232,175,0.24)';
      }
    }
  } else if (pat === 'notebook') {
    // 校园方格作业本纸（清爽小方格 + 柔和纸纹）
    g.fillStyle = '#ffffff';
    g.fillRect(0, 0, S, S);
    // 纸张细粒
    for (let i = 0; i < 450; i++) {
      g.fillStyle = 'rgba(130,140,155,0.035)';
      g.fillRect(r() * S, r() * S, 2, 2);
    }
    // 淡青方格线（每 32px 一小格，每 128px 一主格）
    for (let p = 0; p < S; p += 32) {
      const major = p % 128 === 0;
      g.strokeStyle = major ? 'rgba(92,148,204,0.22)' : 'rgba(120,168,214,0.11)';
      g.lineWidth = major ? 1.5 : 1;
      g.beginPath(); g.moveTo(p, 0); g.lineTo(p, S); g.stroke();
      g.beginPath(); g.moveTo(0, p); g.lineTo(S, p); g.stroke();
    }
    // 小十字星标点在主格交叉处
    g.fillStyle = 'rgba(235,120,130,0.28)';
    for (let y = 0; y < S; y += 128) {
      for (let x = 0; x < S; x += 128) {
        g.beginPath(); g.arc(x, y, 2.5, 0, Math.PI * 2); g.fill();
      }
    }
  } else if (pat === 'neongrid') {
    // 欧美赛博电光网格 + 波普微光节点（去掉高频细扫描线，画面更纯净且 H.264 压缩体积减半）
    g.fillStyle = '#e6e8f2';
    g.fillRect(0, 0, S, S);
    // 霓虹透视方格
    for (let p = 0; p < S; p += 64) {
      const major = p % 128 === 0;
      g.strokeStyle = major ? 'rgba(140,245,255,0.34)' : 'rgba(255,120,210,0.14)';
      g.lineWidth = major ? 2 : 1;
      g.beginPath(); g.moveTo(p, 0); g.lineTo(p, S); g.stroke();
      g.beginPath(); g.moveTo(0, p); g.lineTo(S, p); g.stroke();
    }
    // 网格交叉点发光小十字
    g.fillStyle = 'rgba(255,255,255,0.45)';
    for (let y = 0; y < S; y += 128) {
      for (let x = 0; x < S; x += 128) {
        g.fillRect(x - 5, y - 1, 10, 2);
        g.fillRect(x - 1, y - 5, 2, 10);
      }
    }
  } else if (pat === 'wood') {
    // 乡村复古木板拼接 + 温暖木纹纤维
    g.fillStyle = '#faf3e8';
    g.fillRect(0, 0, S, S);
    const plankW = 128;
    for (let p = 0; p < S; p += plankW) {
      // 每块木板略有色差
      const shade = 242 + Math.floor((r() - 0.5) * 18);
      g.fillStyle = `rgb(${shade},${shade - 6},${shade - 15})`;
      g.fillRect(p, 0, plankW, S);
      // 纵向波浪木纹
      for (let i = 0; i < 28; i++) {
        const bx = p + r() * plankW;
        const amp = 1.5 + r() * 4;
        const ph = r() * Math.PI * 2;
        g.strokeStyle = i % 3 === 0 ? 'rgba(130,88,48,0.12)' : 'rgba(165,118,72,0.07)';
        g.lineWidth = 1 + r() * 2;
        g.beginPath();
        for (let y = 0; y <= S; y += 16) {
          const x = bx + Math.sin(y / S * Math.PI * 2 + ph) * amp;
          if (y === 0) g.moveTo(x, y); else g.lineTo(x, y);
        }
        g.stroke();
      }
      // 木板拼缝阴影线
      g.strokeStyle = 'rgba(92,58,28,0.22)';
      g.lineWidth = 2;
      g.beginPath(); g.moveTo(p, 0); g.lineTo(p, S); g.stroke();
      g.strokeStyle = 'rgba(255,250,240,0.35)';
      g.lineWidth = 1;
      g.beginPath(); g.moveTo(p + 2, 0); g.lineTo(p + 2, S); g.stroke();
    }
  } else if (pat === 'concrete') {
    // 摇滚暗黑工业水泥 + 粗犷斜向铁网暗纹
    g.fillStyle = '#e5e2e6';
    g.fillRect(0, 0, S, S);
    for (let i = 0; i < 900; i++) {
      g.fillStyle = i % 2 ? 'rgba(255,255,255,0.06)' : 'rgba(0,0,0,0.1)';
      g.fillRect(r() * S, r() * S, 2 + r() * 4, 2 + r() * 4);
    }
    g.strokeStyle = 'rgba(255,140,120,0.16)';
    g.lineWidth = 1.5;
    for (let p = -S; p < S * 2; p += 64) {
      g.beginPath(); g.moveTo(p, 0); g.lineTo(p + S, S); g.stroke();
      g.beginPath(); g.moveTo(p, S); g.lineTo(p + S, 0); g.stroke();
    }
  } else if (pat === 'staffpaper') {
    // 古典音乐厅大理石质感 + 淡金五线谱暗纹
    g.fillStyle = '#fdfbf6';
    g.fillRect(0, 0, S, S);
    for (let i = 0; i < 14; i++) {
      const x = r() * S, y = r() * S, rad = 60 + r() * 100;
      for (const ox of [-S, 0, S]) for (const oy of [-S, 0, S]) {
        const gr = g.createRadialGradient(x + ox, y + oy, 4, x + ox, y + oy, rad);
        gr.addColorStop(0, 'rgba(195,175,140,0.055)');
        gr.addColorStop(1, 'rgba(255,255,255,0)');
        g.fillStyle = gr; g.fillRect(0, 0, S, S);
      }
    }
    // 两组优雅淡金五线谱（每组 5 条细线）
    g.strokeStyle = 'rgba(180,145,88,0.2)';
    g.lineWidth = 1.2;
    for (const base of [96, 352]) {
      for (let k = 0; k < 5; k++) {
        const y = base + k * 14;
        g.beginPath(); g.moveTo(0, y); g.lineTo(S, y); g.stroke();
      }
    }
    // 小节竖线
    g.strokeStyle = 'rgba(180,145,88,0.14)';
    for (let x = 128; x < S; x += 256) {
      g.beginPath(); g.moveTo(x, 96); g.lineTo(x, 152); g.stroke();
      g.beginPath(); g.moveTo(x, 352); g.lineTo(x, 408); g.stroke();
    }
  } else if (pat === 'vapor') {
    // 港风/CityPop 落日霓虹复古网格 + 柔和粉紫横纹
    g.fillStyle = '#e7e2f4';
    g.fillRect(0, 0, S, S);
    for (let y = 0; y < S; y += 64) {
      g.fillStyle = (y / 64) % 2 ? 'rgba(255,110,199,0.06)' : 'rgba(0,229,255,0.05)';
      g.fillRect(0, y, S, 32);
    }
    for (let p = 0; p < S; p += 128) {
      g.strokeStyle = 'rgba(255,130,215,0.28)';
      g.lineWidth = 2;
      g.beginPath(); g.moveTo(p, 0); g.lineTo(p, S); g.stroke();
      g.strokeStyle = 'rgba(100,235,255,0.24)';
      g.beginPath(); g.moveTo(0, p); g.lineTo(S, p); g.stroke();
    }
    g.fillStyle = 'rgba(255,245,210,0.45)';
    for (let y = 0; y < S; y += 128) for (let x = 0; x < S; x += 128) {
      g.beginPath(); g.arc(x, y, 3.5, 0, Math.PI * 2); g.fill();
    }
  } else if (pat === 'windowpane') {
    // Lo-Fi 治愈雨夜木窗格暗纹 + 柔和窗外暖晕
    g.fillStyle = '#e4e7f0';
    g.fillRect(0, 0, S, S);
    for (let i = 0; i < 12; i++) {
      const x = r() * S, y = r() * S, rad = 50 + r() * 85;
      for (const ox of [-S, 0, S]) for (const oy of [-S, 0, S]) {
        const gr = g.createRadialGradient(x + ox, y + oy, 4, x + ox, y + oy, rad);
        gr.addColorStop(0, i % 2 ? 'rgba(255,210,145,0.12)' : 'rgba(130,175,235,0.09)');
        gr.addColorStop(1, 'rgba(255,255,255,0)');
        g.fillStyle = gr; g.fillRect(0, 0, S, S);
      }
    }
    // 简约木窗棂细格
    g.strokeStyle = 'rgba(255,220,165,0.18)';
    g.lineWidth = 4;
    for (let p = 0; p < S; p += 256) {
      g.beginPath(); g.moveTo(p, 0); g.lineTo(p, S); g.stroke();
      g.beginPath(); g.moveTo(0, p); g.lineTo(S, p); g.stroke();
    }
  } else if (pat === 'manga') {
    // 二次元晴空漫画网点 + 轻盈四芒星暗纹
    g.fillStyle = '#ffffff';
    g.fillRect(0, 0, S, S);
    // 极轻淡斜向漫画网点
    g.fillStyle = 'rgba(80,160,245,0.11)';
    for (let y = 16; y < S; y += 32) {
      for (let x = 16; x < S; x += 32) {
        const rr = ((x + y) % 64 === 0) ? 2.6 : 1.5;
        g.beginPath(); g.arc(x, y, rr, 0, Math.PI * 2); g.fill();
      }
    }
    // 几颗淡淡的四芒星漫画闪光
    g.fillStyle = 'rgba(110,185,255,0.22)';
    for (const [sx, sy, sr] of [[96, 96, 14], [352, 160, 10], [224, 352, 16], [432, 416, 11]]) {
      g.beginPath();
      g.moveTo(sx, sy - sr); g.quadraticCurveTo(sx, sy, sx + sr, sy);
      g.quadraticCurveTo(sx, sy, sx, sy + sr); g.quadraticCurveTo(sx, sy, sx - sr, sy);
      g.quadraticCurveTo(sx, sy, sx, sy - sr); g.fill();
    }
  } else if (pat === 'brick') {
    // 说唱街头复古砖墙砌缝纹理
    g.fillStyle = '#e5dede';
    g.fillRect(0, 0, S, S);
    const bh = 64, bw = 128;
    for (let row = 0; row < S / bh; row++) {
      const y = row * bh;
      const off = (row % 2) * (bw / 2);
      for (let col = -1; col <= S / bw; col++) {
        const x = col * bw + off;
        const v = 225 + Math.floor((r() - 0.5) * 24);
        g.fillStyle = `rgb(${v},${v - 5},${v - 5})`;
        g.fillRect(x + 3, y + 3, bw - 6, bh - 6);
      }
    }
    // 灰缝线条
    g.strokeStyle = 'rgba(0,0,0,0.22)';
    g.lineWidth = 4;
    for (let y = 0; y <= S; y += bh) {
      g.beginPath(); g.moveTo(0, y); g.lineTo(S, y); g.stroke();
    }
    for (let row = 0; row < S / bh; row++) {
      const y = row * bh, off = (row % 2) * (bw / 2);
      for (let x = off; x <= S; x += bw) {
        g.beginPath(); g.moveTo(x, y); g.lineTo(x, y + bh); g.stroke();
      }
    }
  }

  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.wrapS = THREE.RepeatWrapping;
  tex.wrapT = THREE.RepeatWrapping;
  tex.anisotropy = 8;
  return tex;
}
