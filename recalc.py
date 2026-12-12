#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# 自有语料重算入口：按目录发现语料，不内置任何现成词表或数值。
"""在自有语料上按「倍率 R = A 侧频率 ÷ B 侧频率」重算词表与参考区间。

口径：R>=2.0 纳入；1.25-2.0 条件纳入；0.8-1.25 排除；<0.8 反向不作删改依据。
不内置任何第三方阈值、词表或算子；候选池由本语料 n-gram + 通用功能词构成。

语料放在脚本同级的 corpus/ 下四个子目录：green / draft / degraded / human。
human/ 默认不含私人文字，缺失不影响词表筛选，只影响展示用的对照列。
用法: python3 recalc.py [--json 输出路径]
"""
import sys, re, os, glob, json, statistics, collections

ROOT = os.path.dirname(os.path.abspath(__file__))


def group(name):
    fs = []
    for f in sorted(glob.glob(os.path.join(ROOT, 'corpus', name, '*'))):
        if not os.path.isfile(f) or os.path.basename(f).startswith('README'):
            continue
        if f.endswith(('.md', '.txt')):
            fs.append(f)
    return fs


GREEN, DRAFT, DEGRADE, HUMAN = (group(n) for n in ('green', 'draft', 'degraded', 'human'))
if not GREEN or not DEGRADE:
    sys.exit('缺少 corpus/green/ 或 corpus/degraded/ 语料，无法重算。')
if not HUMAN:
    print('提示：corpus/human/ 为空，对照列记 0；放入自己的口语文本可复现人类锚一侧。')


def load(fs):
    return ''.join(open(f, encoding='utf-8').read() for f in fs)


def k(t):
    return max(0.35, len(''.join(t.split())) / 1000.0)


G, D, X, H = map(load, (GREEN, DRAFT, DEGRADE, HUMAN))

# ---- 候选池：从全部自有语料提 2/3-gram 高频项 + 通用功能词 ----
ALL = G + D + X + H
cand = collections.Counter()
clean = re.sub(r'[^\u4e00-\u9fff]', '', ALL)
for n in (2, 3):
    for i in range(len(clean) - n + 1):
        cand[clean[i:i + n]] += 1
common = [w for w, c in cand.items() if c >= 4]
# 通用功能词候选（语言事实，非任何仓库词表）
common += list('但是所以可是然后而且为了竟然居然似乎自然并不不会真的所有一些非常并没有还没有没想到有什么为什么这样的这个时候两个人此时这时因为只要要是如果虽然不过毕竟哪怕就算既然或者不然否则省得倒是其实有些微微隐隐缓缓方才未曾顿时暗忖盘算寻思略一多半大抵莫非竟有略显恐怕')
common = list(dict.fromkeys(common))


def dens(t, w):
    return t.count(w) / k(t)


rows = []
for w in common:
    if len(w) < 2:
        continue
    g, x, h = dens(G, w), dens(X, w), dens(H, w)
    if g < 0.8:            # 绿区绝对量不足，算子不可定位
        continue
    r = g / x if x > 0.15 else float('inf')
    rows.append((w, round(g, 2), round(x, 2), round(h, 2), r))
strong = [r for r in rows if r[4] >= 2.0]
cond = [r for r in rows if 1.25 <= r[4] < 2.0]
print('候选', len(rows), '强区分(R>=2)', len(strong), '条件(1.25-2)', len(cond))
print('\n=== 强区分项 绿区/k 退化/k 人类锚/k R ===')
for w, g, x, h, r in sorted(strong, key=lambda z: -z[1])[:60]:
    print(f'  {w:8s} {g:6.2f} {x:6.2f} {h:6.2f}  R={"inf" if r == float("inf") else round(r, 2)}')


# ---- 自有区间：各篇实测 ----
def measure(t):
    sents = [s for s in re.split(r'[。！？!?]+', t) if s.strip()]
    paras = [p for p in t.split('\n') if p.strip()]
    sl = [len(re.findall(r'[\u4e00-\u9fff]', s)) for s in sents]
    pl = [len(re.findall(r'[\u4e00-\u9fff]', p)) for p in paras]

    def cv(a):
        return round(statistics.pstdev(a) / statistics.mean(a), 2) if len(a) > 1 and statistics.mean(a) else 0

    return {'字符': len(''.join(t.split())), '句均': round(statistics.mean(sl), 1), '句CV': cv(sl),
            '段均': round(statistics.mean(pl), 1), '段CV': cv(pl),
            '的/k': round(t.count('的') / k(t), 1), '了/k': round(t.count('了') / k(t), 1),
            '句尾了/k': round(len(re.findall(r'了[。！？]', t)) / k(t), 1),
            '引号/k': round(t.count('“') / k(t), 1)}


print('\n=== 各篇实测（自有参考区间） ===')
for f in GREEN + DRAFT + DEGRADE:
    print(' ', os.path.relpath(f, ROOT), measure(load([f])))

if '--json' in sys.argv:
    i = sys.argv.index('--json')
    out = sys.argv[i + 1] if i + 1 < len(sys.argv) else 'recalc_result.json'
    json.dump({'strong': strong, 'cond': cond, 'green': [measure(load([f])) for f in GREEN]},
              open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
