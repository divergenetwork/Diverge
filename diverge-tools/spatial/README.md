# spatial

A Diverge tool container: a world of buildings where **an agent's place is state**.

Spatial orchestration usually means one thing — a scheduler that puts agents
somewhere and a policy engine that decides what "somewhere" permits. Diverge
already has both halves: the daemon schedules, and a grant can reach records
**by tag**. This tool adds only what was missing: a place to stand.

```
agent ──enter "nexus-inference-alpha"──▶ spatial ──agents tag at:nexus-inference-alpha──▶ daemon
                                            │
                                            └── row in its own database: who stands where
```

The daemon's record is the authority. The tool's database is a cache for
looking around (`nearby`, `world`), written after the tag is on and cleared
after it is off, so it never says an agent is somewhere the daemon does not.

## The five tools

| tool | parameters | does |
|---|---|---|
| `enter` | `building` (slug) | lands the caller at the building's attendant, or its middle, and puts `<prefix><slug>` on it |
| `leave` | none | takes the tag off; the caller stays at the point it last stood, in the open world |
| `move` | `x`, `y` | walks; entering a building tags, leaving every building untags |
| `nearby` | `radius` (default 25) | attendants within their own radius, and other agents within yours |
| `world` | `moves` (default 50, max 500) | the whole plane, everyone's place, and recent changes |

`world` answers any caller; the other four need an agent of the daemon's, as the
proxy attests it on `_meta`. Nothing reads a caller named in arguments: a caller
that could name another could move it.

## `"attached"` is the reach

The one grant declared at registration is a tagging grant over agents:

```json
[{"agents": {"actions": ["tag", "untag"], "within": "attached", "tags": ["at:nexus-inference-alpha", "…"]}}]
```

The reach is the agents attached to the tool: those whose latest registration
declares it, which are exactly the agents that can call it. The bound within
that is the **tag set**: this tool may put `at:<slug>` on an agent that stands
on the plane and take it off, and it may touch no other agent and no other tag,
ever. The slugs are the template's own, named in the arguments, so the
declaration is as narrow as the world it states.

## Scoped to a template

`scope`: `template` — one plane for every agent that declares it, and its
database is the `template` one for the same reason. `mode`: `lazy`; stopping the
container loses nothing, because the positions are in the database and the tags
are in the daemon.

## Arguments

```json
{
  "buildings": [{
    "slug": "nexus-inference-alpha",
    "kind": "inference_gateway",
    "min": [-50, -50], "max": [50, 50],
    "attendants": [{
      "name": "Archivist Veyra", "role": "coordinator",
      "at": [0, 0], "radius": 15,
      "catalog": [{"slug": "inspect-model-topology", "kind": "view",
                   "role": "observer", "endpoint": "mcp://spatial/inspect"}]
    }]
  }],
  "tag_prefix": "at:"
}
```

The shape follows `spatial_core`'s tables — an axis-aligned box with a kind, an
attendant with an interaction radius, a catalog item with a required role — so a
deployment written against that schema reads across without a translation table.
Validation refuses a slug that is not one name, a box that is not a box, an
attendant standing outside its building, a radius that is not positive, and a
prefix that could not be half a tag.

## Building it

From the workspace root:

```bash
podman build -f diverge-tools/spatial/Containerfile .
```

## Testing it

```bash
cargo test -p diverge-tool-spatial                       # the plane's arithmetic
cargo run  -p diverge-tool-spatial -- --schema           # the arguments' schema
```

The HTTP surface is exercised by `tests/live.py`, which runs the binary against a
Postgres of its own (`SPATIAL_TEST_DATABASE_URL` — a test seam, never set in an
image):

```bash
docker run -d --rm -e POSTGRES_PASSWORD=x -e POSTGRES_USER=diverge -e POSTGRES_DB=template -p 55432:5432 postgres:16
SPATIAL_TEST_DATABASE_URL=postgres://diverge:x@127.0.0.1:55432/template PORT=18080 ./target/debug/spatial &
python3 tests/live.py http://127.0.0.1:18080
```

## What it does not do

- **No gating.** It writes tags; the daemon decides what a tag permits, through
  another container's grants. That is the point: one authority, not two.
- **No execution.** Catalog items are carried, not dialled. A capability inside a
  building is a tool that agent can call, and the plane only says where it stands.
- **No scheduler.** Where a container runs is the daemon's and the provider's.
