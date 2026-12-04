#!/usr/bin/env python3
"""一条命令从一首歌做到成片：建工程 → 多轨分离与节拍分析 → 搜歌词、定人声卡点 → 按风格自动分段配道具 → 抽帧与卡点试听校验 → 渲染成片与封面。

    python3 make.py <音乐文件> --title 歌名 --artist 歌手
        [--style classic|guofeng|jazz|campus|western|country|auto]   音乐视觉风格包（默认 classic）
        [--hero marble|stickman|pudding-dog]                         主角形态：弹珠 / 线条小人 / 布丁小狗
        [--sync smart|vocal|groove|melody]                           卡点策略：智能多轨 / 人声逐字 / 鼓点律动 / 旋律乐器
        [--separate]                                                 启用 Demucs 四轨分离（vocals/drums/bass/other，首次下载约 500 MB），卡点显著更准
        [--verify-sync]                                              额外输出带碰撞节拍音的快速试听音频 work/sync_preview.mp3
        [--dir 工程目录]                                             默认在当前文件夹建「小球坠落_<歌名>」
        [--lrc 歌词.lrc]                                             自己给带时间轴的歌词，不去搜
        [--no-lyrics]                                                纯音乐 / 不要歌词
        [--themes love,night]                                        classic 风格下限定主题
        [--seed 2]                                                   换一种道具轮换和走位
        [--stop plan|shots]                                          停在分段或抽帧阶段
        [--jobs 4] [--fps 60] [--w 1080 --h 1920]
"""
import argparse, json, re, subprocess, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent


def run(cmd, tee=True):
    """跑一步，实时打印，同时把输出收回来。"""
    p = subprocess.Popen([str(c) for c in cmd], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding='utf-8', errors='replace', bufsize=1)
    out = []
    for line in p.stdout:
        out.append(line)
        if tee:
            sys.stdout.write(line)
            sys.stdout.flush()
    p.wait()
    return p.returncode, ''.join(out)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('audio')
    ap.add_argument('--title', default='')
    ap.add_argument('--artist', default='')
    ap.add_argument('--dir', default='')
    ap.add_argument('--lrc', default='')
    ap.add_argument('--no-lyrics', action='store_true')
    ap.add_argument('--separate', action='store_true')
    ap.add_argument('--style', default='classic',
                    choices=['auto', 'classic', 'guofeng', 'jazz', 'campus', 'western', 'country',
                             'rock', 'classical', 'citypop', 'lofi', 'anime', 'hiphop'])
    ap.add_argument('--hero', default='marble', choices=['marble', 'stickman', 'pudding-dog', 'custom'])
    ap.add_argument('--sync', default='', choices=['', 'smart', 'vocal', 'groove', 'melody'])
    ap.add_argument('--preset', default='hd', choices=['share', 'hd', 'master'],
                    help='成片画质与体积档位：share(30fps ~60MB) / hd(默认 60fps ~110MB) / master(60fps 高码率归档)')
    ap.add_argument('--verify-sync', action='store_true')
    ap.add_argument('--themes', default='')
    ap.add_argument('--seed', type=int, default=0)
    ap.add_argument('--stop', default='', choices=['', 'plan', 'shots'])
    ap.add_argument('--jobs', type=int, default=4)
    ap.add_argument('--fps', type=int, default=60)
    ap.add_argument('--w', type=int, default=1080)
    ap.add_argument('--h', type=int, default=1920)
    a = ap.parse_args()

    src = Path(a.audio).expanduser().resolve()
    if not src.exists():
        sys.exit(f'找不到音乐文件 {src}')
    title = a.title or src.stem
    if not a.title or (not a.artist and not a.no_lyrics):
        print(f'⚠ 没给{"歌名" if not a.title else "歌手"}：搜歌词和片头都要用。先问用户，再加上 --title / --artist 重跑（纯音乐加 --no-lyrics）')
        if not a.no_lyrics and not a.lrc:
            sys.exit(2)
    proj = Path(a.dir).expanduser().resolve() if a.dir else Path.cwd() / f'小球坠落_{title}'
    py, t_start = sys.executable, time.time()
    notes, warns, clean = [], [], False
    step = lambda n, s: print(f'\n━━ {n}/6 {s} ' + '━' * max(4, 50 - len(s) * 2), flush=True)

    step(1, '检查环境')
    rc, out = run([py, HERE / 'doctor.py', '--quick'])
    if rc:
        sys.exit('环境不齐（看上面“要先解决”的几条），装好再跑')

    step(2, '建工程、多轨分析节拍')
    if (proj / 'plan.json').exists() and (proj / 'work/beats.json').exists():
        print(f'接着用已有的工程 {proj}')
    else:
        rc, out = run([py, HERE / 'new_project.py', src, '--title', title, '--artist', a.artist, '--dir', proj])
        if rc:
            sys.exit('建工程失败（看上面的报错）')
    if a.separate and not (proj / 'work/drums.wav').exists():
        rc_sep, _ = run([py, HERE / 'vocals.py', proj])
        if rc_sep == 0 and (proj / 'work/drums.wav').exists():
            plan0 = json.loads((proj / 'plan.json').read_text(encoding='utf-8'))
            run([py, HERE / 'analyze.py', proj / plan0['audio'], '-o', proj / 'work/beats.json'])
    plan = json.loads((proj / 'plan.json').read_text(encoding='utf-8'))
    beats = json.loads((proj / 'work/beats.json').read_text(encoding='utf-8'))
    stem_note = '（Demucs 四轨精准模式）' if beats.get('stems', {}).get('drums') else ''
    notes.append(f'音乐 {beats["duration"]:.0f} 秒，{beats["bpm"]:.0f} BPM{stem_note}')

    step(3, '歌词和人声卡点')
    lyr_path = proj / 'work/lyrics.json'
    if a.no_lyrics:
        if lyr_path.exists():
            lyr_path.unlink()
        print('不要歌词：按节拍/鼓点/旋律卡点')
        notes.append('没有歌词（--no-lyrics）')
    else:
        cmd = [py, HERE / 'lyrics.py', proj] + (['--lrc', a.lrc] if a.lrc else []) + (['--separate'] if a.separate else [])
        rc, out = run(cmd)
        if rc:
            warns.append('歌词这一步没成功（' + (out.strip().splitlines() or ['?'])[-1][:120] + '），这支视频是当纯音乐做的：墙上没有歌词，全部踩拍点。'
                         '想要歌词：换个歌名 / 歌手写法重跑，或用 --lrc 给一份带时间轴的歌词')
            if lyr_path.exists():
                lyr_path.unlink()
        else:
            L = json.loads(lyr_path.read_text(encoding='utf-8'))
            notes.append(f'歌词 {len(L["lines"])} 句，来源：{L["source"]}；逐字歌词：{L.get("word_source") or "没有"}')
            notes.append('版本对齐：' + L['version']['text'])
            if L['version'].get('warn'):
                warns.append(L['version']['warn'])
            m = re.search(r'自检.*?(\d+)% 相差不到 60 ms', out)
            if m:
                notes.append(f'人声卡点自检：重复的歌词两遍的节奏有 {m.group(1)}% 对得上')
                if int(m.group(1)) < 75:
                    warns.append(f'人声卡点自检只有 {m.group(1)}%（低于 75%），球碰的位置可能和唱的字对不齐。' + ('' if L.get('mode') == 'clean' else '装多轨分离会好很多：加 --separate 重跑'))
            if not L.get('word_source'):
                warns.append('没找到逐字歌词（只有一句一句的时间），每个字的位置是按人声起音估的，准头差一截')
            clean = L.get('mode') == 'clean'

    step(4, '风格策划、分段与关卡生成')
    plan = json.loads((proj / 'plan.json').read_text(encoding='utf-8'))
    if plan.get('auto', True) is False:
        print('plan.json 是手改过的（"auto": false），照它来')
    else:
        cmd = [py, HERE / 'auto_plan.py', proj, '--style', a.style, '--hero', a.hero]
        if a.sync:
            cmd += ['--sync', a.sync]
        if a.themes:
            cmd += ['--themes', a.themes]
        if a.seed:
            cmd += ['--seed', str(a.seed)]
        rc, out = run(cmd)
        if rc:
            sys.exit('自动分段失败（看上面的报错）')

    plan = json.loads((proj / 'plan.json').read_text(encoding='utf-8'))
    notes.append(f'视觉风格：{plan.get("style", "classic")} · 主角：{plan.get("hero", "marble")} · 卡点模式：{plan.get("syncMode", "smart")}')
    seed0 = plan.get('seed', 1)
    for k in range(6):
        plan['seed'] = seed0 + k
        (proj / 'plan.json').write_text(json.dumps(plan, ensure_ascii=False, indent=1), encoding='utf-8')
        rc, out = run(['node', HERE / 'build.mjs', proj], tee=False)
        m = re.search(r'穿模 / 走位违规 (\d+)', out)
        if rc:
            print(out)
            sys.exit('生成关卡失败（看上面的报错：多半是 plan.json 里的 prop / 贴纸组名写错了）')
        if m and m.group(1) == '0':
            break
    print(out)
    if m and m.group(1) != '0':
        warns.append(f'换了 6 面墙还有 {m.group(1)} 处道具挤在一起，个别地方会擦着道具过')
    m = re.search(r'片长 ([\d.]+) s', out)
    if m:
        notes.append(f'片长 {float(m.group(1)):.1f} 秒')
    m2 = re.search(r'这些文字没找到宽敞的位置.*', out)
    if m2:
        warns.append(m2.group(0)[:160])
    m2 = re.search(r'有 ([\d.]+) s 贴着边', out)
    if m2 and float(m2.group(1)) >= 1:
        warns.append(f'主角有 {m2.group(1)} 秒贴着画面边 / 出画：在 plan.json 里加 "camera": {{ "lazy": 1.8 }} 再跑一次')

    if a.verify_sync or a.stop == 'shots':
        run([py, HERE / 'verify_sync.py', proj])
        notes.append(f'卡点试听：{proj / "work/sync_preview.mp3"}')

    if a.stop == 'plan':
        print(f'\n停在分段方案。改 {proj / "plan.json"}（改完把 "auto" 改成 false），再跑同一条命令（去掉 --stop）接着做')
        return

    step(5, '抽帧检查、循环自检')
    rc, out = run(['node', HERE / 'render.mjs', 'shots', proj, '--nobuild'])
    if rc:
        sys.exit('抽帧失败（看上面的报错）')
    rc, out = run(['node', HERE / 'render.mjs', 'loop', proj, '--nobuild'])
    if '首尾接得上' in out:
        notes.append('首尾帧一致，可以无缝循环')
    else:
        warns.append('循环自检没过：成片首尾接不上（看 work/shots/loop.jpg）')
    if a.stop == 'shots':
        print(f'\n停在抽帧。看 {proj / "work/shots/sheet.jpg"}，并可试听 {proj / "work/sync_preview.mp3"}，没问题就去掉 --stop 再跑一次')
        return

    step(6, '渲染成片和封面')
    preset_cfg = {
        'share':  {'fps': 30, 'crf': 23, 'maxrate': '3M'},
        'hd':     {'fps': a.fps, 'crf': 23, 'maxrate': '3.5M'},
        'master': {'fps': a.fps, 'crf': 17, 'maxrate': '0'},
    }[a.preset]
    rc, out = run(['node', HERE / 'render.mjs', 'video', proj, '--nobuild',
                   '--jobs', a.jobs, '--fps', preset_cfg['fps'], '--w', a.w, '--h', a.h,
                   '--crf', preset_cfg['crf'], '--maxrate', preset_cfg['maxrate']])
    if rc:
        sys.exit('渲染失败（看上面的报错）')
    m = re.search(r'成片 → (.*)', out)
    video = m.group(1).strip() if m else ''
    rc, out = run(['node', HERE / 'render.mjs', 'cover', proj, '--nobuild', '--w', a.w, '--h', a.h])

    rep = ['# 制作报告：' + ' — '.join(x for x in (plan.get('title', title), plan.get('artist', '')) if x), '',
           f'- 成片：{video}', f'- 封面（成片第一帧）：{proj / "封面.png"}', f'- 抽帧检查图：{proj / "work/shots/sheet.jpg"}',
           f'- 用时 {time.time() - t_start:.0f} 秒', ''] + [f'- {n}' for n in notes]
    if warns:
        rep += ['', '## 要告诉用户的'] + [f'- ⚠ {w}' for w in warns]
    rep += ['', '## 可以告诉用户的升级（都不是必须的）']
    if not a.no_lyrics and not clean:
        rep.append('- 卡点想更准：加 `--separate` 启用 Demucs 四轨分离（人声+鼓点+贝斯+旋律，首次下载约 500 MB），并用 `verify_sync.py` 试听确认')
    rep.append('- 换风格 / 换主角：重跑时传 `--style guofeng|jazz|campus|western|country` 和 `--hero stickman|pudding-dog|marble`')
    rep.append('- 墙上的贴纸想更贴这首歌：有图片生成模型的话，可以按歌词生成一组新图标加进图库（`add_icons.py`，做法见 SKILL.md“往图库里加图标”）')
    rep += ['', '## 想改', f'- 风格、主角、卡点模式、分段、道具、墙色：改 `{proj / "plan.json"}`，把 `"auto"` 改成 `false`，再跑同一条 make.py 命令',
            '- 成片带原曲和完整歌词，公开发布前请确认版权']
    (proj / '制作报告.md').write_text('\n'.join(rep) + '\n', encoding='utf-8')
    print('\n' + '━' * 60 + '\n' + '\n'.join(rep))


if __name__ == '__main__':
    main()
