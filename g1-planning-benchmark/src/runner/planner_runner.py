from __future__ import annotations

import json
import time
from typing import Any, Dict, List, Optional

import requests

from src.adapters.production_plan_adapter import parse_production_plan
from src.adapters.semantic_normalizer import normalize_steps
from src.adapters.unstructured_plan_adapter import parse_unstructured_plan
from src.evaluator.plan_validator import validate_production_then_semantic


class PlannerRunner:
    """Ollama planner. Validation retries are generation recovery, not execution-time replanning."""

    def __init__(
        self,
        ollama_url: str,
        model: str,
        planner_prompt: str,
        timeout_s: int = 90,
    ):
        self.ollama_url = ollama_url
        self.model = model
        self.planner_prompt = planner_prompt
        self.timeout_s = timeout_s

    def _request(
        self,
        user_prompt: str,
        tool_catalog: List[Dict[str, Any]],
        json_schema: Optional[Dict[str, Any]],
        feedback: str,
        extra_messages: Optional[List[Dict[str, str]]] = None,
    ) -> Dict[str, Any]:
        messages = [
            {"role": "system", "content": self.planner_prompt},
            {
                "role": "system",
                "content": (
                    "Registered robot capabilities (name/description/parameters). "
                    "Use only these tools and parameter values:\n"
                    + json.dumps(tool_catalog, ensure_ascii=False)
                ),
            },
        ]
        if extra_messages:
            messages.extend(extra_messages)
        if feedback:
            messages.append(
                {
                    "role": "system",
                    "content": (
                        "The previous plan was not executable under the catalog. "
                        f"Fix it. Error: {feedback}"
                    ),
                }
            )
        messages.append({"role": "user", "content": user_prompt})
        payload: Dict[str, Any] = {
            "model": self.model,
            "messages": messages,
            "stream": False,
            "keep_alive": -1,
            "options": {"temperature": 0},
        }
        if json_schema is not None:
            payload["format"] = json_schema
        resp = requests.post(self.ollama_url, json=payload, timeout=self.timeout_s)
        resp.raise_for_status()
        return resp.json()

    def plan(
        self,
        user_prompt: str,
        tool_catalog: List[Dict[str, Any]],
        json_schema: Optional[Dict[str, Any]],
        max_attempts: int,
        use_validation_retries: bool,
        extra_messages: Optional[List[Dict[str, str]]] = None,
    ) -> Dict[str, Any]:
        attempt_latencies: List[float] = []
        attempt_errors: List[str] = []
        last_raw = ""
        last_production = None
        last_semantic = None
        last_validity = {"valid": False, "errors": ["no attempt"]}
        feedback = ""
        t_all = time.perf_counter()

        for attempt in range(1, max_attempts + 1):
            t0 = time.perf_counter()
            try:
                body = self._request(
                    user_prompt, tool_catalog, json_schema, feedback, extra_messages
                )
                content = (body.get("message", {}) or {}).get("content") or ""
                last_raw = content if isinstance(content, str) else json.dumps(content)
                parser = (
                    parse_unstructured_plan if json_schema is None else parse_production_plan
                )
                production, parse_errors = parser(last_raw)
                last_production = production
                if production is None:
                    semantic, norm_errors = None, parse_errors
                else:
                    semantic, norm_errors = normalize_steps(production)
                last_semantic = semantic
                last_validity = validate_production_then_semantic(
                    production, semantic, parse_errors + norm_errors
                )
                elapsed = (time.perf_counter() - t0) * 1000
                attempt_latencies.append(elapsed)
                if last_validity["valid"]:
                    break
                err = "; ".join(last_validity["errors"]) or "invalid plan"
                attempt_errors.append(f"attempt {attempt}: {err}")
                if not use_validation_retries:
                    break
                feedback = err
            except Exception as e:
                elapsed = (time.perf_counter() - t0) * 1000
                attempt_latencies.append(elapsed)
                last_raw = last_raw or ""
                last_validity = {"valid": False, "errors": [f"planner request failed: {e}"]}
                attempt_errors.append(f"attempt {attempt}: {e}")
                if not use_validation_retries:
                    break
                feedback = str(e)

        return {
            "raw_model_output": last_raw,
            "parsed_production_plan": last_production,
            "normalized_semantic_plan": last_semantic,
            "validity": last_validity,
            "attempt_count": len(attempt_latencies),
            "validation_errors": last_validity.get("errors") or [],
            "attempt_errors": attempt_errors,
            "latency_ms_per_attempt": attempt_latencies,
            "total_planning_latency_ms": (time.perf_counter() - t_all) * 1000,
        }
