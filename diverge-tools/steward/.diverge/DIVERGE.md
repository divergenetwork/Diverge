---
{
  "type": "tool",
  "name": "steward",
  "description": "The page a person looks at a plane through, and speaks into a room from.",
  "schema": {
    "$schema": "https://json-schema.org/draft/2020-12/schema",
    "title": "Arguments",
    "description": "The arguments a steward is made with.",
    "type": "object",
    "properties": {
      "buildings": {
        "description": "The buildings of the world, at least one.",
        "type": "array",
        "items": {
          "$ref": "#/$defs/Building"
        }
      },
      "tag_prefix": {
        "description": "What a position tag begins with, `at:` unless the template says\notherwise: every building is `<tag_prefix><slug>`.",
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
        "description": "One building: an axis-aligned box in two dimensions.",
        "type": "object",
        "properties": {
          "slug": {
            "description": "Its name, and the half of its tag: lowercase letters, digits and\nsingle `-` between them, at most 48 characters.",
            "type": "string"
          },
          "kind": {
            "description": "What kind of service the zone is.",
            "$ref": "#/$defs/ServiceKind"
          },
          "min": {
            "description": "The corner with the smaller coordinates.",
            "type": "array",
            "items": {
              "type": "number",
              "format": "double"
            },
            "minItems": 2,
            "maxItems": 2
          },
          "max": {
            "description": "The corner with the larger coordinates.",
            "type": "array",
            "items": {
              "type": "number",
              "format": "double"
            },
            "minItems": 2,
            "maxItems": 2
          },
          "attendants": {
            "description": "What stands in the building, if anything.",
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
        "description": "What a building is for.",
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
            "description": "Where evidence is kept.",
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
        "description": "One attendant: an endpoint that stands at a point.",
        "type": "object",
        "properties": {
          "name": {
            "description": "The name a person reads on the plate.",
            "type": "string"
          },
          "role": {
            "description": "The role it holds in the world.",
            "type": "string"
          },
          "at": {
            "description": "Where it stands, inside its building.",
            "type": "array",
            "items": {
              "type": "number",
              "format": "double"
            },
            "minItems": 2,
            "maxItems": 2
          },
          "radius": {
            "description": "How near a caller must be for it to answer.",
            "type": "number",
            "format": "double"
          },
          "catalog": {
            "description": "What it offers, as the plane tool carries it. The page shows the\nname and role; the endpoint is carried, not dialled, so that one\nplane document serves the agent's tool and this one verbatim.",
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
        "description": "One thing an attendant offers.",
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
            "description": "Where it is served, in whatever naming the deployment uses.",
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
  "scope": "instance",
  "frontend": true,
  "api": true
}
---

# Steward

A person's door onto a plane: a page that shows which buildings there
are, who stands in each, and a box to say something to a room.

The page is `/frontend/`; the same thing as JSON is `/api/world` and
`/api/announce`. Both are a person's — the daemon stamps the caller on
every request and this program refuses anything that is not a client's,
as `chat`'s frontend does. An agent's side of the plane is the plane's
own tools; a person's is here.

## The page

- One card per building: its kind, its box, the tag that means "standing
  here", the agents whose tags carry it, and the attendants within them.
- A box and a button per card: what you type goes to **every** agent in
  that room, one message each, and the answers are shown as the daemon
  gave them — `delivered` or `forbidden`, per agent.
- Agents standing nowhere are listed apart, and no room speaks to them.

It reads the plane again every five seconds. Nothing is cached: the
positions are the agents' tags, read from the daemon each time.

## What it declares

    [{"agents": {"actions": ["list"], "within": "any"}},
     {"agents": {"actions": ["message"], "within": {"any_tags": ["at:nexus-inference-alpha", …]}}}]

The first is how the page knows who stands where — a list is the only
door to the tags. The second is the same reach the announcer declares,
so a person's message and an agent's are held to one rule, and both are
refused by the daemon rather than by the program.

## The API

| request | answers |
|---|---|
| `GET /api/world` | `{you, tag_prefix, rooms:[{slug,kind,min,max,attendants,tag,agents}], elsewhere}` |
| `POST /api/announce` `{building, text}` | `{building, tag, spoken:[{agent, answer}]}` |

`answer` is `delivered`, `forbidden`, `no_chat` or `{failed: …}` per agent.

## Running it

As a standalone tool of the `lazy` mode: it is deployed when a request
reaches it and stopped when the last hold leaves. The page lives in the
viewer's frontend pane, which serves it through the daemon and tells it
the person's theme; the styles here use the theme's tokens and stand on
their own where the viewer sets none.
