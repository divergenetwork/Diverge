// What can go wrong between a program and the proxy.

/** Which link failed. */
export type ErrorKind = "mcp_connect" | "mcp_service" | "daemon_dial";

/**
 * A failure of the client's own link to the proxy. What a tool SAID is
 * never here: the proxy turns a tool's refusal into a result the
 * program reads. Kinds are named for the feature they belong to, so a
 * program handling one knows which connection it was:
 *
 * - `mcp_connect`: dialing or initializing the MCP session failed.
 * - `mcp_service`: an MCP exchange could not be carried — the session
 *   is gone, the proxy answered something this end could not read, or
 *   it answered with a JSON-RPC error, which is the `cause`.
 * - `daemon_dial`: dialing the proxy's `/daemon` failed: the socket,
 *   or the upgrade.
 */
export class Error extends globalThis.Error {
  /** Which. */
  readonly kind: ErrorKind;

  constructor(kind: ErrorKind, cause?: unknown) {
    super(
      kind === "mcp_connect"
        ? "connecting to the proxy's MCP server failed"
        : kind === "mcp_service"
          ? "an MCP exchange with the proxy failed"
          : "dialing the proxy's daemon failed",
      cause === undefined ? undefined : { cause },
    );
    this.name = "Error";
    this.kind = kind;
  }
}
