// Opening the scope.

import type { Handle } from "../../../../../../wire/client/handle.js";
import { open } from "../../../../client/opening.js";
import * as request from "../request/frame.js";
import { ExecuteError } from "./error.js";
import { ExecuteHandle } from "./execute_handle.js";
import { ExecuteStream } from "./execute_stream.js";

/**
 * Run `command` in the container: its output as a stream, and the
 * handle that cancels it. Letting go of the stream before its finish
 * sends the cancel, which kills the command too.
 */
export async function execute(handle: Handle, command: request.Frame): Promise<[ExecuteStream, ExecuteHandle]> {
  const opened = await open(handle, () => request.encode(command));
  if ("failure" in opened) {
    throw new ExecuteError(opened.failure, opened.cause);
  }
  opened.scope.requestReceiver.letGo();
  return [new ExecuteStream(opened.scope.responseReceiver), new ExecuteHandle(handle, opened.scope.scope)];
}
