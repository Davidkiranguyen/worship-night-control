#!/bin/zsh
set -euo pipefail

project_root="${0:A:h:h}"
cd "$project_root"

echo "1/5 · Kiểm tra bộ bám, rehearsal, safety gate và service"
local-ai/.venv/bin/python -m unittest discover -s local-ai/tests -p 'test_*.py' -v

echo "2/5 · Replay seek tiến/lùi trên feature profile VERIFIED"
local-ai/.venv/bin/python scripts/replay_feature_transport.py --song-id holy-holy-holy --source-cue 20 --target-cue 15
local-ai/.venv/bin/python scripts/replay_feature_transport.py --song-id holy-holy-holy --source-cue 15 --target-cue 20
local-ai/.venv/bin/python scripts/replay_feature_transport.py --song-id friend-of-god-hq-test --source-cue 20 --target-cue 15

echo "3/5 · Benchmark fast-loop xác suất (30 giây mô phỏng)"
local-ai/.venv/bin/python scripts/benchmark_probabilistic_follower.py --simulate-seconds 30

echo "4/5 · Kiểm tra mã giao diện"
npm run lint

echo "5/5 · Build và kiểm tra Operator/Audience"
npm test

echo "Auto Worship verification hoàn tất. Rehearsal holdout thật vẫn là điều kiện bắt buộc trước live."
