// Postgres: where the driver dials.
//
// The proxy is a database to the program beside it — three pgwire
// listeners on the container's loopback, one per `Scope`, each
// carrying every connection to that scope's compartment, raw, one
// connection one session. Nothing here speaks the protocol: the
// program's driver does, as it would to any Postgres, and what it
// needs from this package is where — the address, or the whole URL.
// The port names the scope, and nothing else is chosen: a compartment
// is one database and the one role that owns it, and every connection
// is the owner's. The proxy reads no byte of a connection: it says
// which scope by the listener the socket arrived on, in the channel
// request it opens. So nothing here needs a socket of its own, and this runs
// wherever the package does.

import { z } from "zod";

/**
 * The port of the proxy's pgwire listener for the `instance` scope,
 * inside the container. Each scope has a listener of its own,
 * beside `INSIDE_PORT`, because pgwire is not HTTP and cannot share a
 * listener with the paths, and because the proxy reads no byte of a
 * connection: the port a driver dials is the only thing that can say
 * which scope it means. The proxy binds it; the program's driver
 * dials it; one copy of the number.
 */
export const POSTGRES_INSTANCE_PORT = 81;

/** The port of the proxy's pgwire listener for the `template` scope. See `POSTGRES_INSTANCE_PORT`. */
export const POSTGRES_TEMPLATE_PORT = 82;

/** The port of the proxy's pgwire listener for the `image` scope. See `POSTGRES_INSTANCE_PORT`. */
export const POSTGRES_IMAGE_PORT = 83;

/**
 * Which of its three compartments a container's connection reaches:
 * the listener the driver dials (`scopePort`). Snake case in JSON:
 * `"instance"`, `"template"`, `"image"`. The rules, which are the
 * caller's to keep:
 *
 * 1. **`instance` is the container's own.** An agent's, or a tool's
 *    that one agent owns. Nothing else reaches it.
 * 2. **`template` is every container's made from the same template.**
 *    An agent template's, or a tool template's across every tool made
 *    from it.
 * 3. **`image` is every container's of the same image**, by digest.
 * 4. **A tool whose image's `scope` is `template` has no
 *    `instance`.** It runs for no one agent, and a connection that
 *    names `instance` is refused, as a database that does not exist
 *    is.
 * 5. **No other name is a scope.** A connection that names anything
 *    else is refused the same way.
 *
 * One connection reaches one of them; a program may hold any number of
 * connections to each.
 */
export const Scope = z.enum(["instance", "template", "image"]);
export type Scope = z.infer<typeof Scope>;

/** The scope's name: `instance`, `template` or `image`. */
export function scopeName(scope: Scope): string {
  return scope;
}

/** The port of the scope's listener on the container's loopback: `POSTGRES_INSTANCE_PORT`, `POSTGRES_TEMPLATE_PORT` or `POSTGRES_IMAGE_PORT`. */
export function scopePort(scope: Scope): number {
  switch (scope) {
    case "instance":
      return POSTGRES_INSTANCE_PORT;
    case "template":
      return POSTGRES_TEMPLATE_PORT;
    case "image":
      return POSTGRES_IMAGE_PORT;
  }
}

/** The scope a name is, or `undefined` for a name that is none of the three: rule 5. */
export function scopeNamed(name: string): Scope | undefined {
  const parsed = Scope.safeParse(name);
  return parsed.success ? parsed.data : undefined;
}

/** Where a driver dials: a host and a port. */
export interface Address {
  /** The loopback, `127.0.0.1`. */
  readonly host: string;
  /** The scope's port: see `scopePort`. */
  readonly port: number;
}

/**
 * Where to point the driver for one of the container's scopes: the
 * proxy's pgwire listener for it on the container's loopback.
 *
 * Every connection the driver opens here is one session with that
 * scope's compartment — the port is what chooses it, see `Scope`; the
 * proxy reads no byte of the connection — opened as the driver asks
 * and held until either side hangs up; a pool is the ordinary case.
 * The proxy passes everything through unread, TLS negotiation
 * included. A session that ended is a hang-up the driver already knows
 * how to report, and the proxy retries nothing: a socket cannot be
 * resumed, and a pool reconnects on its own.
 */
export function postgresAddress(scope: Scope): Address {
  return { host: "127.0.0.1", port: scopePort(scope) };
}

/**
 * The whole URL of one of the container's scopes, for a driver that
 * takes one: `postgres://admin@127.0.0.1:81?sslmode=disable`.
 *
 * The port is the `Scope`'s (`scopePort`), which is what chooses it.
 * The user chooses nothing and nothing reads it: it is there because
 * some drivers fail where a URL names none. There is no password, as a
 * container has no credential of its own to offer, and no path: a
 * driver that wants a database name sends one that nothing reads
 * either. TLS is off, because the proxy is loopback and the conduit
 * beyond it is the provider's to secure; a driver that negotiated TLS
 * here would be negotiating with whatever the caller routed the bytes
 * to.
 */
export function postgresUrl(scope: Scope): string {
  return `postgres://admin@127.0.0.1:${scopePort(scope)}?sslmode=disable`;
}
