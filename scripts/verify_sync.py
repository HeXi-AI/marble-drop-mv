#!/usr/bin/env python3
"""快速卡点听觉校验工具：把每一次碰撞（work/level.json 里的 hits）合成清脆的敲击提示音叠到原曲上，
几秒钟输出一段试听音频，不用等几分钟渲染视频就能用耳朵验收卡点准不准。

    python3 verify_sync.py <工程目录> [--from 10 --dur 25] [--out work/sync_preview.mp3] [--gain 0.7]

音色区分：
  - 人声卡点（vocal=true）：清脆高音木鱼/响板（约 1250 Hz）
  - 鼓点/拍点卡点（vocal=false）：低沉清脆鼓边敲击（约 680 Hz）
"""
import argparse, json, subprocess, sys
from pathlib import Path
import numpy as np

SR = 44100


def synth_click(freq, dur=0.045, amp=0.65):
    n = int(SR * dur)
    t = np.arange(n) / SR
    # 瞬态起音（1.5 ms 快速包络）+ 短余音，听感上卡点时刻极度锐利
    env = np.minimum(1.0, t / 0.0015) * np.exp(-t / (dur * 0.24))
    sig = np.sin(2 * np.pi * freq * t) + 0.45 * np.sin(2 * np.pi * freq * 2.13 * t)
    # 叠加极短白噪冲击模拟真实敲击木块声
    rng = np.random.default_rng(int(freq))
    click = rng.normal(0, 0.35, n) * np.exp(-t / 0.004)
    return (sig * env + click) * amp


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('project')
    ap.add_argument('--from', dest='t_from', type=float, default=0.0, help='试听起点（秒），默认 0')
    ap.add_argument('--dur', type=float, default=35.0, help='试听时长（秒），0 表示整首歌')
    ap.add_argument('--out', default='', help='输出路径，默认 work/sync_preview.mp3')
    ap.add_argument('--gain', type=float, default=0.65, help='节拍提示音量（0.2–1.2）')
    a = ap.parse_args()

    proj = Path(a.project).resolve()
    plan = json.loads((proj / 'plan.json').read_text(encoding='utf-8'))
    lv_path = proj / 'work/level.json'
    if not lv_path.exists():
        sys.exit('找不到 work/level.json，先跑 build.mjs 或 make.py')
    lv = json.loads(lv_path.read_text(encoding='utf-8'))
    audio = proj / plan['audio']
    out = Path(a.out).resolve() if a.out else proj / 'work/sync_preview.mp3'

    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(audio), '-ac', '2', '-ar', str(SR), '-f', 'f32le', '-'],
                         capture_output=True, check=True).stdout
    wav = np.frombuffer(raw, dtype=np.float32).reshape(-1, 2).copy()
    total_s = len(wav) / SR
    t0 = max(0.0, min(a.t_from, total_s - 1.0))
    t1 = total_s if a.dur <= 0 else min(total_s, t0 + a.dur)
    i0, i1 = int(t0 * SR), int(t1 * SR)
    seg = wav[i0:i1] * 0.78  # 略压原曲，突出敲击声

    c_vocal = synth_click(1280.0, dur=0.042, amp=a.gain)
    c_beat = synth_click(660.0, dur=0.050, amp=a.gain * 0.92)

    hits = [h for h in lv['hits'] if t0 <= h['t'] < t1]
    for h in hits:
        pos = int(round((h['t'] - t0) * SR))
        clk = c_vocal if h.get('vocal') else c_beat
        end = min(len(seg), pos + len(clk))
        if pos >= 0 and end > pos:
            w = clk[:end - pos]
            seg[pos:end, 0] += w
            seg[pos:end, 1] += w

    seg = np.tanh(seg)  # 软限幅防削波
    pcm = (np.clip(seg, -1, 1) * 32767).astype('<i2').tobytes()
    p = subprocess.run(
        ['ffmpeg', '-v', 'error', '-y', '-f', 's16le', '-ar', str(SR), '-ac', '2', '-i', '-',
         '-c:a', 'libmp3lame', '-b:a', '192k', str(out)],
        input=pcm, capture_output=True,
    )
    if p.returncode:
        sys.exit('合成试听音频失败：' + p.stderr.decode('utf-8', errors='replace'))

    # 额外输出卡点分布诊断
    nv = sum(1 for h in hits if h.get('vocal'))
    nb = len(hits) - nv
    gaps = [hits[k + 1]['t'] - hits[k]['t'] for k in range(len(hits) - 1)]
    med_gap = float(np.median(gaps)) * 1000 if gaps else 0.0
    print(f'卡点试听（{t0:.1f}–{t1:.1f}s，共 {len(hits)} 次碰撞：人声 {nv} / 鼓点拍点 {nb}，中位间隔 {med_gap:.0f} ms）')
    print(f'→ {out}')
    print('提示：如果听感上所有敲击声整体略晚或略早，可在 plan.json 里调整 "offset"（如 -0.02 表示提前 20ms）后重跑 build.mjs')


if __name__ == '__main__':
    main()
