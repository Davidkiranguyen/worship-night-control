#!/usr/bin/env python3
from __future__ import annotations

import argparse
import base64
import json
import subprocess
import sys
import time
import uuid
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
WORKER = PROJECT_ROOT / "local-ai" / "phoasr_viet_worker.py"
DEFAULT_MODEL = PROJECT_ROOT / "local-ai" / "models" / "phoasr-whisper-small"


def read_event(process: subprocess.Popen[str], accepted: set[str]) -> dict[str, object]:
    if not process.stdout:
        raise RuntimeError("PhoASR stdout is unavailable")
    while True:
        line = process.stdout.readline()
        if not line:
            stderr = process.stderr.read()[-2000:] if process.stderr else ""
            raise RuntimeError(f"PhoASR exited unexpectedly. {stderr}".strip())
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            continue
        if event.get("event") in accepted:
            return event


def decode_audio(ffmpeg: str, audio_path: Path) -> bytes:
    completed = subprocess.run(
        [
            ffmpeg,
            "-hide_banner",
            "-loglevel",
            "error",
            "-i",
            str(audio_path),
            "-ac",
            "1",
            "-ar",
            "16000",
            "-f",
            "s16le",
            "pipe:1",
        ],
        check=True,
        stdout=subprocess.PIPE,
    )
    return completed.stdout


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Benchmark the exact PhoASR live worker")
    parser.add_argument("audio", type=Path)
    parser.add_argument("--model", type=Path, default=DEFAULT_MODEL)
    parser.add_argument("--ffmpeg", default="/opt/homebrew/bin/ffmpeg")
    parser.add_argument("--device", choices=("auto", "mps", "cpu"), default="auto")
    parser.add_argument("--repetitions", type=int, default=2)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    pcm = decode_audio(args.ffmpeg, args.audio.resolve())
    duration_seconds = len(pcm) / (16_000 * 2)
    process = subprocess.Popen(
        [
            sys.executable,
            str(WORKER),
            "--model",
            str(args.model.resolve()),
            "--device",
            args.device,
        ],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        bufsize=1,
        cwd=str(PROJECT_ROOT),
    )
    try:
        ready = read_event(process, {"ready", "error"})
        if ready.get("event") == "error":
            print(json.dumps(ready, ensure_ascii=False, indent=2))
            return 1
        results: list[dict[str, object]] = []
        for _ in range(max(1, args.repetitions)):
            request = {
                "event": "transcribe",
                "request_id": uuid.uuid4().hex,
                "sync_revision": 1,
                "capture_epoch": 1,
                "audio_time": duration_seconds,
                "cue_age_seconds": duration_seconds,
                "submitted_at": time.time(),
                "audio": base64.b64encode(pcm).decode("ascii"),
            }
            if not process.stdin:
                raise RuntimeError("PhoASR stdin is unavailable")
            process.stdin.write(json.dumps(request, ensure_ascii=False) + "\n")
            process.stdin.flush()
            event = read_event(process, {"result", "task_error"})
            results.append(event)
        payload = {
            "audio": str(args.audio.resolve()),
            "duration_seconds": round(duration_seconds, 3),
            "worker": ready,
            "results": results,
        }
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 0 if all(item.get("event") == "result" for item in results) else 1
    finally:
        if process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=8)
            except subprocess.TimeoutExpired:
                process.kill()


if __name__ == "__main__":
    raise SystemExit(main())
