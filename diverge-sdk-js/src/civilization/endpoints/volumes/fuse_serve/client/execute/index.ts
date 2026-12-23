// Performing the civilization's FUSE serve: opening it, and — where the
// volume is served — the provider scope's own handle, since the
// channels are the same. Its own files are flattened into it.

export * from "./execute.js";
import type * as source from "../../../../../../provider/endpoints/volumes/fuse_serve/client/execute/execute_handle.js";
export type End = source.End;
export type FiletreeStream = source.FiletreeStream;
export { ExecuteHandle } from "../../../../../../provider/endpoints/volumes/fuse_serve/client/execute/execute_handle.js";
/** What an ask of the served volume could not do: the provider scope's own. */
export { AskError } from "../../../../../../provider/endpoints/volumes/fuse_serve/client/execute/error.js";
