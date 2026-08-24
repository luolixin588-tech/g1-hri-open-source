#!/usr/bin/env python3
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Dict, List

from src.analysis.statistics import clustered_bootstrap, paired_mcnemar_all3
from src.io_utils import read_jsonl, write_json
from src.paths import REPORTS_DIR


def _as_cmp(records: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    out = []
    for r in records:
        x = dict(r)
        x["sample_id"] = r["semantic_task_id"]
        x["task_success_result"] = {"task_success": bool(r.get("recovery_success"))}
        x["validity_result"] = {"valid": True}
        x["diagnostics"] = {
            "capability_selection_accuracy": 0.0,
            "parameter_accuracy": 0.0,
            "order_accuracy": 0.0,
        }
        x["total_planning_latency_ms"] = float(r.get("added_recovery_latency_ms") or 0.0)
        out.append(x)
    return out


def _pct(x: float) -> str:
    return f"{100.0 * x:.1f}%"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-dir", required=True)
    args = parser.parse_args()
    run_dir = Path(args.run_dir)
    recs = read_jsonl(run_dir / "records.jsonl")
    r0 = [r for r in recs if r["condition"] == "R0"]
    r1 = [r for r in recs if r["condition"] == "R1"]
    assert len(r0) == 60 and len(r1) == 60, (len(r0), len(r1))

    n0 = sum(1 for r in r0 if r["recovery_success"])
    n1 = sum(1 for r in r1 if r["recovery_success"])
    lat1 = [float(r.get("added_recovery_latency_ms") or 0) for r in r1]
    lat1_ok = [float(r.get("added_recovery_latency_ms") or 0) for r in r1 if r["recovery_success"]]
    replans = [int(r.get("n_execution_replans") or 0) for r in r1]
    fail_cls = Counter(r.get("injected_failure_class") for r in r1)

    by_fam = defaultdict(lambda: {"R0": [0, 0], "R1": [0, 0]})
    for r in recs:
        slot = by_fam[r["family"]][r["condition"]]
        slot[1] += 1
        if r["recovery_success"]:
            slot[0] += 1

    boot = clustered_bootstrap(
        _as_cmp(r0),
        _as_cmp(r1),
        fields=("success", "latency_median"),
        n_boot=10000,
        seed=0,
    )
    mc = paired_mcnemar_all3(_as_cmp(r0), _as_cmp(r1))

    def med(xs):
        ys = sorted(xs)
        if not ys:
            return None
        return ys[len(ys) // 2]

    def p95(xs):
        if not xs:
            return None
        ys = sorted(xs)
        k = int(round(0.95 * (len(ys) - 1)))
        return ys[k]

    lines = [
        "# Execution-time replanning recovery results",
        "",
        f"Run directory: `{run_dir}`",
        "Protocol: `reports/replanning_recovery_protocol.md`.",
        "v1.1 planning benchmark was not modified. No ordinary planning ablation was added.",
        "",
        "## Headline",
        "",
        "| Condition | Episodes | Recovery Success | Added recovery latency median / P95 | Mean replan attempts |",
        "|---|---:|---:|---:|---:|",
        f"| R0 replanning OFF | {len(r0)} | **{_pct(n0 / len(r0))}** ({n0}/{len(r0)}) | 0 / 0 ms | 0.00 |",
        f"| R1 replanning ON | {len(r1)} | **{_pct(n1 / len(r1))}** ({n1}/{len(r1)}) | "
        f"{med(lat1):.0f} / {p95(lat1):.0f} ms | {sum(replans)/len(replans):.2f} |",
        "",
        f"R1 added-latency among recoveries only: median {med(lat1_ok):.0f} ms "
        f"(n={len(lat1_ok)}).",
        "",
        "Paired design: R0 and R1 share the same initial plan, first physical step, and",
        "injected failure class.",
        "",
        "## Clustered bootstrap and paired test",
        "",
        "Sampling unit: semantic task (n=20). Three repeats stay together.",
        "McNemar aggregation: task recovers iff all 3 repeats recover.",
        "",
        f"- Recovery Success difference (R1 − R0): {_pct(boot['fields']['success']['observed']['diff_b_minus_a'])} "
        f"(95% CI [{100*boot['fields']['success']['diff_ci95'][0]:.1f}%, "
        f"{100*boot['fields']['success']['diff_ci95'][1]:.1f}%])",
        f"- McNemar: R0-only {mc['n_a_only']}, R1-only {mc['n_b_only']}, both success {mc['n_both_success']}, "
        f"both fail {mc['n_both_fail']}; exact p={mc['mcnemar']['p_value']:.4g}.",
        "",
        "## By family",
        "",
        "| Family | R0 | R1 |",
        "|---|---:|---:|",
    ]
    for fam in sorted(by_fam):
        a0, t0 = by_fam[fam]["R0"]
        a1, t1 = by_fam[fam]["R1"]
        lines.append(f"| {fam} | {_pct(a0/t0)} ({a0}/{t0}) | {_pct(a1/t1)} ({a1}/{t1}) |")

    r1_fail = Counter(
        tuple(r.get("recovery_error_labels") or [])
        for r in r1
        if not r["recovery_success"]
    )
    lines += [
        "",
        "## Injected failure classes (R1 episodes)",
        "",
        *[f"- `{k}`: {v}" for k, v in sorted(fail_cls.items())],
        "",
        "## R1 unsuccessful label bags",
        "",
    ]
    if r1_fail:
        for bag, c in r1_fail.most_common():
            lines.append(f"- `{list(bag)}`: {c}")
    else:
        lines.append("- none")
    lines += [
        "",
        "Episode records: `records.jsonl`. Raw planner strings: `raw_outputs.jsonl`.",
        "",
    ]
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    (REPORTS_DIR / "replanning_recovery_results.md").write_text("\n".join(lines), encoding="utf-8")
    write_json(
        REPORTS_DIR / "replanning_recovery_stats.json",
        {
            "run_dir": str(run_dir),
            "r0_success": n0 / len(r0),
            "r1_success": n1 / len(r1),
            "bootstrap": boot,
            "mcnemar": mc,
            "replan_attempts_mean": sum(replans) / len(replans),
            "added_latency_median_ms": med(lat1),
            "added_latency_p95_ms": p95(lat1),
        },
    )
    print("wrote", REPORTS_DIR / "replanning_recovery_results.md")


if __name__ == "__main__":
    main()
