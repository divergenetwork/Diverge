---
summary: 'The payload of the channel request the server sends: the tag byte 3 and the ask, the run’s id, the dependency tool templates and the permissions as JSON.'
files:
  frame: diverge-sdk-rs/src/provider/endpoints/containers/agents/run/server/channel_request/frame.rs
  request: diverge-sdk-rs/src/shared/containers/registration/request/request.rs
  template: diverge-sdk-rs/src/shared/containers/dependencies/template.rs
  mount: diverge-sdk-rs/src/shared/containers/dependencies/mount.rs
---

```text
[3][request JSON …]
```

- **`id`.** A string: the id of the run the container is registered
  for, as the server minted it and as the response carries it after
  the channel has ended. The server has
  entered the container among those it runs when it sends this, so a
  [containers.fuse_serve](../../../../03_containers.fuse_serve/) naming the id is
  answered while the channel is open.
- **`dependencies`.** An array of dependency tool templates, in the
  order the program declared them; absent when empty. Each is an
  object of exactly four members, and two further that may be
  absent: `image`, an object of `digest` and `references` as the
  [request](../../../../02_containers.tools.run/01_Request/) of a tools run
  names one; `extra_memory` and `extra_disk`, each a whole number of
  bytes; `arguments`, any JSON value, the `arguments` of that
  request; and `fuse_file_mounts` and
  `fuse_directory_mounts`, arrays of mounts, each absent when empty.
  A template carries no permissions: the tool's own program declares
  them at the tool's own registration. The volumes of a tools run are
  not here: the client chooses them. The server relays every member
  and reads none.
- **The image of a template.** The image a template names is a
  dependency tool's: the `type` of its
  [document](../../../../../10_Shared/02_Document/) is `dependency_tool`. The document
  states the tool's `mode`, its `scope`, its `memory` and its `disk`. A template states none of
  those.
- **`extra_memory`, `extra_disk`.** What the tool container is given
  beyond what its image's document states.
- **`permissions`.** An array of grants, in the order the program
  declared them; absent when empty. Each grant has the form the
  [registration request](../../../../02_containers.tools.run/04_Server%20Channels/16_Registration/01_Request/)
  of a tools run states. The server relays the array as the proxy
  sent it and reads none of it.
- **The mounts.** Each mount of `fuse_file_mounts` and of
  `fuse_directory_mounts` is an object of `agent_path` and
  `tool_path`, both arrays of path components: a file or a directory
  of the agent container served live at a path of the
  tool container. The server reads no document for a template, and
  refuses no template for its mounts.
- **The id of a template.** A template has no name. The client names
  a dependency by the template's id: the lowercase hexadecimal
  SHA-256 of the template as compact JSON with absent members
  omitted, the image's `references` absent too, the keys of every
  object sorted bytewise at every depth, the `arguments` and every
  object inside them included, and the mounts included. One image under different names is one
  template. Two templates with one id are one dependency.
- **Malformed.** A channel request whose payload does not decode as
  stated is answered by a channel response finish that no channel
  response precedes, and the server does nothing else for it.

The channel request is defined by `diverge-sdk-rs/src/provider/endpoints/containers/agents/run/server/channel_request/frame.rs`:

```rust
{{ frame }}
```

and by `diverge-sdk-rs/src/shared/containers/registration/request/request.rs`:

```rust
{{ request }}
```

and by `diverge-sdk-rs/src/shared/containers/dependencies/template.rs`:

```rust
{{ template }}
```

and by `diverge-sdk-rs/src/shared/containers/dependencies/mount.rs`:

```rust
{{ mount }}
```
