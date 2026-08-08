#!/usr/bin/env python3
"""Exercise the real Gemma coordinator on one fenced backward transport beam."""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "local-ai"))

from service import GemmaCoordinator, discover_gemma_model  # noqa: E402


class BenchmarkEngine:
    def snapshot(self) -> dict[str, Any]:
        return {"fusion": {"music_reacquisition": None}}


def main() -> int:
    model_path = discover_gemma_model()
    if model_path is None:
        print(json.dumps({"ok": False, "error": "Gemma model not found"}))
        return 2
    coordinator = GemmaCoordinator(  # type: ignore[arg-type]
        BenchmarkEngine(),
        model_path,
        disabled=False,
    )
    offer = {
        "schema": "worship-gemma-transport-offer-v3",
        "transport_id": "benchmark-backward-20-to-15",
        "reference_id": "ref-benchmark",
        "song_id": "holy-holy-holy",
        "source_frame": 20,
        "sync_revision": 17,
        "capture_epoch": 23,
        "audio_time": 42.0,
        "local": {
            "status": "JUMP_REJECTED",
            "current_cue_uid": "holy-holy-holy:20",
            "confidence": 0.51,
            "margin": 0.01,
        },
        "bayesian": {
            "state": "TRACKING",
            "cue_uid": "holy-holy-holy:15",
            "confidence": 0.96,
            "margin": 0.35,
            "uncertainty_seconds": 0.24,
            "match_quality": 0.91,
        },
        "candidates": [
            {
                "candidate_id": "holy-holy-holy:15",
                "cue_uid": "holy-holy-holy:15",
                "frame_index": 15,
                "section": "Verse",
                "occurrence": 2,
                "direction": "backward",
                "distance": 5,
                "dtw_cost": 0.02,
                "dtw_margin": 0.10,
                "dtw_confidence": 0.96,
                "reference_frame": 5_100,
            },
            {
                "candidate_id": "holy-holy-holy:20",
                "cue_uid": "holy-holy-holy:20",
                "frame_index": 20,
                "section": "Chorus",
                "occurrence": 3,
                "direction": "stationary",
                "distance": 0,
                "dtw_cost": 0.09,
                "dtw_margin": 0.0,
                "dtw_confidence": 0.54,
                "reference_frame": 6_900,
            },
        ],
    }
    started = time.perf_counter()
    try:
        coordinator._route_music_transport(offer)  # noqa: SLF001 - benchmark harness
        advisory = coordinator.last_transport_advisory
        report = {
            "schema": "gemma-transport-coordinator-benchmark-v1",
            "ok": bool(
                advisory
                and advisory.get("action") == "prepare_recovery"
                and advisory.get("candidate_id") == "holy-holy-holy:15"
                and advisory.get("authority") == "CONSENSUS_SUPPORT_ONLY"
            ),
            "wall_ms": round((time.perf_counter() - started) * 1000, 3),
            "state": coordinator.state,
            "last_error": coordinator.last_error,
            "advisory": advisory,
        }
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 0 if report["ok"] else 1
    finally:
        coordinator.stop()


if __name__ == "__main__":
    raise SystemExit(main())
