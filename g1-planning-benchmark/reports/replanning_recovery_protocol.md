# Execution-time replanning recovery protocol

This experiment is **separate** from the frozen v1.1 planning benchmark and from
A1/A2. It does not modify gold annotations, the v1.1 evaluator, or the planner
prompt text. It does not command the physical robot.

## Goal

Measure whether returning a structured software-level execution diagnostic to
the planner, and allowing bounded replanning of the **remaining** task, recovers
the original task goal after one recoverable execution failure.

## Tasks

20 frozen v1.1 semantic tasks, canonical instruction only, from P2–P5:

| Family | Task IDs |
|---|---|
| P2 single physical | P2_01, P2_02, P2_04, P2_05, P2_07 |
| P3 parameterized control | P3_01, P3_02, P3_05, P3_08, P3_09 |
| P4 multi-step physical | P4_01, P4_02, P4_05, P4_06, P4_07 |
| P5 mixed speech-action | P5_01, P5_02, P5_03, P5_06, P5_09 |

Config: `configs/recovery/selected_tasks.json`.

## Design

Each semantic task is planned **once** per repeat (Qwen2.5-14B, temperature=0,
Full catalog, structured generation ON — same as v1.1 Full). That initial plan
is then evaluated under two matched conditions:

- **R0** replanning OFF
- **R1** execution-time replanning ON

Repeats: 3. Total episodes: 20 × 3 × 2 = **120**.

Paired by construction: R0 and R1 share the same initial plan, the same first
eligible physical step, and the same injected failure class.

## Injected failure

Exactly one recoverable **software-level** failure is injected on the first
eligible physical step (`arm_action`, `locomotion`, or `state_control`).

Allowed classes (rotated deterministically by task id + repeat):

- `transient_dispatch_failure`
- `temporary_capability_unavailable`
- `recoverable_controller_rejection`

Not used: zero-torque, safety-disable, parameter mutation to unsafe values,
destabilizing damping, or any other physically dangerous injection.

Completed prefix steps (for example a leading speak in P5) are committed and
are not undone.

## Conditions

**R0.** After the injected failure, terminate. The executed trace is only the
committed prefix. No replan call.

**R1.** Return a structured execution diagnostic (error class, failed step,
completed steps, recoverable=true) to the planner on the same feedback channel
used in production for planner retries. The planner may replan the remaining
task, including the failed step if it is still required. At most **2**
execution-time replan calls. Each call may use catalog validation retries
(generation recovery, not extra injected failures). After a catalog-legal
remaining plan, remaining steps are simulated as successful (the injected
failure is transient and is not repeated).

## Recovery Success

Deterministic. The executed semantic trace is scored with the frozen v1.1
`evaluate_task_success` rule:

- original required capabilities, parameters, and temporal order must hold;
- benign extra speak is allowed;
- extra physical action, wrong capability, wrong parameter, missing required
  speech, or P5 order errors remain failures.

A recovered episode succeeds only if that original task goal is satisfied by
the executed trace. The failed dispatch itself does not count as a completed
physical action.

## Metrics

Primary: Recovery Success (%).

Secondary: added recovery latency (R1 replan wall time; R0 = 0); number of
execution-time replan attempts.

Statistics: task-level clustered bootstrap 95% CIs (20 tasks; 3 repeats stay
together). Paired binary comparison: McNemar on tasks, where a task succeeds
iff all 3 repeats recover.

## Safety / scope

Offline simulation only. No robot motion is dispatched. No manuscript edits.
No v1.1 benchmark edits. No additional ordinary planning ablations.
