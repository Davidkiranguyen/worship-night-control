#!/usr/bin/env python3
"""Benchmark distant cue retrieval against active immutable rehearsals.

This measures the local algorithm path only. It deliberately excludes room
capture, browser paint/ACK and human playback latency, which must be measured
separately in the live stress test.
"""

from __future__ import annotations

import json
import statistics
import sys
import time
from pathlib import Path

import numpy as np


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "local-ai"))

from music_follower import AlignmentConfig, AudioFeatures, MusicFollower, ReferenceProfile  # noqa: E402


def feature_slice(profile: ReferenceProfile, start: int, stop: int) -> AudioFeatures:
    source = profile.features
    return AudioFeatures(
        chroma=source.chroma[start:stop],
        onset=source.onset[start:stop],
        energy=source.energy[start:stop],
        rms=source.rms[start:stop],
        sample_rate=source.sample_rate,
        frame_length=source.frame_length,
        hop_length=source.hop_length,
    )


def active_profiles() -> list[tuple[str, dict[str, object], ReferenceProfile]]:
    result: list[tuple[str, dict[str, object], ReferenceProfile]] = []
    reference_root = ROOT / "local-ai" / "references"
    for pointer in sorted(reference_root.glob("*/active.json")):
        song_id = pointer.parent.name
        reference_id = str(json.loads(pointer.read_text(encoding="utf-8"))["reference_id"])
        profile_root = pointer.parent / reference_id
        manifest = json.loads((profile_root / "manifest.json").read_text(encoding="utf-8"))
        profile = ReferenceProfile.load_npz(profile_root / str(manifest["features"]["file"]))
        result.append((song_id, manifest, profile))
    return result


def benchmark_profile(song_id: str, profile: ReferenceProfile) -> dict[str, object]:
    config = AlignmentConfig(
        query_context_frames=20,
        min_query_frames=8,
        min_margin=0.018,
        stable_windows=2,
    )
    hop_seconds = profile.features.hop_length / profile.features.sample_rate
    cue_starts = [int(cue.frame_index or 0) for cue in profile.cues]
    cue_ends = cue_starts[1:] + [len(profile.features)]
    cases: list[dict[str, object]] = []
    compute_latencies: list[float] = []
    # Neighbouring transitions are not the problem under test. Pair each cue
    # with a source occurrence at least five cues away when possible.
    for target_index, (target_start, target_end) in enumerate(zip(cue_starts, cue_ends)):
        source_indexes = [
            index for index in range(len(cue_starts))
            if abs(index - target_index) >= 5 and cue_ends[index] - cue_starts[index] >= 8
        ]
        if not source_indexes or target_end - target_start < 8:
            continue
        source_index = max(source_indexes, key=lambda index: abs(index - target_index))
        follower = MusicFollower(profile, config)
        source_start = cue_starts[source_index]
        source_stop = min(cue_ends[source_index], source_start + config.query_context_frames)
        if source_stop - source_start >= config.min_query_frames:
            follower.observe_features(feature_slice(profile, source_start, source_stop))
        detected_after: float | None = None
        landmark_supported = False
        top_confidence = 0.0
        observed_frames = 0
        for start in range(target_start, target_end, 4):
            stop = min(target_end, start + 4)
            if stop <= start:
                break
            began = time.perf_counter()
            follower.observe_features(feature_slice(profile, start, stop))
            hypotheses = follower.global_cue_hypotheses(limit=5)
            compute_latencies.append((time.perf_counter() - began) * 1000.0)
            observed_frames += stop - start
            top = hypotheses[0] if hypotheses else None
            if top and str(top.get("cue_id")) == profile.cues[target_index].cue_id:
                detected_after = observed_frames * hop_seconds
                landmark_supported = bool(top.get("landmark_supported"))
                top_confidence = float(top.get("confidence", 0.0))
                break
            if observed_frames >= config.query_context_frames + 8:
                break
        cases.append({
            "source_cue": source_index + 1,
            "target_cue": target_index + 1,
            "direction": "backward" if target_index < source_index else "forward",
            "detected_seconds": round(detected_after, 3) if detected_after is not None else None,
            "within_one_second": detected_after is not None and detected_after <= 1.0,
            "landmark_supported": landmark_supported,
            "confidence": round(top_confidence, 4),
        })
    successful = [float(item["detected_seconds"]) for item in cases if item["detected_seconds"] is not None]
    return {
        "song_id": song_id,
        "cue_count": len(profile.cues),
        "far_seek_cases": len(cases),
        "detected_cases": len(successful),
        "within_one_second_cases": sum(bool(item["within_one_second"]) for item in cases),
        "detection_p50_seconds": round(statistics.median(successful), 3) if successful else None,
        "detection_max_seconds": round(max(successful), 3) if successful else None,
        "compute_p50_ms": round(statistics.median(compute_latencies), 3) if compute_latencies else None,
        "compute_p95_ms": round(
            float(np.percentile(np.asarray(compute_latencies), 95)), 3
        ) if compute_latencies else None,
        "cases": cases,
    }


def main() -> int:
    reports = [benchmark_profile(song_id, profile) for song_id, _manifest, profile in active_profiles()]
    print(json.dumps({
        "schema": "worship-deep-cue-seek-benchmark-v1",
        "scope": "offline-active-reference-algorithm-only",
        "reports": reports,
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
