import json
from copy import deepcopy

import ollama
from assignment3_tasks import TASKS
from loop import OllamaModel, make_tools, run_agent
from run_assignment3 import grade_answer


class ScriptedModel:
    def __init__(self, replies):
        self.replies = list(replies)
        self.requests = []
        self.next_reply = 0

    def __call__(self, messages):
        self.requests.append(deepcopy(messages))
        reply = self.replies[self.next_reply]
        self.next_reply += 1
        return reply


def test_malformed_tool_call_does_not_run_handler():
    model = ScriptedModel(
        [{"type": "tool_call", "name": "get_notice", "arguments": {}}]
    )
    tools = make_tools()

    def forbidden_lookup(notice_id):
        raise AssertionError(f"A malformed tool call tried to read {notice_id}.")

    tools["get_notice"] = forbidden_lookup
    result = run_agent("Look up a notice.", model, tools=tools)

    assert result["status"] == "malformed_reply"
    assert result["tool_calls"] == {"requested": 1, "executed": 0}
    assert len(model.requests) == 1


def test_timeout_observation_is_forwarded_and_retry_can_complete():
    lookup_ids = []
    model = ScriptedModel(
        [
            {
                "type": "tool_call",
                "name": "get_notice",
                "arguments": {"notice_id": "DN-042"},
            },
            {
                "type": "tool_call",
                "name": "get_notice",
                "arguments": {"notice_id": "DN-042"},
            },
            {"type": "final", "answer": '{"deadline":"2027-01-18"}'},
        ]
    )
    tools = make_tools()

    def flaky_lookup(notice_id):
        lookup_ids.append(notice_id)
        if len(lookup_ids) == 1:
            raise TimeoutError("service timeout")
        return {"ok": True, "text": "Payment deadline: 2027-01-18"}

    tools["get_notice"] = flaky_lookup
    result = run_agent("What is the deadline?", model, tools=tools)

    assert result["status"] == "completed"
    assert result["answer"] == '{"deadline":"2027-01-18"}'
    assert result["tool_calls"] == {"requested": 2, "executed": 2}
    assert lookup_ids == ["DN-042", "DN-042"]
    assert model.requests[1][-1] == {
        "role": "tool",
        "content": {
            "ok": False,
            "error": {
                "code": "TEMPORARY_TIMEOUT",
                "message": "The notice service did not respond in time.",
                "retryable": True,
            },
        },
    }
    assert model.requests[2][-1] == {
        "role": "tool",
        "content": {"ok": True, "text": "Payment deadline: 2027-01-18"},
    }


def test_step_cap_counts_requests_and_leaves_final_reply_unused():
    model = ScriptedModel(
        [
            {
                "type": "tool_call",
                "name": "get_notice",
                "arguments": {"notice_id": "DN-042"},
            },
            {
                "type": "tool_call",
                "name": "get_notice",
                "arguments": {"notice_id": "DN-042"},
            },
            {"type": "final", "answer": "unused"},
        ]
    )
    result = run_agent(
        "What is the deadline?",
        model,
        tools=make_tools(),
        max_steps=2,
    )

    assert result["status"] == "step_limit"
    assert result["model_steps"] == 2
    assert len(model.requests) == 2
    assert result["tool_calls"]["executed"] == 2
    assert model.next_reply == 2


def test_three_corpus_tools_return_bounded_predictable_results():
    tools = make_tools()

    found = tools["search_notices"]("DNSSEC swiftcart-store.com")
    listed = tools["list_notices"](2, "dnssec_alert")
    notice = tools["get_notice"]("DN-042")
    missing = tools["get_notice"]("DN-999")

    assert [item["notice_id"] for item in found["notices"]] == ["DN-005"]
    assert [item["notice_id"] for item in listed["notices"]] == ["DN-004", "DN-005"]
    assert "Payment deadline: 2027-01-18" in notice["text"]
    assert missing == {
        "ok": False,
        "error": {
            "code": "NOTICE_NOT_FOUND",
            "message": "No notice found for ID DN-999.",
        },
    }


def test_task_grader_checks_values_not_only_json_shape():
    task = TASKS[0]

    assert grade_answer('{"deadline":"2027-01-18"}', task["expected"]) == {
        "passed": True,
        "reason": "all_expected_fields_match",
    }
    assert grade_answer('{"deadline":"2026-12-12"}', task["expected"]) == {
        "passed": False,
        "reason": "field_mismatch:deadline",
    }


def test_ollama_json_tool_request_is_normalized(monkeypatch):
    def fake_chat(**kwargs):
        assert kwargs["format"] == "json"
        assert kwargs["tools"]
        return {
            "prompt_eval_count": 12,
            "eval_count": 8,
            "message": {
                "content": json.dumps(
                    {
                        "tool": "get_notice",
                        "parameters": {"notice_id": "DN-042"},
                    }
                ),
                "tool_calls": [],
            },
        }

    monkeypatch.setattr(ollama, "chat", fake_chat)
    model = OllamaModel("test-model")
    reply = model(
        [
            {"role": "system", "content": "Use the notice tools."},
            {"role": "user", "content": "Read DN-042."},
        ]
    )

    assert reply == {
        "type": "tool_call",
        "name": "get_notice",
        "arguments": {"notice_id": "DN-042"},
    }
    assert model.last_usage == {"input_tokens": 12, "output_tokens": 8}
