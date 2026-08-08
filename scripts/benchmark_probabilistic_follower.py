#!/usr/bin/env python3
"""Benchmark only the vectorized fast Bayesian follower update.

The default simulates five minutes at the 80-ms service cadence and reports
the four requested bank sizes.  Capture, UI, ASR, Gemma and disk I/O are not
included in the timing measurement.
"""

from __future__ import annotations

import argparse
import json
import resource
import sys
import time
from dataclasses import dataclass
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "local-ai"))

from flow_graph import FlowGraph
from follower_types import LiveFrameFeature
from music_follower import AudioFeatureConfig, AudioFeatures, CueMarker, ReferenceProfile
from probabilistic_config import ProbabilisticFollowerConfig
from probabilistic_follower import ProbabilisticFollower
from reference_feature_bank import ReferenceEntry, ReferenceFeatureBank


@dataclass(frozen=True)
class Cue:
    song_id: str
    frame_index: int
    section_id: str
    cue_uid: str


class Catalog:
    song_order = ["benchmark-song"]

    def __init__(self, sequence: list[Cue]) -> None:
        self._sequence = sequence

    def sequence(self, song_id: str) -> list[Cue]:
        assert song_id == "benchmark-song"
        return self._sequence


def fixture() -> tuple[ReferenceFeatureBank, FlowGraph, ReferenceProfile]:
    rng = np.random.default_rng(1024)
    frames = 1440
    chroma = rng.random((frames, 12), dtype=np.float64)
    chroma /= np.linalg.norm(chroma, axis=1, keepdims=True)
    config = AudioFeatureConfig()
    features = AudioFeatures(
        chroma=chroma,
        onset=rng.random(frames),
        energy=rng.random(frames),
        rms=np.full(frames, 0.025),
        sample_rate=config.sample_rate,
        frame_length=config.frame_length,
        hop_length=config.hop_length,
    )
    starts = [0, 288, 576, 864, 1152]
    cues = tuple(CueMarker(f"benchmark-song:{index}", frame_index=start) for index, start in enumerate(starts))
    profile = ReferenceProfile(features=features, cues=cues, feature_config=config, profile_id="benchmark")
    sequence = [
        Cue("benchmark-song", index, f"section-{index}", cue.cue_id)
        for index, cue in enumerate(cues)
    ]
    catalog = Catalog(sequence)
    manifest = {
        "reference_id": "benchmark",
        "status": "VERIFIED",
        "quality": {"identity_trust": 0.9, "timing_trust": 0.9, "cue_trust": 0.9},
    }
    bank = ReferenceFeatureBank.from_profiles(
        [ReferenceEntry("benchmark-song", "benchmark", manifest, profile)], catalog=catalog
    )
    return bank, FlowGraph.from_catalog(catalog, bank), profile


def rss_megabytes() -> float:
    value = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    # Darwin reports bytes; Linux reports KiB.
    return round(value / (1024 * 1024) if sys.platform == "darwin" else value / 1024, 2)


def run_bank(size: int, updates: int, bank: ReferenceFeatureBank, graph: FlowGraph, profile: ReferenceProfile) -> dict[str, object]:
    follower = ProbabilisticFollower(
        bank,
        graph,
        config=ProbabilisticFollowerConfig(
            particle_count=size,
            max_particle_count=max(8192, size),
            random_seed=1000 + size,
        ),
    )
    follower.initialize_known_setlist(song_key="benchmark-song", current_cue_uid="benchmark-song:0")
    started = time.perf_counter()
    for index in range(updates):
        frame = (index * 3) % len(profile.features)
        follower.update_live_feature(
            LiveFrameFeature(
                timestamp_monotonic=index * 0.08,
                chroma=profile.features.chroma[frame].astype(np.float32),
                onset=float(profile.features.onset[frame]),
                energy=float(profile.features.energy[frame]),
                rms=0.025,
                clipped=False,
                silence_probability=0.0,
                noise_probability=0.05,
            ),
            safety_context={},
        )
    elapsed = time.perf_counter() - started
    latency = follower.metrics.latency_summary()
    raw_latencies = tuple(follower.metrics.latencies_ms)
    return {
        "particle_count": size,
        "updates": updates,
        "update_p50_ms": latency["p50"],
        "update_p95_ms": latency["p95"],
        "update_p99_ms": latency["p99"],
        "maximum_latency_ms": latency["max"],
        "memory_rss_mb": rss_megabytes(),
        "effective_throughput_updates_per_second": round(updates / max(elapsed, 1e-9), 1),
        "deadline_misses_over_80ms": sum(value > 80.0 for value in raw_latencies),
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--simulate-seconds", type=float, default=300.0)
    args = parser.parse_args()
    if args.simulate_seconds <= 0:
        raise SystemExit("--simulate-seconds must be positive")
    updates = round(args.simulate_seconds / 0.08)
    bank, graph, profile = fixture()
    report = {
        "schema": "probabilistic-follower-benchmark-v1",
        "simulated_seconds": args.simulate_seconds,
        "fast_update_only": True,
        "results": [run_bank(size, updates, bank, graph, profile) for size in (2048, 4096, 8192, 16384)],
    }
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

