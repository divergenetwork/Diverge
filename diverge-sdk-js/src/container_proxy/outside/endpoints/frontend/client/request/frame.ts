// What a client's request frame carries for a frontend request.

import { Head } from "../../../../../../shared/containers/frontend/request/head.js";
import * as tagged_json from "../../../tagged_json.js";

/** Open a frontend request: the tag, then its head as JSON — `shared.containers.frontend`'s `Head`. */
export const Frame = Head;
export type Frame = Head;

/** This frame's tag among the scope-opening requests: see the table in `outside.endpoints`. */
const TAG = 9;

/** The tag, then the head's JSON. */
export function encode(frame: Frame): Uint8Array {
  // `headers` always written, `[]` where there are none, as the Rust's
  // `#[serde(default)]` without a skip writes it.
  return tagged_json.encode(TAG, { method: frame.method, path: frame.path, headers: frame.headers ?? [] });
}

/** The frame out of its payload, its tag checked. */
export function decode(bytes: Uint8Array): Frame {
  return tagged_json.decode(TAG, Frame, bytes);
}
