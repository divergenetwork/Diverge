// The files and directories mounted live, from the caller's server.

import type { Handle } from "../../../../../wire/client/handle.js";
import type { FuseServer } from "../../../../client/fuse_server.js";
import * as ack_frame from "../../../../../shared/containers/fuse/ack/frame.js";
import type { Refused } from "../../../../../shared/containers/fuse/ack/refused.js";
import * as list_response from "../../../../../shared/containers/fuse/list/response/frame.js";
import * as read_response from "../../../../../shared/containers/fuse/read/response/frame.js";
import type { Attrs } from "../../../../../shared/containers/fuse/setattr/attrs.js";
import * as stat_response from "../../../../../shared/containers/fuse/stat/response/frame.js";
import { encoded } from "../encoders.js";
import { finish, respond } from "./send.js";

/** A thrown value's words: the text the wire's error carries. */
function message(error: unknown): string {
  return error instanceof Error ? error.message : String(error);
}

/** One frame — the piece, that there is no file, or the error — then the finish. */
export async function read(handle: Handle, scope: number, channel: number, id: string, path: string, offset: number, length: number, server: FuseServer): Promise<void> {
  let frame: read_response.Frame;
  try {
    const bytes = await server.read(id, path, offset, length);
    frame = bytes === undefined ? "missing" : { present: bytes };
  } catch (error) {
    frame = { error: message(error) };
  }
  await respond(handle, scope, channel, encoded(read_response.encode, frame));
  await finish(handle, scope, channel);
}

/** Ok, or why not, then the finish. */
export async function write(handle: Handle, scope: number, channel: number, id: string, path: string, offset: number, bytes: Uint8Array, server: FuseServer): Promise<void> {
  await ack(handle, scope, channel, () => server.write(id, path, offset, bytes));
}

/** Ok, or why not, then the finish. */
export async function truncate(handle: Handle, scope: number, channel: number, id: string, path: string, size: number, server: FuseServer): Promise<void> {
  await ack(handle, scope, channel, () => server.truncate(id, path, size));
}

/** Ok, or why not, then the finish. */
export async function setattr(handle: Handle, scope: number, channel: number, id: string, path: string, attrs: Attrs, server: FuseServer): Promise<void> {
  await ack(handle, scope, channel, () => server.setattr(id, path, attrs));
}

/** One frame — the entries, that there is no such directory, or the error — then the finish. */
export async function list(handle: Handle, scope: number, channel: number, id: string, path: string, server: FuseServer): Promise<void> {
  let frame: list_response.Frame;
  try {
    const listed = await server.list(id, path);
    frame = listed === undefined ? "missing" : { entries: listed.map((entry) => ({ name: entry.name, kind: entry.kind })) };
  } catch (error) {
    frame = { error: message(error) };
  }
  await respond(handle, scope, channel, encoded(list_response.encode, frame));
  await finish(handle, scope, channel);
}

/** Ok, or why not, then the finish. */
export async function remove(handle: Handle, scope: number, channel: number, id: string, path: string, server: FuseServer): Promise<void> {
  await ack(handle, scope, channel, () => server.remove(id, path));
}

/** Ok, or why not, then the finish. */
export async function rename(handle: Handle, scope: number, channel: number, id: string, from: string, to: string, server: FuseServer): Promise<void> {
  await ack(handle, scope, channel, () => server.rename(id, from, to));
}

/** Ok, or why not, then the finish. */
export async function mkdir(handle: Handle, scope: number, channel: number, id: string, path: string, server: FuseServer): Promise<void> {
  await ack(handle, scope, channel, () => server.mkdir(id, path));
}

/** One frame — the attributes, that there is nothing there, or the error — then the finish. */
export async function stat(handle: Handle, scope: number, channel: number, id: string, path: string, server: FuseServer): Promise<void> {
  let frame: stat_response.Frame;
  try {
    const found = await server.stat(id, path);
    frame = found === undefined ? "missing" : { present: found };
  } catch (error) {
    frame = { error: message(error) };
  }
  await respond(handle, scope, channel, encoded(stat_response.encode, frame));
  await finish(handle, scope, channel);
}

/** The one-frame answer every mutation shares: ok, read only, or the error. A server that throws refuses with the thrown error's words. */
async function ack(handle: Handle, scope: number, channel: number, change: () => Promise<Refused | undefined>): Promise<void> {
  let frame: ack_frame.Frame;
  try {
    const refused = await change();
    frame = refused === undefined ? "ok" : refused;
  } catch (error) {
    frame = { error: message(error) };
  }
  await respond(handle, scope, channel, encoded(ack_frame.encode, frame));
  await finish(handle, scope, channel);
}
