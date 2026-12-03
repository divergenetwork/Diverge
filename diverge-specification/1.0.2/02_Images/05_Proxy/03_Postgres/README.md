---
summary: 'At 127.0.0.1:81 the proxy is a Postgres server to the program of either type: every connection is one session with exactly one of the three databases of the container, instance, template or image, as the user diverge and with no password, the bytes carried unread in both directions.'
files:
  postgres: diverge-sdk-rs/src/container_proxy/inside/postgres.rs
---

On TCP port `81` of the loopback the proxy listens as a Postgres
server. The program's own Postgres driver dials it, as it would dial
any Postgres server, and each connection is one session with one
database that the caller keeps for the container. This section states
the address, the three databases, and what the proxy does with a
connection.

## The address

- **The listener.** The proxy listens on the address `127.0.0.1`, on
  TCP port `81`.
- **The protocol.** The connection speaks the Postgres wire protocol.
  It is not HTTP, and the port is not the port of the
  [paths](../).
- **The URL.** The URL of a database is exactly
  `postgres://diverge@127.0.0.1:81/<database>?sslmode=disable`, in
  which `<database>` is exactly `instance`, exactly `template` or
  exactly `image`.
- **The user.** The user is exactly `diverge`, for every container.
  It is not a credential.
- **No password.** The program presents no password.
- **No TLS.** The program's driver does not negotiate TLS with the
  listener.
- **Either type.** The program of an agent container and the program
  of a tool container each may dial it.

## The three databases

The database a connection reaches is the one its driver names.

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
  agent. A connection of its program that names `instance` is refused
  as a connection that names a database that does not exist.
- **No other name is a database.** A connection that names any other
  database is refused in the same way.
- **One connection, one database.** A connection reaches exactly one
  of the three. The program may hold any number of connections to
  each.

## The connection

- **One connection, one session.** Every connection the driver opens
  is one session with the database it names, held until either side
  ends it.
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

The listener, the user and the three databases are defined by `diverge-sdk-rs/src/container_proxy/inside/postgres.rs`:

```rust
{{ postgres }}
```
