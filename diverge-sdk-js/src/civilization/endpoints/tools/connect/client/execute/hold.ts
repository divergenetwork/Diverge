// A hold on the tool, as the client holds it.

import { decodeServerFrame } from "../../../../../../wire/frame/server.js";
import type { Receiver } from "../../../../../../wire/client/receiver.js";
import type { Error as Refusal } from "../../../../../../shared/error.js";
import * as hold from "../../server/channel_response/hold/index.js";

/**
 * One hold on the tool a connect is open on, from its `held` on: what
 * `ExecuteHandle.hold` hands back. The rules:
 *
 * 1. **The tool is held while this is open.** The civilization holds the
 *    tool from the answer this was made at until the hold's channel
 *    finishes.
 * 2. **Letting go of it lets the tool go.** `close`d before its
 *    channel's finish, it sends the hold's cancel by itself — see
 *    `wire/cancel.ts` — and the civilization holds the tool for it no more.
 *    Nothing else lets a hold go but the connect's own end. Where the
 *    Rust's lets go when it is dropped, this lets go at `close`, and
 *    at nothing else: a `Hold` not closed keeps the tool held until
 *    the connect ends.
 * 3. **The civilization may end it.** `ended` resolves when the channel
 *    finishes with no cancel sent, or the connection ends: the tool
 *    is held for this no more, and whoever still wants it held asks
 *    for another.
 */
export class Hold {
  /** The hold's channel: its reader, armed with its cancel. */
  readonly #channel: Receiver<Uint8Array>;
  /** This end let go of it: rule 2. */
  #closed = false;
  #ended: Promise<void> | undefined;

  constructor(channel: Receiver<Uint8Array>) {
    this.#channel = channel;
  }

  /**
   * Rule 3: resolves once the hold is over by the civilization's word, or
   * the connection has ended. Never by this end's letting go, which
   * is `close`: of a hold closed first, it does not resolve. Resolves
   * once, and answers the same way again after.
   */
  ended(): Promise<void> {
    this.#ended ??= this.#read();
    return this.#ended;
  }

  async #read(): Promise<void> {
    for (;;) {
      const bytes = await this.#channel.next();
      if (bytes === undefined) {
        // The reader's end is the connection's, or this end's own
        // letting go, which rule 3 never answers by.
        if (this.#closed) {
          await new Promise<never>(() => {});
        }
        return;
      }
      let frame;
      try {
        frame = decodeServerFrame(bytes);
      } catch {
        return;
      }
      if (frame.kind === "channel_response_finish") {
        return;
      }
    }
  }

  /**
   * Rule 2: let go of the hold. The channel is let go of, and where
   * it has not finished the hold's cancel is sent. Closing it twice,
   * or after its finish, is nothing.
   */
  close(): void {
    this.#closed = true;
    this.#channel.letGo();
  }
}

/**
 * Reads the answer a hold's channel leads with: the `Hold` where the
 * civilization holds the tool, else the `HoldError` saying why not. Every
 * way out of here but the `Hold` lets go of the channel, which sends
 * the hold's cancel where the channel has not finished. `signal`
 * aborted while this waits is the caller letting go of the hold it
 * asked for: this rejects with the signal's reason. Not part of the
 * package's surface.
 */
export async function answered(channel: Receiver<Uint8Array>, signal?: AbortSignal): Promise<Hold> {
  const giveUp = () => channel.letGo();
  signal?.addEventListener("abort", giveUp, { once: true });
  try {
    if (signal?.aborted === true) {
      throw signal.reason;
    }
    for (;;) {
      const bytes = await channel.next();
      // Read again: the signal may have aborted while the answer was
      // awaited, and an answer that came with it is not kept.
      if (aborted(signal)) {
        throw signal.reason;
      }
      if (bytes === undefined) {
        throw new HoldError("closed");
      }
      let frame;
      try {
        frame = decodeServerFrame(bytes);
      } catch (cause) {
        throw new HoldError("frame", cause);
      }
      switch (frame.kind) {
        case "channel_response": {
          let answer: hold.Frame;
          try {
            answer = hold.decode(frame.payload);
          } catch (cause) {
            throw new HoldError("response", cause);
          }
          if (answer === "held") {
            return new Hold(channel);
          }
          throw new HoldError("refused", undefined, answer.error);
        }
        case "channel_response_finish":
          throw new HoldError("unanswered");
        default:
          continue;
      }
    }
  } catch (error) {
    channel.letGo();
    throw error;
  } finally {
    signal?.removeEventListener("abort", giveUp);
  }
}

/** Whether `signal` has aborted, read now and not narrowed from an earlier read. */
function aborted(signal: AbortSignal | undefined): signal is AbortSignal {
  return signal?.aborted === true;
}

/** Why a hold is not held. */
export type HoldErrorKind = "send" | "closed" | "frame" | "unanswered" | "response" | "refused";

/**
 * A hold that is not held: the hold never went out, the `SendError`
 * its cause; the connection ended before the answer; a frame on the
 * channel did not read; the channel finished with nothing before it —
 * the civilization served no hold; the answer did not read; or `refused`,
 * the civilization's answer — the tool could not be started, and nothing is
 * held — carried as `refusal`.
 */
export class HoldError extends globalThis.Error {
  /** Which. */
  readonly kind: HoldErrorKind;
  /** The civilization's answer, on `refused`. */
  readonly refusal: Refusal | undefined;

  constructor(kind: HoldErrorKind, cause?: unknown, refusal?: Refusal) {
    super(`the tool is not held: ${kind}`, cause === undefined ? undefined : { cause });
    this.name = "HoldError";
    this.kind = kind;
    this.refusal = refusal;
  }
}
