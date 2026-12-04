// What a client's request frame carries for a terminal.

import { Open } from "../../../../../../shared/containers/terminal/open/open.js";
import * as tagged_json from "../../../tagged_json.js";

/** Open a terminal: the tag, then its size as JSON — `shared.containers.terminal`'s `Open`. */
export const Frame = Open;
export type Frame = Open;

/** This frame's tag among the scope-opening requests: see the table in `outside.endpoints`. */
const TAG = 8;

/** The tag, then the size's JSON. */
export function encode(frame: Frame): Uint8Array {
  return tagged_json.encode(TAG, { cols: frame.cols, rows: frame.rows });
}

/** The frame out of its payload, its tag checked. */
export function decode(bytes: Uint8Array): Frame {
  return tagged_json.decode(TAG, Frame, bytes);
}
