// What a client's channel request frame carries for a tree.

import { any, type Cancels } from "../../../../../../../wire/cancel.js";

/**
 * Cancel the watch: the only thing the server asks of a running tree,
 * and the whole of what this channel carries. A payload is nothing at
 * all — which scope it arrived on says which tree.
 *
 * A tree has one and a read does not because a tree is a scope that
 * does not end by itself: without this the only way to be done with
 * one is to stop reading, which tells the proxy nothing, and leaves it
 * watching a tree nobody is listening about.
 *
 * Its answer is a bare finish. It is the scope's cancel, as
 * `wire/cancel.ts` states one: it needs no room, and is acted on where
 * it arrives. This channel is answered with a bare finish, and then
 * comes the end of the SCOPE, after which nothing bearing this scope
 * follows on any channel — so the server sees its tree end the way a
 * tree always ends: the stream stops, with a finish rather than a
 * silence. Closing the connection ends the container; this ends one
 * subscription and nothing else. And it touches nothing: looking away
 * leaves everything where it was.
 */
export type Frame = null;

/** What the request says of cancels: any channel request on its scope is the scope's cancel, and its payload is nothing. */
export const CANCELS: Cancels = any();

/** Nothing at all. */
export function encode(_frame: Frame): Uint8Array {
  return new Uint8Array(0);
}

/** Whatever bytes arrive are ignored: a peer that sent some knows something this version does not. */
export function decode(_bytes: Uint8Array): Frame {
  return null;
}
