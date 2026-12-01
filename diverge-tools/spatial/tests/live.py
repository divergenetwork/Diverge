#!/usr/bin/env python3
"""The spatial tool's HTTP surface, exercised the way the proxy exercises it.

Runs against a program started outside a container (`README.md` states how):
no proxy, so the daemon asks fail — and that is checked too, because a
failure that is named is part of the contract.

    python3 tests/live.py [http://127.0.0.1:18080]

Standard library only: one POST per step, and the streamable-HTTP answers
read as JSON or as server-sent events, whichever comes back.
"""

from __future__ import annotations

import json
import sys
import urllib.error
import urllib.request

BASE = (sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:18080").rstrip("/")

PLANE = {
    "buildings": [
        {
            "slug": "nexus-inference-alpha",
            "kind": "inference_gateway",
            "min": [-50, -50],
            "max": [50, 50],
            "attendants": [
                {
                    "name": "Archivist Veyra",
                    "role": "coordinator",
                    "at": [0, 0],
                    "radius": 15,
                    "catalog": [
                        {
                            "slug": "inspect-model-topology",
                            "kind": "view",
                            "role": "observer",
                            "endpoint": "mcp://spatial/inspect",
                        }
                    ],
                }
            ],
        },
        {
            "slug": "forge-compute-beta",
            "kind": "compute_cluster",
            "min": [100, -50],
            "max": [220, 70],
            "attendants": [],
        },
    ],
    "tag_prefix": "at:",
}

def registration(arguments: dict) -> dict:
    """A `POST /register` body, as the proxy sends one."""
    return {"arguments": arguments, "template": "template-b", "index": 0, "image": {"digest": "sha256:" + "1" * 64}}


AGENT = {"kind": "agent", "image": {"digest": "sha256:" + "0" * 64}, "template": "template-a", "index": 3, "name": "lookout"}

passed: list[str] = []
failed: list[str] = []


def check(name: str, condition: bool, detail: str = "") -> None:
    if condition:
        passed.append(name)
        print(f"  ok   {name}")
    else:
        failed.append(name)
        print(f"  FAIL {name}{(': ' + detail) if detail else ''}")


def post(path: str, body: dict, headers: dict | None = None) -> tuple[int, dict, dict]:
    data = json.dumps(body).encode()
    request = urllib.request.Request(BASE + path, data=data, method="POST")
    request.add_header("Content-Type", "application/json")
    request.add_header("Accept", "application/json, text/event-stream")
    for key, value in (headers or {}).items():
        request.add_header(key, value)
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            raw = response.read()
            return response.status, dict(response.headers), parse(raw)
    except urllib.error.HTTPError as error:
        raw = error.read()
        return error.code, dict(error.headers), parse(raw)


def parse(raw: bytes) -> dict:
    """A body that is JSON, or a server-sent event stream carrying one message."""
    text = raw.decode("utf-8", "replace").strip()
    if not text:
        return {}
    if text.startswith("{"):
        return json.loads(text)
    for line in text.splitlines():
        if line.startswith("data:"):
            payload = line[5:].strip()
            if payload:
                return json.loads(payload)
    return {"_raw": text}


def rpc(session: str | None, method: str, params: dict | None, ident: int | None) -> tuple[dict, str | None]:
    body: dict = {"jsonrpc": "2.0", "method": method}
    if ident is not None:
        body["id"] = ident
    if params is not None:
        body["params"] = params
    headers = {"Mcp-Session-Id": session} if session else {}
    status, response_headers, answer = post("/mcp", body, headers)
    if status >= 400:
        raise SystemExit(f"{method} answered {status}: {answer}")
    return answer, response_headers.get("mcp-session-id") or session


def call(session: str, name: str, arguments: dict, ident: int, caller: dict | None = AGENT) -> dict:
    params: dict = {"name": name, "arguments": arguments}
    if caller is not None:
        params["_meta"] = {"diverge.network": caller}
    answer, _ = rpc(session, "tools/call", params, ident)
    return answer.get("result", answer)


def text_of(result: dict) -> str:
    return " ".join(block.get("text", "") for block in result.get("content", []) if isinstance(block, dict))


print("== registration ==")
status, headers, answer = post("/register", registration(PLANE))
check("a plane registers with 200", status == 200, f"{status}: {answer}")
grant = (answer.get("permissions") or [{}])[0].get("agents", {})
check("the one grant is tagging over agents", grant.get("actions") == ["tag", "untag"] and grant.get("within") == "any", json.dumps(grant))
check("the grant touches exactly the plane's tags", grant.get("tags") == ["at:forge-compute-beta", "at:nexus-inference-alpha"], json.dumps(grant.get("tags")))

status, _, answer = post("/register", registration(PLANE))
check("a second registration is 409", status == 409 and answer.get("kind") == "registered", f"{status}: {answer}")

print("== a plane that is not one ==")
status, _, answer = post("/register", registration({"buildings": []}))
check("no buildings is 400, and said", status == 400 and "at least one building" in json.dumps(answer), f"{status}: {answer}")

print("== MCP ==")
answer, session = rpc(None, "initialize", {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "live", "version": "1"}}, 1)
check("initialize answers, and a session is minted", session is not None and answer.get("result", {}).get("serverInfo", {}).get("name") == "spatial", json.dumps(answer)[:300])
assert session is not None
rpc(session, "notifications/initialized", None, None)

answer, _ = rpc(session, "tools/list", {}, 2)
names = [tool["name"] for tool in answer.get("result", {}).get("tools", [])]
check("five tools, named", names == ["enter", "leave", "move", "nearby", "world"], json.dumps(names))

result = call(session, "world", {}, 3)
structured = result.get("structuredContent", {})
check("world answers the plane", [b["slug"] for b in structured.get("buildings", [])] == ["nexus-inference-alpha", "forge-compute-beta"], json.dumps(result)[:300])
before = {position["agent"] for position in structured.get("positions", [])}
check("world answers positions as rows, not as the plane", isinstance(structured.get("positions"), list), json.dumps(structured.get("positions"))[:200])

result = call(session, "move", {"x": 200.0, "y": 200.0}, 4)
structured = result.get("structuredContent", {})
check("a move into the open world lands, with no tag", structured.get("building") is None and structured.get("tag") is None and structured.get("x") == 200.0, json.dumps(result)[:300])

result = call(session, "nearby", {"radius": 50.0}, 5)
check("nearby answers from the row just written", result.get("structuredContent", {}).get("agent") == "template-a#3", json.dumps(result)[:300])
structure = call(session, "world", {}, 51).get("structuredContent", {})
check("the move is in the world, and was not there before", "template-a#3" in {position["agent"] for position in structure.get("positions", [])} and "template-a#3" not in before, json.dumps(structure.get("positions"))[:300])
check("the move is in the record of moves", (structure.get("moves") or [{}])[0].get("agent") == "template-a#3", json.dumps(structure.get("moves"))[:200])

result = call(session, "enter", {"building": "nowhere"}, 6)
check("an unknown building is refused with the ones there are", "there is no building" in text_of(result), text_of(result)[:300])

result = call(session, "enter", {"building": "nexus-inference-alpha"}, 7)
check("entering needs the daemon, and says so outside a container", result.get("isError") is True and "daemon" in text_of(result).lower(), json.dumps(result)[:300])

result = call(session, "move", {"x": 1.0, "y": 2.0}, 8, caller=None)
check("a move with no attested agent is refused", result.get("isError") is True and "only an agent" in text_of(result), text_of(result)[:300])

print()
print(f"{len(passed)} passed, {len(failed)} failed")
if failed:
    print("failed: " + ", ".join(failed))
    raise SystemExit(1)
