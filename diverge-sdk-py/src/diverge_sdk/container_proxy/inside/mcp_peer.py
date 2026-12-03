"""The MCP session with the proxy's server, over Streamable HTTP.

The Rust's client is rmcp's; this package depends on no MCP client, only
on MCP's own types, so the session is spoken here with `httpx` alone:
the part of MCP's Streamable HTTP transport a program needs to ask the
proxy things, and no more.
"""

from __future__ import annotations

import asyncio
import json
from collections.abc import AsyncIterator
from typing import Any, cast

import httpx
from mcp_types import InitializeResult

from .error import Error

__all__ = ["MCP_PROTOCOL_VERSION", "McpPeer"]

MCP_PROTOCOL_VERSION = "2025-11-25"
"""The MCP revision this end speaks first: rmcp's latest, as the Rust
client offers it."""

_METHOD_NOT_FOUND = -32601
"""JSON-RPC's error code for a method the receiver does not serve."""


class McpPeer:
    """One MCP session with the proxy's server: initialized on `connect`,
    then any number of requests and notifications, each one `POST`. The
    rules, the transport's:

    1. Every `POST` carries `Accept: application/json, text/event-stream`;
       after `initialize`, the session's `Mcp-Session-Id` where the server
       gave one, and the negotiated `MCP-Protocol-Version`.
    2. A request's answer is the JSON-RPC response with its id: the body
       itself when the server answers `application/json`, or the event of
       a `text/event-stream` body that carries it, read until it arrives.
    3. On such a stream, a notification of the server's is ignored, and a
       request of the server's is answered with JSON-RPC's
       method-not-found: this client declares no capability, so it serves
       nothing (rmcp's default handler, which the Rust client keeps).
    4. A JSON-RPC error answering a request is the `mcp_service` error,
       the error object its `data`; so is a status other than `2xx`, a
       body that is not JSON-RPC, and a stream that ends unanswered.
    5. `close` ends the session with a `DELETE`, as the transport's client
       does when it is dropped.
    6. Nothing times out: an exchange waits as long as the proxy takes."""

    __slots__ = ("_url", "_http", "_session", "_protocol", "_next", "_initialized", "_answering")

    def __init__(self, url: str) -> None:
        """A peer of the server at `url`, not yet connected: `connect`
        makes one and initializes it."""
        self._url = url
        # The loopback is dialled directly: no proxy from the environment,
        # and no deadline.
        self._http = httpx.AsyncClient(timeout=None, trust_env=False)
        self._session: str | None = None
        self._protocol: str | None = None
        self._next = 0
        self._initialized: InitializeResult | None = None
        self._answering: set[asyncio.Task[None]] = set()

    @staticmethod
    async def connect(url: str) -> McpPeer:
        """Dial the server at `url` and initialize the session:
        `initialize`, its answer, and `notifications/initialized`. Any
        failure is `mcp_connect`, and leaves nothing behind."""
        from diverge_sdk import __version__

        peer = McpPeer(url)
        try:
            result = InitializeResult.model_validate(
                await peer.request(
                    "initialize",
                    {
                        "protocolVersion": MCP_PROTOCOL_VERSION,
                        "capabilities": {},
                        "clientInfo": {"name": "diverge", "version": __version__},
                    },
                )
            )
            peer._initialized = result
            peer._protocol = result.protocol_version
            await peer.notify("notifications/initialized")
        except BaseException as cause:
            await peer._http.aclose()
            if isinstance(cause, Exception):
                raise Error("mcp_connect") from cause
            raise
        return peer

    @property
    def initialized(self) -> InitializeResult | None:
        """What the server answered to `initialize`."""
        return self._initialized

    async def request(self, method: str, params: Any = None) -> Any:
        """One request, and its result: rules 2 to 4. `params` is a JSON
        value; `None` sends none."""
        id_ = self._next
        self._next += 1
        message: dict[str, Any] = {"jsonrpc": "2.0", "id": id_, "method": method}
        if params is not None:
            message["params"] = params
        try:
            async with self._post(message) as response:
                if response.status_code // 100 != 2:
                    raise Error("mcp_service", f"the server answered {response.status_code}")
                self._remember(response)
                if "text/event-stream" in response.headers.get("content-type", ""):
                    answer = await self._stream(response, id_)
                else:
                    answer = self._find(_json(await response.aread()), id_)
        except httpx.HTTPError as cause:
            raise Error("mcp_service") from cause
        if answer is None:
            raise Error("mcp_service", f"the server did not answer {method}")
        if "error" in answer:
            raise Error("mcp_service", answer["error"])
        return answer.get("result")

    async def notify(self, method: str, params: Any = None) -> None:
        """One notification: accepted, or the `mcp_service` error."""
        message: dict[str, Any] = {"jsonrpc": "2.0", "method": method}
        if params is not None:
            message["params"] = params
        try:
            async with self._post(message) as response:
                if response.status_code // 100 != 2:
                    raise Error("mcp_service", f"the server answered {response.status_code}")
                self._remember(response)
        except httpx.HTTPError as cause:
            raise Error("mcp_service") from cause

    async def close(self) -> None:
        """Rule 5: end the session. Nothing is asked on it after."""
        session, self._session = self._session, None
        try:
            if session is not None:
                headers = self._headers()
                headers["mcp-session-id"] = session
                try:
                    await self._http.delete(self._url, headers=headers)
                except httpx.HTTPError:
                    # A session the server has already let go of is closed
                    # all the same.
                    pass
        finally:
            for task in tuple(self._answering):
                task.cancel()
            await self._http.aclose()

    def _headers(self) -> dict[str, str]:
        """Rule 1."""
        headers = {"content-type": "application/json", "accept": "application/json, text/event-stream"}
        if self._session is not None:
            headers["mcp-session-id"] = self._session
        if self._protocol is not None:
            headers["mcp-protocol-version"] = self._protocol
        return headers

    def _post(self, message: dict[str, Any]) -> Any:
        """One `POST` of `message`, as a streamed response."""
        body = json.dumps(message, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
        return self._http.stream("POST", self._url, headers=self._headers(), content=body)

    def _remember(self, response: httpx.Response) -> None:
        """The session's id, the first time the server gives one."""
        if self._session is None:
            self._session = response.headers.get("mcp-session-id")

    def _find(self, body: Any, id_: int) -> dict[str, Any] | None:
        """The response with `id_` in a body of one message or a batch."""
        messages: list[Any] = cast(list[Any], body) if isinstance(body, list) else [body]
        for message in messages:
            answer = self._route(message, id_)
            if answer is not None:
                return answer
        return None

    def _route(self, message: Any, id_: int) -> dict[str, Any] | None:
        """Rules 2 and 3 for one message: the answer to `id_`, or `None`
        after serving or ignoring it."""
        if not isinstance(message, dict):
            return None
        read = cast(dict[str, Any], message)
        method = read.get("method")
        if isinstance(method, str):
            if "id" in read:
                task = asyncio.get_running_loop().create_task(self._refuse(read["id"], method))
                self._answering.add(task)
                task.add_done_callback(self._answering.discard)
            return None
        return read if read.get("id") == id_ and ("result" in read or "error" in read) else None

    async def _refuse(self, id_: Any, method: str) -> None:
        """Rule 3: a request of the server's, answered method-not-found."""
        refusal = {"jsonrpc": "2.0", "id": id_, "error": {"code": _METHOD_NOT_FOUND, "message": f"method not found: {method}"}}
        try:
            async with self._post(refusal):
                pass
        except httpx.HTTPError:
            return

    async def _stream(self, response: httpx.Response, id_: int) -> dict[str, Any] | None:
        """Rule 2 for an event stream: its events read until the answer to
        `id_`."""
        async for data in _events(response):
            try:
                message = json.loads(data)
            except ValueError:
                continue
            answer = self._find(message, id_)
            if answer is not None:
                return answer
        return None


def _json(data: bytes) -> Any:
    """A body as JSON; one that is not is the `mcp_service` error."""
    try:
        return json.loads(data)
    except ValueError as cause:
        raise Error("mcp_service", "the server's answer is not JSON") from cause


async def _events(response: httpx.Response) -> AsyncIterator[str]:
    """The `data` of every event of a `text/event-stream` body, each
    event's lines joined by newlines, as the event stream format states:
    lines end with CR, LF or CRLF; a blank line dispatches; a line
    beginning `:` is a comment; one space after a field's colon is not
    part of the value."""
    data: list[str] = []
    async for line in response.aiter_lines():
        if line == "":
            if data:
                yield "\n".join(data)
                data = []
            continue
        if line.startswith(":"):
            continue
        field, colon, value = line.partition(":")
        if not colon:
            value = ""
        if field == "data":
            data.append(value[1:] if value.startswith(" ") else value)
    if data:
        yield "\n".join(data)

