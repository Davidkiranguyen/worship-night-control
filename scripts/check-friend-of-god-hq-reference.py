#!/usr/bin/env python3
"""Causally replay and authorize the supplied Friend Of God HQ MP3."""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
import time
from pathlib import Path

import numpy as np


PROJECT_ROOT = Path(__file__).resolve().parents[1]
LOCAL_AI_ROOT = PROJECT_ROOT / "local-ai"
sys.path.insert(0, str(LOCAL_AI_ROOT))

from engine import WorshipCatalog  # noqa: E402
from reference_store import ReferenceStore  # noqa: E402
from reference_validation import ReferenceValidationConfig, ReferenceValidator  # noqa: E402


SONG_ID = "friend-of-god-hq-test"


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("audio", type=Path)
    parser.add_argument("--context-frames", type=int, default=28)
    parser.add_argument("--stable-windows", type=int, default=3)
    parser.add_argument("--trigger-margin", type=float, default=0.045)
    parser.add_argument(
        "--authorize-auto",
        action="store_true",
        help="promote a passing exact-source replay for transparent local Auto testing",
    )
    args = parser.parse_args()
    audio = args.audio.expanduser().resolve()
    if not audio.is_file():
        raise FileNotFoundError(audio)

    catalog = WorshipCatalog(PROJECT_ROOT / "app" / "worship-data.json")
    store = ReferenceStore(catalog)
    loaded = store.load_active(SONG_ID)
    if loaded is None:
        raise RuntimeError("No active Friend Of God HQ test reference")
    manifest, profile = loaded
    source_sha = file_sha256(audio)
    expected_sha = manifest.get("audio", {}).get("source_audio_sha256")
    if source_sha != expected_sha:
        raise ValueError("Audio checksum does not match the file used to build this profile")

    rendered = subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-i",
            str(audio),
            "-vn",
            "-ac",
            "1",
            "-ar",
            "16000",
            "-f",
            "f32le",
            "-",
        ],
        check=True,
        stdout=subprocess.PIPE,
    )
    pcm = np.frombuffer(rendered.stdout, dtype="<f4").copy()
    sequence = catalog.sequence(SONG_ID)
    scorable_cues = [
        cue.cue_uid
        for cue in sequence[:-1]
        if cue.has_lyrics or cue.section_id in {"intro", "instrumental"}
    ]
    started = time.perf_counter()
    result = ReferenceValidator(
        ReferenceValidationConfig(
            follower_query_context_frames=args.context_frames,
            follower_stable_windows=args.stable_windows,
            trigger_margin=args.trigger_margin,
        )
    ).validate(profile, pcm, profile.cues, scorable_cue_ids=scorable_cues)

    promoted_manifest = None
    if args.authorize_auto:
        if manifest.get("status") != "OBSERVE_ONLY":
            raise ValueError("Auto authorization requires an active OBSERVE_ONLY profile")
        if manifest.get("audio", {}).get("source_origin") != "user-provided-local-file":
            raise ValueError("Authorization is limited to a user-provided local source")
        if not result.passed:
            raise RuntimeError("Exact-source causal replay failed; Auto remains blocked")
        validation = result.to_dict()
        validation.update(
            {
                "schema_version": "worship-reference-validation-v1",
                "reference_id": manifest["reference_id"],
                "status": "PASS",
                "validated_at": time.time(),
                "authorization_basis": "USER_PROVIDED_SOURCE_CAUSAL_REPLAY",
                "validation_scope": "EXACT_SOURCE_FILE_LOCAL_AUTO",
                "independent_acoustic_holdout": False,
                "source_audio_sha256": source_sha,
            }
        )
        promoted_manifest = store.promote_active_verified(
            song_id=SONG_ID,
            validation=validation,
        )

    payload = {
        "diagnostic_scope": (
            "EXACT_SOURCE_FILE_LOCAL_AUTO"
            if promoted_manifest
            else "SELF_REPLAY_ONLY_NOT_INDEPENDENT_HOLDOUT"
        ),
        "promoted": bool(promoted_manifest),
        "reference_id": (
            promoted_manifest["reference_id"] if promoted_manifest else manifest["reference_id"]
        ),
        "reference_status": (
            promoted_manifest["status"] if promoted_manifest else manifest["status"]
        ),
        "source_audio_sha256": source_sha,
        "elapsed_seconds": round(time.perf_counter() - started, 3),
        "context_frames": args.context_frames,
        "stable_windows": args.stable_windows,
        "trigger_margin": args.trigger_margin,
        "passed_algorithmic_replay": result.passed,
        "metrics": result.metrics.to_dict(),
        "failures": list(result.failures),
        "missed_cues": [
            {
                "current": item.current_cue_id,
                "next": item.next_cue_id,
                "reason": item.reason,
                "terminal_status": item.terminal_status,
                "confidence": item.confidence,
                "margin": item.margin,
                "observations": item.observations,
                "weak_observations": item.weak_observations,
                "ambiguous_observations": item.ambiguous_observations,
            }
            for item in result.transitions
            if item.scorable and not item.detected
        ],
    }
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0 if result.passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
