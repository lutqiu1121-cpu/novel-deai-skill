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


def measure(text):
    k = max(0.35, len("".join(text.split())) / 1000.0)
    sents = [s for s in re.split(r"[。！？!?]+", text) if s.strip()]
    paras = [p for p in text.split("\n") if p.strip()]
    sl = [len(re.findall(r"[\u4e00-\u9fff]", s)) for s in sents]
    pl = [len(re.findall(r"[\u4e00-\u9fff]", p)) for p in paras]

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
        "句均长": round(statistics.mean(sl), 1) if sl else 0,
        "句长CV": cv(sl),
        "段均长": round(statistics.mean(pl), 1) if pl else 0,
        "段长CV": cv(pl),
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
