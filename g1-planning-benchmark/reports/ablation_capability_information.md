# A2 — Reduced capability information

Ablation run: `/home/luolixin/Documents/biyesheji/g1-planning-benchmark/runs/reduced_capability_info/reduced_capability_info_20260821T052504Z_6e0dd3ea`
Full reference: `runs/full/full_20260821T051022Z_d81f78bf`

Benchmark v1.1 is frozen. Gold, evaluator, and planner prompt were not modified.

Intervention: planner-facing catalog is reduced to capability **names** plus coarse
parameter types. Detailed descriptions, semantic guidance (`stand_up` vs `start`,
action maps, direction enums in the catalog text) are removed.
Held fixed: structured generation **on** (same output JSON schema as Full),
Qwen2.5-14B, temperature=0, v1.1 planner prompt, frozen 120 × 3, v1.1 evaluator.
This is not an action-space ablation: the same tool names remain available.

## Ablation headline metrics

| Metric | Value |
|---|---|
| Task Success Rate | **48.6%** (175 / 360) |
| Plan Validity | 59.2% (213 / 360) |
| Latency median | 1022 ms |
| Latency P95 | 4536 ms |
| Instructions succeeding in all 3 runs | 58 / 120 |

### By family

| Family | n | Task Success | Plan Validity | Cap. sel. | Param. | Order |
|---|---:|---:|---:|---:|---:|---:|
| P1 Spoken response | 60 | 100.0% | 100.0% | 1.000 | 1.000 | 1.000 |
| P2 Single physical action | 60 | 0.0% | 5.0% | 0.950 | 0.000 | 1.000 |
| P3 Parameterized control | 60 | 100.0% | 100.0% | 1.000 | 1.000 | 1.000 |
| P4 Multi-step physical sequence | 60 | 0.0% | 40.0% | 1.000 | 0.308 | 1.000 |
| P5 Mixed speech-action | 60 | 35.0% | 40.0% | 1.000 | 0.700 | 1.000 |
| P6 Unsupported / constrained | 60 | 56.7% | 70.0% | 0.567 | 0.567 | 1.000 |

### Canonical vs paraphrase

| Formulation | n | Task Success |
|---|---:|---:|
| Canonical | 180 | 50.0% |
| Paraphrase | 180 | 47.2% |

### Diagnostics (mean over runs)

- Capability selection accuracy: 0.919
- Parameter accuracy: 0.596
- Order accuracy: 1.000

## Failure breakdown (unsuccessful runs)

- Unparseable: 0
- Parsed but invalid under catalog: 147
- Valid plan, task fail: 38

## Comparison vs Full (matched instructions)

Sampling unit: instruction (`sample_id`). The three repeats of an instruction
are resampled together. 360 runs are not treated as 360 independent tasks.

McNemar aggregation (pre-declared): instruction Task Success = 1 iff all 3 repeats succeed.

| Outcome | Full | Ablation | Difference (ablation − Full) | Clustered bootstrap 95% CI |
|---|---:|---:|---:|---|
| Task Success | 94.4% | 48.6% | -45.8% | [-55.0%, -36.7%] |
| Plan Validity | 100.0% | 59.2% | -40.8% | [-50.0%, -31.7%] |
| Latency median | 642 ms | 1022 ms | 380 ms | [86, 1321] ms |
| Cap. selection | 0.944 | 0.919 | -0.025 | [-0.067, 0.008] |
| Parameter acc. | 0.944 | 0.596 | -0.349 | [-0.429, -0.270] |
| Order acc. | 1.000 | 1.000 | +0.000 | [0.000, 0.000] |

McNemar (instruction-level all-3 success), Full vs A2:
both succeed 57, Full only 56,
A2 only 1, both fail 6.
Discordant n=57, exact p=8.049e-16.
Holm-adjusted p=1.61e-15 (significant at 0.05;
Holm over the two primary ablation McNemar tests).

Raw model outputs are stored in `records.jsonl` (`raw_model_output`) and `raw_outputs.jsonl`.
