from __future__ import annotations

import os
from pathlib import Path
from typing import Mapping

from tg_media_uploader.compat import DAEMON_ENV_ALIASES, UPLOADER_ENV_ALIASES, get_first_env
from tg_media_uploader.models import DaemonConfig, UploaderConfig
from tg_media_uploader.naming import dedupe_tags, normalize_tags


def load_env_file(path: str | Path) -> dict[str, str]:
    env: dict[str, str] = {}
    env_path = Path(path)
    if not env_path.exists():
        return env
    with env_path.open("r", encoding="utf-8") as handle:
        for line in handle:
            text = line.strip()
            if not text or text.startswith("#") or "=" not in text:
                continue
            key, value = text.split("=", 1)
            env[key.strip()] = value.strip().strip('"').strip("'")
    return env


def parse_bool(value: str | None, default: bool = False) -> bool:
    if value is None:
        return default
    return str(value).strip().lower() in {"1", "true", "yes", "y", "on"}


def parse_int(value: str | None, default: int) -> int:
    try:
        return int(str(value).strip())
    except (AttributeError, TypeError, ValueError):
        return default


def parse_float(value: str | None, default: float) -> float:
    try:
        return float(str(value).strip())
    except (AttributeError, TypeError, ValueError):
        return default


def parse_extensions(value: str | None) -> tuple[str, ...]:
    if not value:
        return ()
    extensions: list[str] = []
    for item in value.split(","):
        text = item.strip().lower()
        if not text:
            continue
        if not text.startswith("."):
            text = "." + text
        extensions.append(text)
    return tuple(extensions)


def normalize_tg_base(value: str | None) -> str:
    text = (value or "").strip()
    if not text:
        return "https://api.telegram.org"
    if "://" not in text:
        text = f"http://{text}"
    return text.rstrip("/")


def _merged_env(env: Mapping[str, str] | None = None, env_file: str | Path | None = None) -> dict[str, str]:
    merged = dict(load_env_file(env_file)) if env_file else {}
    if env:
        for key, value in env.items():
            merged[key] = value
    return merged


def _required(env: dict[str, str], key: str, aliases: dict[str, tuple[str, ...]]) -> str:
    value = get_first_env(env, key, aliases)
    if value is None:
        raise ValueError(f"missing required setting: {key}")
    return value


def load_uploader_config(
    env: Mapping[str, str] | None = None,
    env_file: str | Path | None = None,
) -> UploaderConfig:
    merged = _merged_env(env, env_file)

    telegram_bot_token = _required(merged, "UPLOADER_TELEGRAM_BOT_TOKEN", UPLOADER_ENV_ALIASES)
    telegram_chat_id = _required(merged, "UPLOADER_TELEGRAM_CHAT_ID", UPLOADER_ENV_ALIASES)
    source_dir = _required(merged, "UPLOADER_SOURCE_DIR", UPLOADER_ENV_ALIASES)
    telegram_api_base = normalize_tg_base(
        get_first_env(merged, "UPLOADER_TELEGRAM_API_BASE", UPLOADER_ENV_ALIASES)
    )

    only_today = parse_bool(merged.get("ONLY_TODAY"), default=False)
    scan_scope = get_first_env(merged, "UPLOADER_SCAN_SCOPE", UPLOADER_ENV_ALIASES)
    if scan_scope is None:
        scan_scope = "today" if only_today else "all"

    tags = list(
        normalize_tags(
            get_first_env(merged, "UPLOADER_TAGS", UPLOADER_ENV_ALIASES) or ""
        )
    )
    if "#bilibili" not in tags:
        tags.insert(0, "#bilibili")

    convert_dir = (
        get_first_env(merged, "UPLOADER_CONVERT_DIR", UPLOADER_ENV_ALIASES)
        or os.path.join(source_dir, "_converted")
    )

    return UploaderConfig(
        telegram_bot_token=telegram_bot_token,
        telegram_chat_id=telegram_chat_id,
        telegram_api_base=telegram_api_base,
        source_dir=source_dir,
        timezone=get_first_env(merged, "UPLOADER_TIMEZONE", UPLOADER_ENV_ALIASES) or "",
        scan_scope=scan_scope,
        date_source=get_first_env(merged, "UPLOADER_DATE_SOURCE", UPLOADER_ENV_ALIASES) or "name_first",
        delete_after_upload=parse_bool(
            get_first_env(merged, "UPLOADER_DELETE_AFTER_UPLOAD", UPLOADER_ENV_ALIASES),
            default=False,
        ),
        dry_run=parse_bool(
            get_first_env(merged, "UPLOADER_DRY_RUN", UPLOADER_ENV_ALIASES),
            default=False,
        ),
        max_files=parse_int(
            get_first_env(merged, "UPLOADER_MAX_FILES", UPLOADER_ENV_ALIASES),
            default=0,
        ),
        video_extensions=parse_extensions(
            get_first_env(merged, "UPLOADER_VIDEO_EXTENSIONS", UPLOADER_ENV_ALIASES)
        ),
        progress_interval=parse_float(
            get_first_env(merged, "UPLOADER_PROGRESS_INTERVAL", UPLOADER_ENV_ALIASES),
            default=0.5,
        ),
        convert_to_mp4=parse_bool(
            get_first_env(merged, "UPLOADER_CONVERT_TO_MP4", UPLOADER_ENV_ALIASES),
            default=False,
        ),
        convert_dir=convert_dir,
        convert_mode=get_first_env(merged, "UPLOADER_CONVERT_MODE", UPLOADER_ENV_ALIASES) or "auto",
        upload_converted=parse_bool(
            get_first_env(merged, "UPLOADER_UPLOAD_CONVERTED", UPLOADER_ENV_ALIASES),
            default=True,
        ),
        delete_source_after_upload=parse_bool(
            get_first_env(merged, "UPLOADER_DELETE_SOURCE_AFTER_UPLOAD", UPLOADER_ENV_ALIASES),
            default=False,
        ),
        max_upload_mb=parse_int(
            get_first_env(merged, "UPLOADER_MAX_UPLOAD_MB", UPLOADER_ENV_ALIASES),
            default=1950,
        ),
        split_large_video=parse_bool(
            get_first_env(merged, "UPLOADER_SPLIT_LARGE_VIDEO", UPLOADER_ENV_ALIASES),
            default=True,
        ),
        split_fallback_seconds=parse_int(
            get_first_env(merged, "UPLOADER_SPLIT_FALLBACK_SECONDS", UPLOADER_ENV_ALIASES),
            default=1800,
        ),
        tags=dedupe_tags(tags),
        auto_tag_from_name=parse_bool(
            get_first_env(merged, "UPLOADER_AUTO_TAG_FROM_NAME", UPLOADER_ENV_ALIASES),
            default=False,
        ),
        caption_template=get_first_env(merged, "UPLOADER_CAPTION_TEMPLATE", UPLOADER_ENV_ALIASES)
        or "{filename}\n{tags}",
    )


def load_daemon_config(
    env: Mapping[str, str] | None = None,
    env_file: str | Path | None = None,
) -> DaemonConfig:
    merged = _merged_env(env, env_file)
    return DaemonConfig(
        loop_interval=parse_int(
            get_first_env(merged, "UPLOADER_LOOP_INTERVAL", DAEMON_ENV_ALIASES),
            default=600,
        ),
        min_sleep=parse_int(
            get_first_env(merged, "UPLOADER_MIN_SLEEP", DAEMON_ENV_ALIASES),
            default=10,
        ),
        sleep_mode=get_first_env(merged, "UPLOADER_SLEEP_MODE", DAEMON_ENV_ALIASES) or "after_finish",
        lock_file=get_first_env(merged, "UPLOADER_LOCK_FILE", DAEMON_ENV_ALIASES)
        or "/run/tg-media-uploader/uploader.lock",
        backoff_max=parse_int(
            get_first_env(merged, "UPLOADER_BACKOFF_MAX", DAEMON_ENV_ALIASES),
            default=300,
        ),
    )
