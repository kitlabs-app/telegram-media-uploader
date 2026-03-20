# Telegram Media Uploader Design

## Summary

This design defines a new standalone project directory, `telegram-media-uploader`, that standardizes the current Telegram upload workflow without modifying the existing running scripts. The published project keeps the current operational model:

- `telegram-bot-api` runs in Docker Compose
- the uploader runs on the host with Python and `systemd`

The new project is structured as a proper Python package with configuration examples, deployment assets, tests, a Chinese README, and a publishable WeChat article draft.

## Goals

- Preserve the current functional scope: scan local video files, filter by date, optionally convert to MP4, optionally split oversized videos, upload to Telegram, and optionally delete uploaded files.
- Remove hard-coded paths and make all operational paths configurable.
- Introduce a clean project layout suitable for publishing as a dedicated GitHub repository.
- Keep compatibility with the current environment variable names while introducing clearer names for new users.
- Provide `systemd` and Docker deployment assets.

## Non-Goals

- Do not modify any existing files in the current project root.
- Do not change the current production runtime arrangement.
- Do not add a database, web UI, or task queue.

## Project Layout

```text
telegram-media-uploader/
├── README.md
├── pyproject.toml
├── .gitignore
├── config/
│   ├── uploader.env.example
│   └── telegram-bot-api.env.example
├── deploy/
│   ├── docker/
│   │   └── docker-compose.yml
│   └── systemd/
│       └── tg-media-uploader.service
├── docs/
│   ├── plans/
│   │   ├── 2026-03-20-telegram-media-uploader-design.md
│   │   └── 2026-03-20-telegram-media-uploader.md
│   └── wechat-article.md
├── scripts/
│   ├── install_venv.sh
│   └── install_systemd_service.sh
├── src/
│   └── tg_media_uploader/
│       ├── __init__.py
│       ├── __main__.py
│       ├── cli.py
│       ├── compat.py
│       ├── config.py
│       ├── daemon.py
│       ├── ffmpeg_ops.py
│       ├── logging_utils.py
│       ├── models.py
│       ├── naming.py
│       ├── scanner.py
│       ├── telegram_api.py
│       └── uploader.py
└── tests/
    ├── test_config.py
    ├── test_naming.py
    ├── test_scanner.py
    └── test_uploader.py
```

## Configuration Strategy

### New Primary Variable Names

Uploader settings use the `UPLOADER_` prefix. Examples:

- `UPLOADER_TELEGRAM_BOT_TOKEN`
- `UPLOADER_TELEGRAM_CHAT_ID`
- `UPLOADER_TELEGRAM_API_BASE`
- `UPLOADER_SOURCE_DIR`
- `UPLOADER_TIMEZONE`
- `UPLOADER_SCAN_SCOPE`
- `UPLOADER_DATE_SOURCE`
- `UPLOADER_CONVERT_TO_MP4`
- `UPLOADER_MAX_UPLOAD_MB`
- `UPLOADER_TAGS`

Daemon-specific settings use the same prefix:

- `UPLOADER_WORKDIR`
- `UPLOADER_LOOP_INTERVAL`
- `UPLOADER_MIN_SLEEP`
- `UPLOADER_SLEEP_MODE`
- `UPLOADER_LOCK_FILE`

Telegram Bot API settings remain explicit and short:

- `TELEGRAM_API_ID`
- `TELEGRAM_API_HASH`
- `TELEGRAM_API_PORT`
- `TELEGRAM_API_DATA_DIR`

### Compatibility Policy

The new package reads the new `UPLOADER_` variable names first and falls back to the legacy names used by the current scripts:

- `TG_BOT_TOKEN`
- `TG_CHAT_ID`
- `TG_API_BASE`
- `VIDEO_DIR`
- `ONLY_TODAY`
- `UPLOAD_SCOPE`
- and the other currently supported names

This keeps migration low-risk while presenting a cleaner public API in the new project.

## Runtime Model

### Host Uploader

The uploader exposes three CLI actions:

- `check`: validate configuration, required binaries, and Telegram connectivity
- `run-once`: scan and upload one batch
- `daemon`: loop with lock protection and retry backoff for `systemd`

### Docker Bot API

The Docker Compose file is scoped to the local `telegram-bot-api` service only. Its port and data directory are controlled by env variables rather than hard-coded project paths.

## Code Architecture

### `config.py`

- loads `.env` files when present
- normalizes booleans, integers, and lists
- resolves new-vs-legacy variable names
- returns strongly typed config objects

### `scanner.py`

- lists files from the configured source directory
- filters by allowed extensions
- extracts dates from filenames or `mtime`
- filters based on scope: `all`, `today`, `before_today`, `on_or_before_today`

### `naming.py`

- normalizes tags
- optionally derives tags from filename prefixes
- builds captions from templates
- truncates overly long captions

### `ffmpeg_ops.py`

- validates `ffmpeg` and `ffprobe`
- remuxes or re-encodes to Telegram-friendly MP4
- inspects codecs and pixel format
- splits oversized MP4 files into parts

### `telegram_api.py`

- checks `getMe` and `getChat`
- uploads MP4 as `sendVideo`
- uploads non-MP4 as `sendDocument`
- preserves UTF-8 filenames in multipart requests

### `uploader.py`

- turns each source file into one or more upload jobs
- coordinates conversion, splitting, caption generation, upload, and delete behavior
- returns structured results suitable for CLI and tests

### `daemon.py`

- acquires a lock file
- loops with configurable sleep mode
- applies exponential backoff after failed runs
- forwards stop signals and exits cleanly

## Error Handling

The system distinguishes between:

- configuration errors
- environment errors
- single-run failures
- daemon retry behavior

Delete behavior remains conservative:

- uploaded artifacts are deleted only after successful upload
- original source files are deleted only after the entire file workflow succeeds

## Testing

Initial automated tests focus on deterministic logic:

- config compatibility and defaults
- date parsing and scope filtering
- tag normalization and caption rendering
- upload plan generation

External Telegram and `ffmpeg` behavior remains runtime-validated via the `check` command and documented manual verification steps.

## Deliverables

The new directory will contain:

- code
- example config files
- deployment assets
- unit tests
- a Chinese README
- a publishable WeChat article draft

This directory is intended to be published as a separate GitHub repository.
