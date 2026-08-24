from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = REPO_ROOT / "data"
CONFIG_DIR = REPO_ROOT / "configs"
RUNS_DIR = REPO_ROOT / "runs"
REPORTS_DIR = REPO_ROOT / "reports"
SCHEMA_PATH = REPO_ROOT / "schemas" / "task_spec.schema.json"
CATALOG_PATH = CONFIG_DIR / "capability_catalog.json"
SEMANTIC_TASKS_PATH = DATA_DIR / "semantic_tasks.jsonl"
INSTRUCTIONS_PATH = DATA_DIR / "instructions_120.jsonl"
