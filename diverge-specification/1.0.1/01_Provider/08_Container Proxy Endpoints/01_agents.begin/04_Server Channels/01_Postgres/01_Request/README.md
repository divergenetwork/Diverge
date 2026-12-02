---
summary: 'The payload of the channel request: the tag byte 0 and the request of the channel.'
files:
  frame: diverge-sdk-rs/src/container_proxy/outside/endpoints/agents/begin/server/channel_request/frame.rs
  postgres: diverge-sdk-rs/src/shared/containers/postgres/request/postgres.rs
---

```text
[0][connection_id: u32, big-endian]
```

- **`connection_id`.** Four bytes, big-endian, the id of the
  connection.

The channel request is defined by `diverge-sdk-rs/src/container_proxy/outside/endpoints/agents/begin/server/channel_request/frame.rs`:

```rust
{{ frame }}
```

and by `diverge-sdk-rs/src/shared/containers/postgres/request/postgres.rs`:

```rust
{{ postgres }}
```
