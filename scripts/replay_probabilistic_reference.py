#!/usr/bin/env python3
"""Replay a mono PCM WAV through the probabilistic follower without actuation."""

from __future__ import annotations

import argparse
import json
import sys
import wave
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "local-ai"))

from engine import WorshipCatalog
from flow_graph import FlowGraph
from probabilistic_config import ProbabilisticFollowerConfig
from probabilistic_follower import ProbabilisticFollower
from reference_feature_bank import ReferenceEntry, ReferenceFeatureBank
from reference_store import ReferenceStore


def load_wav(path: Path) -> tuple[np.ndarray, int]:
    with wave.open(str(path), "rb") as source:
        if source.getnchannels() != 1 or source.getsampwidth() != 2:
            raise ValueError("only mono 16-bit PCM WAV is supported; convert before replay")
        sample_rate = source.getframerate()
        pcm = np.frombuffer(source.readframes(source.getnframes()), dtype="<i2").astype(np.float32) / 32768.0
    return pcm, sample_rate


def percentile(values: list[float], value: float) -> float | None:
    return round(float(np.percentile(np.asarray(values), value)), 2) if values else None


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("audio", type=Path)
    parser.add_argument("--song-id", required=True)
    parser.add_argument("--ground-truth", type=Path)
    parser.add_argument("--data", type=Path, default=ROOT / "app" / "worship-data.json")
    args = parser.parse_args()
    catalog = WorshipCatalog(args.data)
    store = ReferenceStore(catalog)
    loaded = store.load_active(args.song_id)
    if loaded is None:
        raise SystemExit("No active reference for --song-id")
    manifest, profile = loaded
    audio, rate = load_wav(args.audio)
    if rate != profile.features.sample_rate:
        raise SystemExit(f"WAV must be {profile.features.sample_rate} Hz; got {rate} Hz")
    bank = ReferenceFeatureBank.from_profiles(
        [ReferenceEntry(args.song_id, str(manifest["reference_id"]), manifest, profile)], catalog=catalog
    )
    follower = ProbabilisticFollower(bank, FlowGraph.from_catalog(catalog, bank), config=ProbabilisticFollowerConfig())
    follower.initialize_known_setlist(
        song_key=args.song_id,
        current_cue_uid=catalog.cue(args.song_id, 0).cue_uid,
    )
    chunk = round(rate * 0.08)
    advances: list[dict[str, object]] = []
    previous_next: str | None = None
    for start in range(0, len(audio), chunk):
        snapshot = follower.observe_pcm(
            audio[start : start + chunk],
            timestamp_monotonic=(start + chunk) / rate,
            safety_context={
                "operator_lease_valid": True,
                "audience_ack_healthy": True,
                "reference_authorized": manifest.get("status") == "VERIFIED",
            },
        )
        if snapshot is None or snapshot.safety.action.value != "ADVANCE_NEXT_CUE":
            continue
        next_cue = snapshot.next.get("cue")
        if next_cue and next_cue != previous_next:
            advances.append({"cue": next_cue, "time_seconds": round((start + chunk) / rate, 3)})
            previous_next = str(next_cue)
    ground_truth = (
        json.loads(args.ground_truth.read_text())
        if args.ground_truth
        else manifest.get("validation", {})
    )
    raw_expected = (
        ground_truth.get("transitions", [])
        if isinstance(ground_truth, dict)
        else []
    )
    expected_by_cue: dict[str, float] = {}
    for item in raw_expected:
        if not isinstance(item, dict) or item.get("scorable") is False:
            continue
        cue = item.get("cue") or item.get("next_cue_id")
        seconds = item.get("time_seconds", item.get("expected_boundary_seconds"))
        if cue and seconds is not None:
            expected_by_cue[str(cue)] = float(seconds)
    observed_by_cue = {
        str(item["cue"]): float(item["time_seconds"])
        for item in advances
        if item.get("cue") and item.get("time_seconds") is not None
    }
    matched_cues = [cue for cue in expected_by_cue if cue in observed_by_cue]
    missed_cues = [cue for cue in expected_by_cue if cue not in observed_by_cue]
    false_cues = [cue for cue in observed_by_cue if cue not in expected_by_cue]
    errors = [
        abs(expected_by_cue[cue] - observed_by_cue[cue]) * 1000
        for cue in matched_cues
    ]
    report = {
        "schema": "probabilistic-replay-v1",
        "song_id": args.song_id,
        "reference_id": manifest["reference_id"],
        "ground_truth_source": (
            str(args.ground_truth)
            if args.ground_truth
            else "active_verified_manifest.validation.transitions"
        ),
        "expected_transitions": len(expected_by_cue),
        "detected_transitions": len(advances),
        "matched_transitions": len(matched_cues),
        "missed_transitions": len(missed_cues),
        "false_transitions": len(false_cues),
        "missed_cues": missed_cues,
        "false_cues": false_cues,
        "unsafe_advances": follower.metrics.unsafe_advance_count,
        "timing_error_ms": {"p50": percentile(errors, 50), "p95": percentile(errors, 95), "maximum": max(errors) if errors else None},
        "reacquisition": {"count": follower.metrics.reacquisition_count},
        "performance": follower.metrics.latency_summary(),
        "advances": advances,
    }
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
