#!/usr/bin/env python3
"""一键导入任意宠物 / 自定义卡通主角的 2×2 四态精灵图（idle / jump / happy / slide），
自动绿幕/纯色抠图、最大连通域去噪、去绿边并切分成透明 PNG。

    # 登记到全局主角库 assets/heroes/<name>/（以后任何歌都能用 --hero <name> 或改 plan.json）
    python3 add_hero.py 2x2拼图.png --name mydog [--zh 旺财] [--flip-slide]

    # 或直接导入到单个工程的 hero/ 目录（搭配 --hero custom 使用）
    python3 add_hero.py 2x2拼图.png --project <工程目录> [--flip-slide]

2×2 格子顺序：左上=待机(idle)、右上=空中跃起(jump)、左下=踩点开心(happy)、右下=轨道滑行(slide)。
"""
import argparse, json
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter, ImageOps

ROOT = Path(__file__).resolve().parent.parent


def largest_component(mask):
    h, w = mask.shape
    vis = np.zeros((h, w), dtype=bool)
    best_pts = []
    for y0, x0 in zip(*np.nonzero(mask)):
        if vis[y0, x0]:
            continue
        stack = [(y0, x0)]
        vis[y0, x0] = True
        pts = []
        while stack:
            y, x = stack.pop()
            pts.append((y, x))
            for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                yy, xx = y + dy, x + dx
                if 0 <= yy < h and 0 <= xx < w and mask[yy, xx] and not vis[yy, xx]:
                    vis[yy, xx] = True
                    stack.append((yy, xx))
        if len(pts) > len(best_pts):
            best_pts = pts
    out = np.zeros((h, w), dtype=bool)
    if best_pts:
        ys, xs = zip(*best_pts)
        out[np.array(ys), np.array(xs)] = True
    return out


def key_out(crop):
    a = np.asarray(crop.convert('RGBA')).astype(np.float32)
    if (a[..., 3] < 200).mean() > 0.08:
        return crop.convert('RGBA')
    corners = np.concatenate([a[:8, :8, :3].reshape(-1, 3), a[:8, -8:, :3].reshape(-1, 3),
                              a[-8:, :8, :3].reshape(-1, 3), a[-8:, -8:, :3].reshape(-1, 3)])
    bg = np.median(corners, axis=0)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    is_green = bg[1] > 170 and bg[0] < 120 and bg[2] < 120
    if is_green:
        ge = g - np.maximum(r, b)
        fg = ge < 32.0
    else:
        dist = np.sqrt(((a[..., :3] - bg) ** 2).sum(-1))
        fg = dist > 48.0
    fg = largest_component(fg)
    mask_im = Image.fromarray((fg * 255).astype(np.uint8), 'L')
    mask_im = mask_im.filter(ImageFilter.MinFilter(5)).filter(ImageFilter.GaussianBlur(0.8))
    alpha = np.asarray(mask_im).astype(np.float32) / 255.0
    if is_green:
        ge = g - np.maximum(r, b)
        a[..., 1] = np.where(ge > 4.0, np.minimum(g, np.maximum(r, b)), g)
    a[..., :3] = np.where((alpha < 0.05)[..., None], 255.0, a[..., :3])
    a[..., 3] = np.clip(alpha * 255.0, 0, 255)
    return Image.fromarray(a.astype(np.uint8), 'RGBA')


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('sheet', help='2×2 四态精灵拼图路径（PNG/JPG，透明底或绿幕/纯色底均可）')
    ap.add_argument('--name', default='custom', help='注册到全局库时的英文主角名（如 mycat）')
    ap.add_argument('--zh', default='', help='中文昵称')
    ap.add_argument('--project', default='', help='直接写入单个工程的 <工程目录>/hero/（不写则写入全局 assets/heroes/<name>/）')
    ap.add_argument('--flip-slide', action='store_true', help='如果右下角滑行图朝左，加此参数自动镜像朝右')
    a = ap.parse_args()

    out_dir = (Path(a.project).resolve() / 'hero') if a.project else (ROOT / 'assets' / 'heroes' / a.name)
    out_dir.mkdir(parents=True, exist_ok=True)
    im = Image.open(a.sheet).convert('RGBA')
    W, H = im.size
    hw, hh = W // 2, H // 2
    quads = [
        ('idle', (0, 0, hw, hh), False),
        ('jump', (hw, 0, W, hh), False),
        ('happy', (0, hh, hw, H), False),
        ('slide', (hw, hh, W, H), a.flip_slide),
    ]
    meta = {'name': a.name, 'zh': a.zh or a.name, 'poses': {}}
    for pose, box, flip_x in quads:
        crop = im.crop(box)
        if flip_x:
            crop = ImageOps.mirror(crop)
        out_im = key_out(crop)
        bbox = out_im.getchannel('A').point(lambda v: 255 if v > 16 else 0).getbbox()
        if bbox:
            pad = 14
            out_im = out_im.crop((max(0, bbox[0] - pad), max(0, bbox[1] - pad),
                                  min(out_im.width, bbox[2] + pad), min(out_im.height, bbox[3] + pad)))
        out_im.thumbnail((512, 512), Image.LANCZOS)
        p = out_dir / f'{pose}.png'
        out_im.save(p)
        meta['poses'][pose] = {'file': f'{pose}.png', 'w': out_im.width, 'h': out_im.height}
        print(f'→ {p} ({out_im.width}×{out_im.height})')
    (out_dir / 'index.json').write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding='utf-8')
    if a.project:
        print(f'完成！该工程使用 --hero custom 即可让新主角上墙。')
    else:
        print(f'完成！以后在 plan.json 写 "hero": "{a.name}" 或 heroSprites 即可在任意歌曲里调用。')


if __name__ == '__main__':
    main()
