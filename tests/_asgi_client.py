"""Shared pure Python 3.12 stdlib ASGI test client for API unit and E2E suites."""

from __future__ import annotations

import asyncio
import json
import urllib.parse
from typing import Any


class AsgiResponse:
    def __init__(self, status_code: int, headers: list[tuple[bytes, bytes]], body: bytes) -> None:
        self.status_code = status_code
        self.headers = {k.decode("latin1"): v.decode("latin1") for k, v in headers}
        self.body = body

    @property
    def text(self) -> str:
        return self.body.decode("utf-8")

    def json(self) -> Any:
        return json.loads(self.text)


class AsgiTestClient:
    """Minimal zero-dependency ASGI HTTP client compatible with FastAPI apps."""

    def __init__(self, app: Any, *, raise_server_exceptions: bool = True) -> None:
        self.app = app
        self.raise_server_exceptions = raise_server_exceptions

    def request(
        self,
        method: str,
        url: str,
        headers: dict[str, str] | None = None,
        json_data: Any = None,
        params: dict[str, Any] | None = None,
    ) -> AsgiResponse:
        parsed_url = urllib.parse.urlparse(url)
        path = parsed_url.path
        raw_query = parsed_url.query
        if params:
            encoded_params = urllib.parse.urlencode(params)
            raw_query = f"{raw_query}&{encoded_params}" if raw_query else encoded_params

        req_headers: list[tuple[bytes, bytes]] = []
        if headers:
            for k, v in headers.items():
                req_headers.append((k.lower().encode("latin1"), str(v).encode("latin1")))

        body_bytes = b""
        if json_data is not None:
            body_bytes = json.dumps(json_data).encode("utf-8")
            req_headers.append((b"content-type", b"application/json"))

        req_headers.append((b"content-length", str(len(body_bytes)).encode("latin1")))

        scope = {
            "type": "http",
            "asgi": {"version": "3.0", "spec_version": "2.3"},
            "http_version": "1.1",
            "method": method.upper(),
            "scheme": "http",
            "path": path,
            "raw_path": path.encode("ascii"),
            "query_string": raw_query.encode("ascii"),
            "headers": req_headers,
            "server": ("testserver", 80),
            "client": ("127.0.0.1", 12345),
        }

        response_started = False
        response_status = 500
        response_headers: list[tuple[bytes, bytes]] = []
        response_body = bytearray()

        sent = False

        async def receive() -> dict[str, Any]:
            nonlocal sent
            if not sent:
                sent = True
                return {"type": "http.request", "body": body_bytes, "more_body": False}
            return {"type": "http.disconnect"}

        async def send(message: dict[str, Any]) -> None:
            nonlocal response_started, response_status, response_headers, response_body
            if message["type"] == "http.response.start":
                response_started = True
                response_status = message["status"]
                response_headers = list(message.get("headers", []))
            elif message["type"] == "http.response.body":
                response_body.extend(message.get("body", b""))

        try:
            asyncio.run(self.app(scope, receive, send))
        except Exception:
            if self.raise_server_exceptions or not response_started:
                raise

        return AsgiResponse(response_status, response_headers, bytes(response_body))

    def get(self, url: str, **kwargs: Any) -> AsgiResponse:
        return self.request("GET", url, **kwargs)

    def post(self, url: str, **kwargs: Any) -> AsgiResponse:
        return self.request("POST", url, **kwargs)
