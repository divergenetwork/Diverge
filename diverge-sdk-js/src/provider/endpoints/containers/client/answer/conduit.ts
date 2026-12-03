// A pair of channels carried between the provider and an answerer:
// the provider's half, answered with what the answerer says, and this
// end's own half, read into what the answerer hears.

import type { Handle } from "../../../../../wire/client/handle.js";
import type { Channel } from "../../../../../wire/client/channel.js";
import { decodeServerFrame } from "../../../../../wire/frame/server.js";
import { finish } from "./send.js";

/**
 * This end's half, read lazily: each channel response's payload,
 * decoded by `decode`, as the answerer takes it — so the container
 * is given room for its next piece only once the answerer has taken
 * this one — until the half's finish, which ends it. A payload that
 * will not decode ends it too. `over` is called once when it ends,
 * however it ends.
 */
async function* hear<T>(opened: Promise<Channel | undefined>, decode: (payload: Uint8Array) => T, over: () => void): AsyncGenerator<T> {
  const own = await opened;
  if (own === undefined) {
    over();
    return;
  }
  try {
    for (;;) {
      const bytes = await own.responseReceiver.next();
      if (bytes === undefined) {
        return;
      }
      let frame;
      try {
        frame = decodeServerFrame(bytes);
      } catch {
        return;
      }
      if (frame.kind !== "channel_response") {
        // The finish: the container's end of it ended.
        return;
      }
      let item;
      try {
        item = decode(frame.payload);
      } catch {
        return;
      }
      yield item;
    }
  } finally {
    own.responseReceiver.letGo();
    over();
  }
}

/**
 * The pair, the rules:
 *
 * 1. `half` is this end's channel request for the connection; one
 *    that would not encode is a connection declined: the provider's
 *    channel is finished with nothing.
 * 2. `take` is offered what the container sends, lazily, before this
 *    end's half is opened; `undefined` back declines, and the
 *    provider's channel is finished with nothing.
 * 3. Taken, this end opens its half — a half that cannot open is a
 *    connection declined — and everything the answerer says goes out
 *    on the provider's channel, each item encoded by `say`, until
 *    the answerer's stream ends or this end's half does (its finish,
 *    or the scope with it: a provider sends no cancel, and this is
 *    what stops this half); then the finish.
 */
export async function conduit<In, Out>(
  handle: Handle,
  scope: number,
  channel: number,
  half: Uint8Array | undefined,
  decode: (payload: Uint8Array) => In,
  take: (heard: AsyncIterable<In>) => Promise<AsyncIterable<Out> | undefined>,
  say: (item: Out) => Promise<void>,
): Promise<void> {
  if (half === undefined) {
    return await finish(handle, scope, channel);
  }
  let open: (channel: Channel | undefined) => void = () => undefined;
  const opened = new Promise<Channel | undefined>((resolve) => (open = resolve));
  let over: () => void = () => undefined;
  const ended = new Promise<"ended">((resolve) => (over = () => resolve("ended")));
  const from = await take(hear(opened, decode, over));
  if (from === undefined) {
    open(undefined);
    return await finish(handle, scope, channel);
  }
  try {
    open(await handle.sendChannelRequest(scope, half));
  } catch {
    open(undefined);
    return await finish(handle, scope, channel);
  }
  const iterator = from[Symbol.asyncIterator]();
  try {
    for (;;) {
      const next = await Promise.race([iterator.next(), ended]);
      if (next === "ended" || next.done === true) {
        break;
      }
      await say(next.value);
    }
  } finally {
    await iterator.return?.();
  }
  await finish(handle, scope, channel);
}
