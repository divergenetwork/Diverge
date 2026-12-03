// What a client's channel request frame carries for an exec: the
// cancel.

import { any, type Cancels } from "../../../../../../wire/cancel.js";

/**
 * Cancel the command, killing its process group. Nothing in it: any
 * channel request on an exec scope is the cancel, and the scope's
 * finish answers it.
 */
export type Frame = null;

/** What the request says of cancels: any channel request on its scope is the scope's cancel, and its payload is nothing. */
export const CANCELS: Cancels = any();

/** Nothing to write. */
export function encode(_frame: Frame): Uint8Array {
  return new Uint8Array(0);
}

/** Nothing to read. */
export function decode(_bytes: Uint8Array): Frame {
  return null;
}
