#!/usr/bin/env python3
"""Audit A1 from saved config/code; decompose A2 failures. No reruns."""
from __future__ import annotations

from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Dict, List

from src.analysis.a2_failure_taxonomy import PRIMARY_LABELS, classify_a2_record
from src.io_utils import read_jsonl, write_json
from src.paths import REPORTS_DIR


A1_DIR = Path(
    "/home/luolixin/Documents/biyesheji/g1-planning-benchmark/runs/no_structure/"
    "no_structure_20260821T052009Z_6bf8d7c2"
)
A2_DIR = Path(
    "/home/luolixin/Documents/biyesheji/g1-planning-benchmark/runs/reduced_capability_info/"
    "reduced_capability_info_20260821T052504Z_6e0dd3ea"
)


def _pct(n: int, d: int) -> str:
    if d == 0:
        return "n/a"
    return f"{100.0 * n / d:.1f}%"


def a1_audit(records: List[Dict[str, Any]], config: Dict[str, Any]) -> List[str]:
    parsers = Counter(r.get("parser") for r in records)
    raw_json = 0
    raw_md = 0
    raw_other = 0
    for r in records:
        s = (r.get("raw_model_output") or "").strip()
        if s.startswith("```"):
            raw_md += 1
        elif s.startswith("{") or s.startswith("["):
            raw_json += 1
        else:
            raw_other += 1
    attempts = Counter(r.get("attempt_count") for r in records)
    cond = config.get("condition") or {}
    return [
        "# Ablation sanity audit and A2 failure decomposition",
        "",
        "No reruns. v1.1 gold, evaluator, and planner prompt were not modified.",
        "",
        "## A1 — structured generation actually off?",
        "",
        f"Saved run: `{A1_DIR}`",
        "",
        f"- `config.json` sets `use_json_schema`: **{cond.get('use_json_schema')}**.",
        "- `PlannerRunner._request` adds Ollama `format` (JSON schema constrained decoding)",
        "  only when `json_schema is not None`. A1 therefore sent unconstrained decoding.",
        f"- Recorded parser tag: `{dict(parsers)}` (expected all `unstructured`).",
        f"- n runs: {len(records)}.",
        "",
        "### Did the system prompt still request JSON?",
        "",
        "**Yes.** A1 reused the frozen v1.1 `planner_prompt()`, which still says",
        '`Output a strict JSON plan and nothing else` and specifies the `steps` schema in text.',
        "The ablation removed constrained decoding only, not the natural-language output contract.",
        "Consistent with that, raw outputs still opened as JSON objects even without `format`:",
        f"- starts with `{{` / `[`: {raw_json}",
        f"- markdown fence: {raw_md}",
        f"- other: {raw_other}",
        f"- generation validation retries (`attempt_count`): {dict(attempts)}",
        "",
        "Those retries are parse/catalog validation recovery, not schema-constrained decoding.",
        "",
        "### Did the deterministic parser repair semantics?",
        "",
        "**No.** `parse_unstructured_plan` only:",
        "1. strips an optional markdown fence;",
        "2. `json.loads` or extracts the first complete JSON object/array;",
        "3. hands the object to the same `parse_production_plan` used by Full.",
        "",
        "It does not rewrite capabilities, fill missing catalog parameters, remap action IDs,",
        "or reorder steps. Unknown tools remain unknown tools. Unparseable text is invalid.",
        "Numeric-string coercion / action-name fill-from-ID, if any, live in the shared",
        "Full-condition normalizer, not in an A1-only repair path.",
        "",
    ]


def a2_decomp(records: List[Dict[str, Any]]) -> tuple[List[str], Dict[str, Any]]:
    target = [
        r
        for r in records
        if (not r.get("task_success_result", {}).get("task_success"))
        or (not r.get("validity_result", {}).get("valid"))
    ]
    labels = [classify_a2_record(r) for r in target]
    counts = Counter(labels)
    by_fam: Dict[str, Counter] = defaultdict(Counter)
    for r, lab in zip(target, labels):
        by_fam[r["family"]][lab] += 1
    n = len(target)
    lines = [
        "## A2 — deterministic failure decomposition",
        "",
        f"Saved run: `{A2_DIR}`",
        "",
        f"Universe: every **invalid or unsuccessful** A2 run, n = **{n}** / {len(records)}.",
        "Each run receives exactly one primary label (priority: P6 physical dispatch,",
        "then action-ID/name mismatch, missing/invalid parameter, capability identity,",
        "extra physical, order, wrong gold parameter, other).",
        "",
        "| Primary failure | Count | Percent of invalid/unsuccessful |",
        "|---|---:|---:|",
    ]
    for lab in PRIMARY_LABELS:
        c = counts.get(lab, 0)
        lines.append(f"| {lab} | {c} | {_pct(c, n)} |")
    lines += [
        f"| **Total** | **{n}** | **100%** |",
        "",
        "### By family",
        "",
        "| Family | n | " + " | ".join(PRIMARY_LABELS) + " |",
        "|---|" + "---:|" * (1 + len(PRIMARY_LABELS)),
    ]
    for fam in sorted(by_fam):
        row = by_fam[fam]
        cells = " | ".join(str(row.get(lab, 0)) for lab in PRIMARY_LABELS)
        lines.append(f"| {fam} | {sum(row.values())} | {cells} |")
    lines += [
        "",
        "Reading: A2 keeps the same tool names and the same output JSON schema; it removes",
        "planner-facing action maps and parameter enums. The dominant execute-task failure",
        "is therefore **action-ID/action-name mismatch** (catalog-illegal pairing), not an",
        "action-space deletion. Valid-but-wrong locomotion/state parameters are **wrong",
        "parameter**. P6 physical dispatch is **unsupported/prohibited action**.",
        "",
    ]
    payload = {
        "n_invalid_or_unsuccessful": n,
        "n_runs": len(records),
        "counts": {k: counts.get(k, 0) for k in PRIMARY_LABELS},
        "by_family": {fam: dict(c) for fam, c in by_fam.items()},
    }
    return lines, payload


def main() -> None:
    a1_recs = read_jsonl(A1_DIR / "records.jsonl")
    a1_cfg = __import__("json").loads((A1_DIR / "config.json").read_text())
    a2_recs = read_jsonl(A2_DIR / "records.jsonl")
    lines = a1_audit(a1_recs, a1_cfg)
    decomp_lines, payload = a2_decomp(a2_recs)
    lines.extend(decomp_lines)
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    (REPORTS_DIR / "ablation_failure_decomposition.md").write_text(
        "\n".join(lines), encoding="utf-8"
    )
    write_json(REPORTS_DIR / "ablation_failure_decomposition.json", payload)
    print("wrote", REPORTS_DIR / "ablation_failure_decomposition.md")
    print(payload["counts"])


if __name__ == "__main__":
    main()
