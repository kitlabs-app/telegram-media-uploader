from __future__ import annotations

import json
import os
import shutil
import subprocess

from tg_media_uploader.logging_utils import human_bytes


def ensure_binary(binary: str) -> None:
    if not shutil.which(binary):
        raise RuntimeError(f"{binary} not found in PATH")


def ensure_ffmpeg() -> None:
    ensure_binary("ffmpeg")
    ensure_binary("ffprobe")


def ffprobe_format_name(path: str) -> str:
    command = [
        "ffprobe",
        "-v",
        "error",
        "-show_entries",
        "format=format_name",
        "-of",
        "default=noprint_wrappers=1:nokey=1",
        path,
    ]
    result = subprocess.run(command, capture_output=True, text=True, check=False)
    if result.returncode != 0:
        return ""
    return (result.stdout or "").strip().lower()


def ffprobe_json(path: str, query: str) -> dict:
    command = ["ffprobe", "-v", "error", *query.split(), "-of", "json", path]
    result = subprocess.run(command, capture_output=True, check=False)
    if result.returncode != 0:
        return {}
    try:
        return json.loads(result.stdout.decode("utf-8", errors="ignore"))
    except json.JSONDecodeError:
        return {}


def ffprobe_format_json(path: str) -> dict:
    return ffprobe_json(path, "-show_format")


def ffprobe_streams_json(path: str) -> dict:
    return ffprobe_json(path, "-show_streams")


def is_telegram_friendly_mp4(path: str) -> tuple[bool, str]:
    streams = (ffprobe_streams_json(path).get("streams") or [])
    video_codec = ""
    audio_codec = ""
    pixel_format = ""
    for stream in streams:
        if stream.get("codec_type") == "video" and not video_codec:
            video_codec = (stream.get("codec_name") or "").lower()
            pixel_format = (stream.get("pix_fmt") or "").lower()
        if stream.get("codec_type") == "audio" and not audio_codec:
            audio_codec = (stream.get("codec_name") or "").lower()

    if not video_codec:
        return False, "no video stream"
    if video_codec != "h264":
        return False, f"video codec is {video_codec}, want h264"
    if audio_codec and audio_codec != "aac":
        return False, f"audio codec is {audio_codec}, want aac"
    if pixel_format and pixel_format != "yuv420p":
        return False, f"pix_fmt is {pixel_format}, want yuv420p"
    return True, "ok"


def convert_to_mp4(src: str, out_dir: str, mode: str = "auto") -> str:
    ensure_ffmpeg()
    os.makedirs(out_dir, exist_ok=True)

    stem = os.path.splitext(os.path.basename(src))[0]
    dst = os.path.join(out_dir, f"{stem}.mp4")
    tmp_dst = dst + ".tmp"
    if os.path.exists(dst) and os.path.getsize(dst) > 0:
        return dst
    if os.path.exists(tmp_dst):
        os.remove(tmp_dst)

    ext = os.path.splitext(src)[1].lower()
    copy_command = [
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-nostdin",
        "-i", src,
        "-map", "0:v:0", "-map", "0:a?",
        "-c", "copy",
        "-sn", "-dn",
        "-f", "mp4",
        "-movflags", "+faststart",
    ]
    if ext == ".ts":
        copy_command += ["-bsf:a", "aac_adtstoasc"]
    copy_command += [tmp_dst]

    reencode_command = [
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-nostdin",
        "-i", src,
        "-map", "0:v:0", "-map", "0:a?",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "23",
        "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "128k",
        "-sn", "-dn",
        "-f", "mp4",
        "-movflags", "+faststart",
        tmp_dst,
    ]

    def run(command: list[str]) -> tuple[bool, str]:
        result = subprocess.run(command, capture_output=True, check=False)
        ok = result.returncode == 0 and os.path.exists(tmp_dst) and os.path.getsize(tmp_dst) > 0
        stderr = result.stderr.decode("utf-8", errors="ignore").strip()
        return ok, stderr

    if mode in {"copy", "auto"}:
        ok, stderr = run(copy_command)
        if ok:
            if mode == "copy":
                os.replace(tmp_dst, dst)
                return dst
            friendly, _ = is_telegram_friendly_mp4(tmp_dst)
            if friendly:
                os.replace(tmp_dst, dst)
                return dst
        if os.path.exists(tmp_dst):
            os.remove(tmp_dst)
        if mode == "copy":
            raise RuntimeError(stderr or "ffmpeg remux failed")

    ok, stderr = run(reencode_command)
    if not ok:
        raise RuntimeError(stderr or "ffmpeg reencode failed")
    os.replace(tmp_dst, dst)
    return dst


def mb_to_bytes(mb: int) -> int:
    return int(mb) * 1_000_000


def estimate_segment_seconds(bit_rate: int | None, max_bytes: int, fallback_seconds: int) -> int:
    if bit_rate and bit_rate > 0:
        estimated = int(max_bytes * 8 / bit_rate * 0.97)
        return max(60, min(estimated, 6 * 3600))
    return max(60, int(fallback_seconds))


def calc_segment_time_seconds(mp4_path: str, max_bytes: int, fallback_seconds: int = 1800) -> int:
    try:
        info = ffprobe_format_json(mp4_path)
        bit_rate = int(float((info.get("format") or {}).get("bit_rate") or 0))
    except (TypeError, ValueError):
        bit_rate = 0
    return estimate_segment_seconds(bit_rate, max_bytes, fallback_seconds)


def split_mp4(mp4_path: str, out_dir: str, max_bytes: int, fallback_seconds: int = 1800) -> list[str]:
    ensure_ffmpeg()
    os.makedirs(out_dir, exist_ok=True)

    segment_time = calc_segment_time_seconds(mp4_path, max_bytes, fallback_seconds)
    stem = os.path.splitext(os.path.basename(mp4_path))[0]
    pattern = os.path.join(out_dir, f"{stem}.part%03d.mp4")
    for name in os.listdir(out_dir):
        if name.startswith(stem + ".part") and name.endswith(".mp4"):
            os.remove(os.path.join(out_dir, name))

    command = [
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-nostdin",
        "-i", mp4_path,
        "-map", "0:v:0", "-map", "0:a?",
        "-c", "copy",
        "-sn", "-dn",
        "-f", "segment",
        "-segment_time", str(segment_time),
        "-reset_timestamps", "1",
        "-movflags", "+faststart",
        pattern,
    ]
    result = subprocess.run(command, capture_output=True, check=False)
    if result.returncode != 0:
        raise RuntimeError(result.stderr.decode("utf-8", errors="ignore").strip() or "split failed")

    parts = [
        os.path.join(out_dir, name)
        for name in sorted(os.listdir(out_dir))
        if name.startswith(stem + ".part") and name.endswith(".mp4")
    ]
    too_large = [path for path in parts if os.path.getsize(path) > max_bytes]
    if too_large:
        sizes = ", ".join(f"{os.path.basename(path)}={human_bytes(os.path.getsize(path))}" for path in too_large)
        raise RuntimeError(f"split produced oversized parts: {sizes}")
    if not parts:
        raise RuntimeError("split produced no parts")
    return parts
