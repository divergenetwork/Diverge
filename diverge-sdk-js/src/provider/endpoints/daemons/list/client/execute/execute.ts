// Performing a daemons list.

import type { Handle } from "../../../../../../wire/client/handle.js";
import * as base from "../../../../execute.js";
import * as request from "../request/index.js";
import * as response from "../../server/response/index.js";
import { Cancel } from "./cancel.js";
import { terminal, type ExecuteStream } from "./execute_stream.js";

/**
 * Open the listing and hand back its stream — each identity added,
 * then `listed`, then every change — and the cancel that ends it.
 * A request that never went out is the `send` `OpenError`.
 */
export async function execute(handle: Handle, frame: request.Frame = {}): Promise<[ExecuteStream, Cancel]> {
  const scope = await base.open(handle, request.encode(frame));
  return [new base.ExecuteStream(scope, response.decode, terminal), new Cancel(handle, scope.scope)];
}
