// What the civilization asks on a connect, and the answers to it.

import { decodeServerFrame } from "../../../../../../wire/frame/server.js";
import type { Handle } from "../../../../../../wire/client/handle.js";
import type { Receiver } from "../../../../../../wire/client/receiver.js";
import * as channel_request from "../../server/channel_request/index.js";
import * as channel_response from "../channel_response/index.js";

/**
 * One thing the civilization asked on a connect, with the number of the
 * channel it opened to ask it: what an answer quotes.
 */
export type Ask =
  /** The tool asks the agent the connect is held for something: the channel the answers go on, and what is asked. */
  | { readonly kind: "message"; readonly channel: number; readonly message: channel_request.Message }
  /** The tool wants no more of a message's watch: the channel, to be finished and nothing else, and which message. */
  | { readonly kind: "message_cancel"; readonly channel: number; readonly cancel: channel_request.MessageCancel };

/**
 * The channels the civilization opens on one connect, in the order it
 * opened them: what `executeAttended` hands back beside the tool. The
 * rules:
 *
 * 1. **One at a time.** The civilization may have one ask on its way and no
 *    more: it sends the next only once this end has taken the last.
 *    So an ask is taken as soon as it is there, and answered on a
 *    task of the taker's own; an ask held untaken holds back every
 *    ask behind it, a cancel among them.
 * 2. **An ask that does not read** is one this end cannot serve: its
 *    channel is finished with nothing before it, here, and it is not
 *    handed on.
 * 3. **Ended with the scope.** `next` is `undefined` once the connect
 *    is over, however it ended.
 */
export class Asks {
  readonly #requests: Receiver<Uint8Array>;
  readonly #answers: Answers;

  constructor(requests: Receiver<Uint8Array>, handle: Handle, scope: number) {
    this.#requests = requests;
    this.#answers = new Answers(handle, scope);
  }

  /** The next ask: rules 1 to 3. */
  async next(): Promise<Ask | undefined> {
    for (;;) {
      const bytes = await this.#requests.next();
      if (bytes === undefined) {
        return undefined;
      }
      let envelope;
      try {
        envelope = decodeServerFrame(bytes);
      } catch {
        continue;
      }
      if (envelope.kind !== "channel_request") {
        continue;
      }
      const channel = envelope.channel;
      let asked: channel_request.Frame;
      try {
        asked = channel_request.decode(envelope.payload);
      } catch {
        // Rule 2.
        await this.#answers.finish(channel);
        continue;
      }
      if ("message" in asked) {
        return { kind: "message", channel, message: asked.message };
      }
      return { kind: "message_cancel", channel, cancel: asked.message_cancel };
    }
  }

  /**
   * What answers the asks: the one every task that answers shares,
   * where the Rust hands each a clone.
   */
  answers(): Answers {
    return this.#answers;
  }
}

/**
 * The answering half of a connect's asks: every answer names the
 * channel its `Ask` came on.
 */
export class Answers {
  readonly #handle: Handle;
  readonly #scope: number;

  constructor(handle: Handle, scope: number) {
    this.#handle = handle;
    this.#scope = scope;
  }

  /**
   * One answer on a message's channel. An error — the `SendError` —
   * says no later answer will go out either: the connect is over. An
   * answer that will not be written is not sent, and is no error, as
   * in the Rust.
   */
  async send(channel: number, answer: channel_response.Frame): Promise<void> {
    let payload: Uint8Array;
    try {
      payload = channel_response.encode(answer);
    } catch {
      return;
    }
    await this.#handle.sendChannelResponse(this.#scope, channel, payload);
  }

  /**
   * The channel's finish: the answer is whole. Sent for every ask,
   * one answered with nothing among them. A finish the connection
   * would not take is nothing: the connect is over.
   */
  async finish(channel: number): Promise<void> {
    try {
      await this.#handle.sendChannelResponseFinish(this.#scope, channel);
    } catch {
      return;
    }
  }

  /**
   * Resolves once the answer on `channel` is over before its own
   * finish: the connect finished, or the connection ended. What an
   * answer that follows a source of its own — a watch — waits on
   * beside that source. A handle that cannot tell — one that is not a
   * socket's — never resolves it.
   */
  over(channel: number): Promise<void> {
    const handle = this.#handle as Handle & { answerOver?: (scope: number, channel: number) => Promise<void> };
    return handle.answerOver === undefined ? new Promise<void>(() => {}) : handle.answerOver(this.#scope, channel);
  }
}

/**
 * Answer every ask on a connect whose caller serves no message: a message
 * with `not_connected`, a cancel with nothing, each then finished.
 * What `execute` runs for a connect made by hand, so that the
 * civilization's asks are always taken and always answered. Each ask is
 * answered on its own, so the next is taken at once: rule 1 of
 * `Asks`. Not part of the package's surface.
 */
export async function refuse(asks: Asks): Promise<void> {
  const answers = asks.answers();
  for (;;) {
    const ask = await asks.next();
    if (ask === undefined) {
      return;
    }
    void refused(answers, ask);
  }
}

/** One ask refused, and then finished, whatever came of the refusal. */
async function refused(answers: Answers, ask: Ask): Promise<void> {
  if (ask.kind === "message") {
    try {
      await answers.send(ask.channel, "not_connected");
    } catch {
      // The connect is over: the finish below is nothing either.
    }
  }
  await answers.finish(ask.channel);
}
