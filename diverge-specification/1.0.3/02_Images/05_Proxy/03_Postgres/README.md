---
summary: 'On the ports 81, 82 and 83 of 127.0.0.1 the proxy is a Postgres server to the program of either type, one port for each of the three databases of the container, instance, template and image: the port the driver dials chooses the database, every connection is one session with that database as the user diverge and with no password, and the bytes are carried unread in both directions.'
files:
  postgres: diverge-sdk-rs/src/container_proxy/inside/postgres.rs
---

On three TCP ports of the loopback the proxy listens as a Postgres
server, one port for each of the three databases that the caller
keeps for the container. The program's own Postgres driver dials
them, as it would dial any Postgres server, and each connection is
one session with the database of the port it dialed. This section
states the addresses, the three databases, and what the proxy does
with a connection.

## The addresses

| Port | Database |
|------|----------|
| `81` | `instance` |
| `82` | `template` |
| `83` | `image` |

- **The listeners.** The proxy listens on the address `127.0.0.1`, on
  TCP port `81`, on TCP port `82` and on TCP port `83`.
- **The port chooses the database.** A connection to port `81`
  reaches the database `instance`, a connection to port `82` reaches
  the database `template`, and a connection to port `83` reaches the
  database `image`. No byte the driver sends chooses the database.
- **The protocol.** The connection speaks the Postgres wire protocol.
  It is not HTTP, and no one of the three ports is the port of the
  [paths](../).
- **The URL.** The URL of a database is exactly
  `postgres://diverge@127.0.0.1:<port>/<database>?sslmode=disable`, in
  which `<port>` is the port of the database and `<database>` is its
  name: exactly
  `postgres://diverge@127.0.0.1:81/instance?sslmode=disable`, exactly
  `postgres://diverge@127.0.0.1:82/template?sslmode=disable` or
  exactly `postgres://diverge@127.0.0.1:83/image?sslmode=disable`.
- **The name in the path is not read.** The database the driver
  names in its startup message is read by no party. The port alone
  chooses the database.
- **The user.** The user is exactly `diverge`, for every container.
  It is not a credential.
- **No password.** The program presents no password.
- **No TLS.** The program's driver does not negotiate TLS with the
  listeners.
- **Either type.** The program of an agent container and the program
  of a tool container each may dial every one of the three ports.

## The three databases

The database a connection reaches is the database of the port its
driver dials.

| Database | Is shared by |
|----------|--------------|
| `instance` | nothing: it is the one container's record's own |
| `template` | every container made from the same template |
| `image` | every container of the same image, by digest |

- **`instance`.** The database of an agent, of a tool a caller made
  by its own choice, or of a dependency deployed for the one agent
  it serves. No other record reaches it.
- **`template`.** The database of every container made from one agent
  template, from one tool template, or from one dependency template
  across every agent whose program declares it.
- **`image`.** The database of every container whose image has the
  same digest.
- **A dependency shared by its template has no `instance`.** A
  dependency whose image states the `scope` `template` serves no one
  agent. A connection of its program to port `81` is refused as a
  connection to a database that does not exist: the driver receives
  exactly one ErrorResponse whose SQLSTATE is `3D000`, and the
  connection closes after it.
- **One connection, one database.** A connection reaches exactly one
  of the three. The program may hold any number of connections to
  each.

## The connection

- **One connection, one session.** Every connection the driver opens
  is one session with the database of the port it dialed, held until
  either side ends it.
- **Carried, and not read.** The proxy carries every byte of the
  connection in both directions, in order, and reads none of them.
- **What the session may do.** What a session may do in its database
  is decided by the caller, and not by the proxy.
- **Not resumed, and not retried.** A session that ended is not
  resumed, and the proxy opens none again. The program's driver
  observes a server that closed the connection. A program that keeps
  a pool of connections opens another.
- **Before the container has begun.** A connection the driver opens
  before the proxy has told the provider's server that the container
  has begun is held. The proxy reads no byte of it until then.
- **A session the caller does not open.** A connection whose session
  the caller does not open is closed by the proxy. The driver
  observes a server that closed the connection.

The listeners, the user and the three databases are defined by `diverge-sdk-rs/src/container_proxy/inside/postgres.rs`:

```rust
{{ postgres }}
```
