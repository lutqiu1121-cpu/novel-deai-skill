#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""本书文风基线与跨章漂移审计：只报告，不改正文。

用法:
  python3 style_audit.py baseline <章节目录> [--chapters 5] [--out 路径]
  python3 style_audit.py audit <章节目录> [--baseline 路径] [--window 5] [--threshold 3.5] [--json]

基线用本书前 N 章建立，不是平台阈值。审计只提示相对基线的统计变化；
计划内的文风弧线（例如卷末收紧、换视角）应在 baseline 的 notes 里写明。
"""
import sys
import os
import json
import glob
import argparse
import statistics
from datetime import datetime

ROOT = os.path.dirname(os.path.abspath(__file__))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
from measure import measure

TRACKED = [
    "句均长", "句长CV", "句长P50",
    "段均长", "段长CV", "段长P10", "段长P50", "段长P90",
    "标点/k", "对话占比", "对白段占比", "含对白段占比", "最长连续对白段", "最长连续纯对白段",
    "台词句均长", "台词句长P90", "对话标签率", "句首重复率", "3gram重复率", "MATTR",
    "的/k", "了/k", "引号/k",
    "叙事标签/k", "顺气连接词/k", "弱读词/k", "逻辑连词/k",
]


def chapter_files(directory):
    files = []
    for path in sorted(glob.glob(os.path.join(directory, "*.txt"))):
        name = os.path.basename(path)
        if name.startswith("."):
            continue
        files.append(path)
    return files


def read_text(path):
    with open(path, encoding="utf-8", errors="ignore") as f:
        return f.read()


def summarize(values):
    med = statistics.median(values)
    mad = statistics.median(abs(v - med) for v in values)
    return {
        "median": round(med, 4),
        "mad": round(mad, 4),
        "min": round(min(values), 4),
        "max": round(max(values), 4),
        "n": len(values),
    }


def build_baseline(directory, n_chapters=5, note=""):
    files = chapter_files(directory)
    if not files:
        raise SystemExit("没有找到章节 .txt 文件。")
    chosen = files[:n_chapters]
    rows = [measure(read_text(p)) for p in chosen]
    metrics = {}
    for key in TRACKED:
        vals = [row[key] for row in rows if key in row]
        if vals:
            metrics[key] = summarize(vals)
    return {
        "version": 1,
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "directory": os.path.abspath(directory),
        "chapters": [os.path.basename(p) for p in chosen],
        "metrics": metrics,
        "notes": note or "由本书前几章生成；只作本书内部参考。计划内的文风变化请写在这里。",
    }


def compare(values, baseline, threshold=3.5):
    flags = []
    for key in TRACKED:
        if key not in baseline.get("metrics", {}):
            continue
        b = baseline["metrics"][key]
        if key not in values:
            continue
        med = b.get("median", 0)
        mad = b.get("mad", 0)
        val = values[key]
        if mad and mad > 1e-9:
            z = 0.6745 * (val - med) / mad
            fallback = False
        else:
            scale = max(abs(med) * 0.15, 1e-6)
            z = (val - med) / scale
            fallback = True
        if abs(z) >= threshold:
            flags.append({
                "metric": key,
                "value": val,
                "baseline_median": med,
                "baseline_mad": mad,
                "z": round(z, 2),
                "direction": "高于基线" if z > 0 else "低于基线",
                "fallback_scale": fallback,
            })
    return flags


def print_flags(label, flags, threshold):
    if not flags:
        print(f"  {label}: 无显著漂移（阈值 |z| >= {threshold}）")
        return
    print(f"  {label}: {len(flags)} 项超过阈值")
    for f in flags:
        extra = " [基线MAD=0，用相对量作临时尺度]" if f["fallback_scale"] else ""
        print(
            f"    {f['metric']}={f['value']} 基线中位={f['baseline_median']} "
            f"z={f['z']} {f['direction']}{extra}"
        )


def audit(directory, baseline_path, window=5, threshold=3.5, include_baseline=False):
    files = chapter_files(directory)
    if not files:
        raise SystemExit("没有找到章节 .txt 文件。")
    with open(baseline_path, encoding="utf-8") as f:
        baseline = json.load(f)

    baseline_names = set(baseline.get("chapters", []))
    if not include_baseline:
        files = [p for p in files if os.path.basename(p) not in baseline_names]
    if not files:
        return {
            "baseline": os.path.abspath(baseline_path),
            "threshold": threshold,
            "window": window,
            "skipped_baseline": not include_baseline,
            "chapters": [],
            "rolling_windows": [],
        }

    rows = []
    for path in files:
        text = read_text(path)
        rows.append((path, text, measure(text)))

    per_chapter = []
    for path, text, metrics in rows:
        flags = compare(metrics, baseline, threshold)
        per_chapter.append({"chapter": os.path.basename(path), "flags": flags})

    rolling = []
    for i in range(0, max(0, len(rows) - window + 1)):
        part = rows[i:i + window]
        metrics = measure("\n".join(t for _, t, _ in part))
        flags = compare(metrics, baseline, threshold)
        rolling.append({
            "start": os.path.basename(part[0][0]),
            "end": os.path.basename(part[-1][0]),
            "flags": flags,
        })

    return {
        "baseline": os.path.abspath(baseline_path),
        "threshold": threshold,
        "window": window,
        "chapters": per_chapter,
        "rolling_windows": rolling,
    }


def main():
    ap = argparse.ArgumentParser(description="本书文风基线与跨章漂移审计（只报告，不改正文）")
    sub = ap.add_subparsers(dest="command", required=True)

    b = sub.add_parser("baseline", help="用前 N 章建立本书基线")
    b.add_argument("directory")
    b.add_argument("--chapters", type=int, default=5)
    b.add_argument("--out", default="")
    b.add_argument("--note", default="")

    a = sub.add_parser("audit", help="对照基线检查章节和滚动窗口")
    a.add_argument("directory")
    a.add_argument("--baseline", default="")
    a.add_argument("--window", type=int, default=5)
    a.add_argument("--threshold", type=float, default=3.5)
    a.add_argument("--include-baseline", action="store_true", help="连基线章节一起审计")
    a.add_argument("--json", action="store_true")

    args = ap.parse_args()

    if args.command == "baseline":
        data = build_baseline(args.directory, args.chapters, args.note)
        out = args.out or os.path.join(args.directory, "style_baseline.json")
        with open(out, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        print(f"已写入基线：{out}")
        print(f"采用章节：{', '.join(data['chapters'])}")
        print("基线中位数：")
        for key in TRACKED:
            if key in data["metrics"]:
                print(f"  {key}={data['metrics'][key]['median']} (MAD={data['metrics'][key]['mad']})")
        return 0

    baseline_path = args.baseline or os.path.join(args.directory, "style_baseline.json")
    if not os.path.exists(baseline_path):
        print(f"找不到基线：{baseline_path}", file=sys.stderr)
        print("先运行：python3 style_audit.py baseline <章节目录>", file=sys.stderr)
        return 2
    result = audit(args.directory, baseline_path, args.window, args.threshold, args.include_baseline)
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(f"基线：{result['baseline']}  阈值 |z|>={args.threshold}  窗口={args.window}")
        if result.get("skipped_baseline"):
            print("已跳过基线章节；如需连基线一起看，加 --include-baseline。")
        print("逐章：")
        if not result["chapters"]:
            print("  没有新的待审计章节。")
        for item in result["chapters"]:
            print_flags(item["chapter"], item["flags"], args.threshold)
        print("滚动窗口：")
        if not result["rolling_windows"]:
            print(f"  待审计章节数不足 {args.window}，跳过滚动窗口")
        for item in result["rolling_windows"]:
            print_flags(f"{item['start']} … {item['end']}", item["flags"], args.threshold)
        print("提示：这里只报统计变化，不自动改稿；先判断是计划内变化还是漂移。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
