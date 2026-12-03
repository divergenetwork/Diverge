// A database connection the container opened, carried to the
// caller's database.

import type { Handle } from "../../../../../wire/client/handle.js";
import type { PostgresDialer } from "../../../../client/postgres_dialer.js";
import * as postgres from "../../../../../shared/containers/postgres/response/frame.js";
import type { Encoders } from "../encoders.js";
import { conduit } from "./conduit.js";
import { respondPieces } from "./send.js";

/**
 * The pair: the dialer is offered the connection; declined, the
 * provider's channel is finished with nothing. Accepted, this end
 * opens its own half — the family's `postgres` channel request —
 * whose pieces the dialer reads, while everything the database says
 * goes out on the provider's channel, in pieces of at most the chunk
 * size, until the dialer's stream ends; then the finish, which is the
 * database closing the connection.
 */
export function answer(handle: Handle, scope: number, channel: number, connectionId: number, dialer: PostgresDialer, encoders: Encoders): Promise<void> {
  return conduit(
    handle,
    scope,
    channel,
    encoders.postgres_half(connectionId),
    postgres.decode,
    (fromContainer) => dialer.dial(connectionId, fromContainer),
    (piece) => respondPieces(handle, scope, channel, piece, postgres.encode),
  );
}
