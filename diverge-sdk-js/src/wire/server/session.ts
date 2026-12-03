// One connection, as the scopes a client opens on it.

import { recognize, type Cancels, type Protocol } from "../cancel.js";
import type { Connection } from "../connection.js";
import { Kind, REQUESTS, Window, file, receiver, type Ended, type Filer, type Outbox, type Overrun } from "../credit.js";
import { Receiver } from "../client/receiver.js";
import { decodeClientFrame, type ClientFrame } from "../frame/client.js";
import { encodeServerFrame, type ServerFrame } from "../frame/server.js";
import { Minter, type Notice } from "./notice.js";
import type { Received } from "./received.js";
import { ScopeHandle } from "./scope_handle.js";

/** One open scope. */
interface Entry {
  /** Where the channels the CLIENT opens go, whole and in arrival order: one queue for all of them, the number in each header the client's. */
  readonly requests: Filer;
  /** The channels THIS end opened, by number, and where the client's answers on each go. */
  readonly channels: Map<number, Filer>;
  /** How a channel number gets given back to the handle that mints them, when its answer finishes. */
  readonly minter: Minter;
  /** This end's room for responses in the scope. */
  readonly responses: Window;
  /** This end's room for channel requests in the scope. */
  readonly asked: Window;
  /** This end's room on each channel the client opened, by the client's number. */
  readonly answers: Map<number, Window>;
  /** The handle's own map of those windows, which each is handed into. */
  readonly handed: Map<number, Window>;
  /** Which of the scope's channel requests cancel, and what: its request's own word, taken when the scope opened, so that no cancel can arrive before it is known. */
  readonly cancels: Cancels;
}

/** Rule 8 of `../credit.ts`, for everything under the scope: `true` if this ended the scope's own responses, which no finish and no cancel had ended before. */
function end(entry: Entry, why: Ended): boolean {
  const first = entry.responses.end(why);
  entry.asked.end(why);
  for (const window of entry.answers.values()) {
    window.end(why);
  }
  return first;
}

/** The entry let go of: its inbox and every channel this end opened in it close, as the Rust's queues do when their senders drop. */
function drop(entry: Entry): void {
  entry.requests.close();
  for (const channel of entry.channels.values()) {
    channel.close();
  }
  entry.channels.clear();
}

/**
 * A connection's server side: what a client starts on it, yielded as
 * `Received` — a token, or a request beside the `ScopeHandle` that
 * answers it — read with `next` or `for await`. That is the whole of a
 * server's outer loop: take an item, judge or serve it, take the next.
 *
 * Why this is not a router: a client arranges where a scope's frames
 * will go BEFORE opening it, so its half holds those arrangements and
 * matches arriving frames against them. Nothing here can arrange a
 * SCOPE — a server is told about one — so what would have been a
 * router is a loop that reads frames and hands out the ones that open
 * something. Channels are the other way round: a channel this end opens
 * is this end's to number, and its answer has somewhere to land before
 * it arrives.
 *
 * The loop runs from the moment the session is made, whether or not
 * anyone reads what it yields: every frame on the connection comes
 * through it, the ones bound for scopes already being served included,
 * and none waits on a reader. Serve each scope on its own — a handler
 * awaited inside the loop that takes the next item stalls only the
 * taking, never the connection.
 *
 * Every queue holds one frame ahead of its reader and the finish behind
 * it, so filing a frame always fits: the client sends only into room
 * this end's reader gave it. A frame that finds no room broke the rule
 * and ends the connection.
 *
 * The handshake is done before: a session is built on a connection
 * whose handshake is over, so it sends no token. One that arrives is
 * yielded as `Received`'s `auth`, for the holder to end the connection
 * on.
 *
 * The rules of a cancel, here (`../cancel.ts`):
 *
 * 1. Before room. A channel request is first asked whether it is one
 *    of its scope's cancels; a cancel is not filed in the scope's
 *    queue, so it spends no room and cannot overrun it.
 * 2. A scope's cancel ends every window under the scope and takes the
 *    scope out, which closes its inbox and every channel this end
 *    opened in it; the session sends the cancel's own finish and the
 *    scope's, in that order, and the scope's handle sends nothing
 *    after.
 * 3. A channel's cancel ends the window of the channel it names, if the
 *    client has one open under that number; the session sends that
 *    channel's finish and the cancel's own. The channel's responder
 *    sends nothing after.
 * 4. A cancel for what is over — a scope taken out, a channel
 *    finished, a number never opened — is finished and is nothing.
 *
 * And a channel request in a scope whose handler takes no more of them
 * is finished at once: no one will answer it.
 */
export class Session implements AsyncIterable<Received> {
  readonly #connection: Connection;
  readonly #protocol: Protocol;
  /** Every scope a client has open, and everything routed inside it. */
  readonly #scopes = new Map<number, Entry>();
  /** What the session yields, in the order it arrived. */
  readonly #received = new Receiver<Received>();
  /** Where this end's readers post the credits they owe. A server's readers are armed with no cancel — no server cancels what its client streams to it — so a cancel posted here is nothing. */
  readonly #outbox: Outbox = (post) => {
    if (post.kind === "credit") {
      this.#write(encodeServerFrame({ kind: "credit", scope: post.credit.scope, channel: post.credit.channel, credit: post.credit.kind }));
    }
  };

  /**
   * Take a connection whose handshake is done, however it was made,
   * and start reading it. `protocol` is the table of the requests this
   * connection carries: what each says of cancels, by which the session
   * acts on one where it arrives.
   */
  constructor(connection: Connection, protocol: Protocol) {
    this.#connection = connection;
    this.#protocol = protocol;
    void this.#run();
  }

  /** The next token or request; `undefined` once the connection has ended and everything it yielded was taken. */
  next(): Promise<Received | undefined> {
    return this.#received.next();
  }

  [Symbol.asyncIterator](): AsyncIterator<Received> {
    return this.#received[Symbol.asyncIterator]();
  }

  /** Close the connection: every scope on it is over. */
  close(): void {
    this.#connection.close();
  }

  /** One whole frame out; a write that fails is the connection gone, which every scope on it is about to learn, and is dropped. */
  #write(bytes: Uint8Array): void {
    try {
      this.#connection.send(bytes);
    } catch {
      return;
    }
  }

  /** Frames out, in the order given. */
  #post(frames: readonly ServerFrame[]): void {
    for (const frame of frames) {
      this.#write(encodeServerFrame(frame));
    }
  }

  /** The loop: every frame read, routed, or yielded, until the connection ends or a frame overruns its queue. */
  async #run(): Promise<void> {
    try {
      for (;;) {
        const bytes = await this.#connection.frames.next();
        if (bytes === undefined) {
          return;
        }
        let frame: ClientFrame;
        try {
          frame = decodeClientFrame(bytes);
        } catch {
          continue;
        }
        if (frame.kind === "auth") {
          this.#received.push({ kind: "auth", payload: frame.payload });
        } else if (frame.kind === "request") {
          const handle = this.#open(frame.scope, frame.payload);
          if (handle !== undefined) {
            this.#received.push({ kind: "request", payload: frame.payload, handle });
          }
        } else if (this.#route(frame, bytes) !== undefined) {
          this.#connection.close();
          return;
        }
      }
    } finally {
      // Rule 8 of `../credit.ts` for the whole connection.
      for (const entry of this.#scopes.values()) {
        end(entry, "connection");
        drop(entry);
      }
      this.#scopes.clear();
      this.#received.close();
    }
  }

  /**
   * Make a scope's inbox and windows, and hand them out: `undefined`
   * for a scope that is already open. An entry whose inbox is closed is
   * a scope whose handle is done with it, and it is overwritten rather
   * than refused: a client may reuse a scope number once that scope has
   * ended.
   */
  #open(scope: number, payload: Uint8Array): ScopeHandle | undefined {
    const old = this.#scopes.get(scope);
    if (old !== undefined && !old.requests.closed) {
      return undefined;
    }
    const entry: Entry = {
      requests: receiver(this.#outbox, scope, 0, true),
      channels: new Map(),
      minter: new Minter(),
      responses: new Window(),
      asked: new Window(),
      answers: new Map(),
      handed: new Map(),
      cancels: this.#protocol(payload),
    };
    if (old !== undefined) {
      end(old, "scope");
      drop(old);
    }
    this.#scopes.set(scope, entry);
    const held = () => this.#scopes.get(scope) === entry;
    const notice: Notice = {
      write: (bytes) => this.#write(bytes),
      outbox: this.#outbox,
      register: (channel, answer) => {
        if (held()) {
          entry.channels.set(channel, answer);
        } else {
          answer.close();
        }
      },
      closed: () => {
        if (held() && entry.requests.closed) {
          this.#scopes.delete(scope);
          end(entry, "scope");
          drop(entry);
        }
      },
      answered: (channel) => {
        if (held()) {
          entry.answers.delete(channel);
        }
      },
    };
    return new ScopeHandle(scope, entry.requests, { responses: entry.responses, asked: entry.asked, answers: entry.handed }, entry.minter, notice);
  }

  /** Route one frame that is not a request or a token: an `Overrun` if it broke rule 7 of `../credit.ts`. */
  #route(frame: Exclude<ClientFrame, { kind: "auth" } | { kind: "request" }>, bytes: Uint8Array): Overrun | undefined {
    const entry = this.#scopes.get(frame.scope);
    switch (frame.kind) {
      case "channel_request": {
        if (entry === undefined) {
          return undefined;
        }
        const { scope, channel } = frame;
        // The scope's handler takes no more channel requests: no one
        // will answer this one, so it is finished at once.
        if (entry.requests.closed) {
          this.#post([{ kind: "channel_response_finish", scope, channel }]);
          return undefined;
        }
        const cancelled = recognize(entry.cancels, frame.payload);
        if (cancelled?.kind === "scope") {
          // Rule 2. Whichever of this and the handler's own finish ends
          // the scope's responses first sends the scope's finish.
          this.#scopes.delete(scope);
          const first = end(entry, "cancelled");
          drop(entry);
          this.#post(first ? [{ kind: "channel_response_finish", scope, channel }, { kind: "response_finish", scope }] : [{ kind: "channel_response_finish", scope, channel }]);
          return undefined;
        }
        if (cancelled?.kind === "channel") {
          // Rule 3, and rule 4 for a channel not open.
          const window = entry.answers.get(cancelled.channel);
          entry.answers.delete(cancelled.channel);
          this.#post(
            window !== undefined && window.end("cancelled")
              ? [{ kind: "channel_response_finish", scope, channel: cancelled.channel }, { kind: "channel_response_finish", scope, channel }]
              : [{ kind: "channel_response_finish", scope, channel }],
          );
          return undefined;
        }
        // Its window is made and handed to the handle before the
        // request is filed, so whoever answers finds it.
        const window = new Window();
        entry.answers.set(channel, window);
        entry.handed.set(channel, window);
        return file(entry.requests, bytes);
      }
      case "channel_response":
        return file(entry?.channels.get(frame.channel), bytes);
      case "channel_response_finish": {
        // Filed first, because the finish is what says the answer
        // ended rather than the connection.
        const filer = entry?.channels.get(frame.channel);
        const overrun = file(filer, bytes);
        if (entry !== undefined && filer !== undefined) {
          entry.channels.delete(frame.channel);
          filer.close();
          entry.minter.free(frame.channel);
        }
        return overrun;
      }
      case "credit": {
        // Room on a stream this end sends. An unknown stream or kind
        // is nothing.
        const kind = Kind.of(frame.credit);
        if (kind === undefined || entry === undefined) {
          return undefined;
        }
        if (kind === REQUESTS) {
          entry.asked.apply(kind);
        } else if (frame.channel === 0) {
          entry.responses.apply(kind);
        } else {
          entry.answers.get(frame.channel)?.apply(kind);
        }
        return undefined;
      }
    }
  }
}
