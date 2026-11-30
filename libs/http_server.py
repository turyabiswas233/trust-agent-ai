import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any
from urllib.parse import urlsplit

from libs.model_config import SYSTEM_PROMPT
from libs.ollama_engine import run_agent_turn

MAX_REQUEST_BYTES = 1_048_576


class OllamaHTTPServer(ThreadingHTTPServer):
    daemon_threads = True


def create_server(
    model_name: str | None,
    thinking: bool = True,
    host: str = "127.0.0.1",
    port: int = 8080,
) -> OllamaHTTPServer:
    class RequestHandler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.0"

        def _send_json(self, status: int, payload: dict[str, Any]) -> None:
            body = json.dumps(payload).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _send_stream_line(self, payload: dict[str, Any]) -> None:
            self.wfile.write(json.dumps(payload).encode("utf-8") + b"\n")
            self.wfile.flush()

        def do_POST(self) -> None:
            if urlsplit(self.path).path != "/ollama/chat":
                self._send_json(404, {"error": "Not found."})
                return

            try:
                content_length = int(self.headers.get("Content-Length", ""))
            except ValueError:
                self._send_json(400, {"error": "A valid Content-Length header is required."})
                return
            if content_length < 0:
                self._send_json(400, {"error": "Content-Length cannot be negative."})
                return
            if content_length > MAX_REQUEST_BYTES:
                self._send_json(413, {"error": "Request body exceeds the 1 MiB limit."})
                return

            try:
                payload = json.loads(self.rfile.read(content_length))
            except (json.JSONDecodeError, UnicodeDecodeError):
                self._send_json(400, {"error": "Request body must be valid JSON."})
                return
            if not isinstance(payload, dict):
                self._send_json(400, {"error": "Request body must be a JSON object."})
                return

            message = payload.get("message")
            if not isinstance(message, str) or not message.strip():
                self._send_json(400, {"error": "'message' must be a non-empty string."})
                return
            stream = payload.get("stream", False)
            print(stream)
            if not isinstance(stream, bool):
                self._send_json(400, {"error": "'stream' must be a boolean."})
                return

            messages = [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": message.strip()},
            ]
            if stream:
                self.send_response(200)
                self.send_header("Content-Type", "application/x-ndjson; charset=utf-8")
                self.send_header("Connection", "close")
                self.end_headers()
                try:
                    outcome = run_agent_turn(
                        messages,
                        model_name=model_name,
                        max_steps=5,
                        keep_alive=600,
                        stream=True,
                        thinking=thinking,
                        show_output=False,
                        on_chunk=self._send_stream_line_chunk,
                    )
                    if outcome["status"] == "success":
                        self._send_stream_line({"agent": outcome["content"]})
                    else:
                        self._send_stream_line(
                            {"error": outcome["error"] or outcome["status"]}
                        )
                except Exception as error:
                    self.log_error("Chat request failed: %s", error)
                    self._send_stream_line({"error": "Chat request failed."})
                finally:
                    self.close_connection = True
                return

            try:
                outcome = run_agent_turn(
                    messages,
                    model_name=model_name,
                    max_steps=5,
                    keep_alive=600,
                    stream=False,
                    thinking=thinking,
                    show_output=False,
                )
            except Exception as error:
                self.log_error("Chat request failed: %s", error)
                self._send_json(500, {"error": "Chat request failed."})
                return

            if outcome["status"] != "success":
                self._send_json(
                    502,
                    {"error": outcome["error"] or outcome["status"]},
                )
                return
            self._send_json(200, {"agent": outcome["content"]})

        def _send_stream_line_chunk(self, content: str) -> None:
            self._send_stream_line({"chunk": content})

        def log_message(self, format: str, *args: Any) -> None:
            print(f"[HTTP] {self.address_string()} - {format % args}")

    return OllamaHTTPServer((host, port), RequestHandler)


def serve(
    model_name: str | None,
    thinking: bool = True,
    host: str = "127.0.0.1",
    port: int = 8080,
) -> None:
    server = create_server(model_name, thinking, host, port)
    print(f"Ollama chat API listening at http://{host}:{port}/ollama/chat")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping HTTP server.")
    finally:
        server.server_close()
