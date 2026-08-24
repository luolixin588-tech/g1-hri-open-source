#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import argparse
import csv
import json
import time
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

import requests


class SimpleLogger:
    def info(self, msg: str) -> None:
        print(f"[INFO] {msg}")

    def warn(self, msg: str) -> None:
        print(f"[WARN] {msg}")

    def error(self, msg: str) -> None:
        print(f"[ERROR] {msg}")


@dataclass
class MCPToolSpec:
    name: str
    description: str
    parameters: Dict[str, Any]
    handler: Callable[[Dict[str, Any]], Any]


class MCPToolRegistry:
    """A lightweight MCP-style tool registry."""

    def __init__(self, logger: SimpleLogger):
        self._logger = logger
        self._tools: Dict[str, MCPToolSpec] = {}

    def register_tool(
        self,
        name: str,
        description: str,
        parameters: Dict[str, Any],
        handler: Callable[[Dict[str, Any]], Any],
    ) -> None:
        self._tools[name] = MCPToolSpec(
            name=name,
            description=description,
            parameters=parameters,
            handler=handler,
        )
        self._logger.info(f"[Tool Registry] registered: {name}")

    def get_tool_specs(self) -> List[MCPToolSpec]:
        return list(self._tools.values())


class PlannerEngine:
    """Independent LLM planner layer (same design as brain_update.py)."""

    def __init__(self, logger: SimpleLogger, ollama_url: str, model: str, planner_prompt: str, max_attempts: int = 3):
        self._logger = logger
        self._ollama_url = ollama_url
        self._model = model
        self._planner_prompt = planner_prompt
        self._max_attempts = max_attempts

    @staticmethod
    def _extract_first_json_object(text: str) -> Optional[str]:
        if not text:
            return None
        start = text.find("{")
        end = text.rfind("}")
        if start == -1 or end == -1 or end <= start:
            return None
        return text[start : end + 1]

    def plan(
        self,
        user_prompt: str,
        tool_catalog: List[Dict[str, Any]],
        planner_json_schema: Dict[str, Any],
        plan_validator: Callable[[Any], Tuple[bool, str]] = None,
    ) -> Dict[str, Any]:
        planner_feedback = ""
        last_raw_output = ""
        last_error = "unknown planner error"
        tool_catalog_json = json.dumps(tool_catalog, ensure_ascii=False)

        for attempt in range(1, self._max_attempts + 1):
            try:
                messages = [
                    {"role": "system", "content": self._planner_prompt},
                    {
                        "role": "system",
                        "content": (
                            "下面是当前可用工具目录（name/description/parameters）。"
                            "你只能从这里选择工具名，并严格按参数 schema 填参：\n"
                            f"{tool_catalog_json}"
                        ),
                    },
                ]
                if planner_feedback:
                    messages.append(
                        {
                            "role": "system",
                            "content": (
                                "上一次规划不合法，请严格修正后重试。"
                                f"错误原因: {planner_feedback}"
                            ),
                        }
                    )
                messages.append({"role": "user", "content": user_prompt})

                payload = {
                    "model": self._model,
                    "messages": messages,
                    "format": planner_json_schema,
                    "stream": False,
                    "keep_alive": -1,
                    "options": {"temperature": 0},
                }
                resp = requests.post(self._ollama_url, json=payload, timeout=30)
                resp.raise_for_status()
                content = (resp.json().get("message", {}).get("content") or "").strip()
                last_raw_output = content

                parsed = None
                try:
                    parsed = json.loads(content)
                except Exception:
                    maybe_json = self._extract_first_json_object(content)
                    if maybe_json:
                        parsed = json.loads(maybe_json)

                if not isinstance(parsed, dict):
                    last_error = "planner output is not valid JSON object"
                    planner_feedback = last_error
                    continue

                steps = parsed.get("steps")
                if plan_validator is not None:
                    valid, err = plan_validator(steps)
                    if not valid:
                        last_error = f"invalid plan steps: {err}"
                        planner_feedback = last_error
                        self._logger.warn(
                            f"[PlannerEngine] attempt {attempt}/{self._max_attempts} invalid: {err}"
                        )
                        continue

                return {"status": "ok", "data": {"steps": steps}, "error": None}
            except Exception as e:
                last_error = f"planner request failed: {e}"
                planner_feedback = last_error
                self._logger.warn(
                    f"[PlannerEngine] attempt {attempt}/{self._max_attempts} exception: {e}"
                )

        return {
            "status": "error",
            "data": {"raw_planner_output": last_raw_output},
            "error": last_error,
        }


class PlanningOnlyRunner:
    """Offline runner: keep planning logic, skip tool execution."""

    def __init__(self, ollama_url: str, model: str, output_path: Path, max_attempts: int = 3):
        self.logger = SimpleLogger()
        self.output_path = output_path
        self.planner_tool_enum = [
            "ask_lab_assistant",
            "normalize_neuro_query",
            "execute_arm_action",
            "move_robot_logic",
        ]
        self.planner_direction_enum = [
            "forward",
            "backward",
            "left_strafe",
            "right_strafe",
            "turn_left",
            "turn_right",
            "stand_up",
            "damp",
            "start",
        ]
        self.planner_action_id_enum = [11, 12, 15, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 99]
        self.agent_planner_prompt = (
            "你是机器人任务规划器。你的唯一任务是输出严格 JSON 计划。"
            "JSON 顶层只有一个字段: steps。"
            "steps 是数组，每个元素只能是以下二选一结构："
            "1) speak 步骤: {\"type\":\"speak\",\"content\":\"<要播报的中文文本>\"}。"
            "2) tool 步骤: {\"type\":\"tool\",\"name\":\"<工具名>\",\"args\":{...}}。"
            "name 只能取: ask_lab_assistant / normalize_neuro_query / execute_arm_action / move_robot_logic。"
            "args 约束："
            "ask_lab_assistant.args={\"question\":string};"
            "normalize_neuro_query.args={\"question\":string};"
            "execute_arm_action.args 必须包含 action_id(int, 枚举) 与 action_name(string);"
            "move_robot_logic.args 必须包含 direction(枚举)；duration 可选且为 number。"
            "如果用户有“先/再/然后/最后”顺序语义，steps 必须按该顺序排列。"
            "用户要求问候或自我介绍时，优先先输出 speak 步骤；自称必须为“机器人笨笨”。"
            "当用户意图是挥手/招手/打招呼时，必须调用 execute_arm_action，"
            "并优先使用 action_id=25(胸前挥手) 或 26(高举挥手)。"
            "除非用户明确要求移动（前进/后退/左移/右移/转向），否则禁止使用 move_robot_logic。"
            "禁止输出 markdown、注释、解释文字、代码块。除 JSON 外不能有任何额外文本。"
        )
        self.planner_json_schema = {
            "type": "object",
            "additionalProperties": False,
            "required": ["steps"],
            "properties": {
                "steps": {
                    "type": "array",
                    "minItems": 1,
                    "maxItems": 6,
                    "items": {
                        "oneOf": [
                            {
                                "type": "object",
                                "additionalProperties": False,
                                "required": ["type", "content"],
                                "properties": {
                                    "type": {"type": "string", "enum": ["speak"]},
                                    "content": {"type": "string", "minLength": 1},
                                },
                            },
                            {
                                "type": "object",
                                "additionalProperties": False,
                                "required": ["type", "name", "args"],
                                "properties": {
                                    "type": {"type": "string", "enum": ["tool"]},
                                    "name": {"type": "string", "enum": self.planner_tool_enum},
                                    "args": {
                                        "type": "object",
                                        "additionalProperties": True,
                                        "properties": {
                                            "question": {"type": "string"},
                                            "action_id": {"type": "integer", "enum": self.planner_action_id_enum},
                                            "action_name": {"type": "string"},
                                            "direction": {"type": "string", "enum": self.planner_direction_enum},
                                            "duration": {"type": "number"},
                                        },
                                    },
                                },
                            },
                        ]
                    },
                }
            },
        }
        self.tool_registry = self._build_tool_registry()
        self.planner = PlannerEngine(
            logger=self.logger,
            ollama_url=ollama_url,
            model=model,
            planner_prompt=self.agent_planner_prompt,
            max_attempts=max_attempts,
        )

    @staticmethod
    def _tool_result(status: str, data: Any = None, error: Any = None) -> Dict[str, Any]:
        return {"status": status, "data": data, "error": error}

    def _build_tool_registry(self) -> MCPToolRegistry:
        registry = MCPToolRegistry(self.logger)
        registry.register_tool(
            name="ask_lab_assistant",
            description="当与用户进行日常对话，或者提问实验室人员信息时，使用该工具进行回复",
            parameters={
                "type": "object",
                "properties": {"question": {"type": "string", "description": "转发给对话助手的具体问题"}},
                "required": ["question"],
            },
            handler=self._tool_ask_lab_assistant,
        )
        registry.register_tool(
            name="normalize_neuro_query",
            description="当用户想要查询神经科学数据库、查找特定脑区（如 MOp）或神经元数据时，使用此工具进行查询。",
            parameters={
                "type": "object",
                "properties": {"question": {"type": "string", "description": "需要规范化的原始查询语句"}},
                "required": ["question"],
            },
            handler=self._tool_normalize_neuro_query,
        )
        registry.register_tool(
            name="execute_arm_action",
            description="控制 G1 机器人手臂执行特定的物理预设动作。当用户要求执行手部动作、表达情感（比心等）、提出互动请求或要求机器人展示能力时使用。",
            parameters={
                "type": "object",
                "properties": {
                    "action_id": {
                        "type": "integer",
                        "description": "动作 ID 映射表：99: 恢复初始手臂位姿, 11: 双手飞吻, 12: 单手飞吻, 15: 平举, 17: 鼓掌, 18: 击掌, 19: 拥抱, 20: 双手比心, 21: 右手比心, 22: 双手打X, 23: 右手平举, 24: 动感光波, 25: 胸前挥手, 26: 高举挥手, 27: 握手",
                        "enum": [11, 12, 15, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 99],
                    },
                    "action_name": {
                        "type": "string",
                        "description": "动作的中文描述。例如：'握手'、'飞吻'、'比心'。模型应根据 action_id 选择匹配的名称，用于语音回复。",
                    },
                },
                "required": ["action_id", "action_name"],
            },
            handler=self._tool_execute_arm_action,
        )
        registry.register_tool(
            name="move_robot_logic",
            description="控制 G1 机器人的物理状态和底盘运动。涵盖零力矩模式、阻尼模式、预备模式、运动模式及移动转向。当用户提出向前、向后、向左、向右及左转或右转时，需要根据指令计算执行时间",
            parameters={
                "type": "object",
                "properties": {
                    "direction": {
                        "type": "string",
                        "enum": ["forward", "backward", "left_strafe", "right_strafe", "turn_left", "turn_right", "stand_up", "damp", "start"],
                        "description": "指令模式映射：damp/ start/ stand_up/ forward/ backward/ left_strafe/ right_strafe/ turn_left/ turn_right",
                    },
                    "duration": {
                        "type": "number",
                        "description": "计算出的执行时长。计算公式：距离除以0.2 或 弧度除以0.2。若未给出距离或者弧度，默认为2秒。",
                    },
                    "thought": {
                        "type": "string",
                        "description": "你的计算逻辑",
                    },
                },
                "required": ["direction", "duration", "thought"],
            },
            handler=self._tool_move_robot_logic,
        )
        return registry

    def _build_planner_tool_catalog(self) -> List[Dict[str, Any]]:
        catalog = []
        for spec in self.tool_registry.get_tool_specs():
            catalog.append({"name": spec.name, "description": spec.description, "parameters": spec.parameters})
        return catalog

    def _validate_tool_args(self, tool_name: str, tool_args: Dict[str, Any]) -> Tuple[bool, str]:
        if tool_name in {"ask_lab_assistant", "normalize_neuro_query"}:
            question = tool_args.get("question")
            if not isinstance(question, str) or not question.strip():
                return False, f"{tool_name}.args.question must be non-empty string"
            return True, ""

        if tool_name == "execute_arm_action":
            if "action_id" not in tool_args:
                return False, "execute_arm_action.args.action_id is required"
            if "action_name" not in tool_args:
                return False, "execute_arm_action.args.action_name is required"
            try:
                action_id = int(tool_args.get("action_id"))
            except Exception:
                return False, "execute_arm_action.args.action_id must be integer"
            valid_ids = {11, 12, 15, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 99}
            if action_id not in valid_ids:
                return False, f"execute_arm_action.args.action_id not in allowed ids: {action_id}"
            action_name = tool_args.get("action_name")
            if not isinstance(action_name, str) or not action_name.strip():
                return False, "execute_arm_action.args.action_name must be non-empty string"
            return True, ""

        if tool_name == "move_robot_logic":
            direction = tool_args.get("direction")
            allowed_dirs = {
                "forward",
                "backward",
                "left_strafe",
                "right_strafe",
                "turn_left",
                "turn_right",
                "stand_up",
                "damp",
                "start",
            }
            if direction not in allowed_dirs:
                return False, f"move_robot_logic.args.direction invalid: {direction}"
            if "duration" in tool_args:
                try:
                    float(tool_args.get("duration"))
                except Exception:
                    return False, "move_robot_logic.args.duration must be number when provided"
            return True, ""

        return False, f"unknown tool: {tool_name}"

    def _validate_plan_steps(self, steps: Any) -> Tuple[bool, str]:
        if not isinstance(steps, list):
            return False, "steps must be a list"
        if len(steps) == 0:
            return False, "steps is empty"
        if len(steps) > 6:
            return False, "steps exceeds max length 6"
        has_speak = False
        allowed_tools = {"ask_lab_assistant", "normalize_neuro_query", "execute_arm_action", "move_robot_logic"}
        for idx, step in enumerate(steps):
            if not isinstance(step, dict):
                return False, f"step[{idx}] is not object"
            step_type = step.get("type")
            if step_type == "speak":
                content = str(step.get("content", "")).strip()
                if not content:
                    return False, f"step[{idx}] speak.content is empty"
                has_speak = True
            elif step_type == "tool":
                name = step.get("name")
                if name not in allowed_tools:
                    return False, f"step[{idx}] unsupported tool: {name}"
                tool_args = step.get("args", {})
                if not isinstance(tool_args, dict):
                    return False, f"step[{idx}] tool.args must be object"
                ok, msg = self._validate_tool_args(name, tool_args)
                if not ok:
                    return False, f"step[{idx}] {msg}"
            else:
                return False, f"step[{idx}] invalid type: {step_type}"
        if not has_speak:
            return False, "plan must include at least one speak step"
        return True, ""

    # Planning-only stubs: keep registration/shape, do not execute robot or external services.
    def _tool_ask_lab_assistant(self, args: Dict[str, Any]) -> Dict[str, Any]:
        return self._tool_result("ok", data={"skipped": True, "tool": "ask_lab_assistant", "args": args}, error=None)

    def _tool_normalize_neuro_query(self, args: Dict[str, Any]) -> Dict[str, Any]:
        return self._tool_result("ok", data={"skipped": True, "tool": "normalize_neuro_query", "args": args}, error=None)

    def _tool_execute_arm_action(self, args: Dict[str, Any]) -> Dict[str, Any]:
        return self._tool_result("ok", data={"skipped": True, "tool": "execute_arm_action", "args": args}, error=None)

    def _tool_move_robot_logic(self, args: Dict[str, Any]) -> Dict[str, Any]:
        return self._tool_result("ok", data={"skipped": True, "tool": "move_robot_logic", "args": args}, error=None)

    def run_one(self, user_prompt: str) -> Dict[str, Any]:
        t0 = time.perf_counter()
        raw_plan_result = self.planner.plan(
            user_prompt=user_prompt,
            tool_catalog=self._build_planner_tool_catalog(),
            planner_json_schema=self.planner_json_schema,
            plan_validator=self._validate_plan_steps,
        )
        planning_latency_s = time.perf_counter() - t0
        if isinstance(raw_plan_result, dict):
            plan_data = raw_plan_result.get("data")
            if isinstance(plan_data, dict):
                plan_data["planning_latency_s"] = planning_latency_s
        final_state = "responding" if raw_plan_result.get("status") == "ok" else "error"

        record = {
            "timestamp": datetime.now().isoformat(),
            "input": user_prompt,
            "plan_result": raw_plan_result,
            "exec_result": None,
            "final_answer": "",
            "final_state": final_state,
        }
        with self.output_path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")
        return record


def read_questions_from_csv(csv_path: Path, question_col: Optional[str], limit: Optional[int]) -> List[str]:
    with csv_path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames is None:
            raise ValueError("CSV 缺少表头。")
        fields = reader.fieldnames
        lower_map = {c.lower(): c for c in fields}
        if question_col:
            if question_col not in fields:
                raise ValueError(f"指定列不存在: {question_col}，可用列: {fields}")
            use_col = question_col
        else:
            use_col = None
            for name in ["question", "query", "input_question", "text"]:
                if name in lower_map:
                    use_col = lower_map[name]
                    break
            if use_col is None:
                raise ValueError(f"未找到问题列。请使用 --question-col 指定，当前列: {fields}")

        questions: List[str] = []
        for row in reader:
            q = str(row.get(use_col, "")).strip()
            if q:
                questions.append(q)
                if limit is not None and len(questions) >= limit:
                    break
        if not questions:
            raise ValueError("CSV 中没有有效问题。")
        return questions


def main() -> None:
    parser = argparse.ArgumentParser(description="Planning-only benchmark runner from CSV.")
    parser.add_argument("--input", required=True, help="输入 CSV 文件路径。")
    parser.add_argument("--question-col", default=None, help="问题列名（默认自动识别 question/query/input_question/text）。")
    parser.add_argument("--output", default="agent_plan_log.jsonl", help="输出 jsonl 路径。")
    parser.add_argument("--model", default="qwen2.5:7b", help="Ollama 规划模型名。")
    parser.add_argument("--ollama-url", default="http://127.0.0.1:11434/api/chat", help="Ollama /api/chat URL。")
    parser.add_argument("--max-attempts", type=int, default=3, help="单条请求的最大重试次数。")
    parser.add_argument("--limit", type=int, default=None, help="仅跑前 N 条样本。")
    parser.add_argument("--clear-output", action="store_true", help="运行前清空输出文件。")
    args = parser.parse_args()

    input_csv = Path(args.input).expanduser().resolve()
    if not input_csv.exists():
        raise FileNotFoundError(f"找不到输入 CSV: {input_csv}")
    output_path = Path(args.output).expanduser().resolve()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    if args.clear_output and output_path.exists():
        output_path.unlink()

    questions = read_questions_from_csv(input_csv, args.question_col, args.limit)
    runner = PlanningOnlyRunner(
        ollama_url=args.ollama_url,
        model=args.model,
        output_path=output_path,
        max_attempts=args.max_attempts,
    )

    ok_count = 0
    latencies: List[float] = []
    total = len(questions)
    print(f"开始规划测试，共 {total} 条，输出: {output_path}")
    for idx, question in enumerate(questions, start=1):
        record = runner.run_one(question)
        status = (record.get("plan_result") or {}).get("status")
        latency = float(
            ((record.get("plan_result") or {}).get("data") or {}).get("planning_latency_s", 0.0)
        )
        latencies.append(latency)
        if status == "ok":
            ok_count += 1
        print(f"[{idx}/{total}] status={status} planning_latency_s={latency:.3f}")

    avg_latency = sum(latencies) / len(latencies) if latencies else 0.0
    print(f"完成: success={ok_count}/{total}, avg_planning_latency_s={avg_latency:.3f}")


if __name__ == "__main__":
    main()
