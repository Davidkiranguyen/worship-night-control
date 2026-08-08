#!/usr/bin/env python3
"""Replay the supplied WAV and optionally authorize its profile for local Auto."""

from __future__ import annotations

import argparse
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
from music_follower import CueMarker, ReferenceProfile  # noqa: E402
from reference_store import ReferenceStore  # noqa: E402
from reference_validation import (  # noqa: E402
    ReferenceValidationConfig,
    ReferenceValidator,
)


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
    parser.add_argument("--only-frame", type=int, action="append", default=[])
    parser.add_argument(
        "--override-marker",
        action="append",
        default=[],
        metavar="FRAME=SECONDS",
    )
    args = parser.parse_args()
    audio = args.audio.expanduser().resolve()
    catalog = WorshipCatalog(PROJECT_ROOT / "app" / "worship-data.json")
    loaded = ReferenceStore(catalog).load_active("holy-holy-holy")
    if loaded is None:
        raise RuntimeError("No active Holy reference")
    manifest, profile = loaded
    marker_overrides: dict[int, float] = {}
    for raw_override in args.override_marker:
        frame, separator, seconds = raw_override.partition("=")
        if not separator:
            raise ValueError("--override-marker must use FRAME=SECONDS")
        marker_overrides[int(frame)] = float(seconds)
    if marker_overrides:
        profile = ReferenceProfile(
            features=profile.features,
            cues=tuple(
                CueMarker(
                    cue_id=cue.cue_id,
                    time_seconds=marker_overrides.get(index, cue.time_seconds),
                    label=cue.label,
                )
                for index, cue in enumerate(profile.cues)
            ),
            feature_config=profile.feature_config,
            profile_id=f"{profile.profile_id}-marker-diagnostic",
        )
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
    sequence = catalog.sequence("holy-holy-holy")
    only_frames = set(args.only_frame)
    scorable_cues = [
        cue.cue_uid
        for cue in sequence[:-1]
        if (
            cue.has_lyrics
            or cue.section_id in {"intro", "instrumental"}
        )
        and (not only_frames or cue.frame_index in only_frames)
    ]
    started = time.perf_counter()
    result = ReferenceValidator(
        ReferenceValidationConfig(
            follower_query_context_frames=args.context_frames,
            follower_stable_windows=args.stable_windows,
            trigger_margin=args.trigger_margin,
        )
    ).validate(
        profile,
        pcm,
        profile.cues,
        scorable_cue_ids=scorable_cues,
    )
    promoted_manifest = None
    if args.authorize_auto:
        if only_frames or marker_overrides:
            raise ValueError("Auto authorization requires the complete unmodified replay")
        if manifest.get("status") != "OBSERVE_ONLY":
            raise ValueError("Auto authorization requires an active OBSERVE_ONLY profile")
        if manifest.get("audio", {}).get("source_origin") != "user-provided-local-file":
            raise ValueError("Auto authorization is limited to a user-provided local source file")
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
            }
        )
        promoted_manifest = ReferenceStore(catalog).promote_active_verified(
            song_id="holy-holy-holy",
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
            promoted_manifest["reference_id"]
            if promoted_manifest
            else manifest["reference_id"]
        ),
        "parent_reference_id": (
            promoted_manifest.get("parent_reference_id")
            if promoted_manifest
            else None
        ),
        "reference_status": (
            promoted_manifest["status"]
            if promoted_manifest
            else manifest["status"]
        ),
        "authorization_basis": (
            promoted_manifest.get("authorization_basis")
            if promoted_manifest
            else None
        ),
        "elapsed_seconds": round(time.perf_counter() - started, 3),
        "context_frames": args.context_frames,
        "stable_windows": args.stable_windows,
        "trigger_margin": args.trigger_margin,
        "requested_frames": sorted(only_frames),
        "marker_overrides": marker_overrides,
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
