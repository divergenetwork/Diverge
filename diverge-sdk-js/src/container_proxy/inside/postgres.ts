// Postgres: where the driver dials.
//
// The proxy is a database to the program beside it — three pgwire
// listeners on the container's loopback, one per database, that carry
// every connection to the caller's own database, raw, one connection
// one session. The port the driver dials IS the database: the proxy
// still reads no byte of the connection, and names the database the
// listener stands for when it carries the connection out. Nothing here
// speaks the protocol: the program's driver does, as it would to any
// Postgres, and what it needs from this package is where — the
// address, or the whole URL, with the one user every container uses
// and the database it means. So nothing here needs a socket of its
// own, and this runs wherever the package does.

import { z } from "zod";

/**
 * The port of the proxy's pgwire listener for the `instance` database,
 * inside the container. Each database has a listener of its own,
 * beside `INSIDE_PORT`, because pgwire is not HTTP and cannot share a
 * listener with the paths, and because the proxy reads no byte of a
 * connection: the port a driver dials is the only thing that can say
 * which database it means. The proxy binds it; the program's driver
 * dials it; one copy of the number.
 */
export const POSTGRES_INSTANCE_PORT = 81;

/** The port of the proxy's pgwire listener for the `template` database. See `POSTGRES_INSTANCE_PORT`. */
export const POSTGRES_TEMPLATE_PORT = 82;

/** The port of the proxy's pgwire listener for the `image` database. See `POSTGRES_INSTANCE_PORT`. */
export const POSTGRES_IMAGE_PORT = 83;

/**
 * The user every container connects as. Not a credential: the
 * caller's side is the authority on what the connection may reach, and
 * passes the name through unread.
 */
export const POSTGRES_USER = "diverge";

/**
 * Which of its databases a container's connection reaches: the port
 * the driver dials (`databasePort`), named `"instance"`, `"template"`
 * or `"image"`. The rules, which are the caller's to keep:
 *
 * 1. **`instance` is the container's own.** An agent's, a standalone
 *    tool's, or a dependency tool's for the one agent it runs for.
 *    Nothing else reaches it.
 * 2. **`template` is every container's made from the same template.**
 *    An agent template's, a tool template's, or a dependency
 *    template's across every agent that declares it.
 * 3. **`image` is every container's of the same image**, by digest.
 * 4. **A dependency tool whose image's `scope` is `template` has no
 *    `instance`.** It runs for no one agent, and a connection that
 *    names `instance` is refused, as a database that does not exist
 *    is.
 * 5. **No other name is a database.** A connection that names
 *    anything else is refused the same way.
 *
 * One connection reaches one of them; a program may hold any number of
 * connections to each.
 */
export const Database = z.enum(["instance", "template", "image"]);
export type Database = z.infer<typeof Database>;

/** The database's name: `instance`, `template` or `image`. */
export function databaseName(database: Database): string {
  return database;
}

/** The port the database's listener is on: `POSTGRES_INSTANCE_PORT`, `POSTGRES_TEMPLATE_PORT` or `POSTGRES_IMAGE_PORT`. */
export function databasePort(database: Database): number {
  switch (database) {
    case "instance":
      return POSTGRES_INSTANCE_PORT;
    case "template":
      return POSTGRES_TEMPLATE_PORT;
    case "image":
      return POSTGRES_IMAGE_PORT;
  }
}

/** The database a name is, or `undefined` for a name that is none of the three: rule 5. */
export function databaseNamed(name: string): Database | undefined {
  const parsed = Database.safeParse(name);
  return parsed.success ? parsed.data : undefined;
}

/** Where a driver dials: a host and a port. */
export interface Address {
  /** The loopback, `127.0.0.1`. */
  readonly host: string;
  /** The database's port: see `databasePort`. */
  readonly port: number;
}

/**
 * Where to point the driver for one of the container's databases: the
 * proxy's pgwire listener for it on the container's loopback.
 *
 * Every connection the driver opens here is one session with that
 * database — the port is what chooses it, see `Database`; the proxy
 * reads no byte of the connection — opened as the driver asks and held until either side hangs up; a
 * pool is the ordinary case. The proxy passes everything through
 * unread, TLS negotiation included. A session that ended is a hang-up
 * the driver already knows how to report, and the proxy retries
 * nothing: a socket cannot be resumed, and a pool reconnects on its
 * own.
 */
export function postgresAddress(database: Database): Address {
  return { host: "127.0.0.1", port: databasePort(database) };
}

/**
 * The whole URL of one of the container's databases, for a driver that
 * takes one: `postgres://diverge@127.0.0.1:82/template?sslmode=disable`.
 *
 * The port is the database's (`databasePort`), which is what chooses
 * it. The user is `POSTGRES_USER`, fixed, with no password — a
 * container has no credential of its own to offer — and the path is
 * the `Database`'s name, a label for whoever reads the URL: nothing
 * reads it, since the proxy reads no byte of the connection. TLS is off, because the proxy is loopback and the
 * conduit beyond it is the provider's to secure; a driver that
 * negotiated TLS here would be negotiating with whatever the caller
 * routed the bytes to.
 */
export function postgresUrl(database: Database): string {
  return `postgres://${POSTGRES_USER}@127.0.0.1:${databasePort(database)}/${databaseName(database)}?sslmode=disable`;
}
