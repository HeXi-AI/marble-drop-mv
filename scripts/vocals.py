#!/usr/bin/env python3
"""多轨音源分离（Demucs htdemucs）：<音乐> → work/vocals.wav + work/drums.wav + work/bass.wav + work/other.wav。

    python3 vocals.py <工程目录> [--force]

第一次运行会建一个单独的 Python 环境（默认 ~/.local/share/ball-drop-video/venv，可用环境变量 BALL_VENV 改），
优先使用 Python 3.10–3.12（自动通过 uv 或 py launcher 获取，兼容主系统为 Python 3.13/3.14 的环境），
装 torch + demucs（约 500 MB）并下载模型（约 80 MB）；之后直接复用。

输出：
  work/vocals.wav  干净人声（44.1 kHz 单声道）——用于高精度逐字人声卡点与版本对齐
  work/drums.wav   干净鼓点（22.05 kHz 单声道）——用于高精准节拍跟踪与 groove 律动卡点
  work/bass.wav    干净贝斯（22.05 kHz 单声道）——用于低频强拍相位判定
  work/other.wav   干净旋律乐器（22.05 kHz 单声道）——用于国风/乡村/纯乐器旋律卡点
"""
import json, os, shutil, subprocess, sys, wave
from pathlib import Path

VENV = Path(os.environ.get('BALL_VENV', '~/.local/share/ball-drop-video/venv')).expanduser()
PINS = ['torch==2.6.0', 'torchaudio==2.6.0', 'numpy==2.2.6', 'demucs==4.0.1']


def _find_compat_python():
    """torch 2.6 / demucs 稳定支持 Python 3.10–3.12；若当前是 3.13+，尝试找本地 3.12 / 3.11。"""
    if (3, 10) <= sys.version_info[:2] <= (3, 12):
        return [sys.executable]
    if os.name == 'nt' and shutil.which('py'):
        for ver in ('3.12', '3.11', '3.10'):
            r = subprocess.run(['py', f'-{ver}', '-c', 'import sys; print(sys.executable)'], capture_output=True, text=True)
            if r.returncode == 0 and r.stdout.strip():
                return [r.stdout.strip()]
    for name in ('python3.12', 'python3.11', 'python3.10'):
        p = shutil.which(name)
        if p:
            return [p]
    return [sys.executable]


def ensure_venv():
    py = VENV / ('Scripts/python.exe' if os.name == 'nt' else 'bin/python')
    if not py.exists():
        print(f'第一次使用：创建 {VENV} 并安装 {" ".join(PINS)}（约 500 MB，要几分钟）…', flush=True)
        VENV.parent.mkdir(parents=True, exist_ok=True)
        uv = shutil.which('uv')
        cpu = sys.platform != 'darwin' and not shutil.which('nvidia-smi')
        extra = ['--extra-index-url', 'https://download.pytorch.org/whl/cpu'] if cpu else []
        if uv:
            r = subprocess.run([uv, 'venv', '--python', '3.12', str(VENV)])
            if r.returncode != 0:
                r = subprocess.run([uv, 'venv', str(VENV)])
            if r.returncode == 0:
                r = subprocess.run([uv, 'pip', 'install', '--python', str(py), *extra, *PINS])
                if r.returncode == 0:
                    return py
                shutil.rmtree(VENV, ignore_errors=True)
                sys.exit('uv 安装 Demucs 依赖失败（看上面报错，多半是网络问题）')
        base_py = _find_compat_python()
        subprocess.run([*base_py, '-m', 'venv', str(VENV)], check=True)
        r = subprocess.run([str(py), '-m', 'pip', 'install', '-q', *extra, *PINS])
        if r.returncode:
            shutil.rmtree(VENV, ignore_errors=True)
            sys.exit('安装失败（看上面 pip 的报错：多半是网络，或者当前 Python 版本没有对应的 torch——建议安装 uv 或 Python 3.11/3.12 再试）')
    return py


def _write_wav(path, mono, sr=44100, downsample=1):
    import numpy as np
    if downsample > 1:
        # 轻量抗混叠降采样（2x 均值池化用于 22050 Hz 分析轨足够干净且零额外依赖）
        n = (len(mono) // downsample) * downsample
        mono = mono[:n].reshape(-1, downsample).mean(axis=1)
        sr = sr // downsample
    pcm = (np.clip(mono, -1, 1) * 32767).astype('<i2')
    with wave.open(str(path), 'wb') as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(pcm.tobytes())


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('-')]
    force = '--force' in sys.argv[1:]
    proj = Path(args[0]).resolve()
    work = proj / 'work'
    work.mkdir(parents=True, exist_ok=True)
    needed = [work / 'vocals.wav', work / 'drums.wav', work / 'bass.wav', work / 'other.wav']
    if not force and all(p.exists() for p in needed):
        print('已存在四轨分离文件（vocals / drums / bass / other），直接复用（重分加 --force）')
        return

    if Path(sys.prefix).resolve() != VENV.resolve():
        py = ensure_venv()
        sys.exit(subprocess.run([str(py), __file__, str(proj), *(['--force'] if force else [])]).returncode)

    import numpy as np, torch
    from demucs.pretrained import get_model
    from demucs.apply import apply_model

    plan = json.loads((proj / 'plan.json').read_text(encoding='utf-8'))
    audio = proj / plan['audio']
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(audio), '-ac', '2', '-ar', '44100', '-f', 'f32le', '-'], capture_output=True, check=True).stdout
    x = np.frombuffer(raw, dtype=np.float32).reshape(-1, 2).T.copy()
    wav = torch.from_numpy(x)
    ref = wav.mean(0)
    wav = (wav - ref.mean()) / (ref.std() + 1e-8)
    model = get_model('htdemucs')
    model.eval()
    device = 'cpu' if os.environ.get('BALL_CPU') else 'cuda' if torch.cuda.is_available() else 'mps' if torch.backends.mps.is_available() else 'cpu'
    print(f'四轨音源分离（htdemucs，{device}）…', flush=True)
    try:
        with torch.no_grad():
            src = apply_model(model, wav[None], device=device, shifts=0, split=True, overlap=0.25, progress=False)[0]
    except Exception as e:
        print(f'  {device} 失败（{type(e).__name__}），改用 CPU…', flush=True)
        with torch.no_grad():
            src = apply_model(model, wav[None], device='cpu', shifts=0, split=True, overlap=0.25, progress=False)[0]

    std_val = float(ref.std())
    mean_val = float(ref.mean())
    for stem, ds in (('vocals', 1), ('drums', 2), ('bass', 2), ('other', 2)):
        if stem not in model.sources:
            continue
        arr = src[model.sources.index(stem)].cpu().numpy() * std_val + mean_val
        mono = arr.mean(0)
        out = work / f'{stem}.wav'
        _write_wav(out, mono, sr=44100, downsample=ds)
    print(f'→ {work / "vocals.wav"} + drums.wav + bass.wav + other.wav（{x.shape[1] / 44100:.1f} s）')


if __name__ == '__main__':
    main()
