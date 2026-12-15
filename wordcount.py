#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""统计纯文字字数并判断是否达到目标。

默认忽略空白、标点、Markdown 标题行、代码块和格式符号；计入汉字、假名、
韩文、其他文字字母及数字。用法：python3 wordcount.py <文件或目录> [--min 3000]
"""
import argparse
import re
import sys
import unicodedata
from pathlib import Path

TEXT_SUFFIXES = {".txt", ".md", ".markdown", ".rst"}


def plain_text(text):
    """保留正文文字，去掉常见 Markdown 结构和非正文块。"""
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    if text.startswith("---\n"):
        end = text.find("\n---\n", 4)
        if end != -1:
            text = text[end + 5:]

    lines = []
    in_fence = False
    fence_char = None
    for line in text.splitlines():
        match = re.match(r"^\s*(```+|~~~+)", line)
        if match:
            marker = match.group(1)
            if not in_fence:
                in_fence = True
                fence_char = marker[0]
            elif marker[0] == fence_char:
                in_fence = False
                fence_char = None
            continue
        if in_fence:
            continue
        if re.match(r"^\s{0,3}#{1,6}(?:\s|$)", line):
            continue
        lines.append(line)
    text = "\n".join(lines)

    text = re.sub(r"<!--.*?-->", "", text, flags=re.S)
    text = re.sub(r"!\[([^\]]*)\]\([^)]*\)", r"\1", text)
    text = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", text)
    text = re.sub(r"<https?://[^>]+>", "", text)
    text = re.sub(r"<[^>]*>", "", text)
    text = re.sub(r"(`+|\*\*|__|\*|_|~~)", "", text)
    return text


def count_words(text):
    """统计文字和数字字符；空白及标点不计。"""
    return sum(unicodedata.category(char)[0] in {"L", "N"} for char in plain_text(text))


def collect_files(paths):
    files = []
    for raw in paths:
        path = Path(raw)
        if path.is_file():
            files.append(path)
        elif path.is_dir():
            files.extend(p for p in path.rglob("*") if p.is_file() and p.suffix.lower() in TEXT_SUFFIXES)
        else:
            print("找不到路径：{}".format(path), file=sys.stderr)
    return sorted(set(files))


def main():
    parser = argparse.ArgumentParser(description="统计纯文字字数并检查是否达到目标")
    parser.add_argument("paths", nargs="+", help="文本文件或目录")
    parser.add_argument("--min", type=int, default=3000, dest="minimum", help="最低字数，默认 3000")
    args = parser.parse_args()
    if args.minimum < 0:
        parser.error("--min 不能小于 0")

    files = collect_files(args.paths)
    if not files:
        print("没有找到可统计的文本文件", file=sys.stderr)
        return 2

    failed = False
    for path in files:
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeError) as exc:
            print("读取失败：{} ({})".format(path, exc), file=sys.stderr)
            failed = True
            continue
        count = count_words(text)
        status = "达标" if count >= args.minimum else "未达标"
        print("{}：{} 字（目标 {}，{}）".format(path, count, args.minimum, status))
        failed = failed or count < args.minimum
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
