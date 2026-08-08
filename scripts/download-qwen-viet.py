#!/usr/bin/env python3
from __future__ import annotations

import argparse
import hashlib
import os
import shutil
import threading
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path


MODEL_URL = (
    "https://huggingface.co/sunbv56/Qwen3-ASR-1.7B-Lyrics-Viet/"
    "resolve/main/model.safetensors"
)
MODEL_SIZE = 4_076_191_640
MODEL_SHA256 = "2bc73a208636d9d27552f25c0efd8815165034612da28f2c6b667c91de9e0bdd"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Resumable block downloader for Qwen Lyrics-Viet")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--chunk-mib", type=int, default=64)
    return parser.parse_args()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        while block := stream.read(8 * 1024 * 1024):
            digest.update(block)
    return digest.hexdigest()


def download_part(
    *,
    part_path: Path,
    start: int,
    end: int,
    attempts: int = 10,
) -> int:
    expected = end - start + 1
    if part_path.is_file() and part_path.stat().st_size == expected:
        return expected
    temp_path = part_path.with_suffix(part_path.suffix + ".tmp")
    for attempt in range(1, attempts + 1):
        try:
            request = urllib.request.Request(
                MODEL_URL,
                headers={
                    "Range": f"bytes={start}-{end}",
                    "User-Agent": "WorshipNight-QwenBlockDownloader/1.0",
                },
            )
            with urllib.request.urlopen(request, timeout=120) as response:  # noqa: S310
                content_range = response.headers.get("Content-Range", "")
                expected_prefix = f"bytes {start}-{end}/"
                if response.status != 206 or not content_range.startswith(expected_prefix):
                    raise RuntimeError(
                        f"Range mismatch: status={response.status}, Content-Range={content_range}"
                    )
                received = 0
                with temp_path.open("wb") as output:
                    while block := response.read(1024 * 1024):
                        output.write(block)
                        received += len(block)
                if received != expected:
                    raise RuntimeError(f"Short block: expected {expected}, received {received}")
            os.replace(temp_path, part_path)
            return expected
        except Exception:  # noqa: BLE001 - retry a transient CDN/network failure
            if temp_path.exists():
                temp_path.unlink()
            if attempt == attempts:
                raise
            time.sleep(min(8, attempt))
    raise RuntimeError("unreachable")


def main() -> int:
    args = parse_args()
    output = args.output.resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    if output.is_file() and output.stat().st_size == MODEL_SIZE:
        if sha256_file(output) == MODEL_SHA256:
            print(f"Qwen checkpoint already verified: {output}")
            return 0

    chunk_size = max(8, args.chunk_mib) * 1024 * 1024
    parts_dir = output.parent / f".qwen-model-parts-{max(8, args.chunk_mib)}m"
    parts_dir.mkdir(parents=True, exist_ok=True)
    ranges: list[tuple[int, int, Path]] = []
    start = 0
    index = 0
    while start < MODEL_SIZE:
        end = min(MODEL_SIZE - 1, start + chunk_size - 1)
        ranges.append((start, end, parts_dir / f"part-{index:04d}.bin"))
        start = end + 1
        index += 1

    seeded = 0
    if output.is_file() and 0 < output.stat().st_size < MODEL_SIZE:
        available = output.stat().st_size
        with output.open("rb") as source:
            for start, end, part in ranges:
                expected = end - start + 1
                if end >= available or (part.is_file() and part.stat().st_size == expected):
                    continue
                source.seek(start)
                temp_part = part.with_suffix(part.suffix + ".seed")
                with temp_part.open("wb") as destination:
                    remaining = expected
                    while remaining:
                        block = source.read(min(8 * 1024 * 1024, remaining))
                        if not block:
                            raise RuntimeError("Partial source ended while seeding ranges")
                        destination.write(block)
                        remaining -= len(block)
                os.replace(temp_part, part)
                seeded += expected
        if seeded:
            print(f"Reused {seeded / (1024 * 1024):.0f} MiB from the partial checkpoint")

    completed = sum(
        end - start + 1
        for start, end, part in ranges
        if part.is_file() and part.stat().st_size == end - start + 1
    )
    pending_ranges = [
        (start, end, part)
        for start, end, part in ranges
        if not part.is_file() or part.stat().st_size != end - start + 1
    ]
    progress_lock = threading.Lock()
    print(
        f"Downloading Qwen in {len(ranges)} verified ranges "
        f"({completed / MODEL_SIZE:.1%} already complete)...",
        flush=True,
    )

    with ThreadPoolExecutor(max_workers=max(1, min(16, args.workers))) as pool:
        futures = {
            pool.submit(download_part, part_path=part, start=start, end=end): (start, end)
            for start, end, part in pending_ranges
        }
        for future in as_completed(futures):
            received = future.result()
            with progress_lock:
                completed += received
                print(f"Qwen download: {completed / MODEL_SIZE:.1%}", flush=True)

    assembling = output.with_suffix(output.suffix + ".assembling")
    digest = hashlib.sha256()
    with assembling.open("wb") as destination:
        for start, end, part in ranges:
            expected = end - start + 1
            if part.stat().st_size != expected:
                raise RuntimeError(f"Invalid part size: {part}")
            with part.open("rb") as source:
                while block := source.read(8 * 1024 * 1024):
                    destination.write(block)
                    digest.update(block)
    if assembling.stat().st_size != MODEL_SIZE:
        raise RuntimeError("Assembled Qwen checkpoint has the wrong size")
    actual_sha256 = digest.hexdigest()
    if actual_sha256 != MODEL_SHA256:
        raise RuntimeError(
            f"Qwen SHA-256 mismatch: expected {MODEL_SHA256}, got {actual_sha256}"
        )
    os.replace(assembling, output)
    shutil.rmtree(parts_dir)
    print(f"Qwen checkpoint verified: {actual_sha256}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
