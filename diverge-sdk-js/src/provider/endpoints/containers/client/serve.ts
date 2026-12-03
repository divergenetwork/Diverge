// The loop that reads a run scope's server-opened channels and
// answers each. Not part of the package's surface.

import type { Handle } from "../../../../wire/client/handle.js";
import type { Receiver } from "../../../../wire/client/receiver.js";
import { decodeServerFrame } from "../../../../wire/frame/server.js";
import type { Answerers } from "../../../client/answerers.js";
import type { Image } from "../../../../shared/containers/request/image.js";
import { answer } from "./answer/index.js";
import type { Ask } from "./ask.js";
import type { Encoders } from "./encoders.js";
import type { Writes } from "./writes.js";

/**
 * Read every channel request the provider opens on `scope` and
 * answer it on its own, until the scope's request stream ends.
 *
 * `decode` is the family's: its `server.channel_request.Frame` read
 * into the one owned `Ask`, or `undefined` for one that will not
 * read. `image` is the run's own, which a manifest or a blob, asked
 * by digest alone, belongs to. A frame that is not a channel request
 * is dropped. An ask that will not decode is a channel this end cannot
 * serve, and is answered as such: the finish with nothing before it,
 * the wire's could-not-serve, so the provider is never left waiting.
 * Each answer runs on its own so several can be in flight at once:
 * answers may be given in any order.
 */
export async function serve(
  requests: Receiver<Uint8Array>,
  handle: Handle,
  scope: number,
  image: Image,
  writes: Writes,
  answerers: Answerers,
  decode: (payload: Uint8Array) => Ask | undefined,
  encoders: Encoders,
): Promise<void> {
  for (;;) {
    const bytes = await requests.next();
    if (bytes === undefined) {
      return;
    }
    let frame;
    try {
      frame = decodeServerFrame(bytes);
    } catch {
      continue;
    }
    if (frame.kind !== "channel_request") {
      continue;
    }
    const channel = frame.channel;
    let ask;
    try {
      ask = decode(frame.payload);
    } catch {
      ask = undefined;
    }
    if (ask === undefined) {
      void handle.sendChannelResponseFinish(scope, channel).catch(() => undefined);
      continue;
    }
    void answer(handle, scope, channel, ask, image, writes, answerers, encoders);
  }
}
