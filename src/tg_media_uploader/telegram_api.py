from __future__ import annotations

import json
import os
import re
import sys
import time
from urllib.parse import quote_from_bytes

import requests


def tg_request(base: str, token: str, method: str, **kwargs):
    return requests.post(f"{base.rstrip('/')}/bot{token}/{method}", **kwargs)


def tg_check(base: str, token: str, chat_id: str) -> None:
    response = tg_request(base, token, "getMe", timeout=30)
    if response.status_code != 200:
        raise RuntimeError(f"getMe failed: {response.status_code} {response.text}")
    payload = response.json()
    if not payload.get("ok"):
        raise RuntimeError(json.dumps(payload, ensure_ascii=False))

    response = tg_request(base, token, "getChat", data={"chat_id": chat_id}, timeout=30)
    if response.status_code != 200:
        raise RuntimeError(f"getChat failed: {response.status_code} {response.text}")
    payload = response.json()
    if not payload.get("ok"):
        raise RuntimeError(json.dumps(payload, ensure_ascii=False))


def rfc5987_filename_star(filename: str) -> str:
    return "UTF-8''" + quote_from_bytes(filename.encode("utf-8"), safe=b"")


def ascii_fallback(filename: str) -> str:
    return re.sub(r"[^\x20-\x7E]", "_", filename)


class MultipartBody:
    def __init__(
        self,
        boundary: str,
        fields: list[tuple[str, str]],
        file_field: str,
        file_path: str,
        file_name: str,
        mime: str,
    ) -> None:
        self.boundary = boundary
        self.file_path = file_path
        self.file_size = os.path.getsize(file_path)
        self.file_pointer = open(file_path, "rb")

        prefix = bytearray()
        for key, value in fields:
            prefix += f"--{boundary}\r\n".encode()
            prefix += f'Content-Disposition: form-data; name="{key}"\r\n\r\n'.encode()
            prefix += value.encode("utf-8")
            prefix += b"\r\n"

        prefix += f"--{boundary}\r\n".encode()
        prefix += (
            f'Content-Disposition: form-data; name="{file_field}"; '
            f'filename="{ascii_fallback(file_name)}"; '
            f"filename*={rfc5987_filename_star(file_name)}\r\n"
        ).encode("utf-8")
        prefix += f"Content-Type: {mime}\r\n\r\n".encode("utf-8")

        self.prefix = bytes(prefix)
        self.suffix = b"\r\n" + f"--{boundary}--\r\n".encode()
        self.stage = 0
        self.offset = 0
        self.total_length = len(self.prefix) + self.file_size + len(self.suffix)

    def __len__(self) -> int:
        return self.total_length

    def read(self, size: int = -1) -> bytes:
        if size is None or size < 0:
            size = 4 * 1024 * 1024

        output = bytearray()
        while len(output) < size and self.stage < 3:
            remaining = size - len(output)
            if self.stage == 0:
                chunk = self.prefix[self.offset : self.offset + remaining]
                output += chunk
                self.offset += len(chunk)
                if self.offset >= len(self.prefix):
                    self.stage = 1
                    self.offset = 0
            elif self.stage == 1:
                chunk = self.file_pointer.read(remaining)
                if chunk:
                    output += chunk
                else:
                    self.stage = 2
                    self.offset = 0
            else:
                chunk = self.suffix[self.offset : self.offset + remaining]
                output += chunk
                self.offset += len(chunk)
                if self.offset >= len(self.suffix):
                    self.stage = 3
        return bytes(output)

    def close(self) -> None:
        self.file_pointer.close()


class ProgressReader:
    def __init__(self, reader: MultipartBody, total: int, interval: float = 0.5) -> None:
        self.reader = reader
        self.total = total
        self.interval = max(0.1, float(interval))
        self.start_time = time.time()
        self.last_print = 0.0
        self.sent = 0

    def __len__(self) -> int:
        return self.total

    def read(self, size: int = -1) -> bytes:
        chunk = self.reader.read(size)
        if not chunk:
            return chunk
        self.sent += len(chunk)
        self._maybe_print()
        return chunk

    def close(self) -> None:
        self.reader.close()

    def _maybe_print(self) -> None:
        now = time.time()
        if now - self.last_print < self.interval:
            return
        self.last_print = now
        progress = (self.sent / self.total * 100.0) if self.total else 0.0
        elapsed = max(0.001, now - self.start_time)
        speed = self.sent / elapsed
        eta = int(max(0, self.total - self.sent) / speed) if speed > 0 else 0
        sys.stdout.write(
            f"\r  {progress:6.2f}%  {self.sent}/{self.total} bytes  {int(speed)}/s  eta {eta}s"
        )
        sys.stdout.flush()


def tg_upload_file(
    tg_base: str,
    tg_token: str,
    tg_chat_id: str,
    file_path: str,
    file_name: str,
    caption: str,
    is_mp4: bool,
    progress_interval: float,
) -> None:
    boundary = f"----tgup{int(time.time() * 1000)}{os.getpid()}"
    method = "sendVideo" if is_mp4 else "sendDocument"
    file_field = "video" if is_mp4 else "document"
    mime = "video/mp4" if is_mp4 else "application/octet-stream"

    fields = [("chat_id", tg_chat_id)]
    if caption:
        fields.append(("caption", caption))
    if is_mp4:
        fields.append(("supports_streaming", "true"))

    body = MultipartBody(boundary, fields, file_field, file_path, file_name, mime)
    reader = ProgressReader(body, total=len(body), interval=progress_interval)
    headers = {
        "Content-Type": f"multipart/form-data; boundary={boundary}",
        "Content-Length": str(len(body)),
    }
    try:
        response = requests.post(
            f"{tg_base.rstrip('/')}/bot{tg_token}/{method}",
            data=reader,
            headers=headers,
            timeout=(30, 60 * 60 * 6),
        )
    finally:
        reader.close()
        sys.stdout.write("\n")
        sys.stdout.flush()

    if response.status_code >= 400:
        raise RuntimeError(f"telegram upload failed: {response.status_code} {response.text}")
    payload = response.json()
    if not payload.get("ok"):
        raise RuntimeError(json.dumps(payload, ensure_ascii=False))
