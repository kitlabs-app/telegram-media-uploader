from __future__ import annotations

from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True)
class FileCandidate:
    path: str
    file_date: date | None
    date_source: str


@dataclass(frozen=True)
class UploadJob:
    file_path: str
    file_name: str
    is_mp4: bool


@dataclass(frozen=True)
class PreparedUpload:
    source_path: str
    upload_path: str
    upload_name: str
    caption: str
    jobs: tuple[UploadJob, ...]
    converted_path: str | None = None


@dataclass(frozen=True)
class UploaderConfig:
    telegram_bot_token: str
    telegram_chat_id: str
    telegram_api_base: str
    source_dir: str
    timezone: str
    scan_scope: str
    date_source: str
    delete_after_upload: bool
    dry_run: bool
    max_files: int
    video_extensions: tuple[str, ...]
    progress_interval: float
    convert_to_mp4: bool
    convert_dir: str
    convert_mode: str
    upload_converted: bool
    delete_source_after_upload: bool
    max_upload_mb: int
    split_large_video: bool
    split_fallback_seconds: int
    tags: tuple[str, ...]
    auto_tag_from_name: bool
    caption_template: str

    @property
    def max_upload_bytes(self) -> int:
        return self.max_upload_mb * 1_000_000


@dataclass(frozen=True)
class DaemonConfig:
    loop_interval: int
    min_sleep: int
    sleep_mode: str
    lock_file: str
    backoff_max: int
