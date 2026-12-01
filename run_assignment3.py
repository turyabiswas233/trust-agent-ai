"""Run the 20-task, three-trial Lecture-03 local-model evaluation."""

from __future__ import annotations

import argparse
import json
import math
import statistics
import uuid
from collections import Counter
from datetime import datetime
from pathlib import Path
from typing import Any

from assignment3_tasks import TASKS
from loop import CORPUS_VERSION, MAX_STEPS, SYSTEM_PROMPT, OllamaModel, make_tools, run_agent


MODEL_OPTIONS = {
    "temperature": 0,
    "num_ctx": 4096,
    "num_predict": 256,
}
TRIALS_PER_TASK = 3


def grade_answer(answer: str | None, expected: dict[str, Any]) -> dict[str, Any]:
    """Parse a model's JSON answer and compare every required field."""
    if not isinstance(answer, str):
        return {"passed": False, "reason": "missing_final_answer"}
    try:
        parsed = json.loads(answer)
    except json.JSONDecodeError:
        return {"passed": False, "reason": "invalid_json"}
    if not isinstance(parsed, dict):
        return {"passed": False, "reason": "answer_not_object"}
    for field, expected_value in expected.items():
        if field not in parsed:
            return {"passed": False, "reason": f"missing_field:{field}"}
        if parsed[field] != expected_value:
            return {"passed": False, "reason": f"field_mismatch:{field}"}
    return {"passed": True, "reason": "all_expected_fields_match"}


def _percentile(values: list[int], percentile: float) -> int:
    ordered = sorted(values)
    rank = max(1, math.ceil(percentile * len(ordered)))
    return ordered[rank - 1]


def _record_for_trial(
    task: dict[str, Any],
    model_name: str,
    max_steps: int,
) -> dict[str, Any]:
    model = OllamaModel(model_name, MODEL_OPTIONS)
    result = run_agent(
        task["prompt"],
        model,
        tools=make_tools(),
        max_steps=max_steps,
        task_id=task["task_id"],
        run_id=str(uuid.uuid4()),
    )
    grade = grade_answer(result["answer"], task["expected"])
    if result["status"] != "completed":
        grade = {"passed": False, "reason": f"terminal_status:{result['status']}"}

    return {
        "task_id": task["task_id"],
        "run_id": result["run_id"],
        "status": result["status"],
        "final_answer": result["answer"],
        "expected": task["expected"],
        "grade": grade,
        "task_prompt": task["prompt"],
        "fixture": task["fixture"],
        "model_name": model_name,
        "corpus_version": CORPUS_VERSION,
        "settings": {
            "model_options": MODEL_OPTIONS,
            "max_steps": max_steps,
            "response_format": "JSON object with the task's requested fields",
        },
        "steps": result["model_steps"],
        "tool_calls": result["tool_calls"],
        "tokens": result["tokens"],
        "cost_usd": result["cost_usd"],
        "wall_clock_ms": result["wall_clock_ms"],
        "trace": result["trace"],
    }


def run_evaluation(
    model_name: str,
    output_dir: Path = Path("output/lecture03"),
    max_steps: int = MAX_STEPS,
) -> dict[str, Any]:
    """Execute all 60 fresh attempts and write JSONL records and a summary."""
    if not model_name.strip():
        raise ValueError("model_name must not be empty.")
    if max_steps < 1:
        raise ValueError("max_steps must be a positive integer.")
    output_dir.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().astimezone().strftime("%Y%m%d-%H%M%S")
    output_path = output_dir / f"evaluation-{timestamp}.jsonl"
    records: list[dict[str, Any]] = []

    with output_path.open("w", encoding="utf-8") as output_file:
        for task in TASKS:
            for trial in range(1, TRIALS_PER_TASK + 1):
                print(f"[{len(records) + 1}/60] {task['task_id']} trial {trial}")
                record = _record_for_trial(task, model_name, max_steps)
                record["trial"] = trial
                records.append(record)
                output_file.write(
                    json.dumps(record, ensure_ascii=False, separators=(",", ":")) + "\n"
                )
                output_file.flush()

    outcomes: dict[str, list[bool]] = {
        task["task_id"]: [
            record["grade"]["passed"]
            for record in records
            if record["task_id"] == task["task_id"]
        ]
        for task in TASKS
    }
    passed_records = [record for record in records if record["grade"]["passed"]]
    failures = Counter(
        record["grade"]["reason"]
        for record in records
        if not record["grade"]["passed"]
    )
    elapsed_times = [record["wall_clock_ms"] for record in records]
    available_costs = [
        record["cost_usd"]
        for record in records
        if isinstance(record["cost_usd"], (int, float))
    ]
    summary = {
        "model_name": model_name,
        "corpus_version": CORPUS_VERSION,
        "task_count": len(TASKS),
        "trials_per_task": TRIALS_PER_TASK,
        "attempt_count": len(records),
        "pass_at_3": sum(any(results) for results in outcomes.values()) / len(TASKS),
        "pass_cubed": sum(all(results) for results in outcomes.values()) / len(TASKS),
        "per_trial_pass_rate": len(passed_records) / len(records),
        "passed_trials": len(passed_records),
        "common_failure_reasons": [
            {"reason": reason, "count": count}
            for reason, count in failures.most_common(5)
        ],
        "median_wall_clock_ms": statistics.median(elapsed_times),
        "p95_wall_clock_ms": _percentile(elapsed_times, 0.95),
        "p95_method": "nearest rank",
        "cost_usd": sum(available_costs) if available_costs else None,
        "cost_reporting_policy": (
            "Ollama local inference provides no per-token monetary price; costs are null."
        ),
        "token_reporting_policy": (
            "Input and output token counts are summed across model requests when supplied by Ollama."
        ),
        "settings": {
            "model_options": MODEL_OPTIONS,
            "max_steps": max_steps,
            "trials_per_task": TRIALS_PER_TASK,
            "system_prompt": SYSTEM_PROMPT,
        },
        "jsonl_path": str(output_path),
    }
    summary_path = output_dir / f"summary-{timestamp}.json"
    summary_path.write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    print(f"Run records: {output_path}")
    print(f"Summary: {summary_path}")
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Evaluate the Lecture-03 notice agent with 20 tasks and 3 trials each."
    )
    parser.add_argument("--model", default="qwen3.5:4b", help="Installed Ollama model tag.")
    parser.add_argument("--max-steps", type=int, default=MAX_STEPS)
    parser.add_argument("--output-dir", type=Path, default=Path("output/lecture03"))
    args = parser.parse_args()
    run_evaluation(args.model, args.output_dir, args.max_steps)


if __name__ == "__main__":
    main()
