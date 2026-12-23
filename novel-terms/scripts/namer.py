#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Novel term registry, validator, candidate helper and chapter auditor.

Dependency-free MVP for the novel-terms companion module. The script never
rewrites manuscript files; audit and rename commands only report or update the
registry.
"""
import argparse
import json
import random
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

from registry import (
    all_registered_names,
    append_history,
    checksum_for,
    find_terms,
    history_path,
    init_registry,
    load_history,
    load_json,
    load_registry,
    make_term,
    next_id,
    save_json,
    utc_now,
    validate_registry_shape,
)
from similarity import levenshtein, normalize_name, root_counts

MODULE_DIR = Path(__file__).resolve().parent.parent
PROFILE_DIR = MODULE_DIR / "profiles"
TEXT_SUFFIXES = {".txt", ".md", ".markdown", ".rst"}
CJK_RE = re.compile(r"[\u3400-\u9fff]")


def emit(data) -> None:
    print(json.dumps(data, ensure_ascii=False, indent=2))


def fail(message: str, code: int = 1) -> int:
    emit({"ok": False, "error": message})
    return code


def load_profile(value: str) -> Dict:
    path = Path(value)
    if not path.exists():
        path = PROFILE_DIR / (value + ".json")
    if not path.exists():
        raise ValueError("找不到 profile：{}".format(value))
    profile = load_json(path)
    required = [
        "name",
        "description",
        "min_length",
        "max_length",
        "allowed_chars_pattern",
        "forbidden_chars",
        "forbidden_patterns",
        "discouraged_roots",
        "roots",
        "prefixes",
        "suffixes",
        "templates",
        "type_overrides",
    ]
    missing = [key for key in required if key not in profile]
    if missing:
        raise ValueError("profile 缺少字段：" + ", ".join(missing))
    if profile["min_length"] > profile["max_length"]:
        raise ValueError("profile 的 min_length 不能大于 max_length")
    re.compile(profile["allowed_chars_pattern"])
    for pattern in profile["forbidden_patterns"]:
        re.compile(pattern)
    return profile


def type_config(profile: Dict, term_type: Optional[str]) -> Dict:
    config = {
        "min_length": profile["min_length"],
        "max_length": profile["max_length"],
        "allowed_chars_pattern": profile["allowed_chars_pattern"],
        "suffixes": list(profile["suffixes"]),
        "forbidden_patterns": list(profile["forbidden_patterns"]),
    }
    if term_type:
        override = profile.get("type_overrides", {}).get(term_type, {})
        config.update(override)
        config["forbidden_patterns"] = list(profile["forbidden_patterns"]) + list(
            override.get("forbidden_patterns", [])
        )
    return config


def issue(code: str, message: str, severity: str = "error") -> Dict:
    return {"code": code, "severity": severity, "message": message}


def validate_name(
    name: str,
    profile: Dict,
    term_type: Optional[str] = None,
    registry: Optional[Dict] = None,
    required_roots: Optional[Sequence[str]] = None,
    exclude_id: Optional[str] = None,
) -> List[Dict]:
    issues = []
    config = type_config(profile, term_type)
    if not name:
        return [issue("empty_name", "名称不能为空")]
    if len(name) < config["min_length"] or len(name) > config["max_length"]:
        issues.append(
            issue(
                "length",
                "长度必须在 {}–{} 之间".format(config["min_length"], config["max_length"]),
            )
        )
    if not re.fullmatch(config["allowed_chars_pattern"], name):
        issues.append(issue("charset", "名称含有 profile 不允许的字符"))
    for char in profile.get("forbidden_chars", []):
        if char in name:
            issues.append(issue("forbidden_char", "含有禁用字：{}".format(char)))
    for pattern in config["forbidden_patterns"]:
        if re.search(pattern, name):
            issues.append(issue("forbidden_pattern", "命中禁用模式：{}".format(pattern)))
    for root in required_roots or []:
        if root not in name:
            issues.append(issue("missing_root", "缺少指定词根：{}".format(root)))

    for root in profile.get("discouraged_roots", []):
        if root in name:
            issues.append(issue("discouraged_root", "含高频套路词根：{}".format(root), "warning"))

    rare_chars = set(profile.get("rare_chars", []))
    if rare_chars and name:
        rare_count = sum(char in rare_chars for char in name)
        threshold = float(profile.get("rare_char_ratio_warning", 0.34))
        if rare_count / len(name) > threshold:
            issues.append(issue("readability", "生僻字比例偏高", "warning"))

    if registry:
        normalized = normalize_name(name)
        for term in registry.get("terms", []):
            if term.get("id") == exclude_id:
                continue
            existing_names = [term.get("canonical", "")] + list(term.get("aliases", []))
            for existing in existing_names:
                if not existing:
                    continue
                existing_normalized = normalize_name(existing)
                if normalized == existing_normalized:
                    issues.append(issue("exact_collision", "与 {} 完全同名".format(existing)))
                    continue
                if len(normalized) < 2 or len(existing_normalized) < 2:
                    continue
                same_edge = normalized[0] == existing_normalized[0] or normalized[-1] == existing_normalized[-1]
                if same_edge and levenshtein(normalized, existing_normalized, 1) <= 1:
                    issues.append(
                        issue("near_collision", "与 {} 仅一字之差".format(existing), "warning")
                    )
    return issues


def has_errors(issues: Iterable[Dict]) -> bool:
    return any(item.get("severity") == "error" for item in issues)


def validate_registry(registry: Dict, profile: Dict) -> List[Dict]:
    findings = []
    for term in registry.get("terms", []):
        roots = [item.get("form", "") for item in term.get("roots", []) if item.get("form")]
        for name in [term.get("canonical", "")] + list(term.get("aliases", [])):
            for item in validate_name(
                name,
                profile,
                term.get("type"),
                registry,
                required_roots=roots,
                exclude_id=term.get("id"),
            ):
                findings.append(
                    {
                        "id": term.get("id"),
                        "name": name,
                        "code": item["code"],
                        "severity": item["severity"],
                        "message": item["message"],
                    }
                )
    return findings


def command_init(args) -> int:
    output = Path(args.output)
    if output.exists():
        return fail("注册表已存在，拒绝覆盖：{}".format(output), 2)
    profile = load_profile(args.profile)
    registry = init_registry(args.world_id, profile["name"])
    save_json(output, registry)
    append_history(output, {"action": "init", "world_id": args.world_id, "profile": profile["name"]})
    emit({"ok": True, "registry": str(output), "world_id": args.world_id, "profile": profile["name"]})
    return 0


def command_adopt(args) -> int:
    registry_path = Path(args.registry)
    registry = load_registry(registry_path)
    profile = load_profile(args.profile or registry["profile"])
    aliases = list(dict.fromkeys(args.aliases or []))
    roots = list(dict.fromkeys(args.roots or []))
    issues = validate_name(args.name, profile, args.type, registry, required_roots=roots)
    for alias in aliases:
        issues.extend(validate_name(alias, profile, args.type, registry, required_roots=[]))
    if has_errors(issues):
        emit({"ok": False, "name": args.name, "issues": issues})
        return 1
    term = make_term(
        world_id=registry["world_id"],
        term_type=args.type,
        canonical=args.name,
        profile=profile["name"],
        aliases=aliases,
        roots=roots,
        gloss=args.gloss or "",
        first_seen=args.first_seen or "",
        source_ref=args.source_ref,
        status="approved",
    )
    term["id"] = next_id(registry["terms"])
    term["checksum"] = checksum_for(term)
    registry["terms"].append(term)
    registry["updated_at"] = utc_now()
    save_json(registry_path, registry)
    append_history(
        registry_path,
        {
            "action": "adopt",
            "id": term["id"],
            "name": term["canonical"],
            "type": term["type"],
            "roots": roots,
            "source_ref": term["source_ref"],
        },
    )
    emit({"ok": True, "term": term, "warnings": [item for item in issues if item["severity"] == "warning"]})
    return 0


def command_validate(args) -> int:
    registry_path = Path(args.registry)
    registry = load_registry(registry_path)
    profile = load_profile(args.profile or registry["profile"])
    findings = validate_registry(registry, profile)
    shape_errors = validate_registry_shape(registry)
    ok = not shape_errors and not has_errors(findings)
    emit(
        {
            "ok": ok,
            "registry": str(registry_path),
            "profile": profile["name"],
            "term_count": len(registry.get("terms", [])),
            "shape_errors": shape_errors,
            "findings": findings,
        }
    )
    return 0 if ok else 1


def history_root_counts(registry_path: Path) -> Counter:
    counts = Counter()
    for entry in load_history(registry_path):
        roots = entry.get("roots") or []
        if isinstance(roots, str):
            roots = [roots]
        for root in roots:
            if root:
                counts[root] += 1
        if entry.get("root"):
            counts[entry["root"]] += 1
    return counts


def registry_root_counts(registry: Dict) -> Counter:
    counts = Counter()
    for term in registry.get("terms", []):
        for item in term.get("roots", []):
            if item.get("form"):
                counts[item["form"]] += 1
    return counts


def brief_roots_from_text(brief: str, suffixes: Sequence[str] = ()) -> List[str]:
    if not brief:
        return []
    stopwords = {
        "一个", "一些", "这个", "那个", "名字", "名称", "新宗", "宗门", "小城",
        "城市", "人物", "地点", "组织", "功法", "物品", "请", "需要", "生成",
        "关于", "用于", "的", "了", "和", "与", "及", "或", "在", "是", "有", "无",
    }
    chunks = []
    ordered_suffixes = sorted((item for item in suffixes if item), key=len, reverse=True)
    for run in re.findall(r"[\u3400-\u9fff]+", brief):
        if len(run) <= 4:
            chunks.append(run)
        for suffix in ordered_suffixes:
            if len(suffix) >= 2 and run.endswith(suffix):
                chunks.append(suffix)
                run = run[: -len(suffix)]
                break
        for index in range(0, len(run), 2):
            chunks.append(run[index : index + 2])
    return list(dict.fromkeys(item for item in chunks if item not in stopwords))


def generate_candidates(
    profile: Dict,
    kind: str,
    count: int,
    seed: int,
    registry: Dict,
    registry_path: Path,
    brief: str = "",
    max_per_root: int = 3,
    max_per_suffix: int = 4,
    channel: str = "mixed",
) -> List[Dict]:
    rng = random.Random(seed)
    config = type_config(profile, kind)
    base_roots = list(profile.get("type_roots", {}).get(kind, profile.get("roots", [])))
    prefixes = list(profile.get("prefixes", []))
    suffixes = list(config.get("suffixes", []))
    brief_roots = brief_roots_from_text(brief, suffixes)
    roots = list(dict.fromkeys(base_roots + brief_roots))
    templates = list(profile.get("templates", []))
    if not roots or not templates:
        return []

    available_channels = ["template"]
    if len(roots) > 1:
        available_channels.append("compound")
    if brief_roots:
        available_channels.append("brief")
    if channel != "mixed":
        available_channels = [item for item in available_channels if item == channel]
    if not available_channels:
        return []

    used_roots = registry_root_counts(registry) + history_root_counts(registry_path)
    known_names = {normalize_name(name) for name in all_registered_names(registry)}
    seen = set()
    candidates = []
    attempts = max(500, count * 200)
    for _ in range(attempts):
        selected_channel = rng.choice(available_channels)
        prefix = rng.choice(prefixes) if prefixes else ""
        suffix = rng.choice(suffixes) if suffixes else ""
        template = rng.choice(templates)
        required_roots = []
        if selected_channel == "compound":
            root1, root2 = rng.sample(roots, 2)
            if kind == "person":
                name = prefix + root1 + root2
            elif kind in {"title", "other"}:
                name = root1 + suffix + root2
            else:
                name = root1 + root2 + suffix
            required_roots = [root1, root2]
        else:
            root_pool = brief_roots if selected_channel == "brief" and brief_roots else roots
            root = rng.choice(root_pool)
            name = template.format(root=root, prefix=prefix, suffix=suffix)
            required_roots = [root]
        if not name or normalize_name(name) in seen or normalize_name(name) in known_names:
            continue
        if any(name[index] == name[index + 1] for index in range(len(name) - 1)):
            continue
        if any(root and root == suffix for root in required_roots):
            continue
        if kind in {"organization", "place"} and prefix and len(required_roots[0]) > 1 and "{prefix}" in template and selected_channel != "compound":
            continue
        if kind in {"organization", "place", "technique", "item"}:
            if len(name) < 3 or not any(item and name.endswith(item) for item in suffixes):
                continue
        seen.add(normalize_name(name))
        issues = validate_name(name, profile, kind, registry, required_roots=required_roots)
        if has_errors(issues):
            continue
        warning_count = sum(item["severity"] == "warning" for item in issues)
        matched_roots = [item for item in required_roots if item and item in name]
        matched_suffix = next((item for item in suffixes if item and name.endswith(item)), "")
        score = 10.0 - 2.0 * warning_count
        score -= 1.5 * sum(used_roots.get(item, 0) for item in matched_roots)
        score -= 0.5 * sum(1 for term in registry.get("terms", []) if matched_suffix and term.get("canonical", "").endswith(matched_suffix))
        if selected_channel == "brief":
            score += 0.8
        elif selected_channel == "compound":
            score += 0.3
        score += rng.random()
        candidates.append(
            {
                "name": name,
                "kind": kind,
                "score": round(score, 3),
                "root": matched_roots[0] if matched_roots else "",
                "roots": matched_roots,
                "suffix": matched_suffix,
                "channel": selected_channel,
                "issues": issues,
            }
        )
    candidates.sort(key=lambda item: (-item["score"], item["name"]))
    selected = []
    root_usage = Counter()
    suffix_usage = Counter()
    for candidate in candidates:
        candidate_roots = candidate.get("roots") or ([candidate["root"]] if candidate.get("root") else [])
        if max_per_root > 0 and any(root_usage[item] >= max_per_root for item in candidate_roots):
            continue
        suffix = candidate.get("suffix", "")
        if suffix and max_per_suffix > 0 and suffix_usage[suffix] >= max_per_suffix:
            continue
        selected.append(candidate)
        for item in candidate_roots:
            root_usage[item] += 1
        if suffix:
            suffix_usage[suffix] += 1
        if len(selected) >= count:
            break
    return selected


def command_propose(args) -> int:
    registry_path = Path(args.registry)
    registry = load_registry(registry_path)
    profile = load_profile(args.profile or registry["profile"])
    candidates = generate_candidates(
        profile,
        args.kind,
        args.count,
        args.seed,
        registry,
        registry_path,
        brief=args.brief or "",
        max_per_root=args.max_per_root,
        max_per_suffix=args.max_per_suffix,
        channel=args.channel,
    )
    emit(
        {
            "ok": True,
            "registry": str(registry_path),
            "profile": profile["name"],
            "kind": args.kind,
            "brief": args.brief or "",
            "seed": args.seed,
            "channel": args.channel,
            "max_per_root": args.max_per_root,
            "max_per_suffix": args.max_per_suffix,
            "candidates": candidates,
            "note": "脚本只提供确定性候选与校验；候选来自模板、词根组合和 brief 语义，并按词根/后缀配额去重。语义贴合、审美和最终命名仍由作者决定。",
        }
    )
    return 0 if candidates else 1


def command_concentration(args) -> int:
    registry_path = Path(args.registry)
    registry = load_registry(registry_path)
    profile = load_profile(args.profile or registry["profile"])
    roots = registry_root_counts(registry) + history_root_counts(registry_path)
    suffix_counts = Counter()
    for term in registry.get("terms", []):
        canonical = term.get("canonical", "")
        for suffix in profile.get("suffixes", []):
            if suffix and canonical.endswith(suffix):
                suffix_counts[suffix] += 1
    total = sum(roots.values()) or 1
    rows = [
        {"root": root, "count": count, "share": round(count / total, 3)}
        for root, count in roots.most_common()
    ]
    warnings = []
    for row in rows:
        if row["count"] >= 3 or row["share"] >= 0.3:
            warnings.append(
                issue(
                    "root_concentration",
                    "词根 {} 已出现 {} 次（占比 {}）".format(row["root"], row["count"], row["share"]),
                    "warning",
                )
            )
    emit(
        {
            "ok": True,
            "registry": str(registry_path),
            "roots": rows,
            "suffixes": [{"suffix": suffix, "count": count} for suffix, count in suffix_counts.most_common()],
            "warnings": warnings,
        }
    )
    return 0


def line_and_context(text: str, index: int, name: str) -> Dict:
    line = text.count("\n", 0, index) + 1
    start = max(0, index - 28)
    end = min(len(text), index + len(name) + 28)
    context = text[start:end].replace("\n", " ")
    return {"line": line, "context": context}


def collect_files(raw_paths: Sequence[str]) -> List[Path]:
    files = []
    for raw in raw_paths:
        path = Path(raw)
        if path.is_file():
            files.append(path)
        elif path.is_dir():
            files.extend(item for item in path.rglob("*") if item.is_file() and item.suffix.lower() in TEXT_SUFFIXES)
        else:
            raise ValueError("找不到章节路径：{}".format(path))
    return sorted(set(files))


def command_audit(args) -> int:
    registry_path = Path(args.registry)
    registry = load_registry(registry_path)
    files = collect_files(args.chapters)
    findings = []
    known_names = {normalize_name(name) for name in all_registered_names(registry)}
    rejected_names = set()
    for term in registry.get("terms", []):
        rejected_names.update(normalize_name(name) for name in term.get("rejected_variants", []))

    for path in files:
        text = path.read_text(encoding="utf-8")
        for term in registry.get("terms", []):
            groups = [
                ("canonical", [term.get("canonical", "")], "info"),
                ("alias", list(term.get("aliases", [])), "info"),
                ("rejected_variant", list(term.get("rejected_variants", [])), "error"),
            ]
            for group, names, severity in groups:
                for name in names:
                    if not name:
                        continue
                    for match in re.finditer(re.escape(name), text):
                        row = {
                            "file": str(path),
                            "term_id": term.get("id"),
                            "name": name,
                            "kind": group,
                            "severity": severity,
                        }
                        row.update(line_and_context(text, match.start(), name))
                        findings.append(row)

        near = Counter()
        near_contexts = {}
        for term in registry.get("terms", []):
            canonical = term.get("canonical", "")
            if len(canonical) < 2 or len(canonical) > 6 or not CJK_RE.search(canonical):
                continue
            width = len(canonical)
            for index in range(0, max(0, len(text) - width + 1)):
                window = text[index : index + width]
                if not CJK_RE.fullmatch(window):
                    continue
                normalized = normalize_name(window)
                if normalized in known_names or normalized in rejected_names:
                    continue
                if window[0] != canonical[0] and window[-1] != canonical[-1]:
                    continue
                if levenshtein(normalized, normalize_name(canonical), 1) <= 1:
                    near[window] += 1
                    near_contexts.setdefault(window, line_and_context(text, index, window))
        for name, count in near.most_common(50):
            row = {
                "file": str(path),
                "name": name,
                "kind": "near_variant_candidate",
                "severity": "warning",
                "count": count,
            }
            row.update(near_contexts[name])
            findings.append(row)

        if args.detect_latin:
            for match in re.finditer(r"(?<![A-Za-z])[A-Z][A-Za-z0-9-]{1,30}(?![A-Za-z])", text):
                name = match.group(0)
                if normalize_name(name) in known_names:
                    continue
                row = {
                    "file": str(path),
                    "name": name,
                    "kind": "unregistered_latin_candidate",
                    "severity": "warning",
                }
                row.update(line_and_context(text, match.start(), name))
                findings.append(row)

    errors = [item for item in findings if item["severity"] == "error"]
    warnings = [item for item in findings if item["severity"] == "warning"]
    emit(
        {
            "ok": not errors,
            "registry": str(registry_path),
            "file_count": len(files),
            "error_count": len(errors),
            "warning_count": len(warnings),
            "findings": findings,
            "note": "审计只报告，不修改正文；近似变体是候选，需人工确认。",
        }
    )
    return 1 if errors else 0


def command_rename(args) -> int:
    registry_path = Path(args.registry)
    registry = load_registry(registry_path)
    profile = load_profile(args.profile or registry["profile"])
    matches = find_terms(registry, args.old)
    canonical_matches = [term for term in matches if term.get("canonical") == args.old]
    if len(canonical_matches) != 1:
        return fail("旧规范名必须唯一对应一个术语", 2)
    term = canonical_matches[0]
    roots = [item.get("form", "") for item in term.get("roots", []) if item.get("form")]
    issues = validate_name(
        args.new_name,
        profile,
        term.get("type"),
        registry,
        required_roots=roots,
        exclude_id=term.get("id"),
    )
    if has_errors(issues):
        emit({"ok": False, "name": args.new_name, "issues": issues})
        return 1
    old_name = term["canonical"]
    if args.keep_alias:
        if old_name not in term["aliases"]:
            term["aliases"].append(old_name)
    elif old_name not in term["rejected_variants"]:
        term["rejected_variants"].append(old_name)
    term["canonical"] = args.new_name
    term["checksum"] = checksum_for(term)
    registry["updated_at"] = utc_now()
    save_json(registry_path, registry)
    append_history(
        registry_path,
        {
            "action": "rename",
            "id": term["id"],
            "old": old_name,
            "new": args.new_name,
            "keep_alias": bool(args.keep_alias),
            "reason": args.reason or "",
        },
    )
    emit({"ok": True, "term": term, "warnings": [item for item in issues if item["severity"] == "warning"]})
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="小说术语注册、校验、候选生成与跨章审计")
    subparsers = parser.add_subparsers(dest="command", required=True)

    init_parser = subparsers.add_parser("init", help="创建术语注册表")
    init_parser.add_argument("--world-id", required=True)
    init_parser.add_argument("--profile", default="sino_fantasy")
    init_parser.add_argument("--output", required=True)
    init_parser.set_defaults(func=command_init)

    adopt_parser = subparsers.add_parser("adopt", help="采用并登记一个已确认术语")
    adopt_parser.add_argument("--registry", required=True)
    adopt_parser.add_argument("--profile")
    adopt_parser.add_argument("--name", required=True)
    adopt_parser.add_argument("--type", required=True, choices=["person", "place", "organization", "technique", "item", "title", "other"])
    adopt_parser.add_argument("--aliases", nargs="*", default=[])
    adopt_parser.add_argument("--roots", nargs="*", default=[])
    adopt_parser.add_argument("--gloss", default="")
    adopt_parser.add_argument("--first-seen", default="")
    adopt_parser.add_argument("--source-ref", required=True)
    adopt_parser.set_defaults(func=command_adopt)

    validate_parser = subparsers.add_parser("validate", help="校验注册表")
    validate_parser.add_argument("--registry", required=True)
    validate_parser.add_argument("--profile")
    validate_parser.set_defaults(func=command_validate)

    propose_parser = subparsers.add_parser("propose", help="生成本地确定性候选")
    propose_parser.add_argument("--registry", required=True)
    propose_parser.add_argument("--profile")
    propose_parser.add_argument("--kind", required=True, choices=["person", "place", "organization", "technique", "item", "title", "other"])
    propose_parser.add_argument("--brief", default="")
    propose_parser.add_argument("--count", type=int, default=10)
    propose_parser.add_argument("--seed", type=int, default=0)
    propose_parser.add_argument("--channel", choices=["mixed", "template", "compound", "brief"], default="mixed")
    propose_parser.add_argument("--max-per-root", type=int, default=3)
    propose_parser.add_argument("--max-per-suffix", type=int, default=4)
    propose_parser.set_defaults(func=command_propose)

    concentration_parser = subparsers.add_parser("concentration", help="检查词根与后缀集中度")
    concentration_parser.add_argument("--registry", required=True)
    concentration_parser.add_argument("--profile")
    concentration_parser.set_defaults(func=command_concentration)

    audit_parser = subparsers.add_parser("audit", help="审计章节中的术语变体")
    audit_parser.add_argument("--registry", required=True)
    audit_parser.add_argument("--detect-latin", action="store_true")
    audit_parser.add_argument("chapters", nargs="+")
    audit_parser.set_defaults(func=command_audit)

    rename_parser = subparsers.add_parser("rename", help="重命名术语并保留历史")
    rename_parser.add_argument("--registry", required=True)
    rename_parser.add_argument("--profile")
    rename_parser.add_argument("--old", required=True)
    rename_parser.add_argument("--new-name", required=True)
    rename_parser.add_argument("--keep-alias", action="store_true")
    rename_parser.add_argument("--reason", default="")
    rename_parser.set_defaults(func=command_rename)
    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except (OSError, UnicodeError, json.JSONDecodeError, ValueError, re.error) as exc:
        return fail(str(exc), 2)


if __name__ == "__main__":
    sys.exit(main())
