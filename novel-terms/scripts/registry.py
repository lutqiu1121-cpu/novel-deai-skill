#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Registry persistence helpers for the novel-terms companion module."""
import hashlib
import json
import os
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def load_json(path: Path) -> Dict:
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def save_json(path: Path, data: Dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix=path.name + ".", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(data, handle, ensure_ascii=False, indent=2)
            handle.write("\n")
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def checksum_for(data: Dict) -> str:
    payload = json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return "sha256:" + hashlib.sha256(payload.encode("utf-8")).hexdigest()


def init_registry(world_id: str, profile: str) -> Dict:
    now = utc_now()
    return {
        "schema_version": "1.0",
        "world_id": world_id,
        "profile": profile,
        "created_at": now,
        "updated_at": now,
        "terms": [],
    }


def validate_registry_shape(registry: Dict) -> List[str]:
    errors = []
    if registry.get("schema_version") != "1.0":
        errors.append("schema_version 必须为 1.0")
    if not isinstance(registry.get("world_id"), str) or not registry.get("world_id"):
        errors.append("world_id 不能为空")
    if not isinstance(registry.get("profile"), str) or not registry.get("profile"):
        errors.append("profile 不能为空")
    if not isinstance(registry.get("terms"), list):
        errors.append("terms 必须是数组")
        return errors
    ids = set()
    names = set()
    allowed_types = {"person", "place", "organization", "technique", "item", "title", "other"}
    allowed_statuses = {"candidate", "approved", "deprecated"}
    for index, term in enumerate(registry["terms"]):
        label = "terms[{}]".format(index)
        if not isinstance(term, dict):
            errors.append(label + " 必须是对象")
            continue
        if term.get("type") not in allowed_types:
            errors.append(label + ".type 非法")
        if term.get("status") not in allowed_statuses:
            errors.append(label + ".status 非法")
        if not isinstance(term.get("gloss"), str):
            errors.append(label + ".gloss 必须是字符串")
        if not isinstance(term.get("aliases"), list) or not all(isinstance(item, str) for item in term.get("aliases", [])):
            errors.append(label + ".aliases 必须是字符串数组")
        if not isinstance(term.get("rejected_variants"), list) or not all(isinstance(item, str) for item in term.get("rejected_variants", [])):
            errors.append(label + ".rejected_variants 必须是字符串数组")
        roots = term.get("roots")
        if not isinstance(roots, list) or not all(isinstance(item, dict) and isinstance(item.get("form"), str) for item in roots):
            errors.append(label + ".roots 必须是含 form 的对象数组")
        term_id = term.get("id")
        if not isinstance(term_id, str) or not term_id:
            errors.append(label + ".id 不能为空")
        elif term_id in ids:
            errors.append(label + ".id 重复：" + term_id)
        else:
            ids.add(term_id)
        canonical = term.get("canonical")
        if not isinstance(canonical, str) or not canonical:
            errors.append(label + ".canonical 不能为空")
        else:
            for name in [canonical] + list(term.get("aliases", [])) + list(term.get("rejected_variants", [])):
                key = "".join(name.split()).casefold()
                if key in names:
                    errors.append(label + " 名称与其他术语冲突：" + name)
                names.add(key)
    return errors


def load_registry(path: Path) -> Dict:
    registry = load_json(path)
    errors = validate_registry_shape(registry)
    if errors:
        raise ValueError("; ".join(errors))
    return registry


def next_id(terms: List[Dict]) -> str:
    used = {term.get("id", "") for term in terms}
    number = 1
    while "TERM-{:04d}".format(number) in used:
        number += 1
    return "TERM-{:04d}".format(number)


def make_term(
    world_id: str,
    term_type: str,
    canonical: str,
    profile: str,
    aliases: Optional[List[str]] = None,
    rejected_variants: Optional[List[str]] = None,
    roots: Optional[List[str]] = None,
    gloss: str = "",
    first_seen: str = "",
    source_ref: str = "",
    status: str = "approved",
) -> Dict:
    term = {
        "id": "",
        "world_id": world_id,
        "type": term_type,
        "canonical": canonical,
        "aliases": aliases or [],
        "rejected_variants": rejected_variants or [],
        "status": status,
        "culture_profile": profile,
        "roots": [{"form": root, "sense": ""} for root in (roots or [])],
        "gloss": gloss,
        "first_seen": first_seen,
        "source_ref": source_ref,
    }
    term["checksum"] = checksum_for(term)
    return term


def find_terms(registry: Dict, name: str) -> List[Dict]:
    key = "".join(name.split()).casefold()
    found = []
    for term in registry.get("terms", []):
        names = [term.get("canonical", "")] + term.get("aliases", []) + term.get("rejected_variants", [])
        if any("".join(value.split()).casefold() == key for value in names):
            found.append(term)
    return found


def all_registered_names(registry: Dict) -> List[str]:
    names = []
    for term in registry.get("terms", []):
        names.append(term.get("canonical", ""))
        names.extend(term.get("aliases", []))
    return [name for name in names if name]


def history_path(registry_path: Path) -> Path:
    return registry_path.with_suffix(registry_path.suffix + ".jsonl")


def load_history(registry_path: Path) -> List[Dict]:
    path = history_path(registry_path)
    if not path.exists():
        return []
    rows = []
    with path.open("r", encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if not line:
                continue
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError:
                continue
    return rows


def append_history(registry_path: Path, entry: Dict) -> None:
    path = history_path(registry_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    entry = dict(entry)
    entry.setdefault("timestamp", utc_now())
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(entry, ensure_ascii=False, sort_keys=True) + "\n")
