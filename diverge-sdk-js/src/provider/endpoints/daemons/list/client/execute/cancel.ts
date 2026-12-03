// A daemons list's cancel.

import type { Handle } from "../../../../../../wire/client/handle.js";
import * as base from "../../../../execute.js";
import * as channel_request from "../channel_request/index.js";

/** The listing's cancel: the one-byte `cancel` on its scope, after which the provider finishes it. */
export class Cancel extends base.Cancel {
  constructor(handle: Handle, scope: number) {
    super(handle, scope, channel_request.encode("cancel"));
  }
}
