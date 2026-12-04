// What a client's request frame carries for a read.

import { Request } from "../../../../../../../shared/containers/read/request/request.js";
import * as tagged_json from "../../../../tagged_json.js";

/**
 * One file, read out of the container: the `read.request.Request` the
 * caller sent the provider, carried the last hop — the path, as
 * components from the container's root. See `shared.containers.read`
 * for why this is one file and never a directory.
 */
export const Frame = Request;
export type Frame = Request;

/** This frame's tag among the scope-opening requests: see the table in `outside.endpoints`. */
const TAG = 4;

/** The tag, then the request's own JSON. */
export function encode(frame: Frame): Uint8Array {
  return tagged_json.encode(TAG, Frame, frame);
}

/** The frame out of its payload, its tag checked. */
export function decode(bytes: Uint8Array): Frame {
  return tagged_json.decode(TAG, Frame, bytes);
}
