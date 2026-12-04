#!/usr/bin/env python3
"""音频 → 节拍 / 多轨起音点 / 能量曲线（只依赖 numpy + ffmpeg；存在 Demucs 音轨时自动启用多轨精准分析）。

    python3 analyze.py <音频> -o work/beats.json [--bpm 137] [--drums work/drums.wav] [--other work/other.wav]

输出 JSON：
  duration       时长（秒）
  bpm            估计的速度
  stems          是否用上了 Demucs 分离出的鼓点 / 旋律轨
  beats          每一拍的时间（动态规划跟拍，已对齐到起音峰）
  grid           拍 + 半拍 + 四分之一拍网格点：{t, tp, level, s, lo, hi, db, beat, bar, pos}
  energy         每 0.5 秒的响度（0~1），用来看段落强弱
  onsets         全曲明显起音峰 [{t, s}]
  drums_onsets   干净鼓点起音峰 [{t, s, lo, hi}]（存在 drums.wav 时生成，专供 groove 律动模式与纯乐段卡点）
  melody_onsets  干净旋律/乐器起音峰 [{t, s}]（存在 other.wav 时生成，专供国风/乡村/器乐 melody 模式）
"""
import argparse, json, subprocess
from pathlib import Path
import numpy as np

SR = 22050
HOP = 221          # ≈10.02 ms
NFFT = 2048
LATENCY = 0.0265   # 谱通量峰比真实起音早这么多（合成敲击声标定：偏差 < 3 ms）


def load(path):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(path), '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.float32).astype(np.float64)


def stft_mag(x):
    n = 1 + (len(x) - NFFT) // HOP
    win = np.hanning(NFFT)
    out = np.empty((n, NFFT // 2 + 1), dtype=np.float32)
    for a in range(0, n, 4096):
        b = min(n, a + 4096)
        idx = np.arange(a, b)[:, None] * HOP + np.arange(NFFT)[None, :]
        out[a:b] = np.abs(np.fft.rfft(x[idx] * win, axis=1))
    return out


def mel_bank(nb=40, fmin=30.0, fmax=SR / 2):
    mel = lambda f: 2595 * np.log10(1 + f / 700)
    imel = lambda m: 700 * (10 ** (m / 2595) - 1)
    edges = imel(np.linspace(mel(fmin), mel(fmax), nb + 2))
    freqs = np.linspace(0, SR / 2, NFFT // 2 + 1)
    fb = np.zeros((nb, len(freqs)), dtype=np.float32)
    for i in range(nb):
        l, c, r = edges[i:i + 3]
        fb[i] = np.clip(np.minimum((freqs - l) / (c - l), (r - freqs) / (r - c)), 0, None)
    return fb, edges[1:-1]


def smooth(v, n):
    if n <= 1:
        return v
    k = np.hanning(n + 2)[1:-1]
    return np.convolve(v, k / k.sum(), mode='same')


def flux(M, lag=2):
    d = M[lag:] - M[:-lag]
    f = np.maximum(d, 0).mean(axis=1)
    return np.concatenate([np.zeros(lag), f])


def superflux(M, lag=2):
    """抗颤音谱通量（沿频率轴取邻域最大后再求正差分），适合旋律乐器（二胡、古筝、吉他、萨克斯）。"""
    prev = M[:-lag]
    mx = np.maximum(np.maximum(np.roll(prev, 1, axis=1), prev), np.roll(prev, -1, axis=1))
    f = np.maximum(M[lag:] - mx, 0).mean(axis=1)
    return np.concatenate([np.zeros(lag), f])


def local_norm(env, fps, win=4.0):
    """除以滑动平均，让安静段落里的起音也显眼。"""
    n = int(win * fps) | 1
    k = np.ones(n) / n
    mean = np.convolve(env, k, mode='same')
    return env / (mean + 0.15 * env.mean() + 1e-9)


def parabolic_peak(env, j):
    """三点抛物线插值，把 10ms 帧网格细化到 ~2ms 精度。"""
    if 0 < j < len(env) - 1:
        y0, y1, y2 = float(env[j - 1]), float(env[j]), float(env[j + 1])
        denom = y0 - 2 * y1 + y2
        if abs(denom) > 1e-12:
            delta = np.clip(0.5 * (y0 - y2) / denom, -0.5, 0.5)
            return j + float(delta)
    return float(j)


def estimate_tempo(env, fps, lo=60, hi=200, prior=120.0):
    e = env - env.mean()
    n = len(e)
    ac = np.fft.irfft(np.abs(np.fft.rfft(e, 2 * n)) ** 2)[:n]
    ac /= ac[0] + 1e-9
    best = None
    for bpm in np.arange(lo, hi, 0.05):
        lag = 60 * fps / bpm
        s = 0.0
        for m, w in ((1, 1.0), (2, 0.8), (3, 0.5), (4, 0.6)):
            p = lag * m
            i = int(p)
            if i + 1 >= n:
                break
            s += w * (ac[i] * (1 - (p - i)) + ac[i + 1] * (p - i))
        s *= np.exp(-0.5 * (np.log2(bpm / prior) / 0.9) ** 2)
        if best is None or s > best[0]:
            best = (s, bpm)
    return best[1]


def track_beats(env, fps, bpm, tight=100.0):
    """Ellis 2007 动态规划跟拍。"""
    period = 60 * fps / bpm
    n = len(env)
    score = env.copy()
    back = -np.ones(n, dtype=np.int64)
    lo, hi = int(round(period * 0.5)), int(round(period * 2))
    offs = np.arange(-hi, -lo + 1)
    pen = -tight * (np.log(-offs / period)) ** 2
    for i in range(hi, n):
        cand = score[i + offs] + pen
        j = int(np.argmax(cand))
        if cand[j] > 0:
            score[i] = env[i] + cand[j]
            back[i] = i + offs[j]
    tail = int(n - 2 * period)
    i = tail + int(np.argmax(score[tail:]))
    beats = []
    while i >= 0:
        beats.append(i)
        i = back[i]
    return np.array(beats[::-1])


def regularize(bt, dur):
    """局部线性拟合（±8 拍）让拍点平滑，再向两头外推铺满全曲。"""
    n = len(bt)
    idx = np.arange(n)
    out = np.empty(n)
    for i in range(n):
        a, b = max(0, i - 8), min(n, i + 9)
        p = np.polyfit(idx[a:b], bt[a:b], 1)
        out[i] = np.polyval(p, i)
    per0 = np.median(np.diff(out[:16]))
    per1 = np.median(np.diff(out[-16:]))
    head = []
    t = out[0] - per0
    while t > 0.02:
        head.append(t); t -= per0
    tail = []
    t = out[-1] + per1
    while t < dur - 0.02:
        tail.append(t); t += per1
    return np.concatenate([head[::-1], out, tail])


def peak_near(env, fps, t, half):
    a, b = max(0, int(round((t - half) * fps))), min(len(env), int(round((t + half) * fps)) + 1)
    if b <= a:
        return 0.0, t
    j = a + int(np.argmax(env[a:b]))
    return float(env[j]), parabolic_peak(env, j) / fps


def analyze_stem(path, fb, centers, fps, use_superflux=False):
    x0 = load(path)
    x = np.concatenate([np.zeros(NFFT // 2), x0, np.zeros(NFFT)])
    S = stft_mag(x)
    M = np.log1p(100 * (S @ fb.T))
    fn = superflux if use_superflux else flux
    e_all = fn(M)
    e_lo = fn(M[:, centers < 180])
    e_hi = fn(M[:, centers > 3000])
    e_s = smooth(e_all, 2 if not use_superflux else 3)
    en = local_norm(e_s, fps)
    en = en / (np.percentile(en, 99.5) + 1e-9)
    lo_n = e_lo / (np.percentile(e_lo, 99.5) + 1e-9)
    hi_n = e_hi / (np.percentile(e_hi, 99.5) + 1e-9)

    hop_l = int(SR * 0.05)
    lrms = np.array([np.sqrt(np.mean(x0[i:i + hop_l] ** 2)) for i in range(0, max(hop_l, len(x0) - hop_l), hop_l)])
    ldb = 20 * np.log10(lrms / (np.percentile(lrms, 99) + 1e-9) + 1e-6)
    loud = lambda t: float(ldb[min(len(ldb) - 1, max(0, int(t / 0.05)))])
    return e_all, en, lo_n, hi_n, loud


def extract_peaks(envn, fps, loud, thresh=0.18, min_w=5, lo_n=None, hi_n=None, db_floor=-38):
    out = []
    avg = np.convolve(envn, np.ones(int(0.6 * fps) | 1) / (int(0.6 * fps) | 1), mode='same')
    for i in range(min_w, len(envn) - min_w):
        if envn[i] != envn[i - min_w:i + min_w + 1].max():
            continue
        if envn[i] < max(thresh, avg[i] * 1.25 + 0.04):
            continue
        t_raw = parabolic_peak(envn, i) / fps
        t = t_raw + LATENCY
        if loud(t) < db_floor:
            continue
        item = {'t': round(t, 4), 's': round(min(1.0, float(envn[i])), 3)}
        if lo_n is not None and hi_n is not None:
            item['lo'] = round(min(1.0, float(lo_n[min(len(lo_n) - 1, i)])), 3)
            item['hi'] = round(min(1.0, float(hi_n[min(len(hi_n) - 1, i)])), 3)
        out.append(item)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('audio')
    ap.add_argument('-o', '--out', default='beats.json')
    ap.add_argument('--bpm', type=float, default=0, help='已知速度就填，省得估错成一半 / 两倍')
    ap.add_argument('--prior', type=float, default=120, help='速度先验中心（默认 120）')
    ap.add_argument('--drums', default='', help='Demucs 分离的鼓轨 wav（默认自动探测同目录 drums.wav）')
    ap.add_argument('--other', default='', help='Demucs 分离的旋律轨 wav（默认自动探测同目录 other.wav）')
    ap.add_argument('--plot', default='')
    a = ap.parse_args()

    out_path = Path(a.out).resolve()
    drums_path = Path(a.drums) if a.drums else out_path.parent / 'drums.wav'
    other_path = Path(a.other) if a.other else out_path.parent / 'other.wav'
    has_drums = drums_path.exists()
    has_other = other_path.exists()

    x = load(a.audio)
    dur = len(x) / SR
    x0 = x
    x = np.concatenate([np.zeros(NFFT // 2), x, np.zeros(NFFT)])
    fps = SR / HOP
    S = stft_mag(x)
    fb, centers = mel_bank()
    M = np.log1p(100 * (S @ fb.T))
    env_all = flux(M)
    env_lo = flux(M[:, centers < 180])
    env_hi = flux(M[:, centers > 3000])
    env = smooth(env_all, 3)
    envn = local_norm(env, fps)
    envn = envn / (np.percentile(envn, 99.5) + 1e-9)

    lo_n = env_lo / (np.percentile(env_lo, 99.5) + 1e-9)
    hi_n = env_hi / (np.percentile(env_hi, 99.5) + 1e-9)

    # 存在 Demucs 鼓轨时，用「75% 干净鼓轨 + 25% 混音」来跟拍，彻底摆脱弦乐/人声/混响干扰
    beat_env_raw = env_all
    beat_envn = envn
    drums_onsets, melody_onsets = [], []
    if has_drums:
        d_raw, d_envn, d_lo, d_hi, d_loud = analyze_stem(drums_path, fb, centers, fps, use_superflux=False)
        n = min(len(env_all), len(d_raw))
        beat_env_raw = 0.75 * d_raw[:n] / (np.percentile(d_raw[:n], 99.5) + 1e-9) + 0.25 * env_all[:n] / (np.percentile(env_all[:n], 99.5) + 1e-9)
        beat_envn = 0.78 * d_envn[:n] + 0.22 * envn[:n]
        lo_n = 0.8 * d_lo[:n] + 0.2 * lo_n[:n]
        hi_n = 0.8 * d_hi[:n] + 0.2 * hi_n[:n]
        drums_onsets = extract_peaks(d_envn, fps, d_loud, thresh=0.20, min_w=7, lo_n=d_lo, hi_n=d_hi, db_floor=-36)
    if has_other:
        _, o_envn, _, _, o_loud = analyze_stem(other_path, fb, centers, fps, use_superflux=True)
        melody_onsets = extract_peaks(o_envn, fps, o_loud, thresh=0.22, min_w=9, db_floor=-36)

    bpm = a.bpm or estimate_tempo(smooth(beat_env_raw, 5), fps, prior=a.prior)
    bi = track_beats(beat_envn / (beat_envn.std() + 1e-9), fps, bpm)
    beats = regularize(bi / fps, dur - LATENCY)
    bpm_real = 60 / np.median(np.diff(beats))

    # 响度曲线
    fr = 0.5
    hop_e = int(SR * fr)
    rms = np.array([np.sqrt(np.mean(x0[i:i + hop_e] ** 2)) for i in range(0, len(x0) - hop_e, hop_e)])
    db = 20 * np.log10(rms + 1e-6)
    en = np.clip((db - (db.max() - 36)) / 36, 0, 1)

    # 小节相位：按 4 拍一组，低频能量最大的那一相当作第 1 拍
    lo_at = np.array([peak_near(lo_n, fps, t, 0.05)[0] for t in beats])
    phase = int(np.argmax([lo_at[p::4].sum() for p in range(4)]))

    hop_l = int(SR * 0.05)
    lrms = np.array([np.sqrt(np.mean(x0[i:i + hop_l] ** 2)) for i in range(0, len(x0) - hop_l, hop_l)])
    ldb = 20 * np.log10(lrms / (np.percentile(lrms, 99) + 1e-9) + 1e-6)
    loud = lambda t: float(ldb[min(len(ldb) - 1, max(0, int(t / 0.05)))])

    grid = []
    for i in range(len(beats)):
        t0 = beats[i]
        t1 = beats[i + 1] if i + 1 < len(beats) else t0 + (beats[i] - beats[i - 1])
        for q in range(4):
            t = t0 + (t1 - t0) * q / 4
            if t + LATENCY >= dur - 0.02:
                continue
            level = 0 if q == 0 else (1 if q == 2 else 2)
            half = 0.045 if level < 2 else 0.035
            s, tp = peak_near(beat_envn, fps, t, half)
            grid.append({
                't': round(t + LATENCY, 4), 'tp': round(tp + LATENCY, 4), 'level': level,
                's': round(min(1.0, s), 3),
                'lo': round(min(1.0, peak_near(lo_n, fps, t, half)[0]), 3),
                'hi': round(min(1.0, peak_near(hi_n, fps, t, half)[0]), 3),
                'db': round(max(loud(t + LATENCY), loud(t + LATENCY + 0.05)), 1),
                'beat': i, 'bar': (i - phase) // 4, 'pos': (i - phase) % 4,
            })
    for g in grid:
        if g['db'] < -42:
            g['s'] = g['lo'] = g['hi'] = 0.0
    audible = [g for g in grid if g['level'] < 2 and g['db'] > -36 and g['s'] >= 0.2]
    first = audible[0]['t'] if audible else 0.0
    last = audible[-1]['t'] if audible else dur

    w = 4
    onsets = []
    for i in range(w, len(beat_envn) - w):
        if beat_envn[i] > 0.12 and beat_envn[i] == beat_envn[i - w:i + w + 1].max():
            onsets.append({'t': round(parabolic_peak(beat_envn, i) / fps + LATENCY, 4), 's': round(min(1.0, float(beat_envn[i])), 3)})

    out = {
        'audio': str(a.audio), 'duration': round(dur, 3), 'bpm': round(float(bpm_real), 3), 'bpm_est': round(float(bpm), 2),
        'stems': {'drums': has_drums, 'other': has_other},
        'first': first, 'last': last,
        'beats': [round(float(t) + LATENCY, 4) for t in beats], 'grid': grid, 'onsets': onsets,
        'drums_onsets': drums_onsets, 'melody_onsets': melody_onsets,
        'energy': {'step': fr, 'v': [round(float(v), 3) for v in en]},
    }
    out_path.write_text(json.dumps(out, ensure_ascii=False), encoding='utf-8')
    off = np.array([g['tp'] - g['t'] for g in grid if g['level'] == 0 and g['s'] > 0.3])
    stem_tag = '（多轨精准：' + '+'.join(k for k, v in out['stems'].items() if v) + '）' if (has_drums or has_other) else '（混音基础模式）'
    print(f'duration {dur:.2f}s  bpm {bpm_real:.2f} (est {bpm:.2f})  beats {len(beats)}  grid {len(grid)}  onsets {len(onsets)} {stem_tag}')
    if has_drums or has_other:
        print(f'多轨起音：鼓点 {len(drums_onsets)} 个，旋律乐器 {len(melody_onsets)} 个')
    print(f'第一个可听见的拍点 {first:.2f}s，最后一个 {last:.2f}s')
    if len(off):
        print(f'拍点与起音峰的偏差：均值 {off.mean() * 1000:+.1f} ms，标准差 {off.std() * 1000:.1f} ms（{len(off)} 个强拍）')
    print('能量（每 10 秒）：' + ' '.join(f'{np.mean(en[i:i + 20]):.2f}' for i in range(0, len(en), 20)))


if __name__ == '__main__':
    main()
