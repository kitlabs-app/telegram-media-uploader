from __future__ import annotations

import os
from datetime import date, datetime
from pathlib import Path

from tg_media_uploader.naming import DATE_PATTERNS


def date_from_name(filename: str) -> date | None:
    for pattern in DATE_PATTERNS:
        match = pattern.search(filename)
        if not match:
            continue
        try:
            return date(
                int(match.group("Y")),
                int(match.group("M")),
                int(match.group("D")),
            )
        except ValueError:
            continue
    return None


def file_date(path: str | Path, source: str) -> tuple[date | None, str]:
    path = str(path)
    if source == "mtime":
        timestamp = os.path.getmtime(path)
        return datetime.fromtimestamp(timestamp).date(), "mtime"

    name_date = date_from_name(os.path.basename(path))
    if source == "name_only":
        return name_date, "name" if name_date else "none"
    if name_date:
        return name_date, "name"
    timestamp = os.path.getmtime(path)
    return datetime.fromtimestamp(timestamp).date(), "mtime"


def in_scope(file_dt: date | None, scope: str, today: date) -> bool:
    if scope == "all":
        return True
    if file_dt is None:
        return False
    if scope == "today":
        return file_dt == today
    if scope == "before_today":
        return file_dt < today
    if scope == "on_or_before_today":
        return file_dt <= today
    return False


def list_video_files(video_dir: str | Path, extensions: list[str] | tuple[str, ...]) -> list[str]:
    files: list[str] = []
    for name in os.listdir(video_dir):
        path = os.path.join(video_dir, name)
        if not os.path.isfile(path):
            continue
        if extensions:
            if os.path.splitext(name)[1].lower() not in {ext.lower() for ext in extensions}:
                continue
        files.append(path)
    files.sort()
    return files
