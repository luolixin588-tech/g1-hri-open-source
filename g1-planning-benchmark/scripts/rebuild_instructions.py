#!/usr/bin/env python3
"""Rebuild data/instructions_120.jsonl from data/semantic_tasks.jsonl."""
from __future__ import annotations

from copy import deepcopy

from src.io_utils import read_jsonl, write_jsonl
from src.paths import INSTRUCTIONS_PATH, SEMANTIC_TASKS_PATH


def expand_instructions(tasks):
    rows = []
    for task in tasks:
        for formulation, key in (
            ("canonical", "canonical_instruction"),
            ("paraphrase", "paraphrase_instruction"),
        ):
            row = deepcopy(task)
            row["semantic_task_id"] = task["task_id"]
            row["formulation"] = formulation
            row["sample_id"] = f"{task['task_id']}_{formulation}"
            row["instruction"] = task[key]
            rows.append(row)
    return rows


def main() -> None:
    tasks = read_jsonl(SEMANTIC_TASKS_PATH)
    rows = expand_instructions(tasks)
    write_jsonl(INSTRUCTIONS_PATH, rows, append=False)
    print(f"wrote {len(rows)} instructions to {INSTRUCTIONS_PATH}")


if __name__ == "__main__":
    main()
