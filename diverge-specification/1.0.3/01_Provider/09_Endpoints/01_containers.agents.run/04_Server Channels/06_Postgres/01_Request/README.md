---
summary: 'The payload of the channel request the server sends: the tag byte 5, the connection id and the database.'
files:
  frame: diverge-sdk-rs/src/provider/endpoints/containers/agents/run/server/channel_request/frame.rs
  connect: diverge-sdk-rs/src/shared/containers/postgres/request/connect.rs
---

```text
[5][connection_id: u32, big-endian][database: u8]
```

- **Five bytes.** The payload that follows the tag byte is exactly
  five bytes: the connection id, then the database.
- **`connection_id`.** Four bytes, big-endian, the id of the
  connection.
- **`database`.** One byte, which names the database of the
  connection. It is exactly one of the three values that the table
  below states.

| Byte | Database |
|------|----------|
| `0` | `instance` |
| `1` | `template` |
| `2` | `image` |

- **The database of the proxy's connection.** The byte names the
  database that the proxy's
  [postgres](../../../../../08_Container%20Proxy%20Endpoints/01_agents.begin/04_Server%20Channels/01_Postgres/01_Request/)
  channel request on the begin scope named for the same connection.
- **The database is read here alone.** The client takes the database
  of the connection from this byte. The client does not read the
  database that the driver's startup message names.
- **No user.** The request names no user. The client reads the user
  of the connection from the driver's startup message, which arrives
  on the client's half of the connection.

The channel request is defined by `diverge-sdk-rs/src/provider/endpoints/containers/agents/run/server/channel_request/frame.rs`:

```rust
{{ frame }}
```

and by `diverge-sdk-rs/src/shared/containers/postgres/request/connect.rs`:

```rust
{{ connect }}
```
