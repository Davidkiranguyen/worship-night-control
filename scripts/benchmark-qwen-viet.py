#!/usr/bin/env python3
"""Measure cold-load and warm transcription latency for the local Vietnamese ear."""

from __future__ import annotations

import argparse
import json
import statistics
import time
from pathlib import Path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("audio", type=Path)
    parser.add_argument("--model", type=Path, required=True)
    parser.add_argument("--runs", type=int, default=4)
    parser.add_argument("--max-new-tokens", type=int, default=72)
    parser.add_argument("--language", default="Vietnamese")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    if args.runs < 2:
        raise SystemExit("--runs must be at least 2 so warm latency can be measured")

    from mlx_qwen3_asr import Session

    started = time.perf_counter()
    session = Session(model=str(args.model))
    load_ms = (time.perf_counter() - started) * 1000

    runs: list[dict[str, object]] = []
    for index in range(args.runs):
        started = time.perf_counter()
        result = session.transcribe(
            str(args.audio),
            language=None if args.language.lower() == "auto" else args.language,
            context="",
            return_timestamps=False,
            max_new_tokens=args.max_new_tokens,
            verbose=False,
        )
        runs.append(
            {
                "run": index + 1,
                "latency_ms": round((time.perf_counter() - started) * 1000),
                "text": str(result.text or "").strip(),
            }
        )

    warm_latencies = [float(run["latency_ms"]) for run in runs[1:]]
    print(
        json.dumps(
            {
                "model": str(args.model),
                "audio": str(args.audio),
                "load_ms": round(load_ms),
                "runs": runs,
                "warm_median_ms": round(statistics.median(warm_latencies)),
                "warm_max_ms": round(max(warm_latencies)),
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
