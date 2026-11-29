---
{
  "type": "dependency_tool",
  "name": "spatial",
  "description": "A world of buildings where an agent's place is state. Entering, walking to a point and leaving put a tag on the agent through the daemon \u2014 `<prefix><building>` \u2014 so proximity becomes something another tool's grant can reach by, and the daemon, not this program, decides what a place permits.",
  "schema": {
    "$schema": "https://json-schema.org/draft/2020-12/schema",
    "title": "Arguments",
    "description": "The arguments a spatial tool is made with.\n\nNothing here is a position: where an agent stands is runtime state,\nkept in the tool's database, and the same plane serves every agent\nthat declares it.",
    "type": "object",
    "properties": {
      "buildings": {
        "description": "The buildings of the world, at least one. A point in more than\none of them belongs to the smallest: the most specific zone\nwins, as a nested area should.",
        "type": "array",
        "items": {
          "$ref": "#/$defs/Building"
        }
      },
      "tag_prefix": {
        "description": "What a position tag begins with, `at:` unless the template says\notherwise. A tag is a convention a template may assume, and\nthis is where the convention is stated: every building is\ntagged `<tag_prefix><slug>`, and the tool declares that exact\nset as the only tags it may put on or take off.",
        "type": "string",
        "default": "at:"
      }
    },
    "additionalProperties": false,
    "required": [
      "buildings"
    ],
    "$defs": {
      "Building": {
        "description": "One building: an operational zone in two dimensions, an\naxis-aligned box, and what stands in it.",
        "type": "object",
        "properties": {
          "slug": {
            "description": "Its name, and the half of its tag: lowercase letters, digits and\nsingle `-` between them, at most 48 characters. `nexus-inference-alpha`\nis tagged `at:nexus-inference-alpha`.",
            "type": "string"
          },
          "kind": {
            "description": "What kind of service the zone is.",
            "$ref": "#/$defs/ServiceKind"
          },
          "min": {
            "description": "The corner with the smaller coordinates: `[x, y]`.",
            "type": "array",
            "items": {
              "type": "number",
              "format": "double"
            },
            "minItems": 2,
            "maxItems": 2
          },
          "max": {
            "description": "The corner with the larger coordinates: `[x, y]`.",
            "type": "array",
            "items": {
              "type": "number",
              "format": "double"
            },
            "minItems": 2,
            "maxItems": 2
          },
          "attendants": {
            "description": "What stands in the building, if anything. Absent, none.",
            "type": "array",
            "items": {
              "$ref": "#/$defs/Attendant"
            },
            "default": []
          }
        },
        "additionalProperties": false,
        "required": [
          "slug",
          "kind",
          "min",
          "max"
        ]
      },
      "ServiceKind": {
        "description": "What a building is for, as `spatial_core` names it.",
        "oneOf": [
          {
            "description": "Where work runs.",
            "type": "string",
            "const": "compute_cluster"
          },
          {
            "description": "Where a model answers.",
            "type": "string",
            "const": "inference_gateway"
          },
          {
            "description": "Where what is remembered is kept.",
            "type": "string",
            "const": "vector_memory"
          },
          {
            "description": "Where what is kept as evidence is kept.",
            "type": "string",
            "const": "artifact_vault"
          },
          {
            "description": "Where what happened is watched.",
            "type": "string",
            "const": "telemetry_hub"
          },
          {
            "description": "Where what is permitted is decided.",
            "type": "string",
            "const": "policy_engine"
          }
        ]
      },
      "Attendant": {
        "description": "One attendant: an endpoint that stands at a point and answers those\nnear it.",
        "type": "object",
        "properties": {
          "name": {
            "description": "The name a person reads on the plate.",
            "type": "string"
          },
          "role": {
            "description": "The role it holds in the world, from the world's own vocabulary:\n`observer`, `agent`, `architect`, `coordinator`, `supervisor`.\nCarried, not judged here.",
            "type": "string"
          },
          "at": {
            "description": "Where it stands: `[x, y]`, inside its building.",
            "type": "array",
            "items": {
              "type": "number",
              "format": "double"
            },
            "minItems": 2,
            "maxItems": 2
          },
          "radius": {
            "description": "How near a caller must be for the attendant to answer it.",
            "type": "number",
            "format": "double"
          },
          "catalog": {
            "description": "The capabilities it offers, if any. Absent, none.",
            "type": "array",
            "items": {
              "$ref": "#/$defs/CatalogItem"
            },
            "default": []
          }
        },
        "additionalProperties": false,
        "required": [
          "name",
          "role",
          "at",
          "radius"
        ]
      },
      "CatalogItem": {
        "description": "One capability an attendant offers, to those whose role reaches it.",
        "type": "object",
        "properties": {
          "slug": {
            "description": "Its name: lowercase letters, digits and single `-` between them.",
            "type": "string"
          },
          "kind": {
            "description": "What kind of capability it is.",
            "$ref": "#/$defs/CatalogItemKind"
          },
          "role": {
            "description": "The role that may use it, from the world's own vocabulary.",
            "type": "string"
          },
          "endpoint": {
            "description": "Where it is served: the endpoint a caller would reach, in\nwhatever naming the deployment uses (`objective://\u2026`,\n`mcp://\u2026`, a tool's MCP method). Carried, not dialled here.",
            "type": "string"
          }
        },
        "additionalProperties": false,
        "required": [
          "slug",
          "kind",
          "role",
          "endpoint"
        ]
      },
      "CatalogItemKind": {
        "description": "What a catalog item is, as `spatial_core` names it.",
        "oneOf": [
          {
            "description": "A read-only projection.",
            "type": "string",
            "const": "view"
          },
          {
            "description": "A multi-step mutation of state.",
            "type": "string",
            "const": "procedure"
          },
          {
            "description": "A stateless deterministic call.",
            "type": "string",
            "const": "function"
          },
          {
            "description": "A long-running sandboxed task.",
            "type": "string",
            "const": "worker_task"
          }
        ]
      }
    }
  },
  "memory": 268435456,
  "disk": 268435456,
  "mode": "lazy",
  "scope": "template"
}
---

# Spatial

A plane an agent stands in: buildings with boxes and kinds, attendants
with interaction radii and catalog items, and one row per agent saying
where it is now. The plane is the template's — every agent that
declares this tool stands in one world — and it is the same world
across restarts, because the positions are in the tool's database and
the places are tags on the daemon's agent records.

## The tools

| tool | parameters | does |
|---|---|---|
| `enter` | `building` | lands the caller at the building's attendant, or its middle where none stands there, and puts the position tag on it |
| `leave` | none | takes the tag off; the caller stays at the point it last stood, in the open world |
| `move` | `x`, `y` | walks to a point; entering a building tags, leaving every building untags |
| `nearby` | `radius` (default 25) | attendants within their own radius and the other agents within yours |
| `world` | `moves` (default 50, at most 500) | the plane, everyone's place, and the most recent changes of place |

`world` answers any caller. The other four change a place, so they need
an agent of this daemon's: the caller is the one the daemon attests under
`diverge.network` on the request's `_meta`, never one named in arguments.

## What it declares, and why

At registration the tool answers one grant:

    [{"agents": {"actions": ["tag", "untag"], "within": "any",
                 "tags": ["<prefix><slug>", ...]}}]

A tagging grant's `within` is `"any"` or a list of agents — the daemon has
no `"attached"` word for tagging — so the reach cannot be narrowed to the
agents attached to the tool. The bound is the tag set instead: the tool
may put a plane tag on any agent and take it off, and it may touch no
other tag, ever. The slugs come from the arguments, so the declaration is
as narrow as the world the template states, and the daemon records every
refusal.

Nothing here decides what a place permits. Another container's grant can
reach agents by tag — `{"agents": {"actions": ["message"], "within":
{"tags": ["at:nexus-inference-alpha"]}}}` — and that is the gate: this
tool says where everyone stands, the daemon says what standing there
allows.

## The world

    {"buildings": [{"slug": "nexus-inference-alpha",
                    "kind": "inference_gateway",
                    "min": [-50, -50], "max": [50, 50],
                    "attendants": [{"name": "Archivist Veyra",
                                    "role": "coordinator",
                                    "at": [0, 0], "radius": 15,
                                    "catalog": [{"slug": "inspect-model-topology",
                                                 "kind": "view",
                                                 "role": "observer",
                                                 "endpoint": "mcp://spatial/inspect"}]}]}],
     "tag_prefix": "at:"}

The shape follows `spatial_core`'s tables — box, kind, attendant with a
radius, catalog item with a required role — so a deployment written
against that schema reads across without a translation table. A point in
two overlapping buildings belongs to the smallest. A catalog item is
carried, not dialled: what a caller may do with it is granted elsewhere.

## How it runs

As a dependency tool, declared by an agent's image, of the `template`
scope: one plane for every agent that declares it, its database the
`template` one. Lazy: stopping the container loses nothing, since the
positions are in the database and the places are in the daemon.
