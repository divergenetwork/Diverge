---
summary: 'On the ports 81, 82 and 83 of 127.0.0.1 the proxy is a Postgres server to the program of either type, one port for each of the three databases of the container, instance, template and image: the port the driver dials chooses the database, the user the driver names chooses the role, admin the owner of the database and any other user that the rules admit a role of the database’s own, which its first connection makes with no right but the right to connect; every connection is one session with no password, and the bytes are carried unread in both directions.'
files:
  postgres: diverge-sdk-rs/src/container_proxy/inside/postgres.rs
---

On three TCP ports of the loopback the proxy listens as a Postgres
server, one port for each of the three databases that the caller
keeps for the container. The program's own Postgres driver dials
them, as it would dial any Postgres server, and each connection is
one session with the database of the port it dialed, as the role of
the user it names. This section states the addresses, the three
databases, the roles, and what the proxy does with a connection.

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
- **The URL.** The URL of a database, as its owner, is exactly
  `postgres://admin@127.0.0.1:<port>?sslmode=disable`, in which
  `<port>` is the port of the database: exactly
  `postgres://admin@127.0.0.1:81?sslmode=disable`, exactly
  `postgres://admin@127.0.0.1:82?sslmode=disable` or exactly
  `postgres://admin@127.0.0.1:83?sslmode=disable`. The URL of a
  database as a role of the database's own names that role as its
  user in place of `admin`: the URL of the database `template` as the
  role `reader` is exactly
  `postgres://reader@127.0.0.1:82?sslmode=disable`.
- **No path.** The URL has no path. A database name that the driver
  sends in its startup message is read by no party. The port alone
  chooses the database.
- **The user.** The user that the driver names in its startup message
  chooses the role of the session, as [The roles](#the-roles) states.
  The user is not a credential.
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

## The roles

The user that the driver names in its startup message chooses the
role the session has in its database. The user `admin` chooses the
owner of the database. Every other user that the rules below admit
chooses a role of the database's own.

- **The owner.** The user `admin` chooses the owner of the database.
  The owner owns the database, every schema in it and every object in
  it.
- **A role of the database's own.** Every user other than `admin` that
  the rules admit chooses a role of the database's own. The user
  `diverge` is such a user, and the caller gives it no meaning of its
  own.
- **The rules.** A user is at least 1 byte and at most 29 bytes long.
  It holds only the bytes `a` to `z`, `0` to `9` and `_`.
- **Who reads the user.** The caller reads the user from the driver's
  startup message. The proxy reads no byte of it.
- **A user that the rules refuse.** A startup message that names no
  user, or that names a user the rules do not admit, is refused by the
  caller: the driver receives exactly one ErrorResponse whose SQLSTATE
  is `28000`, and the connection closes after it.
- **Made by its first connection.** A role of the database's own that
  does not exist is made by the first connection whose user chooses
  it. Any number of connections whose user chooses one role that does
  not exist may be opened at once: each of them reaches the database,
  and the role is made exactly once.
- **The right to connect, and nothing else.** A role of the database's
  own holds, when it is made, the right to connect to the database and
  no other right. It reads no object and makes no object until the
  owner grants it the right to do so.
- **Granted by the owner.** The owner grants rights to a role of the
  database's own and revokes them with the statements `GRANT` and
  `REVOKE` and with row-level security, as Postgres defines them.
- **The name in Postgres.** The name of a role of the database's own,
  in Postgres, is the name of the database in Postgres, followed by the
  byte `_`, followed by the user. The name of the database in Postgres
  is the value of `current_database()`, and is not `instance`,
  `template` or `image`. The program's SQL names the role of the user
  `reader` as `current_database() || '_' || 'reader'`, as in the
  following block, which the owner runs:

  ```sql
  DO $$
  BEGIN
    EXECUTE format('GRANT SELECT ON ALL TABLES IN SCHEMA reports TO %I',
                   current_database() || '_reader');
  END
  $$;
  ```

- **A role exists before a grant to it.** The owner grants a right
  only to a role that exists. A program that grants a right to a role
  no connection has yet chosen opens one connection whose user chooses
  that role before it grants.
- **The life of a role.** The roles of a database are removed with the
  database. Until the database is removed, every role made in it
  remains.

## The connection

- **One connection, one session.** Every connection the driver opens
  is one session with the database of the port it dialed, held until
  either side ends it.
- **Carried, and not read.** The proxy carries every byte of the
  connection in both directions, in order, and reads none of them.
- **What the session may do.** What a session may do in its database
  is decided by the caller and by the rights of the session's role,
  and not by the proxy.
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

The listeners, the owner's user, the rules of a role's user and the three databases are defined by `diverge-sdk-rs/src/container_proxy/inside/postgres.rs`:

```rust
{{ postgres }}
```
