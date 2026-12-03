// Opening the scope.

import type { Handle } from "../../../../../../../wire/client/handle.js";
import { open } from "../../../../../client/opening.js";
import * as request from "../request/frame.js";
import { ExecuteError } from "./error.js";
import { ExecuteStream } from "./execute_stream.js";

/**
 * Read the file at the frame's `path`, as components from the
 * container's root.
 *
 * Reads nothing before returning: the proxy's first frame is the first
 * piece, or the error, and both are the stream's. A zero-byte file is
 * one empty piece; a finish with nothing before it is the proxy that
 * could not serve the read, and the stream simply ends. The scope's
 * inbox is let go of, because the proxy opens no channel on a read. A
 * read ends by itself, so there is no handle: letting go of the stream
 * is its cancel.
 */
export async function execute(handle: Handle, frame: request.Frame): Promise<ExecuteStream> {
  const opened = await open(handle, () => request.encode(frame));
  if ("failure" in opened) {
    throw new ExecuteError(opened.failure, opened.cause);
  }
  opened.scope.requestReceiver.letGo();
  return new ExecuteStream(opened.scope.responseReceiver);
}
