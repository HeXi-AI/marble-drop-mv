#!/usr/bin/env python3
"""自动出分段方案：读歌词、节拍与能量曲线，按 12 大音乐风格包（style）自动配好道具混搭、色板、墙色、光线、副歌高潮氛围和贴纸，直接写进 plan.json。

    python3 auto_plan.py <工程目录>
        [--style classic|guofeng|jazz|campus|western|country|rock|classical|citypop|lofi|anime|hiphop|auto]
        [--hero marble|stickman|pudding-dog|custom]
        [--sync smart|vocal|groove|melody]
        [--themes love,night] [--seed 3] [--bars 8] [--force]
"""
import argparse, json, re, sys
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parent.parent

ALL_STYLES = ['auto', 'classic', 'guofeng', 'jazz', 'campus', 'western', 'country',
              'rock', 'classical', 'citypop', 'lofi', 'anime', 'hiphop']

# 经典主题表（classic 风格沿用）
THEMES = {
    'music':      dict(props=['bar', 'piano', 'note', 'vinyl', 'cassette', 'headphone'], wall='#ece3d6', light=1.0, fx='note', amt=0.6),
    'stage':      dict(props=['drum', 'cymbal', 'mic', 'tamb', 'tile', 'amp', 'pic:beats'], wall='#e6e0ee', light=1.0, fx='spark', amt=0.8),
    'love':       dict(props=['heart', 'balloon', 'strawberry', 'lollipop'], wall='#f6e1e4', light=1.04, fx='heart', amt=0.7),
    'heartbreak': dict(props=['cloud', 'umbrella', 'leaf', 'moon'], wall='#d9dee6', light=0.9, fx='rain', amt=0.5),
    'rain':       dict(props=['umbrella', 'cloud', 'lotus', 'lamp'], wall='#cfd6de', light=0.85, fx='rain', amt=1.0),
    'sunny':      dict(props=['sun', 'flower', 'balloon', 'cloud'], wall='#f4ecd2', light=1.08, fx='spark', amt=0.7),
    'night':      dict(props=['moon', 'star', 'planet', 'lantern', 'lamp'], wall='#d8d9ea', light=0.9, fx='star', amt=0.8),
    'sea':        dict(props=['fish', 'duck', 'lotus', 'cloud'], wall='#d6ebf2', light=1.03, fx='bubble', amt=0.7),
    'winter':     dict(props=['snowflake', 'bell', 'cloud'], wall='#e3ecf3', light=0.96, fx='snow', amt=0.9),
    'autumn':     dict(props=['leaf', 'mushroom', 'book', 'coffee'], wall='#f0e2cc', light=1.0, fx='leaf', amt=0.8),
    'spring':     dict(props=['flower', 'leaf', 'bunny', 'mushroom'], wall='#e4efdc', light=1.05, fx='petal', amt=0.8),
    'campus':     dict(props=['book', 'plane', 'chalkboard', 'keycap', 'skateboard'], wall='#ece8d8', light=1.03, fx='petal', amt=0.5),
    'city':       dict(props=['tile', 'keycap', 'cassette', 'vinyl', 'tv'], wall='#e2e2e6', light=0.97, fx='spark', amt=0.5),
    'travel':     dict(props=['cloud', 'balloon', 'planet', 'star', 'plane'], wall='#e0ecf0', light=1.04, fx='leaf', amt=0.5),
    'home':       dict(props=['lantern', 'flower', 'book', 'bear', 'lamp'], wall='#f1e6d6', light=1.02, fx='petal', amt=0.5),
    'guofeng':    dict(props=['fan', 'guqin', 'pipa', 'flute', 'jade', 'teacup', 'lantern', 'lotus'], wall='#eee3d2', light=1.0, fx='petal', amt=0.7),
    'dream':      dict(props=['planet', 'star', 'moon', 'balloon'], wall='#e2ddf0', light=1.0, fx='star', amt=0.8),
    'animals':    dict(props=['cat', 'bear', 'bunny', 'duck', 'pic:pets'], wall='#f3ead8', light=1.04, fx='heart', amt=0.5),
    'toys':       dict(props=['balloon', 'lollipop', 'duck', 'donut', 'pic:sky'], wall='#f5ead0', light=1.05, fx='bubble', amt=0.6),
    'food':       dict(props=['coffee', 'teacup', 'cocktail', 'donut', 'macaron', 'pic:sweets'], wall='#f6ecd6', light=1.04, fx='spark', amt=0.5),
}

# 11 大音乐风格完整美术策划包（+ classic = 12 套，与 engine/js/themes.js 一一对应）
# 每个风格都配齐了：主歌/乐器道具池、副歌多道具混搭组合（chorus_combos）、色板、墙色、高潮粒子、风格贴纸池
STYLE_PROFILES = {
    'guofeng': dict(
        default_sync='melody',
        walls=['#efe6d5', '#dfe9e2', '#e8dfd6', '#d8dfe2', '#ece2cf'],
        rain_wall='#cfd8dc',
        light=1.0,
        accent='#c94a38',
        palette=['#c94a38', '#4f8a74', '#d4a24c', '#3d4c5c', '#e29e6c'],
        inst_props=['guqin', 'pipa', 'flute', 'jade', 'lantern'],
        vocal_props=['fan', 'pipa', 'jade', 'teacup', 'flute', 'lantern', 'lotus', 'guqin', 'moon', 'umbrella'],
        chorus_combos=[['fan', 'jade'], ['pipa', 'lantern'], ['flute', 'lotus']],
        fxs=['ink', 'petal', 'leaf', 'ink'],
        chorus_fx='petal+ink',
        stickers=['guofeng', 'spring', 'night', 'home', 'rain'],
    ),
    'jazz': dict(
        default_sync='groove',
        walls=['#1c1824', '#261822', '#161f2e', '#231b1a', '#1a1b2b'],
        rain_wall='#141c29',
        light=0.95,
        accent='#f2bc4b',
        palette=['#e8b954', '#c94c5b', '#e08b43', '#4da69c', '#f2e6cf'],
        inst_props=['sax', 'gramophone', 'piano', 'vinyl', 'drum'],
        vocal_props=['sax', 'vinyl', 'cocktail', 'coffee', 'piano', 'gramophone', 'mic', 'disco'],
        chorus_combos=[['sax', 'vinyl'], ['piano', 'cocktail'], ['gramophone', 'disco']],
        fxs=['gold', 'note', 'gold', 'spark'],
        chorus_fx='gold+spark',
        stickers=['music', 'stage', 'night', 'city'],
    ),
    'campus': dict(
        default_sync='smart',
        walls=['#f7f4ea', '#ecf3f8', '#f6edf0', '#edf5ee', '#f5f0e2'],
        rain_wall='#dce5ee',
        light=1.04,
        accent='#4dabf7',
        palette=['#4dabf7', '#ff8787', '#ffd43b', '#63e6be', '#ffa94d'],
        inst_props=['chalkboard', 'plane', 'guitar', 'headphone', 'book'],
        vocal_props=['plane', 'book', 'chalkboard', 'guitar', 'skateboard', 'headphone', 'keycap', 'flower'],
        chorus_combos=[['plane', 'flower'], ['guitar', 'book'], ['skateboard', 'headphone']],
        fxs=['petal', 'chalk', 'note', 'spark'],
        chorus_fx='petal+spark',
        stickers=['campus', 'spring', 'music', 'sunny', 'love'],
    ),
    'western': dict(
        default_sync='groove',
        walls=['#121224', '#1d112b', '#0e1b2c', '#221226', '#11162a'],
        rain_wall='#0d1526',
        light=1.0,
        accent='#00f5d4',
        palette=['#00f5d4', '#ff2e93', '#fee440', '#9b5de5', '#00bbf9'],
        inst_props=['synth', 'disco', 'boombox', 'bolt', 'drum'],
        vocal_props=['synth', 'disco', 'tile', 'bolt', 'tv', 'vinyl', 'mic', 'cassette', 'star'],
        chorus_combos=[['disco', 'bolt'], ['synth', 'tile'], ['boombox', 'star']],
        fxs=['neon', 'spark', 'bubble', 'neon'],
        chorus_fx='neon+spark',
        stickers=['stage', 'music', 'dream', 'city', 'night'],
    ),
    'country': dict(
        default_sync='melody',
        walls=['#e7d6be', '#e2cca9', '#e9dfd0', '#dec5a8', '#e5d4ba'],
        rain_wall='#cfc8be',
        light=1.02,
        accent='#c87d4b',
        palette=['#c87d4b', '#e2b254', '#6b8e5a', '#c45b47', '#f0dec0'],
        inst_props=['guitar', 'coffee', 'lamp', 'drum', 'book'],
        vocal_props=['coffee', 'guitar', 'lamp', 'leaf', 'book', 'lantern', 'flower', 'sun'],
        chorus_combos=[['guitar', 'coffee'], ['lamp', 'leaf'], ['coffee', 'sun']],
        fxs=['dust', 'leaf', 'note', 'dust'],
        chorus_fx='dust+leaf',
        stickers=['autumn', 'home', 'food', 'travel', 'music'],
    ),
    'rock': dict(
        default_sync='groove',
        walls=['#1a1518', '#221417', '#151820', '#241715', '#19161d'],
        rain_wall='#14151c',
        light=1.0,
        accent='#ff453a',
        palette=['#ff453a', '#ff8c24', '#ffd43b', '#e2e8f0', '#e64980'],
        inst_props=['eguitar', 'amp', 'drum', 'bolt', 'cymbal'],
        vocal_props=['eguitar', 'amp', 'bolt', 'drum', 'mic', 'skateboard', 'cymbal', 'star'],
        chorus_combos=[['eguitar', 'bolt'], ['amp', 'drum'], ['bolt', 'mic']],
        fxs=['ember', 'spark', 'ember', 'neon'],
        chorus_fx='ember+spark',
        stickers=['stage', 'music', 'night', 'city'],
    ),
    'classical': dict(
        default_sync='melody',
        walls=['#f2ece1', '#ece5d8', '#f0ebe4', '#e8e2d6', '#f4efe5'],
        rain_wall='#dedce0',
        light=1.0,
        accent='#cfa144',
        palette=['#d4a644', '#a85226', '#5e7388', '#c97a63', '#f2e6cf'],
        inst_props=['violin', 'piano', 'gramophone', 'metronome', 'bell'],
        vocal_props=['violin', 'piano', 'gramophone', 'metronome', 'crown', 'book', 'note', 'moon'],
        chorus_combos=[['violin', 'piano'], ['gramophone', 'note'], ['piano', 'crown']],
        fxs=['gold', 'note', 'dust', 'gold'],
        chorus_fx='gold+note',
        stickers=['music', 'dream', 'night', 'spring'],
    ),
    'citypop': dict(
        default_sync='smart',
        walls=['#231638', '#2d163c', '#1b1e3f', '#2a1834', '#1d183b'],
        rain_wall='#181a33',
        light=0.98,
        accent='#ff6ec7',
        palette=['#ff6ec7', '#00e5ff', '#ffd670', '#c77dff', '#ff85a1'],
        inst_props=['tv', 'cocktail', 'synth', 'cassette', 'disco'],
        vocal_props=['tv', 'cocktail', 'cassette', 'vinyl', 'disco', 'headphone', 'synth', 'moon'],
        chorus_combos=[['tv', 'cocktail'], ['disco', 'cassette'], ['synth', 'cocktail']],
        fxs=['sunset', 'spark', 'bubble', 'sunset'],
        chorus_fx='sunset+spark',
        stickers=['city', 'night', 'music', 'stage', 'dream'],
    ),
    'lofi': dict(
        default_sync='melody',
        walls=['#202536', '#252334', '#1d2734', '#27232f', '#1e2433'],
        rain_wall='#192130',
        light=0.92,
        accent='#f2b866',
        palette=['#f2b866', '#e08e6d', '#7aa6c2', '#a8c69f', '#f4e6cc'],
        inst_props=['lamp', 'coffee', 'headphone', 'gramophone', 'book'],
        vocal_props=['lamp', 'coffee', 'headphone', 'book', 'vinyl', 'cat', 'cloud', 'moon'],
        chorus_combos=[['lamp', 'coffee'], ['headphone', 'vinyl'], ['coffee', 'cat']],
        fxs=['rain', 'dust', 'dust', 'rain'],
        chorus_fx='rain+dust',
        stickers=['rain', 'night', 'home', 'animals', 'food'],
    ),
    'anime': dict(
        default_sync='smart',
        walls=['#e6f3ff', '#edf4ff', '#f3eeff', '#e8f7f5', '#fff2f6'],
        rain_wall='#d5e3f2',
        light=1.06,
        accent='#339af0',
        palette=['#339af0', '#ff5c8a', '#ffd43b', '#63e6be', '#9775fa'],
        inst_props=['plane', 'headphone', 'star', 'bolt', 'eguitar'],
        vocal_props=['plane', 'headphone', 'star', 'flower', 'cloud', 'cat', 'bolt', 'note'],
        chorus_combos=[['plane', 'star'], ['headphone', 'bolt'], ['star', 'flower']],
        fxs=['speed', 'petal', 'star', 'speed'],
        chorus_fx='speed+star',
        stickers=['dream', 'spring', 'campus', 'sunny', 'animals'],
    ),
    'hiphop': dict(
        default_sync='groove',
        walls=['#251c1d', '#201e26', '#281d1a', '#1d1f26', '#261a20'],
        rain_wall='#1b1c22',
        light=0.98,
        accent='#ffe066',
        palette=['#ffd43b', '#ff3b5c', '#00d4ff', '#9b5de5', '#f8fafc'],
        inst_props=['boombox', 'crown', 'skateboard', 'mic', 'drum'],
        vocal_props=['boombox', 'crown', 'skateboard', 'headphone', 'mic', 'vinyl', 'bolt', 'cassette'],
        chorus_combos=[['boombox', 'crown'], ['skateboard', 'mic'], ['crown', 'bolt']],
        fxs=['gold', 'spark', 'neon', 'gold'],
        chorus_fx='gold+neon',
        stickers=['stage', 'city', 'music', 'night'],
    ),
}

INSTRUMENTAL = ['bar', 'piano', 'drum', 'tamb', 'bell', 'tile']
CYCLE = ['music', 'stage', 'dream', 'sunny', 'night', 'toys', 'animals', 'food']
WEATHER = [
    (r'暴雨|暴风雨|雷|闪电', 'storm', 1.0),
    (r'风.{0,6}雨|雨.{0,6}风', 'rain+wind', 1.0),
    (r'雨|淋', 'rain', 0.9),
    (r'雪', 'snow', 0.95),
    (r'落叶|枫', ['leaf', 'wind'], 0.85),
    (r'风', 'wind', 0.75),
    (r'花瓣|花落|樱', 'petal', 0.85),
    (r'流星|星空|繁星|星星', 'star', 0.85),
    (r'泡泡|泡沫', 'bubble', 0.85),
]
BALLS = ['#2f7df6', '#ff5d5d', '#22b8a6', '#8b5cf6', '#f59f00']


def keywords():
    p = ROOT / 'assets' / 'icons' / 'index.json'
    idx = json.loads(p.read_text(encoding='utf-8'))['themes'] if p.exists() else {}
    return {k: v.get('keywords', []) for k, v in idx.items()}


def infer_style(text, bpm):
    """--style auto 时按歌词语言、意境关键词和速度智能匹配 12 大曲风。"""
    if not text.strip():
        if bpm < 88:
            return 'classical'
        if bpm < 106:
            return 'lofi'
        return 'western' if bpm >= 124 else 'jazz'
    latin = len(re.findall(r'[A-Za-z]', text))
    cjk = len(re.findall(r'[\u4e00-\u9fff]', text))
    if latin > cjk * 1.5:
        if bpm >= 132:
            return 'rock'
        if bpm < 102:
            return 'jazz'
        return 'western'
    checks = [
        ('guofeng', r'江湖|长安|红尘|青丝|明月|烟雨|江南|古道|琵琶|山水|故人|剑|梦回|桃花|相思|兰亭|折扇|青花|红颜|江山'),
        ('campus', r'教室|操场|课桌|书包|同桌|毕业|校服|黑板|粉笔|青春|初恋|单车|放学|试卷|晴天'),
        ('rock', r'燃烧|呐喊|咆哮|自由|摇滚|热血|电吉他|崩溃|狂奔|冲破|烈火|挣脱'),
        ('citypop', r'霓虹|午夜|舞池|迪斯科|派对|微醺|都市|复古|爱不完|夜未央|闪烁|霓虹灯'),
        ('lofi', r'雨夜|台灯|失眠|窗外|咖啡馆|独处|安静|凌晨|书桌|耳机|雨声'),
        ('anime', r'勇气|奇迹|星空|未来|樱花|冒险|羁绊|少年|梦想|翅膀|光芒|奔跑'),
        ('hiphop', r'街头|皇冠|节奏|态度|兄弟|派对|舞台|灯光|金链|自由'),
        ('country', r'咖啡|小屋|故乡|麦田|吉他|夕阳|秋风|晚风|老街|茶馆|微风|漫步|往事|时光|乡间'),
        ('jazz', r'爵士|黑胶|红酒|摇摆|萨克斯|酒吧|夜色|暧昧'),
        ('classical', r'月光|钢琴|提琴|交响|优雅|圆舞曲|教堂|星空下'),
    ]
    scores = {k: len(re.findall(pat, text)) for k, pat in checks}
    best = max(scores, key=scores.get)
    if scores[best] >= 2:
        return best
    if bpm >= 132:
        return 'rock'
    if bpm < 92:
        return 'lofi'
    return 'citypop' if bpm >= 116 else 'country'


def seg_energy(beats, t0, t1):
    en = beats.get('energy', {})
    vals = en.get('v', [])
    step = en.get('step', 0.5)
    if not vals:
        return 0.5
    i0 = max(0, int(t0 / step))
    i1 = min(len(vals), max(i0 + 1, int(t1 / step)))
    return float(np.mean(vals[i0:i1]))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('project')
    ap.add_argument('--style', default='classic', choices=ALL_STYLES,
                    help='音乐视觉风格包（12 套可选 + auto 自动识别）')
    ap.add_argument('--hero', default='marble', choices=['marble', 'stickman', 'pudding-dog', 'custom'],
                    help='主角形态（marble 弹珠 / stickman 线条小人 / pudding-dog 布丁小狗 / custom 自定义立绘）')
    ap.add_argument('--sync', default='', choices=['', 'smart', 'vocal', 'groove', 'melody'],
                    help='卡点模式（默认按风格自动选；可手动指定）')
    ap.add_argument('--themes', default='', help='classic 模式下只在这几个主题里挑（逗号分隔）')
    ap.add_argument('--seed', type=int, default=0, help='换一种道具轮换顺序 / 换一面墙')
    ap.add_argument('--bars', type=int, default=8, help='纯音乐：每多少小节一段')
    ap.add_argument('--force', action='store_true', help='plan.json 已经手改过也重写')
    a = ap.parse_args()

    proj = Path(a.project).resolve()
    plan_path = proj / 'plan.json'
    plan = json.loads(plan_path.read_text(encoding='utf-8'))
    if plan.get('sections') and not plan.get('auto', True) and not a.force:
        sys.exit('plan.json 是手改过的（"auto": false），不覆盖；确定要重新自动出就加 --force')
    beats = json.loads((proj / 'work/beats.json').read_text(encoding='utf-8'))
    b = beats['beats']
    dur = beats['duration']
    lj = proj / 'work/lyrics.json'
    lyr = json.loads(lj.read_text(encoding='utf-8')) if lj.exists() else None
    lines = lyr['lines'] if lyr and lyr.get('lines') else []
    kw = keywords()
    allow = [t for t in (a.themes.split(',') if a.themes else THEMES) if t in THEMES]
    if kw:
        allow = [t for t in allow if t in kw] or allow
    beat_before = lambda t: max([x for x in b if x <= t - 0.1] or [0.0])

    # 1. 分段
    segs = []
    if lines:
        groups, cur = [], []
        for ln in lines:
            if cur and (ln['t0'] - cur[-1]['t1'] > 2.5 or ln['t1'] - cur[0]['t0'] > 14 or len(cur) >= 4):
                groups.append(cur); cur = []
            cur.append(ln)
        if cur:
            groups.append(cur)
        first = beats.get('first', 0)
        if groups[0][0]['t0'] - first > 4:
            segs.append({'t': 0.0, 'text': '', 'vocal': False, 'name': '前奏'})
        for n, g in enumerate(groups):
            t = 0.0 if not segs else round(beat_before(g[0]['t0']) - 0.03, 2)
            gap = g[0]['t0'] - groups[n - 1][-1]['t1'] if n else 0
            if n and gap >= 6:
                t_int = round(min([x for x in b if x >= groups[n - 1][-1]['t1'] + 0.3] or [t]) - 0.03, 2)
                if t - t_int >= 3.5:
                    segs.append({'t': t_int, 'text': '', 'vocal': False, 'name': '间奏'})
            segs.append({'t': t, 'text': ' '.join(l['text'] for l in g), 'vocal': True, 'after_gap': n == 0 or gap >= 4})
        end = groups[-1][-1]['t1']
        if beats.get('last', dur) - end > 6:
            segs.append({'t': round(min([x for x in b if x >= end + 0.3] or [end + 0.3]) - 0.03, 2), 'text': '', 'vocal': False, 'name': '尾奏'})
    else:
        i0 = next((i for i, t in enumerate(b) if t >= beats.get('first', 0) - 0.03), 0)
        for n, i in enumerate(range(i0, len(b), 4 * a.bars)):
            if b[i] > beats.get('last', dur) - 4:
                break
            segs.append({'t': 0.0 if n == 0 else round(b[i] - 0.03, 2), 'text': '', 'vocal': False, 'name': f'第 {n + 1} 段', 'cycle': n})

    out = []
    for s in segs:
        if out and s['t'] - out[-1]['t'] < 3.0:
            out[-1]['text'] = (out[-1]['text'] + ' ' + s['text']).strip()
            out[-1]['vocal'] = out[-1]['vocal'] or s['vocal']
            continue
        out.append(s)
    segs = out
    segs[0]['t'] = 0.0

    # 计算每段平均能量，识别副歌高潮段（排名前 35% 的高能人声段）
    for i, s in enumerate(segs):
        t1 = segs[i + 1]['t'] if i + 1 < len(segs) else dur
        s['energy'] = seg_energy(beats, s['t'], t1)
    voc_en = [s['energy'] for s in segs if s['vocal']]
    chorus_thresh = float(np.percentile(voc_en, 65)) if len(voc_en) >= 3 else 0.85

    NOT_WEATHER = re.compile(r'风化|风景|风格|风采|风流|风情|风光|风尘|风华|风雅|风筝|风度|风骚|作风|雪白|雪亮|花费|花样|花心|烟花')
    for s in segs:
        s['raw'], s['text'] = s['text'], NOT_WEATHER.sub('', s['text'])

    full_text = ' '.join([plan.get('title', ''), *(s['raw'] for s in segs)])
    style = infer_style(full_text, beats['bpm']) if a.style == 'auto' else a.style
    prof = STYLE_PROFILES.get(style)

    # 2. 主题
    def score(text):
        sc = {t: sum(k in text for k in kw.get(t, [])) for t in allow}
        return {t: v for t, v in sc.items() if v > 0}

    def first_at(text, t):
        return min((text.find(k) for k in kw.get(t, []) if k in text), default=1e9)

    whole = score(' '.join(s['text'] for s in segs))
    ranked = sorted(whole, key=lambda t: -whole[t]) or [t for t in CYCLE if t in allow] or allow
    memo, n_fb = {}, 0
    for s in segs:
        if not s['vocal']:
            s['theme'] = 'music' if 'cycle' not in s else [t for t in CYCLE if t in allow or not a.themes][s['cycle'] % len(CYCLE)]
            continue
        key = re.sub(r'\W', '', s['text'])[:14]
        if key not in memo:
            sc = score(s['text'])
            if sc:
                memo[key] = max(sc, key=lambda t: (sc[t], -first_at(s['text'], t)))
            else:
                memo[key] = ranked[n_fb % min(3, len(ranked))]
                n_fb += 1
        s['theme'] = memo[key]

    # 3. 搭配（副歌高能段自动升级为 2 道具混搭组合 + 更丰富的氛围光感！）
    used, last_prop, pmemo, n_inst, n_voc, n_cho = {}, None, {}, a.seed, a.seed, a.seed
    sections = []
    for n, s in enumerate(segs):
        name = s.get('name') or re.sub(r'\s+', ' ', s['raw'])[:16]
        is_chorus = s['vocal'] and s['energy'] >= chorus_thresh and n > 0
        if prof:
            if not s['vocal'] and 'cycle' not in s:
                prop = prof['inst_props'][n_inst % len(prof['inst_props'])]
                n_inst += 1
            else:
                key = re.sub(r'\W', '', s['text'])[:14] or f'#{n}'
                if key not in pmemo:
                    if is_chorus and prof.get('chorus_combos'):
                        prop = prof['chorus_combos'][n_cho % len(prof['chorus_combos'])]
                        n_cho += 1
                    else:
                        prop = prof['vocal_props'][n_voc % len(prof['vocal_props'])]
                        if prop == last_prop and len(prof['vocal_props']) > 1:
                            n_voc += 1
                            prop = prof['vocal_props'][n_voc % len(prof['vocal_props'])]
                        n_voc += 1
                    pmemo[key] = prop
                prop = pmemo[key]
            last_prop = prop
            wall = prof['walls'][(n + a.seed) % len(prof['walls'])]
            light = min(1.12, prof['light'] + (0.06 if is_chorus else 0.0))
            fx = prof['chorus_fx'] if is_chorus else prof['fxs'][n % len(prof['fxs'])]
            amt = 1.05 if is_chorus else 0.72
            for pat, f, am in WEATHER:
                if s['text'] and re.search(pat, s['text']):
                    fx, amt = f, am
                    break
            if isinstance(fx, str) and ('rain' in fx or fx == 'storm'):
                wall, light = prof['rain_wall'], max(0.82, prof['light'] - 0.1)
            st_pool = prof['stickers']
            st_pick = s['theme'] if (s['theme'] in st_pool) else st_pool[n % len(st_pool)]
            tag = f'{style}·高潮' if is_chorus else style
            sec = {
                't': s['t'], 'name': f'{name}（{tag}）', 'prop': prop, 'palette': prof['palette'],
                'wall': wall, 'light': round(light, 2), 'accent': prof['accent'],
                'fx': fx, 'fxAmt': amt, 'stickers': [st_pick],
            }
        else:
            th = THEMES[s['theme']]
            if not s['vocal'] and 'cycle' not in s:
                prop = INSTRUMENTAL[n_inst % len(INSTRUMENTAL)]
                n_inst += 1
            else:
                key = re.sub(r'\W', '', s['text'])[:14] or f'#{n}'
                if key not in pmemo:
                    k = used.get(s['theme'], a.seed)
                    prop = th['props'][k % len(th['props'])]
                    if prop == last_prop and len(th['props']) > 1:
                        k += 1
                        prop = th['props'][k % len(th['props'])]
                    used[s['theme']] = k + 1
                    pmemo[key] = prop
                prop = pmemo[key]
            last_prop = prop
            fx, amt = th['fx'], th['amt']
            for pat, f, am in WEATHER:
                if s['text'] and re.search(pat, s['text']):
                    fx, amt = f, am
                    break
            wall, light = th['wall'], th['light']
            if isinstance(fx, str) and ('rain' in fx or fx == 'storm'):
                wall, light = '#cfd6de', 0.85
            sec = {'t': s['t'], 'name': f'{name}（{s["theme"]}）', 'prop': prop, 'wall': wall, 'light': light, 'fx': fx, 'fxAmt': amt, 'stickers': [s['theme']]}

        prev_rail = max((x['t'] for x in sections if x.get('rail')), default=-99)
        if n > 0 and s['t'] - prev_rail >= 20 and (s.get('after_gap') or not s['vocal']):
            sec['rail'] = True
        sections.append(sec)

    plan['sections'] = sections
    plan['auto'] = True
    plan['style'] = style
    plan['hero'] = a.hero
    plan['syncMode'] = a.sync or (prof['default_sync'] if (prof and not lines) else 'smart')
    plan.setdefault('seed', 1)
    if a.seed:
        plan['seed'] = a.seed
    plan.setdefault('lead', 2.2)
    if style == 'classic' and a.hero == 'marble':
        plan['ball'] = {'color': BALLS[a.seed % len(BALLS)]}
    else:
        plan['ball'] = {}
    for k in ('stickerStyle', 'cover'):
        plan.pop(k, None)
    plan.setdefault('stickerSets', {})
    plan_path.write_text(json.dumps(plan, ensure_ascii=False, indent=1), encoding='utf-8')
    print(f'{plan_path}：{len(sections)} 段 · 风格 [{style}] · 主角 [{a.hero}] · 卡点 [{plan["syncMode"]}]'
          + ('' if lines else '（没有歌词：按小节分段）'))
    for s in sections:
        m, sec = divmod(s['t'], 60)
        fx = s['fx'] if isinstance(s['fx'], str) else '+'.join(s['fx'])
        pr = '+'.join(s['prop']) if isinstance(s['prop'], list) else s['prop']
        print(f'  {int(m)}:{sec:05.2f}  {"轨道 " if s.get("rail") else "     "}{pr:16s} {fx:11s} {s["name"]}')
    print('想改哪一段：直接改 plan.json 里的 style / hero / syncMode / sections，改完把 "auto" 改成 false（免得被覆盖）')


if __name__ == '__main__':
    main()
