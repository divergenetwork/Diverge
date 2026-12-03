// A running container scope, as every `ExecuteHandle` holds it.

import { decodeServerFrame } from "../../../../wire/frame/server.js";
import type { Handle } from "../../../../wire/client/handle.js";
import type { Receiver } from "../../../../wire/client/receiver.js";
import type { Error } from "../../../../shared/error.js";
import type { Answered } from "./answered.js";
import { ChannelStream } from "./channel_stream.js";
import { OpenError, UnaryError } from "./error.js";
import { unary } from "./unary.js";
import type { Content, Writes } from "./writes.js";

/**
 * How a main stream ended, kept so that every later reader is told
 * the same thing: the finish; the connection ending first; a frame
 * that could not be read, or that does not belong on the main stream;
 * a main-stream frame that did not parse, as the parser's message;
 * the provider's own error; or the reader let go of before the
 * finish, which sent the scope's cancel.
 */
export type Ending =
  | { readonly kind: "finished" }
  | { readonly kind: "closed" }
  | { readonly kind: "frame"; readonly cause: unknown }
  | { readonly kind: "misrouted" }
  | { readonly kind: "undecodable"; readonly message: string }
  | { readonly kind: "provider"; readonly error: Error }
  | { readonly kind: "let_go" };

/**
 * What one main-stream frame decodes to, for `Scoped.read`:
 * something to hand back; the provider's error, which ends the scope;
 * or `skip`, a frame that says nothing about the stream — a
 * wire-forbidden repeat of a first response.
 */
export type Decoded<T> = { readonly item: T } | { readonly error: Error } | "skip";

/** Why a scope stopped without ending as it should. */
export type WaitErrorKind = "closed" | "frame" | "misrouted" | "response" | "undecodable" | "provider" | "let_go";

/**
 * A scope that stopped without ending as it should: the connection
 * ending before the finish; a frame that could not be read, or that
 * does not belong on the main stream; a main-stream frame that did not
 * parse (`response` with the parser's error as its cause, for the
 * reader that met it; `undecodable` with its message, for every
 * later one); the provider ending the scope with its own error,
 * carried as `error`; or the main stream let go of before its finish.
 */
export class WaitError extends globalThis.Error {
  /** Which. */
  readonly kind: WaitErrorKind;
  /** The provider's error, on `provider`. */
  readonly error: Error | undefined;

  constructor(kind: WaitErrorKind, options: { readonly cause?: unknown; readonly message?: string; readonly error?: Error } = {}) {
    super(options.message ?? WaitError.#says(kind), options.cause === undefined ? undefined : { cause: options.cause });
    this.name = "WaitError";
    this.kind = kind;
    this.error = options.error;
  }

  static #says(kind: WaitErrorKind): string {
    switch (kind) {
      case "closed":
        return "connection ended before the scope finished";
      case "frame":
        return "main stream frame did not decode";
      case "misrouted":
        return "a frame arrived that does not belong on the main stream";
      case "response":
      case "undecodable":
        return "main stream frame did not parse";
      case "provider":
        return "the provider ended the scope with an error";
      case "let_go":
        return "the scope's stream was let go of before its finish";
    }
  }
}

/** An ending, as a reader's answer: `undefined` for the finish, a throw for the rest. */
function replay(ending: Ending): undefined {
  switch (ending.kind) {
    case "finished":
      return undefined;
    case "frame":
      throw new WaitError("frame", { cause: ending.cause });
    case "undecodable":
      throw new WaitError("undecodable", { message: `main stream frame did not parse: ${ending.message}` });
    case "provider":
      throw new WaitError("provider", { error: ending.error });
    default:
      throw new WaitError(ending.kind);
  }
}

/** A thrown value's words, for an error carried as JSON. */
function message(error: unknown): string {
  return error instanceof globalThis.Error ? error.message : String(error);
}

/**
 * The scope a run or a connection opened, held for its life: the
 * handle and number every channel is opened on, the writes started and
 * not yet asked for, and the main stream — read by exactly one reader,
 * its ending kept for everyone.
 *
 * The main stream has one reader. `read` takes frames off it one at a
 * time, in turn, decoding each with the family's own reading of its
 * response frame: an item to hand back, a frame that says nothing, or
 * the provider's error. Whatever ends the stream is kept as an
 * `Ending` and answered again, the same way, to every later reader
 * and to every `ended`. Nothing a provider sends on the main stream
 * is read and thrown away: each family hands its items out as a
 * stream, and `ended` waits for that stream's reader to reach the
 * end.
 */
export class Scoped {
  readonly #handle: Handle;
  readonly #scope: number;
  readonly #writes: Writes;
  #main: Receiver<Uint8Array> | undefined;
  #ending: Ending | undefined;
  /** The reads in turn: each waits for the one before it. */
  #turn: Promise<unknown> = Promise.resolve();
  /** Every `ended` waiting, woken when the main stream ends. */
  readonly #waiting: Array<() => void> = [];

  constructor(handle: Handle, scope: number, writes: Writes, main: Receiver<Uint8Array>) {
    this.#handle = handle;
    this.#scope = scope;
    this.#writes = writes;
    this.#main = main;
  }

  /** The scope's number, as this end minted it. */
  get scope(): number {
    return this.#scope;
  }

  /** Open a channel that streams, with `payload` as its request. A send that fails is the `send` `OpenError`. */
  async open<T, R>(payload: Uint8Array, answered: Answered<T, R>): Promise<ChannelStream<T, R>> {
    let channel;
    try {
      channel = await this.#handle.sendChannelRequest(this.#scope, payload);
    } catch (cause) {
      throw new OpenError("send", cause);
    }
    return new ChannelStream<T, R>(channel.responseReceiver, answered);
  }

  /** Open a channel that answers once, and take the answer. */
  unary<T, R>(payload: Uint8Array, answered: Answered<T, R>): Promise<T> {
    return unary(this.#handle, this.#scope, payload, answered);
  }

  /** Open a channel nothing answers on — a cancel, a disconnect — and let it go. */
  async bare(payload: Uint8Array): Promise<void> {
    let channel;
    try {
      channel = await this.#handle.sendChannelRequest(this.#scope, payload);
    } catch (cause) {
      throw new OpenError("send", cause);
    }
    channel.responseReceiver.disarm();
  }

  /**
   * Open a channel that streams and whose body the provider asks for:
   * keep `content` under a fresh write id, open the channel `encode`
   * builds for that id, and hand back its stream and the id. A body
   * the provider never asks for stays kept until `forget` takes it
   * back; one whose channel never opened is taken back at once.
   */
  async openWriting<T, R>(encode: (writeId: number) => Uint8Array, content: Content, answered: Answered<T, R>): Promise<[ChannelStream<T, R>, number]> {
    const writeId = this.#writes.register(content);
    let payload;
    try {
      payload = encode(writeId);
    } catch (cause) {
      this.#writes.take(writeId);
      throw new OpenError("request", cause);
    }
    try {
      return [await this.open(payload, answered), writeId];
    } catch (error) {
      this.#writes.take(writeId);
      throw error;
    }
  }

  /** Take a kept body back, asked for or not: nothing is kept for an ask that will not arrive. */
  forget(writeId: number): void {
    this.#writes.take(writeId);
  }

  /**
   * Write a file: keep `content` under a fresh write id, open the
   * `write_path` channel `encode` builds for that id, and take its
   * answer. The provider asks for the content on a channel of its
   * own, which the serving loop answers from the pending writes.
   * However the write ends — answered, refused, or failed — the
   * content is taken back out of the pending set, so nothing is kept
   * for an ask that will not arrive.
   */
  async write<R>(encode: (writeId: number) => Uint8Array, content: Content, answered: Answered<void, R>): Promise<void> {
    const writeId = this.#writes.register(content);
    try {
      let payload;
      try {
        payload = encode(writeId);
      } catch (cause) {
        throw new UnaryError<R>("request", cause);
      }
      await this.unary(payload, answered);
    } finally {
      this.#writes.take(writeId);
    }
  }

  /**
   * One frame off the main stream, decoded.
   *
   * `decode` reads one main-stream payload as the family's response
   * frame. An `item` is handed back; `skip` is read past; an
   * `error` is the provider ending the scope, kept and thrown as the
   * `provider` `WaitError`. `undefined` is the finish — the run
   * over, or the connection, as it should — and a `WaitError`
   * everything else that ends a stream. A stream that has ended
   * answers every later call the way it answered the first. Reads
   * take turns: one waits for the one before it.
   */
  read<T>(decode: (payload: Uint8Array) => Decoded<T>): Promise<T | undefined> {
    const read = this.#turn.then(() => this.#read(decode));
    this.#turn = read.catch(() => undefined);
    return read;
  }

  async #read<T>(decode: (payload: Uint8Array) => Decoded<T>): Promise<T | undefined> {
    for (;;) {
      const main = this.#main;
      if (main === undefined || this.#ending !== undefined) {
        return replay(this.#ending ?? { kind: "let_go" });
      }
      const bytes = await main.next();
      // Let go of while waiting: the ending is already kept.
      if (this.#ending !== undefined) {
        return replay(this.#ending);
      }
      if (bytes === undefined) {
        return this.#end({ kind: "closed" });
      }
      let envelope;
      try {
        envelope = decodeServerFrame(bytes);
      } catch (cause) {
        return this.#end({ kind: "frame", cause });
      }
      switch (envelope.kind) {
        case "response": {
          let decoded;
          try {
            decoded = decode(envelope.payload);
          } catch (cause) {
            // The first reader gets the parser's own error; every
            // later one gets its message.
            this.#keep({ kind: "undecodable", message: message(cause) });
            throw new WaitError("response", { cause });
          }
          if (decoded === "skip") {
            continue;
          }
          if ("error" in decoded) {
            return this.#end({ kind: "provider", error: decoded.error });
          }
          return decoded.item;
        }
        case "response_finish":
          return this.#end({ kind: "finished" });
        default:
          return this.#end({ kind: "misrouted" });
      }
    }
  }

  /**
   * The scope's end, without reading the main stream: both families'
   * main streams carry items, which somebody else is reading.
   *
   * Resolves when whoever reads the stream reads its end, and answers
   * the same way to every call after. It reads nothing itself, so
   * that no item is lost to a caller who only wanted the end: a
   * caller that wants the end and not the items drains the stream.
   */
  async ended(): Promise<void> {
    while (this.#ending === undefined) {
      await new Promise<void>((resolve) => this.#waiting.push(resolve));
    }
    replay(this.#ending);
  }

  /**
   * The main stream's reader is being let go of.
   *
   * 1. A main stream that has ended is left as it ended.
   * 2. One still open is let go of: its receiver is, which sends the
   *    scope's cancel where its request has one (see
   *    `wire/cancel.ts`) — a run's `cancel`, which stops the
   *    container — and the ending kept is `let_go`, for every
   *    `ended`.
   */
  letGo(): void {
    if (this.#ending !== undefined) {
      return;
    }
    const main = this.#main;
    this.#keep({ kind: "let_go" });
    main?.letGo();
  }

  /** Keep the ending, let go of the receiver's slot, and wake every `ended`. */
  #keep(ending: Ending): void {
    this.#ending = ending;
    this.#main = undefined;
    for (const wake of this.#waiting.splice(0)) {
      wake();
    }
  }

  /** Keep the ending, wake every `ended`, and answer this reader with it. */
  #end(ending: Ending): undefined {
    this.#keep(ending);
    return replay(ending);
  }
}
