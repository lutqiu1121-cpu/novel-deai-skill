#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Small dependency-free similarity helpers for novel term checks."""
from typing import Dict, Iterable, List, Optional, Sequence, Tuple


def normalize_name(value: str) -> str:
    return "".join(value.split()).casefold()


def levenshtein(left: str, right: str, max_distance: Optional[int] = None) -> int:
    """Return edit distance, optionally stopping once max_distance is exceeded."""
    if left == right:
        return 0
    if not left:
        return len(right)
    if not right:
        return len(left)
    if max_distance is not None and abs(len(left) - len(right)) > max_distance:
        return max_distance + 1

    previous = list(range(len(right) + 1))
    for i, char_left in enumerate(left, 1):
        current = [i]
        row_min = i
        for j, char_right in enumerate(right, 1):
            value = min(
                current[-1] + 1,
                previous[j] + 1,
                previous[j - 1] + (char_left != char_right),
            )
            current.append(value)
            row_min = min(row_min, value)
        if max_distance is not None and row_min > max_distance:
            return max_distance + 1
        previous = current
    return previous[-1]


def near_matches(name: str, candidates: Iterable[str], max_distance: int = 1) -> List[Tuple[str, int]]:
    target = normalize_name(name)
    matches = []
    for candidate in candidates:
        normalized = normalize_name(candidate)
        if not normalized or normalized == target:
            continue
        if abs(len(normalized) - len(target)) > max_distance:
            continue
        distance = levenshtein(normalized, target, max_distance)
        if distance <= max_distance:
            matches.append((candidate, distance))
    return sorted(matches, key=lambda item: (item[1], item[0]))


def root_counts(values: Iterable[str], roots: Sequence[str]) -> Dict[str, int]:
    counts = {root: 0 for root in roots}
    for value in values:
        for root in roots:
            if root and root in value:
                counts[root] += 1
    return counts
