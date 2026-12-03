// What a server's channel response frame carries on the connector's
// half of a request.

import { Input } from "../../../../../../shared/containers/frontend/input.js";

/**
 * One frame of the body of a forwarded request: zero or more `body`,
 * then one `end`. The form is the frontend's own `input`, unchanged,
 * and the provider never sends its `cancel`: a finish of the channel
 * that no `end` precedes is the caller gone.
 */
export const Frame = Input;
export type Frame = Input;

export { encode, decode } from "../../../../../../shared/containers/frontend/input.js";
