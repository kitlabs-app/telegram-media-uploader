from __future__ import annotations

import re


DATE_PATTERNS = [
    re.compile(
        r"(?P<Y>20\d{2})-(?P<M>\d{2})-(?P<D>\d{2})[T _-](?P<h>\d{2})[_:-](?P<m>\d{2})[_:-](?P<s>\d{2})"
    ),
    re.compile(r"(?P<Y>20\d{2})-(?P<M>\d{2})-(?P<D>\d{2})"),
]


def extract_prefix_for_tag(filename: str) -> str | None:
    match = DATE_PATTERNS[0].search(filename) or DATE_PATTERNS[1].search(filename)
    if not match:
        return None
    prefix = filename[: match.start()].rstrip("-_ .")
    return prefix or None


def normalize_tags(tags: str) -> tuple[str, ...]:
    if not tags.strip():
        return ()

    normalized: list[str] = []
    seen: set[str] = set()
    for raw_tag in re.split(r"[,\s]+", tags.strip()):
        if not raw_tag:
            continue
        tag = raw_tag if raw_tag.startswith("#") else f"#{raw_tag}"
        if tag in seen:
            continue
        seen.add(tag)
        normalized.append(tag)
    return tuple(normalized)


def dedupe_tags(tags: list[str]) -> tuple[str, ...]:
    unique: list[str] = []
    seen: set[str] = set()
    for tag in tags:
        if tag in seen:
            continue
        seen.add(tag)
        unique.append(tag)
    return tuple(unique)


def build_caption(filename: str, tags: tuple[str, ...], template: str) -> str:
    caption = template.format(filename=filename, tags=" ".join(tags).strip()).strip()
    return caption[:1000] if len(caption) > 1000 else caption
