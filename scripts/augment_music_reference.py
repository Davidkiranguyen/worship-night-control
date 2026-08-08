#!/usr/bin/env python3
"""Optional offline WAV augmentation; never overwrites the original reference."""

from __future__ import annotations

import argparse
import wave
from pathlib import Path

import numpy as np


def read_wav(path: Path) -> tuple[np.ndarray, int]:
    with wave.open(str(path), "rb") as source:
        if source.getnchannels() != 1 or source.getsampwidth() != 2:
            raise ValueError("only mono 16-bit PCM WAV is supported")
        rate = source.getframerate()
        pcm = np.frombuffer(source.readframes(source.getnframes()), dtype="<i2").astype(np.float32) / 32768.0
    return pcm, rate


def write_wav(path: Path, pcm: np.ndarray, rate: int) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as target:
        target.setnchannels(1)
        target.setsampwidth(2)
        target.setframerate(rate)
        target.writeframes(np.clip(pcm, -1, 1).astype("<f4").__mul__(32767).astype("<i2").tobytes())


def stretch(pcm: np.ndarray, ratio: float) -> np.ndarray:
    positions = np.arange(max(1, round(len(pcm) / ratio)), dtype=np.float64) * ratio
    return np.interp(positions, np.arange(len(pcm)), pcm).astype(np.float32)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("audio", type=Path)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    source = args.audio.resolve()
    output = args.output_dir.resolve()
    if output == source.parent:
        raise SystemExit("--output-dir must be a separate directory; originals are immutable")
    pcm, rate = read_wav(source)
    rng = np.random.default_rng(args.seed)
    variants = {
        "tempo-090": stretch(pcm, 0.90),
        "tempo-110": stretch(pcm, 1.10),
        "gain-low": pcm * 0.62,
        "gain-high": pcm * 1.30,
        "room-noise": pcm * 0.88 + rng.normal(0, 0.012, len(pcm)),
        "short-dropout": pcm.copy(),
    }
    midpoint = len(variants["short-dropout"]) // 2
    variants["short-dropout"][midpoint : midpoint + round(rate * 0.18)] = 0.0
    for name, rendered in variants.items():
        destination = output / f"{source.stem}-{name}.wav"
        if destination.exists():
            raise SystemExit(f"Refusing to overwrite existing augmentation: {destination}")
        write_wav(destination, np.asarray(rendered, dtype=np.float32), rate)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

