// Opening the scope.

import type { Handle } from "../../../../../../wire/client/handle.js";
import { open } from "../../../../client/opening.js";
import * as request from "../request/frame.js";
import { ExecuteError } from "./error.js";
import { ExecuteHandle } from "./execute_handle.js";
import { ExecuteStream } from "./execute_stream.js";

/**
 * Open a terminal at `size`: its output as a stream, and the handle
 * that writes its stdin, resizes it and cancels it. Letting go of the
 * stream before its finish sends the cancel, which kills the shell
 * too.
 */
export async function execute(handle: Handle, size: request.Frame): Promise<[ExecuteStream, ExecuteHandle]> {
  const opened = await open(handle, () => request.encode(size));
  if ("failure" in opened) {
    throw new ExecuteError(opened.failure, opened.cause);
  }
  opened.scope.requestReceiver.letGo();
  return [new ExecuteStream(opened.scope.responseReceiver), new ExecuteHandle(handle, opened.scope.scope)];
}
