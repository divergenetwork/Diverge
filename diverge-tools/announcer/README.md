# announcer

A Diverge tool container that sends **one message and reports what the daemon said** — `delivered` for
an agent the tool's grant reaches, `forbidden` for one it does not.

It exists to make one sentence true where it can be re-run: *a place is a precondition of speaking to
someone, and the daemon decides.*

```
agent ──announce {agent, text}──▶ announcer ──agents message──▶ daemon ──grant?──▶ delivered | forbidden
                                                                  │
                                                                  └── refusal recorded in the event log
```

## What it declares

```json
[{"agents": {"actions": ["message"], "within": {"any_tags": ["at:nexus-inference-alpha"]}}}]
```

`within` is a tag reach: the tool may message an agent carrying **any one** of the tags named, and no
other agent for any reason. Paired with a plane that tags an agent `at:<slug>` when it enters a building, the grant
is "may speak to the people in this room".

The tags come from the tool's **arguments**, not its image, so the same image serves one room here and
another there, held to whichever it was given.

## The tool

| tool | parameters | does |
|---|---|---|
| `announce` | `agent`, `text` | sends one chat message and answers the daemon's word |

`agent` is by name, or by template and index. The answers: `delivered`, `forbidden`, `no_chat`,
`unsupported`, `failed`. `forbidden` is not an error of this program — it is the world saying the agent
stands nowhere this tool may reach.

## Building

From the workspace root:

```bash
podman build -f diverge-tools/announcer/Containerfile .
```

A build container usually has no egress; when `apk add` fails with a DNS error, build the binary on the
host (`cargo zigbuild --release --target x86_64-unknown-linux-musl`) and use a Containerfile of
`FROM` + `COPY` + `chmod` only.
