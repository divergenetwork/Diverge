// Sending one message.

import type { Handle } from "../../../../../../wire/client/handle.js";
import * as base from "../../../../execute.js";
import * as request from "../request/index.js";
import { Cancel } from "./cancel.js";
import { Sending } from "./sending.js";

/**
 * Send the message and hand back its `Sending`: the answer to wait
 * for, and the cancel. A request that never went out is the `send`
 * `OpenError`.
 */
export async function execute(handle: Handle, frame: request.Frame): Promise<Sending> {
  const scope = await base.open(handle, request.encode(frame));
  // The provider opens no channel on a message scope.
  scope.requestReceiver.letGo();
  return new Sending(new Cancel(handle, scope.scope), scope.responseReceiver);
}
