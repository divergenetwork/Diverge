import { z } from "zod";
import { Identity } from "./identity.js";

/**
 * Whom a request is asked for: the clients, furthest first. Every request
 * carries this as an optional member, `via`, an array of identities;
 * absent or empty, the account the connection is asks for itself. A
 * daemon that hands a request on — see `Relay` — puts the identity of the
 * account it read the request from at the end of its `via`, the identity
 * its handshake established; the daemon that serves the request adds
 * nothing. So a request relayed from A through B to C is read at C as
 * B's, with `via` `[A]`. What a request arrives with is the word of the
 * account it is read from, which vouches for it, so a client can name only
 * what is behind itself. It changes no judgment: every grant is judged on
 * the account. The daemon names a client as its account and its `via`
 * wherever it says who asked — a log entry's sender, a record's creator, a
 * tool's caller — and a tool that messages an account's agent names that
 * agent by both. A container's request adds nothing: it asks as the daemon
 * it runs on.
 */
export const Via = z.array(Identity);
export type Via = z.infer<typeof Via>;
