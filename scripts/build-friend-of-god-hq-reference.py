#!/usr/bin/env python3
"""Build the source-aligned Friend Of God HQ local Auto profile."""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path

import numpy as np


PROJECT_ROOT = Path(__file__).resolve().parents[1]
LOCAL_AI_ROOT = PROJECT_ROOT / "local-ai"
sys.path.insert(0, str(LOCAL_AI_ROOT))

from engine import WorshipCatalog  # noqa: E402
from music_follower import AudioFeatureConfig, CueMarker, ReferenceProfile  # noqa: E402
from reference_store import ReferenceStore  # noqa: E402


SONG_ID = "friend-of-god-hq-test"
SAMPLE_RATE = 16_000

# Reviewed local Whisper word timestamps for the exact user-provided MP3.
# The profile is arrangement-specific; the original 22-cue worship flow stays
# available under `friend-of-god` and is intentionally not overwritten.
FRIEND_CUE_TIMES_SECONDS = (
    0.00,
    90.58,
    98.56,
    105.96,
    113.58,
    120.36,
    129.12,
    135.60,
    140.32,
    156.04,
    162.34,
    170.98,
    176.38,
    191.34,
    200.36,
    208.54,
    215.64,
    222.94,
    235.74,
    242.50,
    250.58,
    257.28,
    266.08,
    271.74,
    280.56,
    287.32,
    294.92,
    303.10,
    309.92,
    317.64,
    324.50,
    332.46,
    338.79,
    346.44,
    354.12,
    365.00,
)

EXPECTED_SECTIONS = (
    "intro",
    "verse-1",
    "verse-1",
    "verse-2",
    "verse-2",
    *("chorus" for _ in range(4)),
    "verse-1",
    "verse-1",
    "verse-2",
    "verse-2",
    *("chorus" for _ in range(4)),
    "instrumental",
    *("bridge" for _ in range(8)),
    *("chorus" for _ in range(8)),
    "tag",
    "end",
)


def decode_pcm(audio: Path, ffmpeg: str) -> np.ndarray:
    completed = subprocess.run(
        [
            ffmpeg,
            "-v",
            "error",
            "-i",
            str(audio),
            "-vn",
            "-ac",
            "1",
            "-ar",
            str(SAMPLE_RATE),
            "-f",
            "f32le",
            "-",
        ],
        check=True,
        stdout=subprocess.PIPE,
    )
    pcm = np.frombuffer(completed.stdout, dtype="<f4").copy()
    if pcm.size < SAMPLE_RATE or not np.all(np.isfinite(pcm)):
        raise ValueError("Source audio is empty or invalid")
    if float(np.sqrt(np.mean(np.square(pcm, dtype=np.float64)))) < 1e-4:
        raise ValueError("Source audio is effectively silent")
    return pcm


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Build Friend Of God HQ source-aligned OBSERVE_ONLY reference"
    )
    parser.add_argument("audio", type=Path)
    parser.add_argument("--ffmpeg", default="ffmpeg")
    args = parser.parse_args()
    audio = args.audio.expanduser().resolve()
    if not audio.is_file():
        raise FileNotFoundError(audio)

    catalog = WorshipCatalog(PROJECT_ROOT / "app" / "worship-data.json")
    sequence = catalog.sequence(SONG_ID)
    observed_sections = tuple(cue.section_id for cue in sequence)
    if observed_sections != EXPECTED_SECTIONS:
        raise ValueError("Friend HQ catalog flow changed; cue timestamps require review")
    if len(sequence) != len(FRIEND_CUE_TIMES_SECONDS):
        raise ValueError("Friend HQ cue count does not match reviewed timestamps")

    pcm = decode_pcm(audio, args.ffmpeg)
    duration_seconds = pcm.size / SAMPLE_RATE
    if FRIEND_CUE_TIMES_SECONDS[-1] + 0.1 >= duration_seconds:
        raise ValueError("Final cue is outside the supplied audio")
    cues = tuple(
        CueMarker(cue_id=cue.cue_uid, time_seconds=seconds, label=cue.section_label)
        for cue, seconds in zip(sequence, FRIEND_CUE_TIMES_SECONDS)
    )
    profile = ReferenceProfile.from_pcm(
        pcm,
        cues,
        feature_config=AudioFeatureConfig(sample_rate=SAMPLE_RATE),
        profile_id="friend-of-god-israel-houghton-hq-v1",
    )
    source_sha256 = file_sha256(audio)
    manifest = ReferenceStore(catalog).save_profile(
        song_id=SONG_ID,
        profile=profile,
        pcm=pcm,
        marker_source="user-mp3+mlx-whisper-large-v3-turbo+catalog-structure-review",
        capture_metadata={
            "source_origin": "user-provided-local-file",
            "source_file_name": audio.name,
            "source_audio_sha256": source_sha256,
            "source_duration_seconds": round(duration_seconds, 6),
            "analysis_model": "mlx-whisper-large-v3-turbo-local",
            "cue_timing_basis": "word-timestamps-reviewed-against-source-aligned-36-cue-flow",
            "reference_source_kind": "user-provided-mp3",
            "raw_audio_copied_into_project": False,
        },
        status="OBSERVE_ONLY",
        activate=True,
    )
    print(
        json.dumps(
            {
                "ok": True,
                "song_id": SONG_ID,
                "reference_id": manifest["reference_id"],
                "status": manifest["status"],
                "actuation_authorized": False,
                "duration_seconds": round(duration_seconds, 3),
                "cue_count": len(cues),
                "feature_frames": manifest["features"]["feature_frames"],
                "source_audio_sha256": source_sha256,
                "next_step": "run check-friend-of-god-hq-reference.py --authorize-auto",
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
