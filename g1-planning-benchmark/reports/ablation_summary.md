# Ablation summary (v1.1 Full vs A1 / A2)

v1.1 is frozen. No gold, paraphrase, evaluator, or planner-prompt changes were made
after seeing these results. `no_validation` was **not** run. Execution-time replanning
is out of scope for this offline benchmark.

- Full: `/home/luolixin/Documents/biyesheji/g1-planning-benchmark/runs/full/full_20260821T051022Z_d81f78bf`
- A1 no_structure: `/home/luolixin/Documents/biyesheji/g1-planning-benchmark/runs/no_structure/no_structure_20260821T052009Z_6bf8d7c2`
- A2 reduced_capability_info: `/home/luolixin/Documents/biyesheji/g1-planning-benchmark/runs/reduced_capability_info/reduced_capability_info_20260821T052504Z_6e0dd3ea`

## Headline

| Condition | Task Success | Plan Validity | Latency median / P95 | All-3 / 120 |
|---|---:|---:|---:|---:|
| Full | 94.4% | 100.0% | 642 ms / 1448 ms | 113 / 120 |
| A1 no structured generation | 93.1% | 100.0% | 627 ms / 1689 ms | 111 / 120 |
| A2 reduced capability info | 48.6% | 59.2% | 1022 ms / 4536 ms | 58 / 120 |

## Primary paired tests (McNemar, instruction all-3 success, Holm over 2 tests)

| Comparison | Full only | Ablation only | Both success | Both fail | p raw | p Holm | sig. 0.05 |
|---|---:|---:|---:|---:|---:|---:|---|
| Full vs A1 | 2 | 0 | 111 | 7 | 0.5 | 0.5 | no |
| Full vs A2 | 56 | 1 | 57 | 6 | 8.049e-16 | 1.61e-15 | yes |

Clustered bootstrap 95% CIs (instruction resampling, 10000 replicates, seed 0):

- A1 − Full Task Success: [-3.6%, 0.0%]
- A2 − Full Task Success: [-55.0%, -36.7%]
- A1 − Full Plan Validity: [0.0%, 0.0%]
- A2 − Full Plan Validity: [-50.0%, -31.7%]

See `reports/ablation_structured_generation.md` and
`reports/ablation_capability_information.md` for family splits, diagnostics, and
canonical vs paraphrase.

Stop: no further ablations and no v1.1 edits.
