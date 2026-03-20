from __future__ import annotations

import os
import time
from datetime import datetime
from pathlib import Path
from typing import Callable

from tg_media_uploader.ffmpeg_ops import convert_to_mp4, ensure_ffmpeg, split_mp4
from tg_media_uploader.logging_utils import log
from tg_media_uploader.models import FileCandidate, PreparedUpload, UploadJob, UploaderConfig
from tg_media_uploader.naming import build_caption, dedupe_tags, extract_prefix_for_tag
from tg_media_uploader.scanner import file_date, in_scope, list_video_files
from tg_media_uploader.telegram_api import tg_check, tg_upload_file

SplitFunc = Callable[[str, str, int], list[str]]


def _build_tags(candidate: FileCandidate, config: UploaderConfig) -> tuple[str, ...]:
    tags = list(config.tags)
    if config.auto_tag_from_name:
        prefix = extract_prefix_for_tag(Path(candidate.path).name)
        if prefix:
            tags.append("#" + prefix.replace(" ", "_"))
    return dedupe_tags(tags)


def _resolve_upload_target(
    source_path: str,
    config: UploaderConfig,
    converted_path: str | None,
) -> tuple[str, str, str | None]:
    source_name = Path(source_path).name
    if not config.convert_to_mp4 or source_name.lower().endswith(".mp4"):
        return source_path, source_name, None

    resolved_converted = converted_path or os.path.join(
        config.convert_dir,
        f"{Path(source_name).stem}.mp4",
    )
    if config.upload_converted:
        return resolved_converted, Path(resolved_converted).name, resolved_converted
    return source_path, source_name, resolved_converted


def prepare_upload(
    candidate: FileCandidate,
    config: UploaderConfig,
    *,
    converted_path: str | None = None,
    split_func: Callable[..., list[str]] | None = None,
    size_getter: Callable[[str], int] = os.path.getsize,
) -> PreparedUpload:
    upload_path, upload_name, resolved_converted = _resolve_upload_target(
        candidate.path,
        config,
        converted_path,
    )
    tags = _build_tags(candidate, config)
    caption = build_caption(upload_name, tags, config.caption_template)
    is_mp4 = upload_name.lower().endswith(".mp4")
    jobs = [UploadJob(upload_path, upload_name, is_mp4)]

    if not config.dry_run and is_mp4 and config.split_large_video and os.path.exists(upload_path):
        size_bytes = size_getter(upload_path)
        if size_bytes > config.max_upload_bytes:
            if split_func is None:
                raise ValueError("split_func is required when a file exceeds the upload limit")
            part_dir = os.path.join(os.path.dirname(upload_path), "_parts")
            jobs = [
                UploadJob(file_path=part_path, file_name=Path(part_path).name, is_mp4=True)
                for part_path in split_func(
                    upload_path,
                    part_dir,
                    config.max_upload_bytes,
                    fallback_seconds=config.split_fallback_seconds,
                )
            ]

    return PreparedUpload(
        source_path=candidate.path,
        upload_path=upload_path,
        upload_name=upload_name,
        caption=caption,
        jobs=tuple(jobs),
        converted_path=resolved_converted,
    )


def _apply_timezone(config: UploaderConfig) -> None:
    if config.timezone:
        os.environ["TZ"] = config.timezone
        try:
            time.tzset()
        except AttributeError:
            pass


def _today() -> datetime.date:
    return datetime.now().date()


def collect_candidates(config: UploaderConfig) -> list[FileCandidate]:
    files = list_video_files(config.source_dir, list(config.video_extensions))
    today = _today()
    candidates: list[FileCandidate] = []
    for path in files:
        detected_date, origin = file_date(path, config.date_source)
        if in_scope(detected_date, config.scan_scope, today):
            candidates.append(FileCandidate(path=path, file_date=detected_date, date_source=origin))
    if config.max_files > 0:
        return candidates[: config.max_files]
    return candidates


def perform_check(config: UploaderConfig) -> None:
    _apply_timezone(config)
    if not os.path.isdir(config.source_dir):
        raise RuntimeError(f"source directory does not exist: {config.source_dir}")
    if config.convert_to_mp4 or config.split_large_video:
        ensure_ffmpeg()
    tg_check(config.telegram_api_base, config.telegram_bot_token, config.telegram_chat_id)
    log("check", f"source_dir={config.source_dir}")
    log("check", f"telegram_api_base={config.telegram_api_base}")


def _build_caption_for_job(plan: PreparedUpload, index: int) -> str:
    if len(plan.jobs) <= 1:
        return plan.caption
    return f"{plan.caption}\n(part {index}/{len(plan.jobs)})".strip()


def run_upload_once(config: UploaderConfig) -> int:
    _apply_timezone(config)
    perform_check(config)
    candidates = collect_candidates(config)
    if not candidates:
        log("scan", "no files to upload in scope")
        return 0

    for candidate in candidates:
        converted_path = None
        source_name = Path(candidate.path).name
        if config.convert_to_mp4 and not source_name.lower().endswith(".mp4"):
            log("convert", f"{source_name} -> mp4 (mode={config.convert_mode})")
            if config.dry_run:
                converted_path = os.path.join(config.convert_dir, f"{Path(source_name).stem}.mp4")
            else:
                converted_path = convert_to_mp4(candidate.path, config.convert_dir, mode=config.convert_mode)

        plan = prepare_upload(
            candidate,
            config,
            converted_path=converted_path,
            split_func=split_mp4,
        )

        for index, job in enumerate(plan.jobs, start=1):
            log("upload", f"{job.file_path}")
            if config.dry_run:
                continue
            tg_upload_file(
                tg_base=config.telegram_api_base,
                tg_token=config.telegram_bot_token,
                tg_chat_id=config.telegram_chat_id,
                file_path=job.file_path,
                file_name=job.file_name,
                caption=_build_caption_for_job(plan, index),
                is_mp4=job.is_mp4,
                progress_interval=config.progress_interval,
            )

        if config.dry_run:
            continue

        if config.delete_after_upload:
            for job in plan.jobs:
                if os.path.exists(job.file_path):
                    os.remove(job.file_path)
                    log("delete", f"removed uploaded artifact: {job.file_path}")

        if config.delete_source_after_upload and plan.upload_path != candidate.path and os.path.exists(candidate.path):
            os.remove(candidate.path)
            log("delete", f"removed source file: {candidate.path}")
    return 0
