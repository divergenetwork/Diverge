---
summary: 'The payload is the tag byte 31 followed by one JSON object: the path of the exposure, and optionally the container and the door every request is forwarded to.'
files:
  frame: diverge-sdk-rs/src/provider/endpoints/expose/run/client/request/frame.rs
  path: diverge-sdk-rs/src/provider/endpoints/expose/path.rs
---

The payload of the request is the tag byte followed by the request as
JSON, read as [Notation](../../#notation) provides:

```text
[31][request JSON …]
```

```json
{"path":"chat","container":{"id":"7c1f…","door":"frontend"}}
```

- **`path`.** A string: the path of the exposure, which is the last
  part of the exposure's URL.
- **The path rule.** `path` is not the empty string. Every character
  of `path` is an ASCII letter, an ASCII digit, or one of the
  characters `-`, `.`, `_` and `~`. `path` is neither the string `.`
  nor the string `..`. A `path` that satisfies the rule holds no `/`
  character and is exactly one segment of the path of a URL, written
  with no character escaped.
- **`container`.** An object with the members `id` and `door`.
  Absent, the request names no container, and the server forwards
  every request to the exposure to the client, on the scope.
- **`id`.** A string: the id of a container, as the id response of
  its [containers.tools.run](../../02_containers.tools.run/) scope
  carried it.
- **`door`.** Exactly the string `"frontend"` or the string `"api"`:
  the door of the container's program to which the server forwards
  every request to the exposure.
- **Malformed.** A payload with no byte is not a request of any
  endpoint. A payload whose bytes after the tag do not parse as the
  stated JSON, an object with no `path` member, a `container` with no
  `id` member or no `door` member, and a `door` that is neither of
  the two strings are malformed. [Endpoints](../../) states how a
  server answers a request it cannot read.

The request is defined by `diverge-sdk-rs/src/provider/endpoints/expose/run/client/request/frame.rs`:

```rust
{{ frame }}
```

and the path rule by `diverge-sdk-rs/src/provider/endpoints/expose/path.rs`:

```rust
{{ path }}
```
