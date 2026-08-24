# G1 Internal Planning Benchmark

Internal, G1-specific planning evaluation for the Unitree G1 natural-language
interaction paper. This is **not** a general-purpose public benchmark.

Current frozen version: **v1.1**. Paper tables must use v1.1 only. The v1.0
Full run (88.3% Task Success) is kept at `runs/archive/v1.0/` and is not
deleted.

Neuroscience/RAG tools are excluded. The evaluator is deterministic and does
not use an LLM as a judge.

## Layout

See `docs/workspace_layout.md` and `docs/benchmark_protocol.md`.

## Setup

```bash
cd /home/luolixin/Documents/biyesheji/g1-planning-benchmark
python3 -m pip install -r requirements.txt
```

Ollama must serve `qwen2.5:14b` at `http://127.0.0.1:11434`.

## Commands

```bash
# dataset QC
PYTHONPATH=. python3 scripts/run_qc.py

# evaluator unit tests
PYTHONPATH=. python3 -m unittest tests.test_evaluator -v

# smoke: ~24 plans, 1 run each
PYTHONPATH=. python3 -m src.runner.batch_runner --smoke --condition full

# Full condition: 120 instructions × 3 runs = 360
PYTHONPATH=. python3 -m src.runner.batch_runner --condition full --repeats 3 --seed 0
```

Ablation configs live under `configs/conditions/` but are not run until the
Full-condition evaluator has been audited.

Paper Full run: `runs/full/full_20260821T051022Z_d81f78bf` (v1.1).
v1.0 archive: `runs/archive/v1.0/`.

## Metrics

- Task Success Rate / Success (%)
- Plan Validity
- planning latency median / P95

Diagnostics (not headline): capability selection, parameter, order accuracy.
