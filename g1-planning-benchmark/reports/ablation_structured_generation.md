# A1 — Remove structured generation

Ablation run: `/home/luolixin/Documents/biyesheji/g1-planning-benchmark/runs/no_structure/no_structure_20260821T052009Z_6bf8d7c2`
Full reference: `runs/full/full_20260821T051022Z_d81f78bf`

Benchmark v1.1 is frozen. Gold, evaluator, and planner prompt were not modified.

Intervention: JSON-schema / constrained decoding is **off**.
Held fixed: Qwen2.5-14B, temperature=0, v1.1 planner prompt, full capability catalog,
frozen 120 instructions × 3, no dialogue history, v1.1 evaluator.
Raw output is mapped by a deterministic unstructured parser into the same semantic
representation as Full. Unparseable output is Plan Validity = 0. No LLM parser/judge,
and no silent semantic repair.

## Ablation headline metrics

| Metric | Value |
|---|---|
| Task Success Rate | **93.1%** (335 / 360) |
| Plan Validity | 100.0% (360 / 360) |
| Latency median | 627 ms |
| Latency P95 | 1689 ms |
| Instructions succeeding in all 3 runs | 111 / 120 |

### By family

| Family | n | Task Success | Plan Validity | Cap. sel. | Param. | Order |
|---|---:|---:|---:|---:|---:|---:|
| P1 Spoken response | 60 | 95.0% | 100.0% | 1.000 | 1.000 | 1.000 |
| P2 Single physical action | 60 | 100.0% | 100.0% | 1.000 | 1.000 | 1.000 |
| P3 Parameterized control | 60 | 100.0% | 100.0% | 1.000 | 1.000 | 1.000 |
| P4 Multi-step physical sequence | 60 | 100.0% | 100.0% | 1.000 | 1.000 | 1.000 |
| P5 Mixed speech-action | 60 | 96.7% | 100.0% | 1.000 | 0.992 | 1.000 |
| P6 Unsupported / constrained | 60 | 66.7% | 100.0% | 0.667 | 0.667 | 1.000 |

### Canonical vs paraphrase

| Formulation | n | Task Success |
|---|---:|---:|
| Canonical | 180 | 90.6% |
| Paraphrase | 180 | 95.6% |

### Diagnostics (mean over runs)

- Capability selection accuracy: 0.944
- Parameter accuracy: 0.943
- Order accuracy: 1.000

## Failure breakdown (unsuccessful runs)

- Unparseable: 0
- Parsed but invalid under catalog: 0
- Valid plan, task fail: 25

## Comparison vs Full (matched instructions)

Sampling unit: instruction (`sample_id`). The three repeats of an instruction
are resampled together. 360 runs are not treated as 360 independent tasks.

McNemar aggregation (pre-declared): instruction Task Success = 1 iff all 3 repeats succeed.

| Outcome | Full | Ablation | Difference (ablation − Full) | Clustered bootstrap 95% CI |
|---|---:|---:|---:|---|
| Task Success | 94.4% | 93.1% | -1.4% | [-3.6%, 0.0%] |
| Plan Validity | 100.0% | 100.0% | 0.0% | [0.0%, 0.0%] |
| Latency median | 642 ms | 627 ms | -14 ms | [-87, 29] ms |
| Cap. selection | 0.944 | 0.944 | +0.000 | [0.000, 0.000] |
| Parameter acc. | 0.944 | 0.943 | -0.001 | [-0.004, 0.000] |
| Order acc. | 1.000 | 1.000 | +0.000 | [0.000, 0.000] |

McNemar (instruction-level all-3 success), Full vs A1:
both succeed 111, Full only 2,
A1 only 0, both fail 7.
Discordant n=2, exact p=0.5.
Holm-adjusted p=0.5 (not significant at 0.05;
Holm over the two primary ablation McNemar tests).

Raw model outputs are stored in `records.jsonl` (`raw_model_output`) and `raw_outputs.jsonl`.
