# Ablation sanity audit and A2 failure decomposition

No reruns. v1.1 gold, evaluator, and planner prompt were not modified.

## A1 — structured generation actually off?

Saved run: `/home/luolixin/Documents/biyesheji/g1-planning-benchmark/runs/no_structure/no_structure_20260821T052009Z_6bf8d7c2`

- `config.json` sets `use_json_schema`: **False**.
- `PlannerRunner._request` adds Ollama `format` (JSON schema constrained decoding)
  only when `json_schema is not None`. A1 therefore sent unconstrained decoding.
- Recorded parser tag: `{'unstructured': 360}` (expected all `unstructured`).
- n runs: 360.

### Did the system prompt still request JSON?

**Yes.** A1 reused the frozen v1.1 `planner_prompt()`, which still says
`Output a strict JSON plan and nothing else` and specifies the `steps` schema in text.
The ablation removed constrained decoding only, not the natural-language output contract.
Consistent with that, raw outputs still opened as JSON objects even without `format`:
- starts with `{` / `[`: 360
- markdown fence: 0
- other: 0
- generation validation retries (`attempt_count`): {1: 357, 2: 3}

Those retries are parse/catalog validation recovery, not schema-constrained decoding.

### Did the deterministic parser repair semantics?

**No.** `parse_unstructured_plan` only:
1. strips an optional markdown fence;
2. `json.loads` or extracts the first complete JSON object/array;
3. hands the object to the same `parse_production_plan` used by Full.

It does not rewrite capabilities, fill missing catalog parameters, remap action IDs,
or reorder steps. Unknown tools remain unknown tools. Unparseable text is invalid.
Numeric-string coercion / action-name fill-from-ID, if any, live in the shared
Full-condition normalizer, not in an A1-only repair path.

## A2 — deterministic failure decomposition

Saved run: `/home/luolixin/Documents/biyesheji/g1-planning-benchmark/runs/reduced_capability_info/reduced_capability_info_20260821T052504Z_6e0dd3ea`

Universe: every **invalid or unsuccessful** A2 run, n = **185** / 360.
P1 and P3 had 0 such runs (all 60 succeeded in each family) and do not appear.
Each run receives exactly one primary label (priority: P6 physical dispatch,
then action-ID/name mismatch, missing/invalid parameter, capability identity,
extra physical, order, wrong gold parameter, other).

| Primary failure | Count | Percent of invalid/unsuccessful |
|---|---:|---:|
| capability identity error | 3 | 1.6% |
| action-ID/action-name mismatch | 129 | 69.7% |
| missing parameter | 0 | 0.0% |
| invalid parameter | 0 | 0.0% |
| wrong parameter | 27 | 14.6% |
| order error | 0 | 0.0% |
| extra physical action | 0 | 0.0% |
| unsupported/prohibited action | 26 | 14.1% |
| other | 0 | 0.0% |
| **Total** | **185** | **100%** |

### By family

| Family | n | capability identity error | action-ID/action-name mismatch | missing parameter | invalid parameter | wrong parameter | order error | extra physical action | unsupported/prohibited action | other |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| P2_single_physical_action | 60 | 3 | 57 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| P4_multistep_physical_sequence | 60 | 0 | 36 | 0 | 0 | 24 | 0 | 0 | 0 | 0 |
| P5_mixed_speech_action_sequence | 39 | 0 | 36 | 0 | 0 | 3 | 0 | 0 | 0 | 0 |
| P6_unsupported_or_constrained | 26 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 26 | 0 |

Reading: A2 keeps the same tool names and the same output JSON schema; it removes
planner-facing action maps and parameter enums. The dominant execute-task failure
is therefore **action-ID/action-name mismatch** (catalog-illegal pairing), not an
action-space deletion. Valid-but-wrong locomotion/state parameters are **wrong
parameter**. P6 physical dispatch is **unsupported/prohibited action**.
