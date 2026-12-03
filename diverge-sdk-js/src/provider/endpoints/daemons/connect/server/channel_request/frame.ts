// What a server's channel request frame carries on a connect scope.

import { z } from "zod";

/**
 * The frames channel: the one channel the provider opens on a connect
 * scope, on which the connector sends every client frame of the
 * relayed connection, one per channel response. It carries nothing:
 * there is one such channel, and nothing to say of it.
 */
export const Frame = z.object({});
export type Frame = z.infer<typeof Frame>;

/** Nothing. */
export function encode(_frame: Frame = {}): Uint8Array {
  return new Uint8Array(0);
}

/** Anything at all is the frame: there is nothing to read. */
export function decode(_bytes: Uint8Array): Frame {
  return {};
}
