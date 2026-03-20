from __future__ import annotations


UPLOADER_ENV_ALIASES: dict[str, tuple[str, ...]] = {
    "UPLOADER_TELEGRAM_BOT_TOKEN": ("TG_BOT_TOKEN",),
    "UPLOADER_TELEGRAM_CHAT_ID": ("TG_CHAT_ID",),
    "UPLOADER_TELEGRAM_API_BASE": ("TG_API_BASE",),
    "UPLOADER_SOURCE_DIR": ("VIDEO_DIR",),
    "UPLOADER_TIMEZONE": ("TZ",),
    "UPLOADER_SCAN_SCOPE": ("UPLOAD_SCOPE",),
    "UPLOADER_DATE_SOURCE": ("DATE_SOURCE",),
    "UPLOADER_DELETE_AFTER_UPLOAD": ("DELETE_AFTER_UPLOAD",),
    "UPLOADER_DRY_RUN": ("DRY_RUN",),
    "UPLOADER_MAX_FILES": ("MAX_FILES",),
    "UPLOADER_VIDEO_EXTENSIONS": ("VIDEO_EXTS",),
    "UPLOADER_PROGRESS_INTERVAL": ("PROGRESS_INTERVAL",),
    "UPLOADER_CONVERT_TO_MP4": ("CONVERT_TO_MP4",),
    "UPLOADER_CONVERT_DIR": ("CONVERT_DIR",),
    "UPLOADER_CONVERT_MODE": ("CONVERT_MODE",),
    "UPLOADER_UPLOAD_CONVERTED": ("UPLOAD_CONVERTED",),
    "UPLOADER_DELETE_SOURCE_AFTER_UPLOAD": ("DELETE_SOURCE_AFTER_UPLOAD",),
    "UPLOADER_MAX_UPLOAD_MB": ("TG_MAX_UPLOAD_MB",),
    "UPLOADER_SPLIT_LARGE_VIDEO": ("SPLIT_LARGE_VIDEO",),
    "UPLOADER_SPLIT_FALLBACK_SECONDS": ("SPLIT_FALLBACK_SECONDS",),
    "UPLOADER_TAGS": ("TG_TAGS",),
    "UPLOADER_AUTO_TAG_FROM_NAME": ("AUTO_TAG_FROM_NAME",),
    "UPLOADER_CAPTION_TEMPLATE": ("CAPTION_TEMPLATE",),
}

DAEMON_ENV_ALIASES: dict[str, tuple[str, ...]] = {
    "UPLOADER_LOOP_INTERVAL": ("LOOP_INTERVAL",),
    "UPLOADER_MIN_SLEEP": ("MIN_SLEEP",),
    "UPLOADER_SLEEP_MODE": ("SLEEP_MODE",),
    "UPLOADER_LOCK_FILE": ("LOCK_FILE",),
    "UPLOADER_BACKOFF_MAX": ("BACKOFF_MAX",),
}


def get_first_env(env: dict[str, str], primary: str, aliases: dict[str, tuple[str, ...]]) -> str | None:
    for key in (primary, *aliases.get(primary, ())):
        value = env.get(key)
        if value is None:
            continue
        text = str(value).strip()
        if text:
            return text
    return None
