from __future__ import annotations

import argparse
import sys
from pathlib import Path

from tg_media_uploader.config import load_daemon_config, load_uploader_config
from tg_media_uploader.daemon import run_daemon
from tg_media_uploader.uploader import perform_check, run_upload_once


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="tg-media-uploader",
        description="Upload local media files to Telegram with optional conversion and splitting.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    for command in ("check", "run-once", "daemon"):
        subparser = subparsers.add_parser(command)
        subparser.add_argument(
            "--env-file",
            default=str(Path.cwd() / ".env"),
            help="Path to the uploader env file.",
        )
    return parser


def _load_config(args: argparse.Namespace):
    env_file = args.env_file if args.env_file else None
    return load_uploader_config(env=None, env_file=env_file)


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    if args.command == "check":
        perform_check(_load_config(args))
        return 0
    if args.command == "run-once":
        return run_upload_once(_load_config(args))
    if args.command == "daemon":
        uploader_config = _load_config(args)
        daemon_config = load_daemon_config(env=None, env_file=args.env_file)
        return run_daemon(lambda: run_upload_once(uploader_config), daemon_config)

    print(f"unknown command: {args.command}", file=sys.stderr)
    return 2
