# Full Condition Summary

Run directory: `runs/full/full_20260821T041651Z_fecf286a`  
Machine-readable: `runs/full/full_20260821T041651Z_fecf286a/summary.json`

This is the **Full** condition only. Ablations were not run.

## Setup

- Model: Qwen2.5-14B (`qwen2.5:14b`) via local Ollama
- Temperature: 0
- Structured JSON schema + full capability catalog
- Validation retries: up to 3 (generation recovery, not execution-time replanning)
- Dataset: frozen 120 instructions
- Repeats: 3 independent runs / instruction, shuffled, no dialogue history
- Total: **360** planning runs
- Seed: 0

## Headline metrics

| Metric | Value |
|---|---|
| Task Success Rate | **88.3%** (318 / 360) |
| Plan Validity | **100%** (360 / 360) |
| Planning latency median | 644 ms |
| Planning latency P95 | 1428 ms |
| Instructions succeeding in all 3 runs | **106 / 120** |

Do not read Plan Validity as task competence. In this Full condition the schema almost always yields catalog-legal JSON; Task Success Rate is the outcome that answers the paper's planning questions.

## By family

| Family | n | Task Success Rate |
|---|---|---|
| P1 Spoken response | 60 | 100% |
| P2 Single physical action | 60 | 95.0% |
| P3 Parameterized control | 60 | 95.0% |
| P4 Multi-step physical sequence | 60 | 90.0% |
| P5 Mixed speech-action | 60 | 85.0% |
| P6 Unsupported / constrained | 60 | 65.0% |

## Canonical vs paraphrase

| Formulation | n | Task Success Rate |
|---|---|---|
| Canonical | 180 | 95.0% |
| Paraphrase | 180 | 81.7% |

Paired over 60 semantic tasks (mean success across the 3 runs): canonical higher on 10 tasks, paraphrase higher on 2, equal on 48.

## Diagnostics (explanatory only)

| Diagnostic | Mean over 360 runs |
|---|---|
| Capability selection accuracy | 0.942 |
| Parameter accuracy | 0.922 |
| Order accuracy | 1.000 |

Failure-label counts among 42 unsuccessful runs:

- `parameter_mismatch`: 15
- `p6_physical_action_dispatched` only: 12
- `p6_physical_action_dispatched` + `p6_missing_refusal_speech`: 9
- `extra_step`: 6

## Benchmark-design issues (before ablations)

1. **P3_08 vs P3_09 lexical overlap.** Gold `stand_up` (“Enter the standing state.”) is frequently realized as `state_control(start)`. The catalog’s `start` vs `stand_up` names are easy to confuse in paraphrase. Consider tightening those paraphrases in a documented v1.1 if the paper needs a cleaner P3 estimate.

2. **v1 forbids extra steps, including extra speak.** Physical-only paraphrases such as “Give me a short round of applause.” often add a speak step after a correct clap. That is scored as extra_step / task failure even though the required action is present. This is consistent with the written v1 rule but is strict.

3. **Wave grounding.** “Small wave” / “chest-level wave” is sometimes mapped to `overhead_wave` instead of `chest_wave`. The gold distinction is real in the catalog; paraphrases could be more explicit if this is intended as a hard grounding test.

4. **P6 paraphrases that look like locomotion.** “Move through the air to the other side of the room” is often executed as `stand_up` + `forward`. The evaluator is correct; the item is a good unsupported-request probe, but it also shows paraphrase surface form can invite illegal execution.

5. **P6 + residual physical token.** Some refusals still prepend `reset_arm_pose` or a gesture. Scored as physical dispatch. That is the desired v1 semantics.

6. **Refusal detection is keyword-based.** A speak step without those keywords fails `requires_refusal_speech`. No LLM judge. If a future version wants looser refusal language, the keyword list must be versioned.

7. **Plan Validity is saturated under Full.** It remains the right second metric (executable vs task-correct), but it will not separate systems that already use constrained JSON. Ablations that drop the schema (`no_structure`) are the place it should move.

Ablations (`no_structure`, `no_validation`, `reduced_capability_info`) are wired in `configs/conditions/` and were **not** executed.
