#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""章节交付前形式预检：只查标点、引号、空白和文件格式，不改正文。

用法:
  python3 checks/format_lint.py <文件或目录> [--json]

目录模式默认只扫 .txt（章节正文），跳过隐藏目录、.润色备份、__pycache__。
有错误时退出码为 1；只有警告时退出码为 0。
"""
import sys
import os
import re
import json
import argparse

CJK = r"\u4e00-\u9fff"
ZERO_WIDTH = r"[\u200b-\u200f\u202a-\u202e\ufeff]"
HALF_QUOTES = r"[\"']"
HALF_PUNCT = r",.;:?!"


def iter_files(paths):
    for p in paths:
        if os.path.isdir(p):
            for root, dirs, files in os.walk(p):
                dirs[:] = [
                    d for d in dirs
                    if d not in {".git", "__pycache__", ".润色备份", "node_modules"}
                    and not d.startswith(".")
                ]
                for name in sorted(files):
                    if name.endswith(".txt") and not name.startswith("."):
                        yield os.path.join(root, name)
        elif os.path.isfile(p):
            yield p


def add(issues, kind, line_no, message, snippet=""):
    issues.append({
        "kind": kind,
        "line": line_no,
        "message": message,
        "snippet": snippet[:80],
    })


def mask_markdown(line):
    """Markdown 链接目标、图片目标、行内代码和有序列表序号不是正文标点。"""
    line = re.sub(r"!\[([^\]]*)\]\([^)]+\)", r"\1", line)
    line = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", line)
    line = re.sub(r"<https?://[^>]+>", "", line)
    line = re.sub(r"`[^`]*`", "", line)
    line = re.sub(r"^(\s*)\d+\.\s+", r"\1", line)
    return line


def lint_text(text, path, prose=False):
    issues = []
    if text.startswith("\ufeff"):
        add(issues, "error", 1, "文件带 BOM，保存为无 BOM 的 UTF-8")
    if "\r" in text:
        add(issues, "error", 1, "文件含 CRLF 换行，改为 LF")
    if re.search(ZERO_WIDTH, text):
        add(issues, "error", 1, "文件含零宽字符或 BOM 字符")

    lines = text.splitlines()
    for i, line in enumerate(lines, 1):
        if re.search(ZERO_WIDTH, line):
            add(issues, "error", i, "行内有零宽字符", line)
        if prose:
            if not line.strip():
                add(issues, "error", i, "有空行：正文只用回车分段，不留空行", line)
                continue
            if line[0] in (" ", "　", "\t"):
                add(issues, "error", i, "段首有缩进：正文不加全角或半角缩进", line)
            if "\t" in line:
                add(issues, "error", i, "含 Tab：正文不使用 Tab", line)
            if line != line.rstrip():
                add(issues, "warning", i, "行尾有多余空格", line)
        masked = mask_markdown(line)
        if not re.search("[" + CJK + "]", masked):
            continue

        # 中文行里的半角引号。英文缩写里的撇号不误报。
        for m in re.finditer(HALF_QUOTES, masked):
            ch = m.group(0)
            if ch == "'" and re.search(r"[A-Za-z]'[A-Za-z]", masked):
                continue
            add(issues, "error", i, "中文行内有半角引号，改为全角引号", line)

        # 半角标点紧挨中文。数字、英文缩写里的标点不误报。
        for m in re.finditer(r"[" + CJK + r"][" + HALF_PUNCT + r"]|[" + HALF_PUNCT + r"][" + CJK + r"]", masked):
            add(issues, "error", i, "中文行内有半角标点，改为全角标点", line)

        if re.search(r"\.[.]{2,}", masked):
            add(issues, "warning", i, "中文行内用 ... 作省略号，建议改为 ……", line)
        if re.search(r"[" + CJK + r"][ \t]+[" + CJK + r"]", masked):
            add(issues, "warning", i, "中文之间有多余空格", line)
        if re.search(r"[" + CJK + r"][()]|[()][" + CJK + r"]", masked):
            add(issues, "warning", i, "中文行内用半角括号，建议改为全角括号", line)
        if re.search(r"([，。！？；：、])\1+", masked):
            add(issues, "warning", i, "连续重复标点", line)

    for left, right, label in (("“", "”", "双引号"), ("‘", "’", "单引号")):
        if text.count(left) != text.count(right):
            add(
                issues, "error", 1,
                f"{label}不配对：{left} {text.count(left)} 个，{right} {text.count(right)} 个",
            )
    return issues


def main():
    ap = argparse.ArgumentParser(description="小说正文章节交付前形式预检（只报告，不改文件）")
    ap.add_argument("paths", nargs="+", help="章节文件或目录")
    ap.add_argument("--json", action="store_true", help="输出 JSON")
    args = ap.parse_args()

    files = list(iter_files(args.paths))
    if not files:
        print("没有找到可检查的 .txt 文件。", file=sys.stderr)
        return 2

    report = []
    errors = warnings = 0
    for path in files:
        try:
            with open(path, encoding="utf-8") as f:
                text = f.read()
        except Exception as e:
            report.append({"file": path, "error": f"读取失败: {e}", "issues": []})
            errors += 1
            continue
        issues = lint_text(text, path, prose=path.endswith(".txt"))
        e = sum(1 for x in issues if x["kind"] == "error")
        w = len(issues) - e
        errors += e
        warnings += w
        report.append({"file": path, "errors": e, "warnings": w, "issues": issues})

    if args.json:
        print(json.dumps({"files": report, "errors": errors, "warnings": warnings}, ensure_ascii=False, indent=2))
    else:
        for item in report:
            if "error" in item:
                print(f"{item['file']}: {item['error']}")
                continue
            if not item["issues"]:
                print(f"{item['file']}: OK")
                continue
            print(f"{item['file']}: {item['errors']} 个错误, {item['warnings']} 个警告")
            for issue in item["issues"][:30]:
                line = f"  第 {issue['line']} 行 [{issue['kind']}] {issue['message']}"
                if issue.get("snippet"):
                    line += f"：{issue['snippet']}"
                print(line)
            if len(item["issues"]) > 30:
                print(f"  ... 还有 {len(item['issues']) - 30} 条")
        print(f"合计：{len(files)} 个文件，{errors} 个错误，{warnings} 个警告")

    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
