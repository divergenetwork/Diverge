---
{
  "type": "dependency_tool",
  "name": "announcer",
  "description": "Messages the agents standing inside one place, and the daemon refuses every other.",
  "schema": {
    "$schema": "https://json-schema.org/draft/2020-12/schema",
    "title": "Arguments",
    "description": "The arguments an announcer is made with.",
    "type": "object",
    "properties": {
      "tags": {
        "description": "The tags a message may reach: one or more, each a tag the plane\nputs on an agent \u2014 `<prefix><slug>` \u2014 and no other. An agent\ncarrying none of them is refused by the daemon, whatever this\ntool asks.",
        "type": "array",
        "items": {
          "type": "string"
        }
      }
    },
    "additionalProperties": false,
    "required": [
      "tags"
    ]
  },
  "memory": 268435456,
  "disk": 268435456,
  "mode": "lazy",
  "scope": "template"
}
---

# Announcer

One message, and the daemon's answer. This tool exists to show where
authority sits: it declares one grant at its registration, and the daemon
judges every message it asks for against it.

## The tool

| tool | parameters | does |
|---|---|---|
| `announce` | `agent`, `text` | sends one chat message to that agent, and answers what the daemon said |

`agent` is by name — as its create gave it — or by template and index.

The answer is the daemon's word, carried back unchanged:

- `delivered` — the agent's program has the message;
- `forbidden` — the tool's grant does not reach that agent, and nothing was sent;
- `no_chat` — the agent's image does not chat;
- `unsupported` — the image refused a modality the message carried.

`forbidden` is not an error of this program. It is the world saying the
agent stands nowhere this tool may reach.

## What it declares

At registration, from its arguments:

    [{"agents": {"actions": ["message"], "within": {"any_tags": ["at:nexus-inference-alpha"]}}}]

`within` is a tag reach: the tool may message an agent that carries
**any one** of the tags named, and no other agent for any reason. Pair it with a
plane that puts `at:<slug>` on an agent when it enters a building, and
the grant becomes "may speak to the people in this room" — enforced by
the daemon, before anything is delivered, and recorded when it is refused.

The tags are the arguments', not the image's, so the same image serves
one room here and another there, held to whichever it was given.

## Running it

As a dependency tool of the `template` scope: one announcer for every
agent that declares it, so one call is one world's answer. Lazy; it
holds nothing between calls.
