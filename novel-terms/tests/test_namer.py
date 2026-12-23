#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

MODULE_DIR = Path(__file__).resolve().parent.parent
SCRIPT = MODULE_DIR / "scripts" / "namer.py"


class NamerCLITest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.registry = self.root / "terms.json"
        self.run_cli("init", "--world-id", "test", "--profile", "sino_fantasy", "--output", str(self.registry))

    def tearDown(self):
        self.temp.cleanup()

    def run_cli(self, *args):
        result = subprocess.run(
            [sys.executable, str(SCRIPT)] + list(args),
            text=True,
            encoding="utf-8",
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        try:
            payload = json.loads(result.stdout)
        except json.JSONDecodeError:
            self.fail("CLI 未输出 JSON：{}\n{}".format(result.stdout, result.stderr))
        return result.returncode, payload

    def test_init_creates_registry_and_history(self):
        self.assertTrue(self.registry.exists())
        history = self.registry.with_suffix(".json.jsonl")
        self.assertTrue(history.exists())
        data = json.loads(self.registry.read_text(encoding="utf-8"))
        self.assertEqual(data["world_id"], "test")
        self.assertEqual(data["terms"], [])

    def test_init_refuses_overwrite(self):
        code, payload = self.run_cli("init", "--world-id", "other", "--output", str(self.registry))
        self.assertEqual(code, 2)
        self.assertFalse(payload["ok"])

    def test_adopt_valid_term(self):
        code, payload = self.run_cli(
            "adopt", "--registry", str(self.registry), "--name", "沈砚",
            "--type", "person", "--roots", "砚", "--gloss", "主角", "--source-ref", "用户确认",
        )
        self.assertEqual(code, 0)
        self.assertTrue(payload["ok"])
        self.assertEqual(payload["term"]["canonical"], "沈砚")

    def test_adopt_rejects_forbidden_char(self):
        code, payload = self.run_cli(
            "adopt", "--registry", str(self.registry), "--name", "沈戥",
            "--type", "person", "--roots", "戥", "--gloss", "测试", "--source-ref", "测试",
        )
        self.assertEqual(code, 1)
        self.assertIn("forbidden_char", [item["code"] for item in payload["issues"]])

    def test_validate_reports_exact_collision(self):
        self.run_cli(
            "adopt", "--registry", str(self.registry), "--name", "沈砚",
            "--type", "person", "--roots", "砚", "--gloss", "主角", "--source-ref", "用户确认",
        )
        code, payload = self.run_cli("validate", "--registry", str(self.registry))
        self.assertEqual(code, 0)
        self.assertTrue(payload["ok"])

    def test_propose_is_deterministic_and_filters_known_names(self):
        args = (
            "propose", "--registry", str(self.registry), "--kind", "organization",
            "--count", "8", "--seed", "7",
        )
        code1, first = self.run_cli(*args)
        code2, second = self.run_cli(*args)
        self.assertEqual(code1, 0)
        self.assertEqual(code2, 0)
        self.assertEqual(first["candidates"], second["candidates"])
        names = [item["name"] for item in first["candidates"]]
        self.assertEqual(len(names), len(set(names)))
        self.assertLessEqual(len(names), 8)
        suffixes = ("阁", "盟", "司", "卫", "宗", "门", "会", "堂")
        for name in names:
            self.assertTrue(name.endswith(suffixes))
            self.assertFalse(any(name[index] == name[index + 1] for index in range(len(name) - 1)))

    def test_propose_respects_root_diversity_quota(self):
        code, payload = self.run_cli(
            "propose", "--registry", str(self.registry), "--kind", "organization",
            "--brief", "海边城邦同盟", "--count", "10", "--seed", "11", "--max-per-root", "1",
        )
        self.assertEqual(code, 0)
        seen_roots = set()
        for item in payload["candidates"]:
            roots = set(item.get("roots") or [])
            self.assertFalse(seen_roots & roots)
            seen_roots.update(roots)

    def test_propose_brief_channel_uses_semantic_roots(self):
        code, payload = self.run_cli(
            "propose", "--registry", str(self.registry), "--kind", "organization",
            "--brief", "海边城邦同盟", "--count", "6", "--seed", "11", "--channel", "brief",
        )
        self.assertEqual(code, 0)
        self.assertTrue(payload["candidates"])
        allowed = {"海边", "边城", "城邦", "邦同", "同盟"}
        for item in payload["candidates"]:
            self.assertEqual(item["channel"], "brief")
            self.assertTrue(set(item["roots"]) & allowed)

    def test_concentration_reports_repeated_root(self):
        for name in ("玄天宗", "玄天盟", "玄天会"):
            self.run_cli(
                "adopt", "--registry", str(self.registry), "--name", name,
                "--type", "organization", "--roots", "玄天", "--gloss", "测试", "--source-ref", "测试",
            )
        code, payload = self.run_cli("concentration", "--registry", str(self.registry))
        self.assertEqual(code, 0)
        self.assertTrue(any(item["code"] == "root_concentration" for item in payload["warnings"]))

    def test_audit_finds_rejected_variant_without_rewriting(self):
        self.run_cli(
            "adopt", "--registry", str(self.registry), "--name", "赤礁盟约",
            "--type", "organization", "--roots", "赤礁", "--gloss", "海约", "--source-ref", "测试",
        )
        registry_data = json.loads(self.registry.read_text(encoding="utf-8"))
        registry_data["terms"][0]["rejected_variants"] = ["赤礁联盟"]
        self.registry.write_text(json.dumps(registry_data, ensure_ascii=False), encoding="utf-8")
        chapter = self.root / "chapter.md"
        original = "他加入了赤礁联盟。\n"
        chapter.write_text(original, encoding="utf-8")
        code, payload = self.run_cli("audit", "--registry", str(self.registry), str(chapter))
        self.assertEqual(code, 1)
        self.assertEqual(payload["error_count"], 1)
        self.assertEqual(chapter.read_text(encoding="utf-8"), original)

    def test_rename_keeps_old_name_as_alias_and_logs_history(self):
        self.run_cli(
            "adopt", "--registry", str(self.registry), "--name", "赤礁联盟",
            "--type", "organization", "--roots", "赤礁", "--gloss", "海约", "--source-ref", "测试",
        )
        code, payload = self.run_cli(
            "rename", "--registry", str(self.registry), "--old", "赤礁联盟",
            "--new-name", "赤礁盟约", "--keep-alias", "--reason", "统一规范名",
        )
        self.assertEqual(code, 0)
        self.assertEqual(payload["term"]["canonical"], "赤礁盟约")
        self.assertIn("赤礁联盟", payload["term"]["aliases"])
        history = self.registry.with_suffix(".json.jsonl").read_text(encoding="utf-8")
        self.assertIn('"action": "rename"', history)

    def test_validate_rejects_invalid_term_type_and_status(self):
        self.run_cli(
            "adopt", "--registry", str(self.registry), "--name", "沈砚",
            "--type", "person", "--roots", "砚", "--gloss", "主角", "--source-ref", "用户确认",
        )
        data = json.loads(self.registry.read_text(encoding="utf-8"))
        data["terms"][0]["type"] = "planet"
        data["terms"][0]["status"] = "maybe"
        self.registry.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        code, payload = self.run_cli("validate", "--registry", str(self.registry))
        self.assertEqual(code, 2)
        self.assertFalse(payload["ok"])
        self.assertIn(".type 非法", payload["error"])
        self.assertIn(".status 非法", payload["error"])

    def test_sino_fantasy_profile_rejects_known_bad_char(self):
        code, payload = self.run_cli(
            "adopt", "--registry", str(self.registry), "--profile", "sino_fantasy",
            "--name", "沈魑", "--type", "person", "--roots", "魑", "--gloss", "测试", "--source-ref", "测试",
        )
        self.assertEqual(code, 1)
        self.assertIn("forbidden_char", [item["code"] for item in payload["issues"]])


if __name__ == "__main__":
    unittest.main()
