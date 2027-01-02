---
name: diverge-storage
description: Storage in Diverge through the `diverge` CLI — the one Postgres server the civilization serves into its containers (`diverge run postgres get|list` and `diverge run postgres compartments list|get|tag|untag|create|connect|delete`), each compartment a database of its own on it, the three compartments every container reaches, one per scope `instance`, `template` or `image`, which of them are shared, how each is removed, listing open container connections. Load it when a program needs to keep something past its container's end, or when you need to know where a container's database is, what is in it, or how it is removed.
---

# Diverge storage: Postgres

A container's own disk goes with the container. What outlives it is in **Postgres**: the one Postgres
server the *civilization* serves into its containers. Each container reaches three compartments on it with
no credential: its own, its template's and its image's. Each compartment is a database of its own.

Every command is `diverge run <family> <leaf> [BODY]`, the body one JSON object. `request-schema` and
`response-schema` beneath any leaf print the exact shapes and dial nothing. Global flags
(`--civilization`, `--account`, `--jq`, `--timeout`) go right after `run`. Every body also accepts
`justification`, why you are running the command (see `diverge-access`), and `relay` (see `diverge-civilizations`). Every leaf can answer `"unauthorized"`,
`{"unauthorized_with_message":…}` or `{"unauthorized_with_error":…}` (`diverge-access`) and `{"error":…}`.

---

# Postgres

The civilization serves exactly **one** Postgres server into its containers, and keeps its own records on
it too. Which server is the civilization's `postgres` setting (`diverge civilization postgres get`: `local`, a
Postgres the civilization runs beside itself, the default; or `remote`, one it dials), read at start.
Nothing on the wire changes it; see `diverge-config`.

What a container sees: its own proxy listens for Postgres on three loopback ports, one per **scope**,
**no password**. The **port** the driver dials picks the scope: `81` is `instance`, `82` is
`template`, `83` is `image`. Nothing else is chosen: every connection is the compartment's owner. The URL has a
user, `admin`, because some drivers fail without one, and no path; whatever user and database name a driver
sends are read by no one. The civilization authenticates toward the real database for it.

```
postgres://admin@127.0.0.1:81?sslmode=disable
postgres://admin@127.0.0.1:82?sslmode=disable
postgres://admin@127.0.0.1:83?sslmode=disable
```

Each scope reaches one **compartment**: a Postgres database on the civilization's server and the one role
that owns it. Both have the compartment's name, `d` and 25 base-36 characters, which a session reads as
`current_database()`.

- The owner owns its database, every schema and every object in it, including the `public` schema.
  Unqualified names land in `public` (the default search path).
- Inside its database the owner may create schemas of its own, and extensions Postgres marks
  trusted (`CREATE EXTENSION` of a trusted extension).
- There is no other role in a compartment, and a program cannot make one. To show someone only part of what a
  compartment holds, the program itself decides what it returns.
- Only the compartment's owner connects to the database. A connection reaches its one
  compartment's database and no other, so another compartment's tables cannot be reached at all.

Which compartment each scope reaches:

| container | `instance` | `template` | `image` |
|---|---|---|---|
| an agent | that agent's own | every agent's of the same agent template | every agent's of the same image digest |
| a tool an agent owns (its image's `scope` is `instance`) | that tool's own: that agent's, for that tool template | every tool's of the same tool template, under whatever owner | every tool's of the same image digest |
| a tool that is nobody's in particular (owner `"template"`; its image's `scope` is `template`) | **none**: the connection is refused | the same | the same |

- One connection reaches exactly one compartment. A program may hold any number of connections to
  each, so a pool per scope is the ordinary case. No single query reaches two compartments.
- When the server has no connections left, a new one is not refused: it waits in line until one closes, and the
  program sees only a slow connect. A program that holds all of its connections while it opens one more can wait
  on itself, so keep a pool small and close what is not in use.
- A connection to port `81` from a tool whose owner is `"template"`, which runs for no one agent, is
  refused with Postgres's own error for a database that does not exist (SQLSTATE `3D000`). A wrong
  name in the URL changes nothing: the port alone decides.
- A compartment is made by the first connection to it (or by `postgres compartments create`): its
  record, its role and its database together. Before that it does not exist: it is not listed and cannot be tagged or deleted. A
  container that never opens a connection to one of its three leaves that one unmade, and a connection
  makes only the one compartment its port reaches.
- A program built with the Rust SDK asks for the URL with `client.postgres_url(Scope::Instance)` (or
  `Template`, `Image`).

How each compartment goes away:

| compartment | removed |
|---|---|
| an agent's `instance` | with the agent's delete |
| an agent's `template` | with the agent template's delete |
| a tool's `instance` | with the tool: with its delete (`tools delete`), or with the delete of the agent that owns it. A tool taken from its agent keeps it, and has it again when the agent has the tool again |
| a tool template's `template` | **only** with the tool template: with its delete (`tools templates delete`), or with the delete of an agent that alone uses it and owns the tool it names as its authorizer (`diverge-access`). It stays while the tools made from the template come and go, and no `postgres compartments delete` removes it |
| an `image` | only by `postgres compartments delete`. An agent's image: only while no existing agent template contains the digest. A tool's image: only while no existing tool template contains the digest |

Removing a compartment drops its database with everything in it (every schema, table and extension),
then its role. It cannot be undone.

## `postgres get`: which database

```bash
diverge run postgres get        # {"mode":{"kind":"local"}}  or  {"mode":{"kind":"remote","url":"postgres://user@host:5432/db"}}
```

The body is `{}`. A remote URL is answered with its password taken out.

## `postgres list`: open container connections

```bash
diverge run postgres list
diverge run postgres list --watch
```

One line per connection a container holds open through the database now, oldest first, then
`"listed"`:

```json
{"added":{"id":17,"container":{"agent":{"template":"…","index":0}},"opened":"2026-11-10T09:01:02Z"}}
```

`container` is `{"agent":{"template":…,"index":…}}` or `{"tool":{"template":…,"owner":…}}`.
`compartment` is which of the container's three the
connection reaches, in the form below. A container holding a pool is listed once per connection,
told apart by `id`. There is no filter and no count. With `--watch`, connections are printed as
`{"added":…}` when they open and `{"removed":…}` when they close. Use it to see which containers are
actually using their database.

## `postgres compartments`: list, get, tag, untag, create, connect, delete

A compartment is named by one JSON object, its one member saying which of the three it is:

| form | names |
|---|---|
| `{"instance":{"agent":<agent>}}` | an agent's own. `<agent>` is `{"name":…}` or `{"template":…,"index":…}` |
| `{"instance":{"tool":{"template":"<tool template id>","owner":{"agent":<agent>}}}}` | a tool's own. Only a tool an agent owns has one: a tool whose owner is `"template"` has no `instance` compartment |
| `{"template":{"kind":"agent"\|"tool","template":"<id>"}}` | a template's: an agent template's or a tool template's |
| `{"image":{"digest":"sha256:…"}}` | an image's |

The civilization always answers an agent by template and index, a tool's owning agent included. A list filter
matches that form only.

```bash
diverge run postgres compartments list                              # {"added":…}… "listed"
diverge run postgres compartments list '{"deletable":true}'         # what a delete would be allowed for now
diverge run postgres compartments list '{"scopes":["image"]}' --watch
diverge run postgres compartments get '{"compartment":{"image":{"digest":"sha256:…"}}}'
diverge run postgres compartments tag '{"compartment":{"template":{"kind":"tool","template":"<id>"}},"tags":["keep"]}'
diverge run postgres compartments untag '{"compartment":{"instance":{"agent":{"name":"echo"}}},"tags":["keep"]}'
diverge run postgres compartments delete '{"compartment":{"image":{"digest":"sha256:…"}}}'
```

### Reaching a compartment from outside its container: `create`, `connect`

For working on the data itself, such as moving what an old compartment holds into a new one.

```bash
# Make a compartment before any connection has. -> "created" | "exists" | "not_found" | "unauthorized" | {"error":…}
diverge run postgres compartments create '{"compartment":{"instance":{"agent":{"name":"echo"}}}}'

# Run SQL in a compartment, as its owner, and print what it returns.
diverge run postgres compartments connect '{"compartment":{"instance":{"agent":{"name":"echo"}}}}' \
  --sql 'SELECT id, name FROM notes ORDER BY id'
# {"row":{"id":"1","name":"first"}}
# {"row":{"id":"2","name":null}}
# {"done":"SELECT 2"}
```

- `create` answers `"not_found"` where there is nothing to make it for: no such agent, tool
  or template, or an image no template contains. `"exists"` changes nothing.
- `connect` makes the compartment if it is not there yet, and reaches one that is on record even where its
  agent, tool or template is gone.
- `connect` runs one `--sql`, which may hold several statements separated by `;`. It prints one line per
  row (`{"row":{<column>:<text or null>}}`, every value as text), `{"done":"<tag>"}` per statement,
  `{"notice":{…}}`, and `{"error":{"severity":…,"code":"<SQLSTATE>","message":…}}` for a statement that
  failed. Then it ends. It is not an interactive session.
- The owner owns its own database and nothing else: a `connect` reads and writes that one compartment only.
- A `delete` of the compartment answers `"in_use"` while a `connect` is open on it.

One list item:

```json
{"added":{"compartment":{"image":{"digest":"sha256:…"}},"kind":"agent","created":"2026-11-25T09:01:02Z","deletable":false,"connections":2}}
```

| member | meaning |
|---|---|
| `compartment` | which one, in the form above |
| `kind` | `"agent"` or `"tool"`: what kind of container it is of. For an `image`, the `type` its image's `DIVERGE.md` states |
| `tags` | absent when empty |
| `created` | since when it is on record |
| `deletable` | whether `delete` would be allowed now, connections apart. Always `false` for the compartments that go with an agent, a tool or their template |
| `connections` | how many connections containers hold through it now |

List filter, all optional; a list matches any one of its items:

| member | matches |
|---|---|
| `compartments` | exactly these, each in the answered form |
| `scopes` | `"instance"`, `"template"`, `"image"` |
| `kinds` | `"agent"`, `"tool"` |
| `templates` | template ids: a `template` compartment's own, an agent's `instance`'s agent template, a tool's `instance`'s tool template |
| `images` | image digests: an `image` compartment's own |
| `deletable` | `true` or `false` |
| `all_tags`, `any_tags` | tags |
| `created_from`, `created_to` | inclusive RFC 3339 bounds |
| `count` | keep to the first N that match |

Answers:

| leaf | answers |
|---|---|
| `list` | `{"added":<item>}`…, `"listed"`; with `--watch` also `{"changed":…}`, `{"removed":…}` |
| `get` | `{"found":<item>}`, `"not_found"` |
| `tag` | `"tagged"`, `"not_found"` |
| `untag` | `"untagged"`, `"not_found"` |
| `delete` | `"deleted"`, `"not_found"`, `"not_deletable"`, `"in_use"` |

- **Only an `image` compartment is ever deleted by this command.** An `instance` compartment goes with its
  agent or its tool, and a `template` compartment with its template: both always answer `"not_deletable"`.
- `"not_deletable"`: the compartment goes with what it is of, or what keeps it is still there (a
  template that contains the image). Nothing changed.
- `"in_use"`: a container holds a connection through it.
  Nothing changed. Wait for the container to stop and retry. A tool stays up until nothing holds it
  for `idle_seconds`, and an agent that has it holds an eager one
  (see `diverge-tools`).
- To empty a tool template's `template` compartment, take the tool from every agent that has it, then
  `diverge run tools templates delete '{"id":"<id>"}'`. An agent that comes to have the same template
  again gets a new tool with new, empty compartments.

`connect` is full read and write of a compartment's data: an authorizer should allow it narrowly.

## Not verified

- No request was run live while writing this (the civilization was down); answers are from the SDK's
  response types, the civilization's handlers and the CLI's `response-schema`.

## When this task is done

Load the `diverge` skill again before starting the next Diverge task: it is the index, and it says which
skill the next task needs.
