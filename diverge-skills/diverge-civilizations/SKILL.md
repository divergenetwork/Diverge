---
name: diverge-civilizations
description: Connecting a Diverge civilization to providers and to other civilizations. Covers provider records (`diverge run providers add|get|list|edit|delete|enable|disable|tag|untag`, incoming vs outgoing direction, ips and address, the pool of connections the civilization keeps to each, what an edit and a disable do to its connections and to the runs on them, status, capabilities and capacity), remote civilization records (`diverge run civilizations add|get|list|edit|delete|tag|untag`, the required `address` a civilization is dialled at, the id as the hash of the two identities, `connections`), how one civilization reaches another (it dials the record's address itself and keeps a pool of connections open there, which every use shares; the other civilization must be reachable there and must have this civilization's identity as an account), what a delete and an address edit do, the `relay` member every request may carry to have another civilization serve it, giving an agent here a tool that another civilization runs (an entry of the agent's `tools` that names the civilization, set with `diverge run agents edit`), and mounting a volume that is on another civilization. Load it when a provider shows `disconnected`, when adding or changing a provider, when making two civilizations talk, when a request should run on another civilization, or when an agent needs a tool or a volume that lives on another civilization.
---

# Diverge civilizations: providers, remote civilizations, relay, another civilization's tools

A **provider** is where containers run and volumes live; a civilization works with the providers it has records
of. A provider carries nothing between civilizations. A civilization reaches another civilization by **dialling it**, at the
address its **remote civilization record** names (one account of ours on another civilization). With such a record a
civilization may serve any request **on** the remote (`relay`), give its own agents a tool that runs on the
remote (an entry of the agent's `tools` that names the remote civilization), mount a volume that is on the
remote, and look for images there.

All commands are `diverge run <family> <request> '<JSON body>'`, one compact JSON line per answer. Run
`<command> request-schema` / `response-schema` for exact shapes. An identity is always
`{"issuer":"…","subject":"…"}`. Grants named below are explained in `diverge-access`.

**What has never been run live:** everything civilization-to-civilization. One civilization dialling another, `relay`,
another civilization's tools on an agent and a volume mounted from another civilization are described from the source
only. Provider records with an outgoing provider are live-proven. Expect to debug the two-civilization flow; see
"Not verified" at the end.

## 1. Provider records (`diverge run providers …`)

One record per provider identity. The record says which end dials and whether the civilization works with the
provider (`enabled`). A provider runs this civilization's containers, keeps its volumes and its images, and
exposes its tools. Another civilization is never reached through a provider.

### Add

```bash
# Outgoing: the civilization dials the provider. Dialled at once when enabled.
diverge run providers add '{"identity":{"issuer":"https://identity.diverge.network","subject":"ronald.provider"},
  "direction":"outgoing","address":"127.0.0.1:14979",
  "description":"local podman provider","tags":["local"]}'

# Incoming: the provider dials the civilization; admitted only from these source IPs (absent = any, [] = none).
diverge run providers add '{"identity":{"issuer":"https://issuer.example","subject":"edge-provider"},
  "direction":"incoming","ips":[{"type":"cidr","cidr":"10.0.0.0/24"},{"type":"ip","ip":"203.0.113.7"}]}'
# -> "added" | "exists" | "forbidden" | {"error":…}
```

Members: `identity` (required), `direction` with its own members beside it (`address` for `outgoing`: a
`host:port` dialled as `ws://host:port/`, or a full URL; `ips` for `incoming`), `enabled`
(default `true`), `description` (your own note about the provider; the provider never sees it), `tags`.
Grant: `{"providers":["add"]}`.

Rules:

- Exactly one direction per provider. An incoming provider is never dialled; an outgoing provider that
  dials in is refused. An IP is never a dial target, and an address is never an IP filter.
- Every connection is encrypted after its handshake, with keys only its two ends hold.
- The mutual handshake establishes the provider's identity; an outgoing dial is refused unless the
  identity that answers is the record's.
- The other side must agree: the provider's `incoming` setting must list this civilization's identity (and,
  for an incoming provider, its `outgoing` must dial this civilization), and each must have its own `identity` set, signed in
  under its root. The two need not be at the same issuer. See `diverge-config`.
- The civilization keeps a **pool of connections** to each enabled provider, and puts each thing it asks of
  the provider on one drawn at random, the likelier the more room it has. To an outgoing provider it opens
  them itself: never
  fewer than its `connections min` nor more than its `connections max` (settings of the civilization,
  `diverge-config`), with the unused ones it has no need of closed. An incoming provider opens its own,
  as many as it will (Diverge's own provider opens one), and the civilization uses every one and opens none.
  All of them are the one provider.
- **A container's run is on one of those connections for its whole life.** If that connection is lost
  the run ends (`undeployed` with `provider_lost`), whether or not other connections to the provider are
  open, and nothing on another connection is touched. The container is started again as after any
  unexpected end: on its next use, or at once where it is eager or held.

### Read: status, capabilities, capacity

```bash
diverge run providers list                      # {"added":{…}} per provider, then "listed"
diverge run providers list '{"connected":true,"enabled":true}'
diverge run providers get '{"identity":{"issuer":"https://identity.diverge.network","subject":"ronald.provider"}}'   # {"found":{…}}
diverge run providers list --jq '.added? | {subject: .identity.subject, status: .status.type, enabled}'
```

A provider item: `identity`, `direction` (+ `address` or `ips`), `enabled`, `description`, `tags`,
`created`, `creator`, `status`, `capacity`.

- `status.type` is `disconnected`, `connected` (with `info`), or `different_version` (with `info`). It
  is the provider's, whatever the number of connections: `connected` is at least one connection the
  civilization uses, `disconnected` is none.
- A `disconnected` provider carries `status.reason` where the civilization knows one: why its last dial made no
  connection, or that its last connection ended. It is absent for a disabled provider, and for one no
  connection was yet made or tried with. Read it first. The civilization dials an outgoing provider again five
  seconds after a dial that failed, for as long as the record is enabled, so a `reason` that keeps saying
  the same thing is a problem to fix on the provider's side or the network, not something a restart of
  the civilization cures.
  `info` is what the provider answered: `version` and `capabilities`. A provider counts as `connected`
  only once that answer is cached. **`different_version`** means one connection is held open, no other
  is opened, and the provider is used for nothing (no container, volume or image) until civilization and
  provider are the same version.
- `capabilities` says which optional parts the provider serves: `containers` (an object, there when it
  runs containers: `platforms`, the platforms it runs, such as `["linux/amd64"]`, and `memory_usage` and
  `disk_usage`, each `true` when it says how much of that a running container is using), `images` (an object:
  `store`, there when it keeps a Store, with `build` there when it builds and naming the `platforms` it
  builds for; and `registries`, the registries it pulls from), `volumes_persistent` / `volumes_ephemeral` /
  `volumes_read_only` (each an object of `create`, `mount`, `fuse_serve`, `mount_many`, `fuse_serve_many`,
  `mount_and_fuse_serve`), and `expose`
  (an empty object, present only when the provider serves frontends and APIs to the public). A member
  absent is the capability absent. The civilization asks a provider nothing its capabilities exclude.
- `capacity` is the provider's latest answer, polled every ten seconds (fixed; not configurable):
  `volumes_disk`, `images_disk`, `container_memory`, `container_disk`, `fuse_disk`, in bytes.
  `container_disk` is the room a container's `disk` and its ephemeral volume mounts' `overlay_disk` are
  reserved from. `fuse_disk` is a separate room, for an ephemeral FUSE serve's `overlay_disk`. Absent unless
  `connected`.
- List filter members: `identities`, `connected`, `enabled`, plus `count`. `providers list --watch` keeps
  the list open: a status or capacity change arrives as `{"changed":{…}}`.

If a record stays `disconnected`: the provider is down or unreachable at `address`; the civilization's identity
is not in the provider's `incoming`; the civilization or the provider has no `identity` set, or it is not signed in; or the record is disabled.
The civilization keeps redialling an enabled outgoing provider, so fix the cause and list again.

### Change

```bash
# Edit: every member given replaces the record's; absent members stay.
diverge run providers edit '{"identity":{"issuer":"…","subject":"ronald.provider"},"description":"main provider"}'
# An incoming provider's source IPs: a value replaces them, null admits any IP.
diverge run providers edit '{"identity":{"issuer":"…","subject":"edge-provider"},"ips":[{"type":"cidr","cidr":"10.0.1.0/24"}]}'
# -> "edited" | "not_found" | "forbidden" | {"error":…}

diverge run providers disable '{"identity":{"issuer":"…","subject":"ronald.provider"}}'   # -> "done" | "not_found" | "forbidden"
diverge run providers enable  '{"identity":{"issuer":"…","subject":"ronald.provider"}}'   # -> "done"
diverge run providers tag     '{"identity":{"issuer":"…","subject":"ronald.provider"},"tags":["gpu"]}'   # -> "tagged"
diverge run providers untag   '{"identity":{"issuer":"…","subject":"ronald.provider"},"tags":["gpu"]}'   # -> "untagged"
diverge run providers delete  '{"identity":{"issuer":"…","subject":"ronald.provider"}}'
# -> "deleted" | "not_found" | "enabled" | "in_use" | "forbidden" | {"error":…}
```

What `edit` takes: `identity` (names the record), `ips`, `description`. Nothing else: a body naming any
other member, `direction` and `address` included, fails to parse.

- **`ips`**: absent = leave as is, `null` = clear (any IP), a value = set. **`description`**: absent = leave,
  a value = set.
- **Fixed for the record's life:** the identity, the direction (incoming or outgoing) and an outgoing
  record's `address`. A provider reached another way is a `disable`, a `delete` and an `add`.
- **`ips` belongs to an incoming record.** `ips` (a value or `null`) on an outgoing record is refused with
  an `error`, and nothing changes.
- **An edit closes none of the provider's connections**, and no container stops, with one exception:
  each connection whose source IP the new `ips` no longer admit is closed.

Pitfalls, all of which stop running work:

- **`edit` whose new `ips` no longer admit a connection's source address closes that connection**, and
  only it. Every agent and tool container whose run is on it ends (its log's `undeployed` carries
  `reason: "provider_edited"`); the runs on the provider's other connections go on. The provider is
  admitted again when it dials from an admitted IP. No other edit closes a connection.
- **`disable` closes every connection to the provider and takes down every run on it**
  (`reason: "provider_disabled"`), stops the dials and refuses a dial in. `enable` dials or admits it
  again; containers start again on their next use.
- **`delete` stops nothing and so refuses to**: it answers `enabled` unless the record is disabled first,
  and `in_use` while any agent, tool or template names the provider or mounts its volumes. Deleting also
  drops the tags the civilization kept on that provider's volumes.
- `enabled` is changed only by `enable` / `disable`, and tags only by `tag` / `untag`, never by `edit`.
- Grants: `get`, `list`, `edit`, `enable`, `disable`, `delete` over providers, and the tagging shape; a
  providers grant's `within` is `"any"`, the providers named by identity, or a tags test over the record's
  tags.

## 2. Remote civilization records (`diverge run civilizations …`)

A record says: *that* civilization (`civilization`, the identity it answers as), reached as *this* account of ours
(`identity`, one of this host's signed-in identities, from any issuer), dialled at *this* `address`. It is
known by its **CivilizationId**: a base62 string of 1 to 11 characters that is the hash of `civilization` and
`identity`, and of nothing else. There are no names.

```bash
diverge run civilizations add '{"civilization":{"issuer":"https://identity.diverge.network","subject":"ronald.civilization-b"},
  "identity":{"issuer":"https://identity.diverge.network","subject":"ronald.civilization-a"},
  "address":"10.0.0.5:14980",
  "description":"civilization B","tags":["peer"]}'
# -> {"added":"3kTq9ZbW1xY"} | {"exists":"3kTq9ZbW1xY"} | "forbidden" | {"error":…}

# Capture the ID either way:
ID_B="$(diverge run civilizations add --jq '.added // .exists' '{…}' | tr -d '"')"

diverge run civilizations get    '{"id":"3kTq9ZbW1xY"}'      # {"found":{id, description, civilization, identity, address, tags, created, creator, connections}}
diverge run civilizations list                                 # {"added":{…}} …, "listed"; --watch supported
diverge run civilizations list '{"connected":true,"issuers":["https://identity.diverge.network"]}'
diverge run civilizations edit   '{"id":"3kTq9ZbW1xY","description":"civilization B (staging)"}'   # "edited" | "not_found" | "forbidden"
diverge run civilizations edit   '{"id":"3kTq9ZbW1xY","address":"wss://b.example.com/"}'     # where the next connection is dialled
diverge run civilizations tag    '{"id":"3kTq9ZbW1xY","tags":["staging"]}'                    # "tagged"
diverge run civilizations untag  '{"id":"3kTq9ZbW1xY","tags":["staging"]}'                    # "untagged"
diverge run civilizations delete '{"id":"3kTq9ZbW1xY"}'       # "deleted" | "not_found" | "in_use" | "forbidden"
```

`add` takes `civilization`, `identity` and `address` (all required), and `description` and `tags` (optional).
`edit` takes `id`, and `description`, `address` or both; any other member fails to parse.

The record:

- **The ID is the target.** It is the hash of the remote's identity and ours, so neither ever changes. The
  description, the address and the tags do. To reach another civilization, or the same one as another account:
  add another record, which has another ID.
- **The address is no part of the ID.** A record keeps its ID wherever its civilization is dialled. A record
  deleted and added again for the same two identities has the same ID.
- Adding the same `civilization` + `identity` again answers `exists` with the same ID and changes nothing: the
  record keeps the address it had. Change an address with `edit`.
- Several records may name the same remote: each is another account of ours there. One remote as one
  account is one record.
- `identity` and `civilization` may be from different issuers. `identity` must be signed in on this civilization's
  host (`diverge run identities list`) for the record to work; `add` does not check it.
- **`address`** is a `host:port`, dialled as `ws://host:port/`, or a URL with its own scheme (such as
  `wss://…`), dialled as written. It is the other civilization's host and the port that civilization accepts
  connections on (`14980` unless that civilization was given another). It is not checked when it is given, and
  is dialled from the moment the record has it: a wrong address is a record whose `connections` stays
  `0`, and the error of whatever uses it.
- **`connections`** is how many connections this civilization has open to the remote now: those it keeps,
  whether or not anything uses them. It is `0` while the remote is not reached. It does not count uses:
  any number of them share one connection. The list filter's `connected` is `true` for a count above
  zero and `false` for zero, so it says that the remote is reached, not that anything is using it.
- Grants: `{"civilizations":["add"]}`; `get`, `list`, `edit`, `delete`, `relay` over civilizations. `relay` is the one
  grant to **use** a remote civilization: relaying a request, giving an agent a tool on it, FUSE-mounting a
  volume on it, and asking it for images
  (`within` filter members `ids`, `issuers`, `creators`, `connected`, tags, created range); tagging shape.

### How this civilization reaches the remote

- **It dials the address itself.** No provider is asked, and none carries the connection. The two civilizations
  need no provider in common.
- **The handshake presents the record's `identity` and admits only the record's `civilization`.** Whatever else
  answers at the address is refused: an address says where to dial, never who is there. The connection is
  encrypted after the handshake, with keys only the two civilizations hold.
- **It keeps a pool of connections open to the remote**, whether or not anything uses them. It dials
  from the moment the record has an address and at every start of its own, and again five seconds after
  a dial that failed, for as long as the record stands. It keeps never fewer than its `connections min`
  nor more than its `connections max` (settings of the civilization, `diverge-config`), with one unused
  connection ready whenever it can; an unused one beyond that is closed after fifteen seconds.
- **Every use shares those connections.** A use is put on a connection drawn at random, the likelier the
  more room it has, beside whatever else that connection carries, and ends without closing it:

  | Use | It lasts |
  |---|---|
  | a relayed request | for that request |
  | a tool of the remote's that an agent here lists | one connect for each agent that lists it, for as long as the agent lists the tool, whether or not the agent's container runs and whether the tool is lazy or eager. It is opened when the tool is listed and at every start of this civilization, and opened again whenever it is lost |
  | an image looked for on the remote (`images read`, a push or a run that searches for an image) | while the remote is asked and taken from |
  | a volume on the remote, mounted over FUSE | for the length of the mount |

  While this civilization has no connection to the remote, and for fifteen seconds after the first one is made,
  each use gets a connection of its own, up to `connections max`.
- **A connection that is lost ends every use that was on it**, each as on a dropped connection, and
  nothing that was on another.
- **A use made while the remote is not reached** has a connection dialled for it and waits for that
  dial. In the five seconds after a dial that failed, or a connection that ended as soon as it was made,
  nothing is dialled, and the use is answered at once with why.
- **Nothing is timed.** A dial waits for as long as the network takes to answer or refuse. A connection
  whose other end vanished without closing it is ended by the transport's own keepalive, and what was open
  on it ends as on a dropped connection.
- **`edit` of the address** changes where the **next** connection is dialled. The connections dialled at
  the address before are used only where there is no other, and each is closed once nothing is open on
  it: what is open on one goes on to its own end. They count toward `connections max` meanwhile: where
  that leaves no room for a connection at the new address, they are closed at once, and what was on
  them ends as on a dropped connection.
- **`delete` closes every connection open to the remote**, and what was running on them ends as on a
  dropped connection. `delete` answers `in_use` while an agent's `tools` lists a tool on that civilization, while
  any agent's `external` names the record (that civilization still holds the agent, or is still to delete it
  there: wait, or `agents delete-external`, skill `diverge-agents`), or an agent's or a template's FUSE
  mount names the record; take those tools from their agents, or take the mounts out, first.

### What civilization B needs before A can reach it

1. **B is reachable at the address in A's record.** A opens every connection, so A must be able to reach B's
   host and the port B's civilization accepts connections on. Nothing gets a connection through a NAT or a
   firewall: a civilization that cannot be dialled is not reached. Only the civilization that is reached needs to be
   dialled; B needs no record of A and never dials A for A's uses.
2. **The civilization that answers there is the record's `civilization`**: B's own identity (`diverge civilization identity
   get` on B's root), signed in on B's host.
3. The identity A presents (the record's `identity`) is an **account on B**: a stored account, with roles
   for exactly what A should be able to do on B, or one of B's administrators (an identity in B's `admins`
   with no stored account), which is allowed everything on B.
4. A's host holds the `identity` signed in. B keeps no list of trusted issuers: its account (item 3) is what
   admits that identity.

On B, A is an ordinary client connected as that account. Any number of connections are open as one account
at once: none is refused for another. A keeps its connections to B open whether or not it uses them, so
the account shows `connected` on B for as long as A reaches it. `accounts disconnect` of that account on B
closes them all, A's among them, and everything of A's that was on them ends; A then dials again by
itself, and opens again the connect of each tool its agents list.

## 3. `relay`: serving a request on another civilization

Every request body may carry `relay`, an array of CivilizationIds. Absent or empty, the civilization dialled serves
the request itself.

```bash
diverge run agents list  '{"relay":["3kTq9ZbW1xY"]}'                        # B's agents, as our account on B
diverge run info         '{"relay":["3kTq9ZbW1xY"]}'                        # B's version: the cheapest reachability test
diverge run agents message '{"agent":{"name":"echo"},"type":"chat","content":[{"type":"text","text":"hi"}],"relay":["3kTq9ZbW1xY"]}'
diverge run agents list  '{"relay":["3kTq9ZbW1xY","7Qm2"]}'                 # two hops: A -> B -> C; "7Qm2" is B's record of C
```

How it is served:

1. The civilization that reads a request with `relay` does not serve it. It takes the **first ID** off, finds
   *its own* record of that ID, and checks one thing: the caller holds `relay` over that record
   (`{"civilizations":{"actions":["relay"],"within":"any"}}`).
2. It picks one of the connections it keeps to that remote, each made **as the account the record
   names**, and puts the request there with the first ID removed, beside whatever else that connection
   carries. Nothing of you goes with it.
3. **In the order you sent them.** The requests it reads off your connection for one remote are put there
   in the order it read them, so messages you send an agent through a relay reach it in the order you
   sent them, however many civilizations are between.
4. The remote judges what is left: the next ID, if any, as that account's `relay` over *its* record; and
   finally the request itself, **by that account's roles on the remote**. The remote sees a request from
   that account, and nothing of whom it was relayed for.
5. The relaying civilization is a pure conduit: every answer, channel and stream comes back unchanged, so
   streams, `--watch`, uploads, downloads, exec, terminals and MCP connects all work through a relay.
6. The relay ends with the request: when the remote finishes it, when you cancel it, or when your own
   connection goes. The connection between the two civilizations stays open. A request held open (`--watch`, a
   terminal) is on that connection for as long, and ends with `{"error":…}` if the connection is lost.

Consequences:

- **Your identity on the remote is the record's `identity`, not you.** Things created through a relay have
  that account as their creator there. Being an administrator on A means nothing on B.
- A refusal looks like the request's own answer: `"forbidden"` (no `relay` grant here, or the remote
  account lacks the grant for the request) or `{"error":…}` (no record of that ID, the record has no address,
  the remote could not be dialled there, the handshake did not complete, or the connection was lost
  mid-request). The same `forbidden` can
  come from either civilization; check the local `relay` grant first, then the remote account's roles.
- IDs are per civilization: the second ID of a two-hop relay is a record held by the *first* remote. List them
  with `diverge run civilizations list '{"relay":["<first id>"]}'`.
- An ID finds nothing once its record is deleted. Adding a record for the same two identities again gives
  the same ID.
- A relay to an address that never answers waits for the network to give up; bound it with `--timeout`.

## 4. Another civilization's tool on an agent here

An agent on this civilization can have a tool that **another civilization** runs. There is no record to create for it:
you list the tool on the agent, in the agent's `tools`, with a value that names the civilization. This civilization
never starts, stops, edits or inspects the container: its image, limits, files, exec, terminal, frontend,
API and usage all belong to the other civilization. Here it can only be listed on agents, seen and logged.

```bash
# Give A's agent "echo" the tool of template <id> that civilization B (record 3kTq9ZbW1xY) runs.
diverge run agents edit '{"agent":{"name":"echo"},"patch":[
  {"op":"add","path":"/tools/<tool template id>","value":{"civilization":"3kTq9ZbW1xY"}}
]}'
# -> "edited" | {"partly_edited":{"failed":[{"template":"<id>","reason":"forbidden"|"not_found"|{"error":…}}]}}
#    | "not_found" (no such agent) | "forbidden"

# The value says where the tool is, and names nobody there:
#   {"civilization":"3kTq9ZbW1xY"}                          the tool is on B
#   {"civilization":"3kTq9ZbW1xY","route":["7Qm2"]}         further away: 7Qm2 is B's record of C; the tool is on C

diverge run agents get '{"agent":{"name":"echo"}}' --jq '.found.tools'     # {"<id>":{"civilization":"3kTq9ZbW1xY"}}
diverge run tools list '{"arguments":false,"owners":[{"civilization":{"civilization":"3kTq9ZbW1xY"}}]}'   # --watch supported
diverge run tools get  '{"tool":{"template":"<id>","owner":{"civilization":{"civilization":"3kTq9ZbW1xY"}}},"arguments":false}'

# Take it away again
diverge run agents edit '{"agent":{"name":"echo"},"patch":[{"op":"remove","path":"/tools/<tool template id>"}]}'

diverge run logs '{"of":{"type":"tool","template":"<id>","owner":{"civilization":{"civilization":"3kTq9ZbW1xY"}}}}'   # every call routed into it
```

What to know:

- **Naming the tool.** The key under `/tools/` is the tool template's id. A template's id is a hash of what
  the template says, so it is the same id on every civilization. The value names the civilization (`civilization`, this
  civilization's record of it) and optionally the way beyond it (`route`, each id a record of the civilization before
  it). It has no other member: nothing names an agent on the other civilization. Everywhere else here the tool is
  named `{"template":"<id>","owner":{"civilization":<that same value>}}`.
- **Only a tool that is nobody's in particular there.** The tool's image must say `"scope":"template"`. A
  tool that is one agent's own (`"scope":"instance"`) runs on that agent's civilization and is reached from no
  other: the connect answers `"not_found"` for it.
- **The tool must exist there.** A tool exists on the other civilization only while an agent there has it (its
  image declares it, or its record lists it) or a connect is open on it. A connect never makes a tool: if
  nothing there has it, the connect answers `"not_found"`. Check first through a relay:
  `diverge run tools list '{"arguments":false,"relay":["<id>"]}'`.
- **Listing connects at once.** The add checks that the civilization named is a record here and that you hold the
  grants, then opens the agent's connect to the tool and waits for it, whether the agent's container is
  running or down. The remote starts the tool's container if it is down. A remote that is unreachable, has
  no such tool, or does not allow it makes that entry fail with `{"error":…}`, and the entry is not kept.
  On an agent whose container runs, the add also waits for the remote to hold the tool, and fails the same
  way if it does not.
- **One connect per agent and tool.** For each agent that lists the tool, this civilization opens that
  civilization's `tools connect` on the tool, on one of the connections it keeps to the remote as the record's
  account, stating the agent by its template and index. Two agents here that list one tool are two
  connects, two callers to the tool and two MCP sessions in it, whether or not the two share a
  connection. A connect that is closed takes down nothing of another agent's. A connection that is lost
  ends every connect that was on it, and this civilization opens each of them again.
- **Open while it is listed.** The agent's connect stays open for as long as the agent lists the tool,
  whether or not the agent's container runs. Nothing closes it for being idle. This civilization opens it again
  when it is lost and at every start of its own; an open that fails, or a connect that ends as soon as it
  opened, is tried again after five seconds.
- **An open connect keeps the tool in existence on the remote, and does not keep a lazy tool running.**
  Opening one starts the tool's container once. After that a lazy tool stops on the remote's own
  `idle_seconds` with the connect still open, and the connect stays open. So a listed lazy tool runs for a
  short while at each start of either civilization and after each lost connection.
- **Held as a tool of this civilization's is.** The tool is held for an agent exactly while that agent would
  hold a tool of this civilization's: it is starting (from its registration on), a message is on its way into
  it, or it is active. At those moments this civilization asks the remote, over the agent's connect, to hold the
  tool; the remote starts the tool if it is down, answers once it runs, and keeps it running until this
  civilization lets the hold go. Then the tool stops on the remote's idle time. An exchange in flight holds the
  tool there by itself. If the tool's container ends while it is held, the remote ends the hold and this
  civilization asks again at once, which starts the tool again; a start that fails there is tried again every
  five seconds for as long as the agent still holds its tools.
- **This civilization is not told whether the tool is lazy or eager**, and holds either the same way. The remote
  keeps an eager tool running for as long as any connect is open on it, so for as long as an agent here
  lists it and the remote is reached.
- **The agent's start waits for the remote to hold the tool.** The start of an agent that lists the tool,
  and a message for such an agent that is already up, wait until the remote answers that the tool runs and
  is held, as they wait for a tool of this civilization's to be deployed. A remote that cannot be reached, or
  cannot start the tool, fails the start or the message with that reason.
- **`deployed` and `active` here.** `deployed` = a connect to the tool is open, for any agent here: for as
  long as an agent here lists the tool and the remote is reached. It does not say that the tool's
  container runs on the remote; ask the remote, with a relayed `tools get`. `active` = a call is in
  flight. The tool's run here begins with the first agent's connect and ends when the last one closes.
- **The tool may message the agent, at any time the tool itself runs.** The agent's connect is open
  whether or not the agent's container runs, and over it the tool on the remote can send that agent a chat
  message or a structured decision, and watch it. This civilization serves it as any message
  for that agent: the same checks of its content, the same place in the agent's order, the same answers,
  and the agent's container is started if it is down. The sender in the agent's log is the tool,
  `{"type":"tool","template":"<id>","owner":{"civilization":{…}}}`. No grant is judged on either civilization: listing
  the tool on the agent is what allows it, so list a remote tool only on an agent it may message. Taking the
  tool from the agent closes that agent's connect and ends it.
- **It runs on no provider of this civilization's.** Its log's `deployed` and `undeployed` name the identity of
  the civilization the record names, where a tool of this civilization's names a provider.
- **Adding and taking work on a running agent**: the tool appears in its tool list and the agent is told
  its tool list changed. Taking it answers `"active"` for that entry while the agent has a call or a read
  into it unanswered.
- **One tool per template id per agent.** The same template is not listed here and on another civilization at
  once, or on two civilizations. To move an entry, `replace` its value: the old one is taken and the new one added.
- **What it has here, and has not.** `tools get` and `tools list` show it with owner `{"civilization":{…}}`,
  `scope` (always `template`), `created`, `creator`, `agents`, `active`, `last_active`, `deployed`,
  `last_deployed`. It has no `mode`, no tags, and no `template`, `run`, `permissions` or `exposures`
  here. `tools tag`, `filetree`,
  `download`, `upload`, `transfer`, `exec`, `terminal`, `frontend`, `api`, `memory-usage`, `disk-usage` and
  `tools connect` do not work on it here; relay them to the civilization that runs it instead, naming the tool as
  that civilization does.
- **It is deleted here when no agent here lists it.** Nothing happens to the tool on the other civilization.
- The agent sees its MCP tools under the tool server's own name, as for any tool (`diverge-tools`).

Grants needed:

| Where | Who | Grant |
|---|---|---|
| This civilization | the caller of the `agents edit` that adds it | one attach grant reaching both the tool and the agent, `{"tools_templates":{"actions":["attach"],"within":"any","agents":…}}` or with `"within":{"ids":["<tool template id>"]}`; **and** `relay` over the civilizations record. A `within` of tags, creators or dates reaches no tool of another civilization |
| This civilization | the caller of the `agents edit` that takes it | the same with `detach` (no `relay` needed) |
| Remote civilization | the account the record names | `{"tools":{"actions":["connect"],"within":…}}` reaching the tool; for a `route`, `relay` over each further record on each hop. It is judged when a connect opens: at the listing, and each time this civilization opens the connect again. Taking it away does not close a connect that is open |
| Either civilization | the tool, messaging an agent that lists it over that agent's connect | none: the listing allows it |

## 5. Mounting a volume that is on another civilization

An agent or a tool on this civilization can FUSE-mount a file or a directory of a volume that belongs
to a provider of **another civilization's**. The mount entry, on an agent's create or edit, on an agent template
or on a tool template, names the remote civilization:

```json
"fuse_directory_mounts": [
  {"civilization": "3kTq9ZbW1xY", "route": [],
   "provider": {"issuer": "…", "subject": "ronald.provider-of-b"},
   "volume_name": "shared", "volume_relative_path": [],
   "volume_mode": "read_only", "container_path": ["shared"]}
]
```

- `civilization` is this civilization's record of the remote; `route` (optional) names further records beyond it, each
  on the civilization before, exactly as the `civilization` and `route` of another civilization's tool do. A `route` without a `civilization`
  is the create's error. `provider` and `volume_name` name the volume **as the last civilization names it**.
- **A create by a request checks one thing: `relay` over the `civilization` record.** A tool template that an
  agent's image declares is asked no grant: the record must exist. It does not look at the remote volume,
  its provider, its path or its mode. A wrong name is not the create's error.
- **At the container's start** this civilization opens the remote's `volumes fuse_serve` of the volume, on one
  of the connections it keeps to the remote as the account the record names, and forwards every file
  operation to it. The serve is held open for the length of the mount. The remote refuses with its own
  answers (`forbidden`, `not_found`, `mounted`, `fuse_served`, `held`, a mode mismatch, `unsupported`); any
  of them is the start's error, in the agent's or tool's log.
- **The account on the remote needs `fuse_serve` over the volume there**:
  `{"volumes":{"actions":["fuse_serve"],"within":…}}`. `mount` there is not enough. For a `route`, the
  account at each hop needs `relay` over the next record.
- While the serve is open the remote counts the volume as in use: `volumes delete` there answers `in_use`
  and the at-rest requests answer `held`.
- **A lost serve ends the run.** A serve is on one connection at each step of its way: from this civilization
  to the remote, along the route, and from the last civilization to the volume's provider. If any of those
  ends, the container is stopped and the run ends as `undeployed` with reason `mount_lost`, whatever
  other connections are open. The same holds for a FUSE mount of a local provider's volume: its serve is
  on one of this civilization's connections to that provider.
- `diverge run volumes fuse-serve` exists as a command so its `request-schema` and `response-schema` can be
  read, but the request itself is refused by the CLI: it holds a scope open and answers a filesystem, which
  a command cannot do. It is what one civilization asks of another.

## 6. Worked example: A records B, relays, and gives its agent B's tool

Civilization A is the CLI's default civilization; civilization B is `--civilization b`, a civilization the CLI was given with `diverge cli civilizations add`. B's civilization accepts
connections at `127.0.0.1:14982`, which A's host can reach. A's civilization presents `ronald.civilization-a`; B's presents `ronald.civilization-b`. You are an
administrator on both. B has an agent named `keeper`.

```bash
ISS=https://identity.diverge.network

# --- On B: a role and an account for the identity A will present (or name it in B's `admins` for full access).
diverge run --civilization b roles create '{"name":"peer","description":"civilization A on this civilization","grants":[
  {"agents":{"actions":["get","list","logs","message"],"within":"any"}},
  {"agents_templates":{"actions":["get","list"],"within":"any"}},
  {"tools":{"actions":["get","list","logs","connect"],"within":"any"}},
  {"tools_templates":{"actions":["get","list"],"within":"any"}},
  {"events":["list"]},
  {"providers":{"actions":["read"],"within":"any"}}]}'
diverge run --civilization b accounts create '{"identity":{"issuer":"'$ISS'","subject":"ronald.civilization-a"},"roles":["peer"]}'

# --- On A: record B, reached as ronald.civilization-a, dialled at B's address.
ID_B="$(diverge run civilizations add --jq '.added // .exists' \
  '{"civilization":{"issuer":"'$ISS'","subject":"ronald.civilization-b"},"identity":{"issuer":"'$ISS'","subject":"ronald.civilization-a"},"address":"127.0.0.1:14982","description":"civilization B"}' | tr -d '"')"

# --- Relay: A forwards, B serves as ronald.civilization-a's account.
diverge run info        '{"relay":["'$ID_B'"]}'       # {"info":{"version":"…"}}
diverge run agents list '{"relay":["'$ID_B'"]}'       # B's agents (or just "listed"); not "forbidden"
diverge run civilizations get '{"id":"'$ID_B'"}' --jq '.found.connections'  # 1 or more: the connections A keeps open to B, used or not

# --- A tool on B. A tool exists only while an agent has it, so B's own agent "keeper" is given one.
# The image must be a tool image (its DIVERGE.md says "type":"tool"), here a notebook of your own whose
# document says "scope":"template": the tool is nobody's in particular, and any agent that has it shares it.
TPL="$(diverge run --civilization b tools templates create --jq '.created // .exists'   '{"image":{"digest":"sha256:<digest>","references":[{"registry":"docker.io","name":"<repository of the image>"}]},
    "extra_memory":0,"extra_disk":0,"arguments":{}}' | tr -d '"')"
diverge run --civilization b agents edit '{"agent":{"name":"keeper"},"patch":[{"op":"add","path":"/tools/'$TPL'","value":{}}]}'   # "edited"

# --- From A, through the relay: B's tool is there for ronald.civilization-a's account to see.
diverge run tools get '{"tool":{"template":"'$TPL'","owner":"template"},"arguments":false,"relay":["'$ID_B'"]}'   # {"found":{…}}

# --- Give A's agent "echo" B's tool, use it.
diverge run agents edit '{"agent":{"name":"echo"},"patch":[{"op":"add","path":"/tools/'$TPL'","value":{"civilization":"'$ID_B'"}}]}'   # "edited": A connected to B's tool for "echo" as it listed it
diverge run agents message '{"agent":{"name":"echo"},"type":"chat","content":[{"type":"text","text":"remember that the launch is on Friday"}]}'

# --- See what happened.
diverge run logs '{"of":{"type":"agent","name":"echo"}}'                               # the agent's side
diverge run logs '{"of":{"type":"tool","template":"'$TPL'","owner":{"civilization":{"civilization":"'$ID_B'"}}}}'    # every call A routed into B's tool
diverge run tools get '{"tool":{"template":"'$TPL'","owner":{"civilization":{"civilization":"'$ID_B'"}}},"arguments":false}' --jq '.found | {deployed, active, last_deployed}'
diverge run civilizations get '{"id":"'$ID_B'"}' --jq '.found.connections'  # above 0 for as long as B is reached; the connect is on one of them
diverge run logs '{"of":{"type":"tool","template":"'$TPL'","owner":"template"},"relay":["'$ID_B'"]}'   # B's own log of the tool
```

The notebook image must say `"scope":"template"` for this. If it said `"scope":"instance"`, the tool on B
would be `keeper`'s own, and no agent on A could list it: A's `agents edit` would fail for that entry with
`{"error":…}`.

Template and tool bodies are covered in `diverge-tools`; image digests in `diverge-images`.

## Troubleshooting

| Symptom | Likely cause |
|---|---|
| Provider record stays `disconnected` | Provider down or wrong `address`; civilization not in the provider's `incoming`; the civilization or the provider has no `identity` set, or it is not signed in; record disabled. |
| Provider is `different_version` | Civilization and provider builds differ; the provider is held but unused. Reinstall so both match. |
| Containers died after a provider edit | The edit set `ips` that no longer admit the source address of a connection the incoming provider dialled in on: each such connection was closed, and the runs on it ended (`undeployed` with `provider_edited`). Runs on connections still admitted went on, and no other edit closes one. They start again on next use, while the provider is connected. |
| `providers edit` answers a parse error | The body names a member `edit` does not take, such as `direction`, `address`, `enabled` or `tags`. It takes only `identity`, `ips` and `description`. |
| `civilizations add` answers a parse error | The body has no `address`, or lacks `civilization` or `identity`. All three are required. |
| `civilizations edit` answers a parse error | The body names a member `edit` does not take. It takes only `id`, `description` and `address`. |
| Relayed request answers `{"error":…}` | No record of that ID; the record's address is empty or wrong, or nothing answers there (B down, or not reachable from A's host); the civilization that answers there is not the record's `civilization`; B has no **account** for the identity presented and it is not one of B's administrators; the identity is not signed in on A's host. The error says which: no address, could not be dialled, or the handshake did not complete. |
| Relayed request answers `"forbidden"` | Caller lacks `relay` over the record on A, or the account on B lacks the grant for the request itself. |
| A relayed request does not answer | Nothing answers at the address and nothing refuses the connection (a firewall that drops it, for example). The civilization sets no deadline on a dial and waits until the network gives up: end the command, or run it with `--timeout`, and fix the address or the network. |
| `civilizations get` shows `connections` at `0` | The remote is not reached: this civilization keeps connections open to it whenever it can. Nothing answers at the record's address, or the address is empty; the civilization that answers there is not the record's `civilization`; it has no account for the record's `identity`; or that identity is not signed in on this host. This civilization dials again five seconds after each attempt that fails. A relayed `info` answers `{"error":…}` with why. |
| An agent's start, or a message to it, fails naming a tool on another civilization; or adding it answers `partly_edited` with `{"error":…}` | No agent on B has a tool of that template (a connect makes none); the tool there is one agent's own (its image says `"scope":"instance"`), which no other civilization reaches; B's account lacks `connect` over that tool; B could not be dialled at the record's address; B could not start the tool's container, which the start and the message wait for. Check with a relayed `tools get`. |
| Another civilization's tool shows `deployed` here and is not running on B | Nothing is wrong. `deployed` here means the agent's connect is open. A lazy tool stops on B when it is idle, with the connect open, and B starts it again for the agent's next start, message or call. |
| A tool on B that messages A's agent is answered `"not_connected"` | A holds no connect to that tool for that agent at that moment: the connect is down (A cannot reach B, or A is still opening it again after a lost connection or a start of either civilization), the agent lists the tool no more, or the only connect open was made by hand. Whether the tool is lazy or eager makes no difference. |
| `civilizations delete` answers `in_use` | An agent's `tools` lists a tool on that civilization, or an agent's or a template's FUSE mount names the record. |
| A run ends `undeployed` with reason `mount_lost` | A FUSE mount's serve ended under the running container: a connection it was on ended, to the volume's civilization at some hop or to the volume's provider. Message again; where the civilization or the provider is not reached, make it reachable first. |
| A container with a remote FUSE mount fails at start | The account on the remote lacks `fuse_serve` over the volume; wrong provider or volume name there; the volume is in another mode; the remote could not be dialled. Read the start error in the log. |
| Tools and mounts on a remote ended at once | They were on one connection, and it was lost: a lost connection ends everything that was on it. Or the record was deleted: a delete closes every connection open to the remote. Or the account was disconnected, edited or deleted on the remote, which closes them all. This civilization opens the connect of every tool an agent still lists again by itself, and the remote admits and judges it as the account then stands. |

## Not verified

- **Civilization-to-civilization has never been run live**: one civilization dialling another, `relay` (single or multi-hop),
  another civilization's tool on an agent (listing it, calls, logs, the connect kept open while the tool is
  listed and opened again when lost, the hold asked for while the agent holds its tools, a lazy tool
  stopping with the connect open, the tool messaging the agent), `route` on such an entry, and FUSE mounts of
  a volume on another civilization (`volumes fuse_serve`). Everything in
  sections 2 to 6 is from the SDK, the civilization source and the CLI schemas. Expect debugging.
- Incoming-direction providers have not been run live either.
- The pool of connections to a provider and to a remote civilization has not been run live: how many are kept,
  which one a use is put on, what a lost connection ends, and what an address edit does to the connections
  open are from the civilization source.
- What `providers edit` does to a live connection is from the SDK's request types and the civilization source;
  no edit has been run against a connected provider.
- Provider records with an outgoing provider have been run live. The record, status, capabilities and
  capacity shapes above are from the SDK's types.
- Whether a tool on B made by someone other than the relayed account can be reached: the source judges the
  remote `connect` by the account's grant reach over the tool (not by who made it), so a
  `within: "any"` connect grant should reach any tool on B. Not exercised.
- The example ID `3kTq9ZbW1xY` and the example addresses are illustrative.

## When this task is done

Load the `diverge` skill again before starting the next Diverge task: it is the index, and it says which
skill the next task needs.
