// What a client's request frame carries for an exec.

import { Request } from "../../../../../../shared/containers/exec/request/request.js";
import * as tagged_json from "../../../tagged_json.js";

/** Run one command: the tag, then the command as JSON — `shared.containers.exec`'s request. */
export const Frame = Request;
export type Frame = Request;

/** This frame's tag among the scope-opening requests: see the table in `outside.endpoints`. */
const TAG = 7;

/** The tag, then the command's JSON. */
export function encode(frame: Frame): Uint8Array {
  return tagged_json.encode(TAG, Frame, frame);
}

/** The frame out of its payload, its tag checked. */
export function decode(bytes: Uint8Array): Frame {
  return tagged_json.decode(TAG, Frame, bytes);
}
