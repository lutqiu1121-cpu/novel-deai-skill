#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""新检查工具的回归测试。运行: python3 tests/test_checks.py"""
import os
import sys
import json
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
if os.path.join(ROOT, "checks") not in sys.path:
    sys.path.insert(0, os.path.join(ROOT, "checks"))

from format_lint import lint_text
from measure import measure
import style_audit


class FormatLintTests(unittest.TestCase):
    def test_clean_text(self):
        text = "他说：“你好。”\n雪落下来。\n"
        self.assertEqual(lint_text(text, "clean.txt"), [])

    def test_halfwidth_quotes_and_punctuation(self):
        text = '他说:"你好"。\n第二行,有半角逗号。\n'
        messages = [x["message"] for x in lint_text(text, "bad.txt")]
        self.assertTrue(any("半角引号" in m for m in messages))
        self.assertTrue(any("半角标点" in m for m in messages))

    def test_unpaired_quotes(self):
        text = "“没有结束。\n"
        messages = [x["message"] for x in lint_text(text, "bad.txt")]
        self.assertTrue(any("不配对" in m for m in messages))

    def test_markdown_links_are_not_flagged(self):
        text = "1. [第一章　往南走](01_第一章_往南走.txt)\n2. ![封面](cover.png)\n"
        self.assertEqual(lint_text(text, "00_目录.md"), [])

    def test_prose_rejects_indent_blank_and_tab(self):
        text = "　　第一段。\n\n  第二段。\n第三段\t有制表符。\n"
        messages = [x["message"] for x in lint_text(text, "01.txt", prose=True)]
        self.assertTrue(any("空行" in m for m in messages))
        self.assertTrue(any("缩进" in m for m in messages))
        self.assertTrue(any("Tab" in m for m in messages))

    def test_prose_clean_plain_text(self):
        text = "他说：“你好。”\n雪落下来。\n"
        self.assertEqual(lint_text(text, "01.txt", prose=True), [])


class MeasureTests(unittest.TestCase):
    def test_new_distribution_keys(self):
        r = measure("他说：“你好。”\n\n雪落在屋檐上，慢慢压弯了草。\n")
        for key in ("标点/k", "对话占比", "段长P10", "段长P50", "段长P90",
                    "句长CV", "句首重复率", "3gram重复率", "MATTR",
                    "对白段占比", "含对白段占比", "最长连续对白段", "最长连续纯对白段",
                    "台词句均长", "台词句长P90", "对话标签率"):
            self.assertIn(key, r)
        self.assertTrue(0 <= r["对话占比"] <= 1)
        self.assertTrue(0 <= r["MATTR"] <= 1)

    def test_dialogue_distribution_metrics(self):
        text = "“你好。”他说。\n“走。”\n雪落下来。\n“等等。”掌柜把簿子合上。\n"
        r = measure(text)
        self.assertEqual(r["对白段占比"], 0.75)
        self.assertEqual(r["最长连续对白段"], 2)
        self.assertEqual(r["最长连续纯对白段"], 2)
        self.assertGreater(r["台词句均长"], 0)
        self.assertEqual(r["对话标签率"], 0.33)


class StyleAuditTests(unittest.TestCase):
    def test_baseline_and_audit(self):
        with tempfile.TemporaryDirectory() as d:
            for i in range(1, 6):
                with open(os.path.join(d, f"0{i}.txt"), "w", encoding="utf-8") as f:
                    f.write(f"第{i}章。他说：“你好。”\n雪落在屋檐上，慢慢压弯了草。\n")
            base = style_audit.build_baseline(d, 3)
            self.assertEqual(len(base["chapters"]), 3)
            base_path = os.path.join(d, "base.json")
            with open(base_path, "w", encoding="utf-8") as f:
                json.dump(base, f, ensure_ascii=False)
            result = style_audit.audit(d, base_path, window=2, threshold=3.5)
            self.assertEqual([x["chapter"] for x in result["chapters"]], ["04.txt", "05.txt"])
            self.assertEqual(len(result["rolling_windows"]), 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
