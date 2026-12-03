// Performing the exchange: one request, the file in pieces.

import type { Handle } from "../../../../../wire/client/handle.js";
import * as base from "../../../execute.js";
import * as request from "./request/index.js";
import * as response from "../server/response/index.js";

/** The answers that end a read as an error. */
export type Kinds = "mounted" | "fuse_served" | "held" | "unsupported" | "refused";

/** Why a read ended other than by its finish. */
export const ExecuteStreamError = base.ExecuteStreamError;
export type ExecuteStreamError = base.ExecuteStreamError<Kinds>;

/** Which answers end the stream. */
const terminal: base.Terminal<response.Frame, Kinds> = (frame) => {
  if (typeof frame === "string") {
    return { kind: frame };
  }
  if ("error" in frame) {
    return { kind: "refused", refusal: frame.error };
  }
  return undefined;
};

/**
 * The file, piece by piece, each appending to the pieces before it,
 * until the finish — which is the whole file. A refusal, first and
 * alone, ends it as an `ExecuteStreamError`. Leaving the loop before
 * the finish, or `close`, lets go of it, which sends the read's
 * cancel.
 */
export class ExecuteStream implements AsyncIterable<Uint8Array> {
  readonly #inner: base.ExecuteStream<response.Frame, Kinds>;

  constructor(inner: base.ExecuteStream<response.Frame, Kinds>) {
    this.#inner = inner;
  }

  /** The scope's number. */
  get scope(): number {
    return this.#inner.scope;
  }

  /** Read nothing more: let go of the read, sending its cancel where it has not finished. */
  close(): void {
    this.#inner.close();
  }

  /** The next piece, or `undefined` at the finish. */
  async next(): Promise<Uint8Array | undefined> {
    const frame = await this.#inner.next();
    if (frame === undefined) {
      return undefined;
    }
    // Every other answer is terminal, and thrown by the inner stream.
    return (frame as { readonly body: Uint8Array }).body;
  }

  /** Reading to the end; leaving the loop early closes it. */
  async *[Symbol.asyncIterator](): AsyncIterator<Uint8Array> {
    try {
      for (;;) {
        const piece = await this.next();
        if (piece === undefined) {
          return;
        }
        yield piece;
      }
    } finally {
      this.close();
    }
  }
}

/**
 * Send the request and hand back the file's stream, without reading
 * anything. Failing to encode is the `request` `OpenError`, failing
 * to send the `send` one.
 */
export async function execute(handle: Handle, frame: request.Frame): Promise<ExecuteStream> {
  let payload: Uint8Array;
  try {
    payload = request.encode(frame);
  } catch (cause) {
    throw new base.OpenError("request", cause);
  }
  const scope = await base.open(handle, payload);
  return new ExecuteStream(new base.ExecuteStream(scope, response.decode, terminal));
}
