// Performing a listen.

import type { Handle } from "../../../../../../wire/client/handle.js";
import * as base from "../../../../execute.js";
import * as request from "../request/index.js";
import { Cancel } from "./cancel.js";
import { stream, type ExecuteStream } from "./execute_stream.js";

/**
 * Open the listen and hand back its stream of messages and the
 * cancel that ends it. A request that never went out is the `send`
 * `OpenError`.
 */
export async function execute(handle: Handle, frame: request.Frame = {}): Promise<[ExecuteStream, Cancel]> {
  const scope = await base.open(handle, request.encode(frame));
  return [stream(scope), new Cancel(handle, scope.scope)];
}
