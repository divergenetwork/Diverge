# steward

A Diverge tool container that gives a **person** a page onto the plane: which buildings there are, who
stands in each, and a box to say something to a room.

```
person ──the viewer's frontend pane──▶ steward /frontend/ ──agents list──▶ daemon   (who is where: the tags)
                                            │
                                            └──api/announce──▶ agents message ──grant?──▶ delivered | forbidden
```

It is the other side of the announcer. Both declare the same reach — `agents: message` within the plane's
tags — so a person's message and an agent's are held to one rule, and the daemon is what refuses the
agents standing outside.

## What a person sees

- One card per building: kind, box, the tag that means "standing here", the agents carrying it, and the
  attendants inside their radii.
- A box and a button per card. What is typed goes to **every** agent in that room, one message each, and
  the answers show per agent: `delivered`, `forbidden`.
- Agents standing nowhere are listed apart; no room speaks to them.

The page reads the plane every five seconds and caches nothing: positions are the agents' tags.

## The doors

| | path | declared |
|---|---|---|
| the page | `/frontend/` | `"frontend": true` |
| the same thing as JSON | `/api/world`, `/api/announce` | `"api": true` |

Both refuse a caller that is not a `client` — the daemon stamps `diverge.network` on every request, and a
page is a person's. An agent's side of the plane is the plane's own tools.

## Declared grant

```json
[{"agents": {"actions": ["list"], "within": "any"}},
 {"agents": {"actions": ["message"], "within": {"any_tags": ["at:nexus-inference-alpha"]}}}]
```

`list` is how the page knows who stands where — a list is the only door to an agent's tags. `message`
reaches only the tagged, so the same tool that shows the world can speak into one room and no other.

## Testing the page without a viewer

```bash
# the frontend asks for a person's stamp; the daemon sets it, so without one it is 403
curl -s localhost:8080/api/world                     # {"error":"no caller is stamped on the request"}
curl -s -H 'diverge.network: {"kind":"client","identity":{"issuer":"…","subject":"joeberg.admin"},"scope":"…"}' \
     localhost:8080/api/world                        # the plane
```
