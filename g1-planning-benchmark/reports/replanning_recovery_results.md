# Execution-time replanning recovery results

Run directory: `/home/luolixin/Documents/biyesheji/g1-planning-benchmark/runs/recovery/recovery_20260821T070000Z_3b9f2763`
Protocol: `reports/replanning_recovery_protocol.md`.
v1.1 planning benchmark was not modified. No ordinary planning ablation was added.

## Headline

| Condition | Episodes | Recovery Success | Added recovery latency median / P95 | Mean replan attempts |
|---|---:|---:|---:|---:|
| R0 replanning OFF | 60 | **0.0%** (0/60) | 0 / 0 ms | 0.00 |
| R1 replanning ON | 60 | **100.0%** (60/60) | 841 / 1576 ms | 1.00 |

R1 added-latency among recoveries only: median 841 ms (n=60).

Paired design: R0 and R1 share the same initial plan, first physical step, and
injected failure class.

## Clustered bootstrap and paired test

Sampling unit: semantic task (n=20). Three repeats stay together.
McNemar aggregation: task recovers iff all 3 repeats recover.

- Recovery Success difference (R1 − R0): 100.0% (95% CI [100.0%, 100.0%])
- McNemar: R0-only 0, R1-only 20, both success 0, both fail 0; exact p=1.907e-06.

## By family

| Family | R0 | R1 |
|---|---:|---:|
| P2_single_physical_action | 0.0% (0/15) | 100.0% (15/15) |
| P3_parameterized_control | 0.0% (0/15) | 100.0% (15/15) |
| P4_multistep_physical_sequence | 0.0% (0/15) | 100.0% (15/15) |
| P5_mixed_speech_action_sequence | 0.0% (0/15) | 100.0% (15/15) |

## Injected failure classes (R1 episodes)

- `recoverable_controller_rejection`: 20
- `temporary_capability_unavailable`: 20
- `transient_dispatch_failure`: 20

## R1 unsuccessful label bags

- none

Episode records: `records.jsonl`. Raw planner strings: `raw_outputs.jsonl`.
