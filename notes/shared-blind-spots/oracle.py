"""The facts behind seats.spock, established without the classifier under test.

Two changes truly conflict when the order they land in matters: compose them both ways,
rebuild the generated index after each, and compare. Changes that edit different entries of
the same generated file don't conflict, though they touch one file.
"""

from __future__ import annotations

import json
from itertools import combinations

# A change writes entries of source files: {file: {entry: value}}.
Change = dict[str, dict[str, int]]
Sources = dict[tuple[str, str], int]


def land(sources: Sources, change: Change) -> Sources:
    """The sources after a change lands."""
    out = dict(sources)
    for file, entries in change.items():
        for entry, value in entries.items():
            out[(file, entry)] = value
    return out


def build_index(sources: Sources) -> str:
    """The generated index, as the build writes it."""
    files: dict[str, dict[str, int]] = {}
    for (file, entry), value in sorted(sources.items()):
        files.setdefault(file, {})[entry] = value
    return json.dumps(files, sort_keys=True)


def clash(base: Sources, a: Change, b: Change) -> bool:
    """Whether the two orders of `a` and `b` build different indexes."""
    return build_index(land(land(base, a), b)) != build_index(land(land(base, b), a))


def same_file(a: Change, b: Change) -> bool:
    return bool(set(a) & set(b))


def facts(base: Sources, changes: dict[int, Change]) -> dict[str, list[list[int]]]:
    """The `clash` and `same_file` pairs of seats.spock, for every pair of requests."""
    pairs = list(combinations(sorted(changes), 2))
    return {
        "clash": [[a, b] for a, b in pairs if clash(base, changes[a], changes[b])],
        "same_file": [[a, b] for a, b in pairs if same_file(changes[a], changes[b])],
    }
