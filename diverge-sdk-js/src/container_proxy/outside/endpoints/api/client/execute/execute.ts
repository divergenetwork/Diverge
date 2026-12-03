// Opening the scope.

import type { Handle } from "../../../../../../wire/client/handle.js";
import { open } from "../../../frontend/client/execute/open.js";
import type { ExecuteHandle } from "../../../frontend/client/execute/execute_handle.js";
import type { ExecuteStream } from "../../../frontend/client/execute/execute_stream.js";
import * as request from "../request/frame.js";

/**
 * Open an API request with `head`: the answer as a stream, and the
 * handle that writes its body and cancels it. Letting go of the stream
 * before its finish sends the cancel, which drops the request too.
 */
export function execute(handle: Handle, head: request.Frame): Promise<[ExecuteStream, ExecuteHandle]> {
  return open(handle, () => request.encode(head));
}
