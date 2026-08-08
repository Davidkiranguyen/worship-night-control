#!/usr/bin/env python3
"""Build an OBSERVE_ONLY score-follower profile from the supplied Holy WAV."""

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


SONG_ID = "holy-holy-holy"
SAMPLE_RATE = 16_000
ANALYSIS_MODEL = "whisper-large-v3-turbo"

# Reviewed Whisper word timestamps for the exact official-video flow.
# The single Tag cue remains visible through its repeated phrases.
HOLY_CUE_TIMES_SECONDS = (
    0.00,
    31.64,
    45.60,
    59.84,
    72.66,
    98.58,
    112.22,
    127.12,
    140.52,
    151.82,
    179.54,
    186.24,
    192.20,
    200.02,
    207.02,
    214.02,
    221.50,
    227.70,
    234.00,
    308.66,
    322.44,
    337.28,
    349.82,
    367.22,
    371.76,
)

EXPECTED_SECTIONS = (
    "intro",
    *(["verse-1"] * 4),
    *(["verse-2"] * 4),
    "instrumental",
    *(["bridge-1"] * 4),
    *(["bridge-2"] * 4),
    "tag",
    *(["verse-3"] * 5),
    "end",
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Build the AWAKE84 Holy OBSERVE_ONLY music reference"
    )
    parser.add_argument("audio", type=Path)
    parser.add_argument("--ffmpeg", default="ffmpeg")
    return parser.parse_args()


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
    if pcm.size < SAMPLE_RATE:
        raise ValueError("Source audio is shorter than one second")
    if not np.all(np.isfinite(pcm)):
        raise ValueError("Source audio contains invalid PCM samples")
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
    args = parse_args()
    audio = args.audio.expanduser().resolve()
    if not audio.is_file():
        raise FileNotFoundError(audio)

    catalog = WorshipCatalog(PROJECT_ROOT / "app" / "worship-data.json")
    sequence = catalog.sequence(SONG_ID)
    observed_sections = tuple(cue.section_id for cue in sequence)
    if observed_sections != EXPECTED_SECTIONS:
        raise ValueError("Holy catalog flow changed; cue timestamps require a fresh review")
    if len(sequence) != len(HOLY_CUE_TIMES_SECONDS):
        raise ValueError("Holy cue count does not match the reviewed timestamp count")

    pcm = decode_pcm(audio, args.ffmpeg)
    duration_seconds = pcm.size / SAMPLE_RATE
    if HOLY_CUE_TIMES_SECONDS[-1] + 0.1 >= duration_seconds:
        raise ValueError("Final cue is outside the supplied audio")

    cues = tuple(
        CueMarker(
            cue_id=cue.cue_uid,
            time_seconds=cue_time,
            label=cue.section_label,
        )
        for cue, cue_time in zip(sequence, HOLY_CUE_TIMES_SECONDS)
    )
    profile = ReferenceProfile.from_pcm(
        pcm,
        cues,
        feature_config=AudioFeatureConfig(sample_rate=SAMPLE_RATE),
        profile_id="holy-awake84-official-audio-v1",
    )
    source_sha256 = file_sha256(audio)
    manifest = ReferenceStore(catalog).save_profile(
        song_id=SONG_ID,
        profile=profile,
        pcm=pcm,
        marker_source="user-wav+mlx-whisper-large-v3-turbo+catalog-review",
        capture_metadata={
            "source_origin": "user-provided-local-file",
            "source_file_name": audio.name,
            "source_audio_sha256": source_sha256,
            "source_duration_seconds": round(duration_seconds, 6),
            "analysis_model": ANALYSIS_MODEL,
            "cue_timing_basis": "word-timestamps-reviewed-against-25-frame-flow",
            "reference_source_kind": "official-youtube-audio-export",
            "reference_source_url": "https://www.youtube.com/watch?v=eTr4rJRLeAY",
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
                "next_step": (
                    "run check-holy-music-reference.py with --authorize-auto, "
                    "then start Auto from Intro"
                ),
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
