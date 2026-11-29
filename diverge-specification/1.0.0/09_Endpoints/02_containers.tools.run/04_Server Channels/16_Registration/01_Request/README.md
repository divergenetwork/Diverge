---
summary: 'The payload of the channel request the server sends: the tag byte 15 and the ask, the run’s id, the declaration of secrets and the permissions as JSON, with no dependencies.'
files:
  frame: diverge-sdk-rs/src/provider/endpoints/containers/tools/run/server/channel_request/frame.rs
  request: diverge-sdk-rs/src/shared/containers/registration/request/request.rs
  declaration: diverge-sdk-rs/src/shared/containers/secrets/declaration.rs
  mode: diverge-sdk-rs/src/shared/containers/secrets/mode.rs
  grant: diverge-sdk-rs/src/shared/permission/grant.rs
  reach: diverge-sdk-rs/src/shared/permission/reach.rs
  permission_within: diverge-sdk-rs/src/shared/permission/within.rs
  agents_within: diverge-sdk-rs/src/shared/permission/agents/within.rs
  key: diverge-sdk-rs/src/shared/permission/agents/key.rs
  tags: diverge-sdk-rs/src/shared/permission/tags.rs
---

```text
[15][request JSON …]
```

- **`id`.** A string: the id of the run the container is registered
  for, as the server minted it and as the response carries it after
  the channel has ended and the values have been fed. The server has
  entered the container among those it runs when it sends this, so a
  [containers.fuse_serve](../../../../03_containers.fuse_serve/) naming the id is
  answered while the channel is open.
- **`dependencies`.** Absent. A tool container declares no
  dependencies, and the server carries none on a tools-run scope.
- **`secrets`.** A JSON object whose every member is a secret's name,
  as the container's template declares it, to the mode the program
  takes it in, the string `fixed` or `rotating`, in the order the
  program declared them. A `fixed` secret is read: the client hands
  the container one value at every activation and takes nothing
  back. A `rotating` secret is held: the client locks one value to
  the container at every activation, and the container hands it
  back, as the program leaves it, on the `Inactive` that ends the
  container's activity. A name the template does not declare is the
  registration's error, in the client's words. A name the template
  declares and the declaration omits is a secret the program does
  not take, and is never fed. The server relays the declaration as
  the proxy sent it and reads none of it. Absent when empty.
- **`permissions`.** An array of grants, in the order the program
  declared them; absent when empty. Each grant is an object of
  exactly one member named for a kind, whose value is a bare array of
  making actions, an object of `actions` and `within`, or an object
  of `actions`, `within` and `tags`. A `within` is exactly one of
  three forms. The first form is the string `any`, which reaches
  every record of the kind. The second form is an object of exactly
  one member, the kind's list, an array that names records one by
  one; it reaches exactly the records listed and no other, whatever
  their tags, and an empty list reaches nothing. The third form is an
  object of `all_tags` and `any_tags`, which reaches the records
  whose tags pass both. No `within` carries a list and tags together:
  an object that has a list's member and a tags member does not
  decode. The list's member is `identities` for accounts, for
  identities, for providers, for the daemons through providers and
  for images; `ids` for agent templates, for standalone tool
  templates and for remote daemons; `agents` for agents; `tools` for
  standalone tools, for connected standalone tools and for
  dependency tools; `names` for roles; `keys` for the vault; and
  `volumes` for volumes. An agent and a standalone tool are each
  listed as an object of exactly two members, `template`, a string,
  and `index`, an unsigned integer: the record of that index among
  the records made from that template. Over agents alone, a `within`
  may also be the string `attached`, which reaches the agents
  attached to the tool, or the string `never_active`, which reaches
  the agents that have never run. The server relays the array as the
  proxy sent it and reads none of it.
- **Malformed.** A channel request whose payload does not decode as
  stated is answered by a channel response finish that no channel
  response precedes, and the server does nothing else for it.

The channel request is defined by `diverge-sdk-rs/src/provider/endpoints/containers/tools/run/server/channel_request/frame.rs`:

```rust
{{ frame }}
```

and by `diverge-sdk-rs/src/shared/containers/registration/request/request.rs`:

```rust
{{ request }}
```

and by `diverge-sdk-rs/src/shared/containers/secrets/declaration.rs`:

```rust
{{ declaration }}
```

and by `diverge-sdk-rs/src/shared/containers/secrets/mode.rs`:

```rust
{{ mode }}
```

and by `diverge-sdk-rs/src/shared/permission/grant.rs`:

```rust
{{ grant }}
```

and by `diverge-sdk-rs/src/shared/permission/reach.rs`:

```rust
{{ reach }}
```

and, for the tags a tagging grant may touch, by
`diverge-sdk-rs/src/shared/permission/within.rs`:

```rust
{{ permission_within }}
```

and, for the grant over agents, by
`diverge-sdk-rs/src/shared/permission/agents/within.rs`:

```rust
{{ agents_within }}
```

and by `diverge-sdk-rs/src/shared/permission/agents/key.rs`:

```rust
{{ key }}
```

and by `diverge-sdk-rs/src/shared/permission/tags.rs`:

```rust
{{ tags }}
```
