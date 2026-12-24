"""A local stand-in for an OpenAI-compatible vendor. Needs no key or network."""

import hashlib
import json
import threading
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

# Optional fields that some vendors answer with a 400, so the app should not send them.
_REJECTED = {"logprobs", "logit_bias", "top_logprobs"}


def fake_vector(text: str) -> list[float]:
    return [b / 255 for b in hashlib.sha256(text.encode()).digest()[:8]]


class FakeVendor:
    def __init__(self) -> None:
        self.requests: list[dict] = []
        self.chat_replies: list[dict] = []  # assistant messages, used in order
        self.errors: list[tuple[int, str]] = []  # (status, message), used first
        self.fail_after: int | None = None  # 401 once this many requests succeeded
        self.base_url = ""

    def answer(self, request: dict) -> tuple[int, dict]:
        self.requests.append(request)
        body = request["body"]
        if self.errors:
            status, message = self.errors.pop(0)
            return status, {"error": {"message": message}}
        if self.fail_after is not None and len(self.requests) > self.fail_after:
            return 401, {"error": {"message": f"Bad key {request['key']}"}}
        if request["path"] == "/v1/embeddings":
            data = [
                {"object": "embedding", "index": i, "embedding": fake_vector(t)}
                for i, t in enumerate(body["input"])
            ]
            # Reversed, because only `index` says which input a vector is for.
            return 200, {"object": "list", "model": body["model"], "data": data[::-1]}
        if request["path"] == "/v1/chat/completions":
            if _REJECTED & body.keys() or any("name" in m for m in body["messages"]):
                return 400, {"error": {"message": "unsupported field"}}
            message = {"role": "assistant", "content": None, **self.chat_replies.pop(0)}
            reason = "tool_calls" if message.get("tool_calls") else "stop"
            return 200, {
                "id": "chat-1",
                "object": "chat.completion",
                "created": 0,
                "model": body["model"],
                "choices": [{"index": 0, "message": message, "finish_reason": reason}],
                "usage": {"prompt_tokens": 1, "completion_tokens": 1, "total_tokens": 2},
            }
        return 404, {"error": {"message": "not found"}}


@contextmanager
def fake_vendor():
    vendor = FakeVendor()

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            key = self.headers.get("Authorization", "").removeprefix("Bearer ")
            status, reply = vendor.answer({"path": self.path, "key": key, "body": body})
            data = json.dumps(reply).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            if status == 429:
                self.send_header("retry-after-ms", "1")
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, *args):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    vendor.base_url = f"http://127.0.0.1:{server.server_port}/v1"
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        yield vendor
    finally:
        server.shutdown()
        server.server_close()
