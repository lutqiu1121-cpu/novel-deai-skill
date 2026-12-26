#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# 自有语料测量入口：只输出「这份语料实际是什么样」，不判定作者、不承诺分数。
"""自有语料测量脚本：从语料本身统计词表密度与节奏区间。

不内置任何第三方阈值；输出的是「这份语料实际是什么样」，
供 语料与阈值表.md 与 SKILL.md 的区间设定取用。
用法: python3 measure.py <文件或目录> [--json]
"""
import sys, re, os, glob, json, statistics

# 通用中文功能词候选池（语言事实）；顺序按本项目自有绿区语料的出现频次降序排列，
# 同频按词长与词形稳定排序，不沿用任何外部词表的顺序。最终用于规则的 27 项由
# recalc.py 在自有语料上筛出，见 语料与阈值表.md 第二、三节。
NARRATIVE_TAGS = [
    "问道", "说道", "点了点头", "皱了皱眉头", "叹了口气",
    "低声道", "笑道", "皱起了眉头", "微微一愣", "心中一动",
    "摇了摇头", "冷声道", "开口道", "摇头道", "沉声道",
    "淡淡道", "点头道",
]

CONNECTIVES = [
    "并没有", "可是", "的时候", "似乎", "这个时候",
    "的样子", "不会", "自然", "这时", "两个人",
    "为什么", "有什么", "没想到", "的东西", "的事情",
    "看到了", "还没有", "这样的", "一些", "为了",
    "但是", "发现", "听到", "居然", "并不",
    "所以", "所有", "此时", "然后", "真的",
    "竟然", "而且", "非常",
]

HEDGES = [
    "方才", "似乎", "其实", "有些", "略一",
    "倒也", "倒是", "多半", "寻思", "未曾",
    "大抵", "微微", "居然", "恐怕", "悄然",
    "暗忖", "毕竟", "略显", "盘算", "竟有",
    "竟然", "缓缓", "莫非", "隐隐", "顿时",
]

LOGICS = [
    "可是", "不过", "要是", "因为", "不然",
    "但是", "只要", "否则", "哪怕", "如果",
    "就算", "或者", "所以", "既然", "毕竟",
    "省得", "虽然",
]


def _percentile(xs, q):
    if not xs:
        return 0.0
    xs = sorted(xs)
    pos = (len(xs) - 1) * q
    lo = int(pos)
    hi = min(lo + 1, len(xs) - 1)
    frac = pos - lo
    return xs[lo] + (xs[hi] - xs[lo]) * frac


def _mattr(chars, window=50):
    if not chars:
        return 0.0
    if len(chars) <= window:
        return round(len(set(chars)) / len(chars), 3)
    vals = [len(set(chars[i:i + window])) / window for i in range(len(chars) - window + 1)]
    return round(sum(vals) / len(vals), 3)


def _ngram_repeat(chars, n=3):
    if len(chars) < n:
        return 0.0
    grams = [chars[i:i + n] for i in range(len(chars) - n + 1)]
    return round(1 - len(set(grams)) / len(grams), 3)


def measure(text):
    k = max(0.35, len("".join(text.split())) / 1000.0)
    sents = [s for s in re.split(r"[。！？!?]+", text) if s.strip()]
    paras = [p for p in text.split("\n") if p.strip()]
    cjk_chars = re.findall(r"[\u4e00-\u9fff]", text)
    clean_cjk = "".join(cjk_chars)
    sl = [len(re.findall(r"[\u4e00-\u9fff]", s)) for s in sents]
    pl = [len(re.findall(r"[\u4e00-\u9fff]", p)) for p in paras]
    dialogue = "".join(re.findall(r"“[^”]*”", text))
    dialogue_cjk = len(re.findall(r"[\u4e00-\u9fff]", dialogue))
    quote_sents = []
    for q in re.findall(r"“([^”]*)”", text):
        for s in re.split(r"[。！？!?…]+", q):
            n = len(re.findall(r"[\u4e00-\u9fff]", s))
            if n:
                quote_sents.append(n)
    dialogue_paras = [p for p in paras if p.lstrip().startswith("“")]
    containing_paras = [p for p in paras if "“" in p]
    max_run = 0
    run = 0
    max_pure_run = 0
    pure_run = 0
    tagged = 0
    for p in paras:
        if p.lstrip().startswith("“"):
            run += 1
            max_run = max(max_run, run)
            outside = re.sub(r"“[^”]*”", "", p)
            outside_cjk = len(re.findall(r"[\u4e00-\u9fff]", outside))
            if outside_cjk <= 6:
                pure_run += 1
                max_pure_run = max(max_pure_run, pure_run)
            else:
                pure_run = 0
            if re.search(r"(说道|说|问道|问|答道|答|喊道|喊|叫道|叫|嚷道|嚷|低声道|低声|开口道|开口|应道|应了一声|回了一句|回了句)", outside):
                tagged += 1
        else:
            run = 0
            pure_run = 0
    starts = []
    for s in sents:
        clean_s = re.sub(r"[^\u4e00-\u9fff]", "", s)
        if len(clean_s) >= 2:
            starts.append(clean_s[:2])
    punct = "，。！？；：、,.!?;:…—"

    def cv(xs):
        return round(statistics.pstdev(xs) / statistics.mean(xs), 2) if len(xs) > 1 and statistics.mean(xs) else 0.0

    d = lambda ws: round(sum(text.count(w) for w in ws) / k, 1)
    return {
        "字符数": len("".join(text.split())),
        "叙事标签/k": d(NARRATIVE_TAGS),
        "顺气连接词/k": d(CONNECTIVES),
        "弱读词/k": d(HEDGES),
        "逻辑连词/k": d(LOGICS),
        "句尾了。/k": round(len(re.findall(r"了[。！？]", text)) / k, 1),
        "的/k": round(text.count("的") / k, 1),
        "了/k": round(text.count("了") / k, 1),
        "是……的/k": round(len(re.findall(r"是[^，。！？\n“”\"]{1,18}的", text)) / k, 1),
        "引号/k": round(text.count("“") / k, 1),
        "标点/k": round(sum(text.count(c) for c in punct) / k, 1),
        "句均长": round(statistics.mean(sl), 1) if sl else 0,
        "句长CV": cv(sl),
        "句长P50": round(_percentile(sl, 0.5), 1),
        "段均长": round(statistics.mean(pl), 1) if pl else 0,
        "段长CV": cv(pl),
        "段长P10": round(_percentile(pl, 0.1), 1),
        "段长P50": round(_percentile(pl, 0.5), 1),
        "段长P90": round(_percentile(pl, 0.9), 1),
        "对话占比": round(dialogue_cjk / len(cjk_chars), 2) if cjk_chars else 0.0,
        "对白段占比": round(len(dialogue_paras) / len(paras), 2) if paras else 0.0,
        "含对白段占比": round(len(containing_paras) / len(paras), 2) if paras else 0.0,
        "最长连续对白段": max_run,
        "最长连续纯对白段": max_pure_run,
        "台词句均长": round(statistics.mean(quote_sents), 1) if quote_sents else 0,
        "台词句长P90": round(_percentile(quote_sents, 0.9), 1) if quote_sents else 0,
        "对话标签率": round(tagged / len(dialogue_paras), 2) if dialogue_paras else 0.0,
        "句首重复率": round(1 - len(set(starts)) / len(starts), 2) if starts else 0.0,
        "3gram重复率": _ngram_repeat(clean_cjk),
        "MATTR": _mattr(cjk_chars),
    }


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    paths = []
    for a in args:
        paths += glob.glob(a + "/**/*", recursive=True) if os.path.isdir(a) else ([a] if os.path.exists(a) else [])
    out = {}
    for p in sorted(set(paths)):
        if not os.path.isfile(p) or p.endswith((".py", ".json", ".png", ".jpg")):
            continue
        try:
            out[os.path.relpath(p)] = measure(open(p, encoding="utf-8", errors="ignore").read())
        except Exception:
            pass
    if "--json" in sys.argv:
        print(json.dumps(out, ensure_ascii=False, indent=1))
    else:
        for p, d in out.items():
            print(p)
            print("  " + "  ".join(f"{k}={v}" for k, v in d.items()))


if __name__ == "__main__":
    main()
