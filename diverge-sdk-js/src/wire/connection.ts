// One connection, incoming or outgoing.
//
// What goes out is binary, always, and what comes in is read as whole
// messages. Pings and pongs are the platform's business, and a text
// message, which this protocol has none of, is skipped rather than
// reported. A close and the end of the stream are the same thing: the
// connection is over, so every scope on it is over.
//
// Which end dialled is a fact about the transport and not about the
// protocol: a client may be dialled into and a server may dial, and
// the frames are the same frames whichever way round it went. The one
// place it shows is the handshake, where the end that dialled is the
// connector. So one type carries any transport, under either half —
// a WebSocket this end dialled (`open`), one a listener accepted
// (`carried`, from the adapter that listens), or a connection carried
// inside this program with no transport at all (`local`).

import { Receiver } from "./client/receiver.js";
import { ConnectionError } from "./connection_error.js";
import type { Seal } from "./seal.js";

export { ConnectionError, ConnectionError as Error } from "./connection_error.js";
export type { ConnectionErrorKind } from "./connection_error.js";

/** The `readyState` of an open WebSocket, the same in every platform's. */
const OPEN = 1;

/**
 * What carries a connection's messages out: whatever transport is
 * under it. `send` writes one whole binary message, and throws when
 * the transport refuses it; `close` ends the transport.
 */
export interface Carrier {
  /** Whether a message can still be written. */
  readonly open: boolean;
  /** One whole binary message out. */
  send(bytes: Uint8Array): void;
  /** End the transport. */
  close(): void;
}

/**
 * A connection over a carrier, and the two things the transport's
 * adapter tells it: each whole binary message that arrives, and the
 * transport's end, however it ended.
 */
export interface Carried {
  /** The connection. */
  readonly connection: Connection;
  /** One whole binary message arrived. */
  arrive(message: Uint8Array): void;
  /** The transport ended: closed, errored, or gone. */
  end(): void;
}

/**
 * A connection, however it was made: binary frames out through
 * `send`, binary frames in through `frames`, which ends when the
 * connection does.
 *
 * Once `seal` is called — the handshake's last act — every frame
 * crosses the transport encrypted:
 *
 * 1. A frame sent is sealed under this end's direction, and a message
 *    received is opened under the other end's, each under the count
 *    of the messages its direction carried before it.
 * 2. The count is taken as `send` is called and as a message arrives,
 *    and the sealing and the opening, which are asynchronous, run one
 *    after another in that order: frames leave and reach `frames` in
 *    the order they were sent.
 * 3. A message that does not open closes the connection, and `frames`
 *    ends.
 * 4. `frames` ends only after every message that arrived before the
 *    transport's end has been opened.
 */
export class Connection {
  readonly #carrier: Carrier;
  readonly #frames = new Receiver<Uint8Array>();
  /** The two directions, once sealed: this end's, and the other end's. */
  #sealed: { readonly send: Seal; readonly receive: Seal } | undefined;
  /** The two directions, to seal with once one more message has arrived in the clear. */
  #sealing: { readonly send: Seal; readonly receive: Seal } | undefined;
  /** How many messages each direction has carried since the sealing. */
  #sent = 0;
  #received = 0;
  /** The sealing and the opening still to run, each chain in its order. */
  #outgoing: Promise<void> = Promise.resolve();
  #incoming: Promise<void> = Promise.resolve();
  #ended = false;

  private constructor(carrier: Carrier) {
    this.#carrier = carrier;
  }

  /**
   * A connection over `carrier`, for the adapter of a transport this
   * package does not name — a listener's accepted socket — to feed:
   * `arrive` each whole binary message, `end` once the transport is
   * over.
   */
  static carried(carrier: Carrier): Carried {
    const connection = new Connection(carrier);
    return { connection, arrive: (message) => connection.#arrive(message), end: () => connection.#end() };
  }

  /**
   * A connection carried inside this program: every message the peer
   * sends arrives on `incoming`, whole, and every message sent goes to
   * `outgoing`, whole. It ends as a socket ends: `incoming` ending is
   * the peer gone, and `outgoing.send` throwing is a write that failed.
   */
  static local(incoming: AsyncIterable<Uint8Array>, outgoing: { send(bytes: Uint8Array): void; close(): void }): Connection {
    let open = true;
    const carried = Connection.carried({
      get open() {
        return open;
      },
      send: (bytes) => outgoing.send(bytes),
      close: () => {
        if (open) {
          open = false;
          outgoing.close();
        }
      },
    });
    void (async () => {
      try {
        for await (const message of incoming) {
          carried.arrive(message);
        }
      } finally {
        open = false;
        carried.end();
      }
    })();
    return carried.connection;
  }

  /**
   * Dial `url` and wait until the socket is open, over the platform's
   * global `WebSocket` — every browser, webview, Node 22, Deno and Bun
   * have one — with its binary type set to `arraybuffer` so a message
   * arrives as bytes and never as a Blob. A socket that errors or
   * closes before it opens is the `open` error, with what the platform
   * said as its cause where it said anything.
   */
  static open(url: string): Promise<Connection> {
    return new Promise((resolve, reject) => {
      let socket: WebSocket;
      try {
        socket = new WebSocket(url);
      } catch (cause) {
        reject(new ConnectionError("open", cause));
        return;
      }
      socket.binaryType = "arraybuffer";
      const opened = () => {
        socket.removeEventListener("error", failed);
        socket.removeEventListener("close", failed);
        const carried = Connection.carried({
          get open() {
            return socket.readyState === OPEN;
          },
          // Every array this package makes is over an ArrayBuffer,
          // never a shared one, which is what the socket's type asks.
          send: (bytes) => socket.send(bytes as Uint8Array<ArrayBuffer>),
          close: () => socket.close(),
        });
        socket.addEventListener("message", (event) => {
          const data: unknown = event.data;
          if (data instanceof ArrayBuffer) {
            carried.arrive(new Uint8Array(data));
          }
        });
        socket.addEventListener("close", () => carried.end());
        socket.addEventListener("error", () => carried.end());
        resolve(carried.connection);
      };
      const failed = (event: Event) => {
        socket.removeEventListener("open", opened);
        reject(new ConnectionError("open", event));
      };
      socket.addEventListener("open", opened, { once: true });
      socket.addEventListener("error", failed, { once: true });
      socket.addEventListener("close", failed, { once: true });
    });
  }

  /** One whole message from the transport: rules 1 to 3. */
  #arrive(message: Uint8Array): void {
    if (this.#ended) {
      return;
    }
    const sealed = this.#sealed;
    if (sealed === undefined) {
      this.#frames.push(message);
      // The last message in the clear: everything after it is sealed.
      if (this.#sealing !== undefined) {
        this.#sealed = this.#sealing;
        this.#sealing = undefined;
      }
      return;
    }
    const count = this.#received++;
    this.#incoming = this.#incoming.then(async () => {
      try {
        this.#frames.push(await sealed.receive.open(count, message));
      } catch {
        this.#frames.close();
        this.#carrier.close();
      }
    });
  }

  /** The transport's end: rule 4. */
  #end(): void {
    if (this.#ended) {
      return;
    }
    this.#ended = true;
    this.#incoming = this.#incoming.then(() => this.#frames.close());
  }

  /** Seal the connection from here on: `send` this end's direction, `receive` the other end's. The handshake's last act, made in the same turn as its last frame is sent. */
  seal(send: Seal, receive: Seal): void {
    this.#sealed = { send, receive };
  }

  /**
   * Seal the connection once ONE more message has arrived in the
   * clear: that message is read as it is, and every message after it,
   * in either direction, is sealed. What the connectee of a handshake
   * does before it reads the connector's proof, the last frame in the
   * clear: a transport may deliver the proof and the sealed frames
   * behind it in one turn, before any reader of the proof could seal.
   */
  sealAfterNext(send: Seal, receive: Seal): void {
    this.#sealing = { send, receive };
  }

  /** This connection, sealed from here on, as the Rust's `sealed` hands it back: the same object. */
  sealed(send: Seal, receive: Seal): Connection {
    this.seal(send, receive);
    return this;
  }

  /** Every binary message, in order, until the connection ends. */
  get frames(): Receiver<Uint8Array> {
    return this.#frames;
  }

  /**
   * One frame out. A transport not open is the `closed` error. On a
   * sealed connection the frame is sealed first, and leaves after
   * every frame sent before it; a frame that then cannot be sealed or
   * written closes the connection, since the count it took is spent.
   */
  send(bytes: Uint8Array): void {
    if (this.#ended || !this.#carrier.open) {
      throw new ConnectionError("closed");
    }
    const sealed = this.#sealed;
    if (sealed === undefined) {
      this.#write(bytes);
      return;
    }
    const count = this.#sent++;
    this.#outgoing = this.#outgoing.then(async () => {
      try {
        this.#write(await sealed.send.seal(count, bytes));
      } catch {
        this.#carrier.close();
      }
    });
  }

  /** One binary message onto the transport, as it is. */
  #write(bytes: Uint8Array): void {
    if (!this.#carrier.open) {
      throw new ConnectionError("closed");
    }
    try {
      this.#carrier.send(bytes);
    } catch (cause) {
      throw new ConnectionError("send", cause);
    }
  }

  /**
   * Close the connection; every scope on it is over. What was sent
   * before the close leaves first: the transport closes behind the
   * frames still being sealed, as a socket's close frame follows the
   * messages written before it.
   */
  close(): void {
    this.#outgoing = this.#outgoing.then(() => this.#carrier.close());
    this.#end();
  }
}
