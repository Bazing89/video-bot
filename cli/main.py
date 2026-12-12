"""Phase 1 command-line entry point and controller."""

from __future__ import annotations

import argparse
import json
from typing import Sequence
from urllib.parse import urlparse

from app.config import ConfigError, load_config
from db.sqlite import SQLiteDatabase


class Controller:
    """Coordinate local controller state and job records."""

    def __init__(self, database: SQLiteDatabase) -> None:
        self.database = database

    def status(self) -> dict[str, object]:
        return {
            "processing": self.database.get_state("processing", "running"),
            "devices": self.database.list_devices(),
        }

    def stop(self) -> int:
        count = self.database.stop_running_jobs()
        self.database.set_state("processing", "stopped")
        return count

    def pause(self) -> None:
        self.database.set_state("processing", "paused")

    def resume(self) -> None:
        self.database.set_state("processing", "running")

    def run(self, url: str, *, dry_run: bool) -> dict[str, object]:
        parsed = urlparse(url)
        if parsed.scheme not in {"http", "https"} or not parsed.netloc:
            raise ValueError("url must be an absolute http(s) URL")
        job_id = self.database.create_job(url, dry_run=dry_run)
        return {"job_id": job_id, "url": url, "status": "pending", "dry_run": dry_run}


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="video-bot", description="Control the local video bot")
    parser.add_argument("--db-path", help="Override DB_PATH for this invocation")
    subparsers = parser.add_subparsers(dest="command", required=True)
    subparsers.add_parser("status", help="List connected devices and processing status")
    subparsers.add_parser("stop", help="Emergency stop pending and running jobs")
    subparsers.add_parser("pause", help="Pause job processing")
    subparsers.add_parser("resume", help="Resume paused job processing")
    run_parser = subparsers.add_parser("run", help="Queue view generation for a URL")
    run_parser.add_argument("url")
    run_parser.add_argument(
        "--execute",
        action="store_true",
        help="Queue a live job; dry-run is the safe default",
    )
    
    watch_parser = subparsers.add_parser("watch", help="Watch mode: repeatedly view videos")
    watch_parser.add_argument("url", help="YouTube video URL to watch")
    watch_parser.add_argument(
        "--mode", 
        choices=["repeated", "linear", "explore"],
        default="repeated",
        help="Watch mode type (default: repeated)",
    )
    watch_parser.add_argument(
        "--dry-run", 
        action="store_true",
        default=True,
        help="Preview actions without executing (default)",
    )
    watch_parser.add_argument(
        "--max-cycles",
        type=int,
        default=10,
        help="Maximum number of return cycles (default: 10)",
    )
    
    return parser


create_parser = build_parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        config = load_config()
        if args.db_path:
            from dataclasses import replace
            config = replace(config, db_path=args.db_path)
        controller = Controller(SQLiteDatabase(config.db_path))
        if args.command == "status":
            result = controller.status()
        elif args.command == "stop":
            result = {"stopped_jobs": controller.stop(), "processing": "stopped"}
        elif args.command == "pause":
            controller.pause()
            result = {"processing": "paused"}
        elif args.command == "resume":
            controller.resume()
            result = {"processing": "running"}
        else:
            result = controller.run(args.url, dry_run=not args.execute)
    except (ConfigError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
