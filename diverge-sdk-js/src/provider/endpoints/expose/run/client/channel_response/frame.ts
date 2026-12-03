// What a client's channel response frame carries on the provider's
// half of a request.

/**
 * One frame of the response the connector gives a forwarded request:
 * exactly one `head`, then zero or more `body`; or one `error` alone.
 * The form is the frontend's own `output`, unchanged.
 */
export { Frame, encode, decode } from "../../../../../../shared/containers/frontend/output/frame.js";
