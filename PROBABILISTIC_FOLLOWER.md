# Continuous Bayesian Multi-Hypothesis Follower

`probabilistic_multi_hypothesis` is the default local Auto Worship mode. It
keeps the existing `legacy_reference` follower as an explicit diagnostic option, rehearsal validation,
operator lease, Audience painted ACK, manual slide controls and Emergency Stop.

## Run

Start the production mode with the normal local service command:

```bash
cd "/Users/bachtieuthuan233998gmail.com/Documents/Worship night/worship-night-control"
./scripts/start-auto-worship.sh
```

The M5 Pro production launcher uses 8,192 particles, a 40 ms local score poll
and a 160 ms whole-song update. Every fast update uses in-memory, vectorized
arrays; it does not call a language model, ASR, subprocess, network API, or
read a reference file.

To return to the existing follower:

```bash
AUTO_WORSHIP_FOLLOWER_MODE=legacy_reference \
WORSHIP_TIMING_MODE=music-reference \
./scripts/start-auto-worship.sh
```

`AUTO_WORSHIP_FOLLOWER_MODE=manual` leaves the manual presentation controls
available and does not issue particle-follower slide commands.

If probabilistic initialization cannot load compatible active references, the
service records the error, stops Auto and enters `manual`; it never silently
enables another automatic follower.

## Safety contract

The posterior proposes position only. A slide advances only after the existing
engine fence and the new deterministic gate agree on all of these conditions:

- next cue probability is at least 0.86;
- position uncertainty is at most 0.85 s;
- the winning cue leads the nearest competing cue by at least 0.12;
- the exact `(current cue, next cue)` hypothesis remains stable for the engine dwell window;
- follower state is exactly `TRACKING`;
- the flow graph permits exactly the pre-armed next cue;
- boundary evidence is present;
- the Operator lease is valid;
- Audience has a fresh painted/visible ACK for the displayed cue;
- no command is pending and Emergency Stop is not active;
- the current reference is `VERIFIED`, scorable, and has usable timing/cue trust.

Anything ambiguous produces `HOLD`, `REACQUIRE`, or `MANUAL_REQUIRED` rather
than a speculative slide transition. Gemma performs full structured reasoning
over bounded rich telemetry and a pre-vetted whole-score cue beam. It predicts
direction, transition readiness and the next likely cue, and may support a
forward/backward relocation only when Global DTW and the Bayesian posterior
already agree. It cannot write posterior state or issue a slide command. Qwen
is semantic evidence only, yields compute while the reference lock is strong,
and cannot write posterior state or issue a slide command.

The scheduler keeps only the newest background packet to avoid stale backlog;
this does not reduce the model response to a classifier token. Transport work
has priority, exact revision/epoch/cue/audio-age fences, and a larger generation
budget. Rolling background and transport p50/p95 are exposed in status. Neither
path blocks the millisecond DTW/Bayes update loop.

## Local API

The normal status endpoint includes `score_follower` telemetry. These additive
endpoints are also available:

```bash
curl -sS http://127.0.0.1:8766/auto-worship/follower-snapshot
curl -sS -X POST http://127.0.0.1:8766/auto-worship/follower-mode \
  -H 'Content-Type: application/json' \
  -d '{"mode":"probabilistic_multi_hypothesis"}'
curl -sS -X POST http://127.0.0.1:8766/auto-worship/reacquire \
  -H 'Content-Type: application/json' -d '{}'
curl -sS -X POST http://127.0.0.1:8766/auto-worship/reset-probabilistic-follower \
  -H 'Content-Type: application/json' -d '{}'
```

The Operator dashboard shows follower state, current posterior cue, next-cue
probability/ETA, uncertainty, particle count, ESS, alternatives, audio
reliability, safety action and update percentiles when this mode is active.

## Validation and benchmark

Run the focused Python suite:

```bash
local-ai/.venv/bin/python -m unittest discover -s local-ai/tests -p 'test_*.py'
```

Run the complete local verification (Python suite, short benchmark, lint,
production build and Operator/Audience render tests):

```bash
./scripts/test-auto-worship.sh
```

Run the five-minute simulated fast-loop benchmark:

```bash
local-ai/.venv/bin/python scripts/benchmark_probabilistic_follower.py
```

Replay a legal, mono, 16-bit, 16 kHz live WAV against an active reference:

```bash
local-ai/.venv/bin/python scripts/replay_probabilistic_reference.py \
  /path/to/live-take.wav --song-id holy-holy-holy \
  --ground-truth /path/to/cues.json
```

The replay command is diagnostic and does not connect to the presentation
controller or advance Audience slides.

Optional offline WAV augmentation writes variants to a separate directory and
refuses to overwrite originals:

```bash
local-ai/.venv/bin/python scripts/augment_music_reference.py \
  /path/to/reference.wav --output-dir /path/to/reference-augmentations
```

Synthetic results and benchmarks establish implementation behavior and timing
only. They do not validate a new worship arrangement or prove live-show
readiness; a real independent rehearsal/holdout is still required before Auto
actuation.
