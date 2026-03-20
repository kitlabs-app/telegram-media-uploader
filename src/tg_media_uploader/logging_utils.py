from __future__ import annotations


def log(section: str, message: str) -> None:
    print(f"[{section}] {message}", flush=True)


def human_bytes(num_bytes: int) -> str:
    units = ["B", "KB", "MB", "GB", "TB"]
    value = float(num_bytes)
    index = 0
    while value >= 1024 and index < len(units) - 1:
        value /= 1024.0
        index += 1
    if index == 0:
        return f"{int(value)}{units[index]}"
    return f"{value:.2f}{units[index]}"
