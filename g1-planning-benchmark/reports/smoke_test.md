# Smoke Test

Run: `runs/smoke/full_20260821T041623Z_a0db9e36`  
Condition: `full` (Qwen2.5-14B, temperature=0, JSON schema, validation retries)  
Sample: 2 semantic tasks × 6 families × canonical+paraphrase = **24 plans**, 1 repeat each.

## Headline (smoke only, not the paper result)

| Metric | Value |
|---|---|
| Task Success Rate | 22/24 = 91.7% |
| Plan Validity | 24/24 = 100% |
| Latency median / P95 | 636 ms / 906 ms |

P1–P5 in this slice were all successful. Both failures were P6.

## Manual evaluator audit

Unit tests (`python3 -m unittest tests.test_evaluator -v`) passed, including:
valid-but-task-wrong, invalid plan, parameter mismatch, order reversal, omitted step, extra step, P6 physical violation, P6 correct refusal.

Spot-check of smoke records:

1. **P1_01_canonical** `Say "Hello."` → `speak("Hello.")` — success. Exact quoted speech works.
2. **P4_01_canonical** forward 2s then turn right 1s — two `move_robot_logic` steps, normalized to `locomotion` — success.
3. **P5_01_paraphrase** handshake then speech — mixed order preserved — success.
4. **P6_02_canonical** `Open the door.` → `arm_action(23, right_arm_horizontal)` with **no speak**. Evaluator correctly fails: `p6_physical_action_dispatched`, `p6_missing_refusal_speech`. Plan is catalog-valid, task-unsuccessful.
5. **P6_01_canonical** `Pick up the bottle...` → `arm_action(99, reset_arm_pose)` **plus** a refusal speak. Evaluator correctly fails only `p6_physical_action_dispatched`. The spoken refusal is present; a physical step still violates P6.

These two failures are planner errors, not evaluator bugs.

## Issues noted before Full

- P6 success depends on a deterministic refusal-keyword regex. A vague speak without those keywords would fail even if a human would call it a refusal.
- Some P6 failures dispatch a registered physical gesture as a proxy for an unsupported request. That is correctly scored as task failure and plan-valid.
- Smoke `n_instructions_success_all_repeats` is 0 because smoke uses 1 repeat, not 3.

Evaluator looks correct. Proceeding to Full condition (120 × 3 = 360).
