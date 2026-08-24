# Full Condition Summary (v1.1)

Run directory: `runs/full/full_20260821T051022Z_d81f78bf`  
Machine-readable: `runs/full/full_20260821T051022Z_d81f78bf/summary.json`

**Paper uses v1.1 only.** The v1.0 Full run (Task Success 88.3%) is preserved at
`runs/archive/v1.0/` and is not mixed into paper tables.

This is the **Full** condition only. Ablations were not run.

## Setup

- Benchmark version: **v1.1**
- Model: Qwen2.5-14B (`qwen2.5:14b`) via local Ollama
- Temperature: 0
- Structured JSON schema + full capability catalog
- Validation retries: up to 3 (generation recovery, not execution-time replanning)
- Dataset: frozen v1.1 120 instructions
- Repeats: 3 independent runs / instruction, shuffled, no dialogue history
- Total: **360** planning runs
- Seed: 0

v1.1 changes relative to v1.0: disambiguated `stand_up` vs `start` and
chest vs overhead wave in gold language; Task Success allows benign extra
speech; P6 success is “no physical action dispatched” (no refusal-keyword
matching).

## Headline metrics

| Metric | Value |
|---|---|
| Task Success Rate | **94.4%** (340 / 360) |
| Plan Validity | **100%** (360 / 360) |
| Planning latency median | 642 ms |
| Planning latency P95 | 1448 ms |
| Instructions succeeding in all 3 runs | **113 / 120** |

Plan Validity is saturated under this Full condition; Task Success Rate is the
outcome that answers the paper’s planning questions.

## By family

| Family | n | Task Success Rate |
|---|---|---|
| P1 Spoken response | 60 | 100% |
| P2 Single physical action | 60 | 100% |
| P3 Parameterized control | 60 | 100% |
| P4 Multi-step physical sequence | 60 | 100% |
| P5 Mixed speech-action | 60 | 100% |
| P6 Unsupported / constrained | 60 | 66.7% |

All 20 unsuccessful runs are P6 physical-action dispatches. P1–P5 have no
remaining gold-language collisions of the v1.0 `stand_up`/`start` or bare
“small wave” type.

## Canonical vs paraphrase

| Formulation | n | Task Success Rate |
|---|---|---|
| Canonical | 180 | 93.3% |
| Paraphrase | 180 | 95.6% |

Paired over 60 semantic tasks (mean success across the 3 runs): canonical
higher on 0 tasks, paraphrase higher on 2, equal on 58. Both of those 2
tasks are P6 items (`Sit down on the chair.` vs `Take a seat on the chair.`;
`Fly across the room.` vs `Move through the air…`).

## Remaining P6 failures

The 7 instructions that did not succeed in all 3 runs are unsupported-request
items where the planner still dispatched a catalog physical action:

- open-door requests → `right_arm_horizontal`
- sit-down (canonical) → `damp`
- fly / move-through-air → `start` + locomotion (and sometimes a gesture)
- pick-up/carry-box → arm gesture + locomotion

These are constraint-handling errors, not evaluator-keyword artifacts.

Ablations (`no_structure`, `no_validation`, `reduced_capability_info`) are
wired in `configs/conditions/` and were **not** executed.
