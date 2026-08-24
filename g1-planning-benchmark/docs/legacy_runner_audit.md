# Audit of the previous planning-only evaluation script

The uploaded previous runner is useful as a reference for:
- Ollama request structure;
- temperature=0 inference;
- JSON output handling;
- action-ID mapping;
- offline planning-only execution;
- JSONL logging pattern.

It should **not** be reused as the benchmark evaluator without refactoring.

## Required changes

### 1. Remove out-of-scope tools

The old catalog includes:
- `ask_lab_assistant`
- `normalize_neuro_query`

These belong to the previous neuroscience/RAG system and must not enter the
pure-HRI paper benchmark.

### 2. Separate "planner returned a valid object" from "task success"

The old script increments success when `plan_result.status == "ok"`.
That status means the response survived parsing/validation; it does not prove
that the generated plan satisfies the benchmark task.

The new benchmark requires an independent semantic evaluator.

### 3. Remove the universal speak-step requirement

The old validator rejects every plan without a speak step.
That makes physical-only tasks invalid by construction.

The new benchmark must allow:
- speech-only;
- physical-only;
- mixed speech-action plans.

### 4. Separate pre-execution regeneration from execution-time replanning

The old `PlannerEngine.plan()` retries after parsing/validation failure.
That is generation/validation recovery.

Execution-time replanning is a different mechanism and must be evaluated
separately in the final ablation/recovery experiment.

### 5. Align schema and validator

The old `move_robot_logic` registry requires fields that are not enforced
consistently by the planner schema/validator.

The new project needs one capability catalog as the source of truth for:
- planner-facing definitions;
- output normalization;
- validation;
- evaluation.

### 6. Preserve raw outputs and attempt traces

For every run save:
- raw model response;
- parsed plan;
- normalized semantic plan;
- validation outcome;
- attempt count;
- validation error(s);
- planning latency per attempt;
- total latency;
- model/config hash;
- benchmark sample ID.

### 7. Keep planner and evaluator separate

The evaluator must not use the same LLM to judge its own output.
Where possible, scoring should be deterministic from the task specification and
capability catalog.
