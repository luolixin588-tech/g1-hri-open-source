# Workspace Layout

Use a new repository, separate from both the paper and the external benchmark.

Recommended path:

`/home/luolixin/Documents/biyesheji/g1-planning-benchmark`

Structure:

```text
g1-planning-benchmark/
├── README.md
├── configs/
│   ├── capability_catalog.json
│   └── conditions/
│       ├── full.json
│       ├── no_structure.json
│       ├── no_validation.json
│       └── reduced_capability_info.json
├── data/
│   ├── semantic_tasks.jsonl
│   └── instructions_120.jsonl
├── schemas/
│   └── task_spec.schema.json
├── src/
│   ├── runner/
│   │   ├── planner_runner.py
│   │   └── batch_runner.py
│   ├── adapters/
│   │   ├── production_plan_adapter.py
│   │   └── semantic_normalizer.py
│   ├── evaluator/
│   │   ├── plan_validator.py
│   │   ├── task_success.py
│   │   └── diagnostics.py
│   └── analysis/
│       ├── summarize_results.py
│       └── statistics.py
├── tests/
├── runs/
│   ├── full/
│   ├── smoke/
│   └── archive/
│       └── v1.0/
├── reports/
├── docs/
│   ├── benchmark_protocol.md
│   └── legacy_runner_audit.md
└── legacy/
    └── old_planning_only_runner.py
```

## Repository separation

- `humanoid-g1-natural-language-paper/`
  - manuscript only;
  - receives final tables/figures/results summaries.

- `g1-planning-benchmark/`
  - internal G1 planning benchmark;
  - contains dataset, runner, evaluator, ablations, analysis.

- `external_benchmarks/rei_bench_feasibility/`
  - external benchmark only;
  - keep third-party source and dependencies isolated.

Do not install third-party benchmark code inside the paper repository.

## Source-of-truth rule

`configs/capability_catalog.json` is the benchmark's semantic capability source
of truth.

Production-runtime adapters may translate:
- locomotion;
- state_control

to the existing `move_robot_logic` tool, but the evaluator scores the
paper-facing semantic capability classes.

Do not copy the old neuroscience/RAG capability catalog into the new benchmark.
