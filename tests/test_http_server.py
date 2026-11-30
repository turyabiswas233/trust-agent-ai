import json
from threading import Thread
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import pytest

from libs import http_server
from libs import ollama_engine
from libs.model_config import SYSTEM_PROMPT


@pytest.fixture
def api_server(monkeypatch):
    captured_messages = []

    def fake_run_agent_turn(messages, **kwargs):
        captured_messages.append([message.copy() for message in messages])
        if kwargs["stream"]:
            kwargs["on_chunk"]("Hello ")
            kwargs["on_chunk"]("there!")
        messages.append({"role": "assistant", "content": "Hello there!"})
        return {"status": "success", "content": "Hello there!", "error": None}

    monkeypatch.setattr(http_server, "run_agent_turn", fake_run_agent_turn)
    server = http_server.create_server(model_name="test-model", port=0)
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{server.server_port}/ollama/chat", captured_messages
    server.shutdown()
    server.server_close()
    thread.join()


def post_json(url, payload):
    request = Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    return urlopen(request)


def test_chat_returns_agent_response_with_fresh_system_context(api_server):
    url, captured_messages = api_server

    with post_json(url, {"message": "First request"}) as response:
        assert json.load(response) == {"agent": "Hello there!"}
    with post_json(url, {"message": "Second request"}) as response:
        assert json.load(response) == {"agent": "Hello there!"}

    assert captured_messages == [
        [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": "First request"},
        ],
        [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": "Second request"},
        ],
    ]


def test_chat_streams_ndjson_chunks_and_final_agent(api_server):
    url, _ = api_server

    with post_json(url, {"message": "Hello", "stream": True}) as response:
        events = [json.loads(line) for line in response]

    assert events == [
        {"chunk": "Hello "},
        {"chunk": "there!"},
        {"agent": "Hello there!"},
    ]


def test_chat_rejects_empty_message(api_server):
    url, _ = api_server

    with pytest.raises(HTTPError) as error:
        post_json(url, {"message": " "})

    assert error.value.code == 400
    assert json.load(error.value) == {"error": "'message' must be a non-empty string."}


def test_agent_engine_forwards_stream_chunks(monkeypatch):
    chunks = []

    def fake_chat(**kwargs):
        assert kwargs["stream"] is True
        return iter(
            [
                {"message": {"content": "Hello "}, "done": False},
                {
                    "message": {"content": "there!"},
                    "done": True,
                    "prompt_eval_count": 1,
                    "eval_count": 2,
                },
            ]
        )

    monkeypatch.setattr(ollama_engine, "chat", fake_chat)
    outcome = ollama_engine.run_agent_turn(
        [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": "Hello"},
        ],
        stream=True,
        show_output=False,
        on_chunk=chunks.append,
    )

    assert chunks == ["Hello ", "there!"]
    assert outcome["status"] == "success"
    assert outcome["content"] == "Hello there!"
