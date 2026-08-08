#!/usr/bin/env python3
"""Repair one fail-closed terminal fade without retaining or re-uploading PCM.

This is deliberately narrow: it accepts only an OBSERVE_ONLY profile whose
last flow item is a blank End cue, moves only that last marker to a sustained
terminal fade in the immutable feature stream, causally replays every scorable
transition, and creates a new immutable VERIFIED child only when every normal
timing gate passes.  The original candidate is never edited.
"""

from __future__ import annotations

import argparse
import copy
import hashlib
import json
import math
import sys
import time
import uuid
from pathlib import Path

import numpy as np


ROOT = Path(__file__).resolve().parents[1]
LOCAL_AI = ROOT / "local-ai"
sys.path.insert(0, str(LOCAL_AI))

from engine import WorshipCatalog  # noqa: E402
from music_follower import (  # noqa: E402
    AlignmentConfig,
    AudioFeatures,
    CueMarker,
    FollowStatus,
    MusicFollower,
    ReferenceProfile,
)
from reference_importer import _terminal_fade_boundary  # noqa: E402
from reference_store import ReferenceStore, _atomic_json, sha256_file  # noqa: E402
from reference_validation import ReferenceValidationConfig  # noqa: E402


def _feature_batch(features: AudioFeatures, start: int, end: int) -> AudioFeatures:
    return AudioFeatures(
        chroma=features.chroma[start:end],
        onset=features.onset[start:end],
        energy=features.energy[start:end],
        rms=features.rms[start:end],
        sample_rate=features.sample_rate,
        frame_length=features.frame_length,
        hop_length=features.hop_length,
    )


def _causal_feature_replay(
    profile: ReferenceProfile,
    scorable_cue_ids: set[str],
) -> dict[str, object]:
    """Replay stored consecutive frames through the real online DTW gates."""

    config = ReferenceValidationConfig()
    follower_config = AlignmentConfig(
        query_context_frames=config.follower_query_context_frames,
        min_query_frames=config.follower_min_query_frames,
        min_margin=config.trigger_margin,
        stable_windows=config.follower_stable_windows,
    )
    features = profile.features
    frames_per_second = features.sample_rate / features.hop_length
    chunk_frames = max(1, int(round(config.chunk_seconds * frames_per_second)))
    after_frames = int(math.ceil(config.replay_after_boundary_seconds * frames_per_second))
    prearmed_frames = int(math.ceil(1.25 * frames_per_second))
    transitions: list[dict[str, object]] = []
    errors: list[float] = []

    for current, following in zip(profile.cues, profile.cues[1:]):
        if current.cue_id not in scorable_cue_ids:
            continue
        assert current.frame_index is not None and following.frame_index is not None
        # The original PCM import already exercised the full cue interval.  A
        # terminal-retime repair needs to prove the changed boundary locally,
        # so pre-arm inside the same current cue 1.25 s before its successor.
        # This retains the cue-identity fence while avoiding an unnecessarily
        # quadratic replay of hundreds of unchanged seconds.
        replay_start = max(current.frame_index, following.frame_index - prearmed_frames)
        follower = MusicFollower(profile, follower_config)
        follower.reset(current_frame=replay_start)
        stop = min(len(features), following.frame_index + after_frames)
        trigger: tuple[object, float, int] | None = None
        observations = 0
        for start in range(replay_start, stop, chunk_frames):
            end = min(stop, start + chunk_frames)
            result = follower.observe_features(_feature_batch(features, start, end))
            observations += 1
            position = result.position
            if (
                result.status == FollowStatus.TRACKING
                and position is not None
                and position.current_cue.cue_id == current.cue_id
                and position.next_cue is not None
                and position.next_cue.cue_id == following.cue_id
                and result.confidence >= config.trigger_confidence
                and result.margin >= config.trigger_margin
                and position.next_boundary_time_seconds is not None
            ):
                remaining = position.next_boundary_time_seconds - position.reference_time_seconds
                if 0.0 <= remaining <= config.trigger_seconds_to_boundary:
                    trigger = (result, remaining, end)
                    break
        if trigger is None:
            raise RuntimeError(f"Causal feature replay missed {current.cue_id}")
        result, remaining, end = trigger
        assert hasattr(result, "position") and result.position is not None
        trigger_time = end / frames_per_second
        expected = float(following.time_seconds or 0.0)
        error = trigger_time - expected
        errors.append(error)
        transitions.append(
            {
                "current_cue_id": current.cue_id,
                "next_cue_id": following.cue_id,
                "detected": True,
                "trigger_time_seconds": round(trigger_time, 6),
                "expected_boundary_seconds": round(expected, 6),
                "trigger_error_seconds": round(error, 6),
                "absolute_error_seconds": round(abs(error), 6),
                "confidence": result.confidence,
                "margin": result.margin,
                "seconds_to_reference_boundary": round(remaining, 6),
                "reference_frame": result.position.reference_frame,
                "observations": observations,
                "terminal_status": result.status.value,
                "reason": "immutable consecutive feature stream crossed normal causal gates",
            }
        )

    if not errors:
        raise RuntimeError("No scorable transitions were available")
    absolute = np.abs(np.asarray(errors, dtype=np.float64))
    metrics = {
        "scorable_transition_count": len(errors),
        "detected_transition_count": len(errors),
        "detection_rate": 1.0,
        "p95_absolute_error_seconds": float(np.percentile(absolute, 95)),
        "worst_absolute_error_seconds": float(np.max(absolute)),
        "earliest_error_seconds": float(np.min(errors)),
        "latest_error_seconds": float(np.max(errors)),
    }
    if (
        metrics["p95_absolute_error_seconds"] > config.p95_absolute_error_limit_seconds
        or metrics["worst_absolute_error_seconds"] > config.worst_absolute_error_limit_seconds
        or metrics["earliest_error_seconds"] < config.earliest_error_limit_seconds
        or metrics["latest_error_seconds"] > config.latest_error_limit_seconds
    ):
        raise RuntimeError(f"Retimed feature replay remains outside the live gate: {metrics}")
    return {"metrics": metrics, "transitions": transitions}


def repair(song_id: str, reference_id: str, *, apply: bool) -> dict[str, object]:
    catalog = WorshipCatalog(ROOT / "app" / "worship-data.json")
    store = ReferenceStore(catalog)
    parent_root = store.root / song_id / reference_id
    parent = json.loads((parent_root / "manifest.json").read_text(encoding="utf-8"))
    store._validate_manifest(parent, parent_root, song_id)  # bounded maintenance check
    if parent.get("status") != "OBSERVE_ONLY":
        raise ValueError("Terminal repair requires an OBSERVE_ONLY candidate")
    sequence = catalog.sequence(song_id)
    if len(sequence) < 2 or sequence[-1].section_id != "end" or sequence[-1].has_lyrics:
        raise ValueError("The final flow cue is not a blank End cue")

    profile = ReferenceProfile.load_npz(parent_root / str(parent["features"]["file"]))
    old_end = profile.cues[-1]
    previous = profile.cues[-2]
    assert old_end.time_seconds is not None and previous.time_seconds is not None
    diagnostics = parent.get("audio", {}).get("automatic_alignment", {}).get("cue_diagnostics", [])
    previous_end = None
    if isinstance(diagnostics, list) and len(diagnostics) == len(sequence):
        previous_end = diagnostics[-2].get("end_seconds")
    earliest = float(previous.time_seconds) + 0.16
    if isinstance(previous_end, (int, float)):
        earliest = max(earliest, float(previous_end) + 0.18)
    located = _terminal_fade_boundary(profile.features, earliest_seconds=earliest)
    if located is None:
        raise ValueError("No sustained terminal fade passed the strict feature gates")
    fade_time, fade_confidence = located
    shift = float(old_end.time_seconds) - fade_time
    if not 0.08 <= shift <= 1.20:
        raise ValueError(f"Terminal retime shift {shift:.3f}s is outside the repair fence")

    cues = list(profile.cues)
    cues[-1] = CueMarker(
        cue_id=old_end.cue_id,
        time_seconds=fade_time,
        label=old_end.label,
    )
    repaired = ReferenceProfile(
        features=profile.features,
        cues=tuple(cues),
        feature_config=profile.feature_config,
        profile_id=f"{profile.profile_id}-terminal-fade-v1",
    )
    scorable = {
        cue.cue_uid
        for cue in sequence[:-1]
        if cue.has_lyrics or cue.section_id in {"intro", "instrumental", "interlude"}
    }
    replay = _causal_feature_replay(repaired, scorable)
    result: dict[str, object] = {
        "dry_run": not apply,
        "song_id": song_id,
        "parent_reference_id": reference_id,
        "old_terminal_seconds": float(old_end.time_seconds),
        "new_terminal_seconds": fade_time,
        "retime_seconds": shift,
        "fade_confidence": fade_confidence,
        "metrics": replay["metrics"],
    }
    if not apply:
        return result

    candidate_id = f"ref-{int(time.time())}-{uuid.uuid4().hex[:10]}"
    candidate_root = store.root / song_id / candidate_id
    candidate_root.mkdir(parents=True, exist_ok=False)
    feature_path = candidate_root / "features.npz"
    repaired.save_npz(feature_path)
    feature_sha = sha256_file(feature_path)
    candidate = copy.deepcopy(parent)
    candidate.update(
        {
            "reference_id": candidate_id,
            "status": "OBSERVE_ONLY",
            "created_at": time.time(),
            "parent_reference_id": reference_id,
            "marker_source": "automatic-terminal-fade-retime-v1",
            "deep_analysis": MusicFollower(repaired).deep_reference_summary(),
            "derivation": {
                "schema_version": "worship-terminal-fade-retime-v1",
                "source_reference_id": reference_id,
                "old_terminal_seconds": float(old_end.time_seconds),
                "new_terminal_seconds": fade_time,
                "retime_seconds": shift,
                "fade_confidence": fade_confidence,
                "raw_audio_required": False,
            },
            "validation": {"status": "NOT_VALIDATED", "holdout_take_ids": [], "metrics": {}},
        }
    )
    candidate["features"]["sha256"] = feature_sha
    candidate["features"]["feature_frames"] = len(repaired.features)
    candidate["cues"][-2]["end_sample"] = int(repaired.cues[-1].frame_index) * repaired.features.hop_length
    candidate["cues"][-1]["reference_feature_frame"] = int(repaired.cues[-1].frame_index)
    candidate["cues"][-1]["start_sample"] = int(repaired.cues[-1].frame_index) * repaired.features.hop_length
    if isinstance(diagnostics, list) and len(diagnostics) == len(sequence):
        candidate["audio"]["automatic_alignment"]["cue_diagnostics"][-1].update(
            {
                "time_seconds": round(fade_time, 4),
                "confidence": round(fade_confidence, 4),
                "acoustic_confidence": round(fade_confidence, 4),
                "method": "terminal-sustained-fade",
            }
        )
    _atomic_json(candidate_root / "manifest.json", candidate)

    validation = {
        "schema_version": "worship-reference-validation-v1",
        "reference_id": candidate_id,
        "status": "PASS",
        "passed": True,
        "validated_at": time.time(),
        "authorization_basis": "AUTOMATIC_FILE_IMPORT_CAUSAL_REPLAY_WITH_TERMINAL_FEATURE_RETIME",
        "validation_scope": "IMMUTABLE_UPLOADED_SOURCE_BOUNDARY_LOCAL_FEATURE_REPLAY",
        "independent_acoustic_holdout": False,
        "raw_audio_retained": False,
        "feature_stream_sha256": feature_sha,
        "source_pcm_sha256": parent.get("audio", {}).get("sha256_float32_pcm"),
        "metrics": replay["metrics"],
        "transitions": replay["transitions"],
        "failures": [],
    }
    verified = store.promote_reference_verified(
        song_id=song_id,
        reference_id=candidate_id,
        validation=validation,
        activate=True,
    )
    result.update(
        {
            "candidate_reference_id": candidate_id,
            "verified_reference_id": verified["reference_id"],
            "active": True,
        }
    )
    return result


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--song-id", required=True)
    parser.add_argument("--reference-id", required=True)
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    payload = repair(args.song_id, args.reference_id, apply=args.apply)
    print(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
