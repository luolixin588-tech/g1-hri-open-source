from __future__ import annotations

import argparse
import json
import random
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from src.adapters.production_plan_adapter import parse_production_plan
from src.adapters.semantic_normalizer import normalize_steps
from src.catalog import (
    BENCHMARK_VERSION,
    build_planner_json_schema,
    build_planner_tool_catalog,
    load_catalog,
    planner_prompt,
)
from src.evaluator.diagnostics import compute_diagnostics
from src.evaluator.plan_validator import validate_production_then_semantic
from src.evaluator.task_success import evaluate_task_success
from src.io_utils import read_jsonl, write_json, write_jsonl
from src.paths import CONFIG_DIR, INSTRUCTIONS_PATH, RUNS_DIR
from src.runner.planner_runner import PlannerRunner


def load_condition(name: str) -> Dict[str, Any]:
    path = CONFIG_DIR / "conditions" / f"{name}.json"
    with path.open(encoding="utf-8") as f:
        return json.load(f)


def select_smoke_samples(instructions: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Two semantic tasks per family, both formulations when present (~24)."""
    by_family: Dict[str, List[str]] = {}
    for row in instructions:
        fam = row["family"]
        tid = row["semantic_task_id"]
        by_family.setdefault(fam, [])
        if tid not in by_family[fam]:
            by_family[fam].append(tid)
    wanted = set()
    for fam, tids in by_family.items():
        for tid in tids[:2]:
            wanted.add(tid)
    return [row for row in instructions if row["semantic_task_id"] in wanted]


def _stamp() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def evaluate_offline_plan(task: Dict[str, Any], raw: Any) -> Dict[str, Any]:
    production, parse_errors = parse_production_plan(raw)
    semantic, norm_errors = (None, [])
    if production is not None:
        semantic, norm_errors = normalize_steps(production)
    validity = validate_production_then_semantic(
        production, semantic, parse_errors + norm_errors
    )
    success = evaluate_task_success(task, semantic, validity["valid"])
    diag = compute_diagnostics(task, semantic)
    return {
        "parsed_production_plan": production,
        "normalized_semantic_plan": semantic,
        "validity": validity,
        "task_success": success,
        "diagnostics": diag,
    }


def run_batch(
    condition_name: str = "full",
    n_repeats: int = 3,
    smoke: bool = False,
    seed: int = 0,
    ollama_url: str = "http://127.0.0.1:11434/api/chat",
    limit: Optional[int] = None,
) -> Path:
    condition = load_condition(condition_name)
    catalog = load_catalog()
    tool_catalog = build_planner_tool_catalog(
        catalog, reduced=bool(condition.get("reduced_capability_info"))
    )
    schema = (
        build_planner_json_schema(catalog) if condition.get("use_json_schema") else None
    )
    instructions = read_jsonl(INSTRUCTIONS_PATH)
    if smoke:
        instructions = select_smoke_samples(instructions)
        n_repeats = 1
    if limit is not None:
        instructions = instructions[:limit]

    jobs = []
    for row in instructions:
        for r in range(n_repeats):
            jobs.append((row, r))
    rng = random.Random(seed)
    rng.shuffle(jobs)

    run_id = f"{condition_name}_{_stamp()}_{uuid.uuid4().hex[:8]}"
    out_dir = RUNS_DIR / ("smoke" if smoke else condition_name) / run_id
    out_dir.mkdir(parents=True, exist_ok=True)
    records_path = out_dir / "records.jsonl"

    runner = PlannerRunner(
        ollama_url=ollama_url,
        model=condition["model"],
        planner_prompt=planner_prompt(),
    )
    records: List[Dict[str, Any]] = []
    print(
        f"run_id={run_id} condition={condition_name} n_jobs={len(jobs)} "
        f"smoke={smoke} model={condition['model']}",
        flush=True,
    )
    for i, (sample, repeat_idx) in enumerate(jobs, 1):
        plan = runner.plan(
            user_prompt=sample["instruction"],
            tool_catalog=tool_catalog,
            json_schema=schema,
            max_attempts=int(condition.get("max_attempts", 1)),
            use_validation_retries=bool(condition.get("use_validation_retries")),
        )
        success = evaluate_task_success(
            sample,
            plan["normalized_semantic_plan"],
            plan["validity"]["valid"],
        )
        diag = compute_diagnostics(sample, plan["normalized_semantic_plan"])
        rec = {
            "run_id": run_id,
            "sample_id": sample["sample_id"],
            "semantic_task_id": sample["semantic_task_id"],
            "formulation": sample["formulation"],
            "family": sample["family"],
            "model": condition["model"],
            "condition": condition_name,
            "repeat_index": repeat_idx,
            "instruction": sample["instruction"],
            "raw_model_output": plan["raw_model_output"],
            "parsed_production_plan": plan["parsed_production_plan"],
            "normalized_semantic_plan": plan["normalized_semantic_plan"],
            "validity_result": plan["validity"],
            "task_success_result": success,
            "diagnostic_error_labels": success.get("error_labels", []),
            "diagnostics": diag,
            "attempt_count": plan["attempt_count"],
            "validation_errors": plan["validation_errors"],
            "latency_ms_per_attempt": plan["latency_ms_per_attempt"],
            "total_planning_latency_ms": plan["total_planning_latency_ms"],
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "seed": seed,
            "parser": "unstructured" if schema is None else "production",
        }
        write_jsonl(records_path, [rec])
        records.append(rec)
        ok = "OK" if success["task_success"] else "FAIL"
        valid = "V" if plan["validity"]["valid"] else "I"
        print(
            f"[{i:03d}/{len(jobs)}] {ok}/{valid} {sample['sample_id']} r{repeat_idx} "
            f"{sample['family']} {plan['total_planning_latency_ms']:.0f}ms "
            f"{success.get('error_labels')}",
            flush=True,
        )

    from src.analysis.summarize_results import summarize_records

    summary = summarize_records(records, run_id=run_id, condition=condition_name)
    write_json(out_dir / "summary.json", summary)
    write_jsonl(
        out_dir / "raw_outputs.jsonl",
        [
            {
                "sample_id": r["sample_id"],
                "repeat_index": r["repeat_index"],
                "instruction": r["instruction"],
                "raw_model_output": r["raw_model_output"],
            }
            for r in records
        ],
        append=False,
    )
    write_json(
        out_dir / "config.json",
        {
            "benchmark_version": BENCHMARK_VERSION,
            "condition": condition,
            "n_jobs": len(jobs),
            "n_instructions": len(instructions),
            "n_repeats": n_repeats,
            "seed": seed,
            "smoke": smoke,
        },
    )
    print(f"wrote {out_dir}", flush=True)
    return out_dir


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--condition", default="full")
    parser.add_argument("--repeats", type=int, default=3)
    parser.add_argument("--smoke", action="store_true")
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument("--ollama-url", default="http://127.0.0.1:11434/api/chat")
    args = parser.parse_args()
    run_batch(
        condition_name=args.condition,
        n_repeats=args.repeats,
        smoke=args.smoke,
        seed=args.seed,
        ollama_url=args.ollama_url,
        limit=args.limit,
    )


if __name__ == "__main__":
    main()
