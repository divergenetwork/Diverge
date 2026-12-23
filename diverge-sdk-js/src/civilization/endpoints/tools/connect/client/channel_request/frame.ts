// What a client asks on the channels it opens on a connect.

import { DecodeError, splitTag } from "../../../../../../wire/decode.js";
import { tagged } from "../../../../../../wire/encode.js";
import { channelCancel, channelOf, scope, withChannels, type Cancels } from "../../../../../../wire/cancel.js";
import * as call_tool from "../../../../../../shared/mcp/call_tool/request/request.js";
import * as list_resources from "../../../../../../shared/mcp/list_resources/request/request.js";
import * as list_tools from "../../../../../../shared/mcp/list_tools/request/request.js";
import * as notifications from "../../../../../../shared/mcp/notifications/request/request.js";
import * as read_resource from "../../../../../../shared/mcp/read_resource/request/request.js";

/**
 * What a client asks the civilization for while a connect is open, each on
 * a channel of its own.
 *
 * A payload leads with one byte saying which, and the rest is that
 * variant's own bytes: nothing for the disconnect and for a hold, the
 * exchange's request as JSON for the five MCP exchanges, the number
 * of the channel it stops for a cancel.
 *
 * | tag | asks for |
 * |-----|----------|
 * | `0` | `disconnect` |
 * | `1` | `mcp_list_tools` |
 * | `2` | `mcp_list_resources` |
 * | `3` | `mcp_call_tool` |
 * | `4` | `mcp_read_resource` |
 * | `5` | `mcp_notifications` |
 * | `6` | `mcp_notifications_cancel` |
 * | `7` | `hold` |
 * | `8` | `hold_cancel` |
 *
 * The five MCP exchanges reach INTO the tool's container, which is
 * the thing the client cannot reach: it runs on a provider of the
 * serving civilization's, and the serving civilization has its run. A hold is
 * what keeps that container up: the scope by itself does not.
 *
 * An exchange's request is carried as `shared.mcp` writes it: the
 * params as JSON and nothing in front, no JSON-RPC envelope, the tag
 * byte the whole of the distinction. The civilization answers each on its
 * channel with the exchange's frame.
 */
export type Frame =
  /**
   * Leave the tool. Tag `0`.
   *
   * Carries nothing — the variant is bare — and it is the scope's
   * cancel, as `wire/cancel.ts` states one: it needs no room, the
   * civilization acts on it where it arrives, and this channel is answered
   * with a bare finish. What follows is the scope's finish: every
   * hold open on the scope is over, the scope has the tool no more, a
   * tool held by nothing else stops when it is idle, and one that no
   * agent has is deleted. A disconnect of a scope that has finished
   * already, or is finishing, changes nothing; a second disconnect
   * changes nothing either.
   */
  | "disconnect"
  /**
   * What tools are there. Tag `1`.
   *
   * One of the five exchanges `shared.mcp` defines. See
   * `shared.mcp.list_tools` for what it asks and what answers it.
   */
  | { readonly mcp_list_tools: list_tools.Request }
  /**
   * What resources are there. Tag `2`.
   *
   * One of the five exchanges `shared.mcp` defines. See
   * `shared.mcp.list_resources` for what it asks and what answers it.
   */
  | { readonly mcp_list_resources: list_resources.Request }
  /**
   * Run one tool. Tag `3`.
   *
   * One of the five exchanges `shared.mcp` defines. See
   * `shared.mcp.call_tool` for what it asks and what answers it.
   */
  | { readonly mcp_call_tool: call_tool.Request }
  /**
   * Read one resource. Tag `4`.
   *
   * One of the five exchanges `shared.mcp` defines. See
   * `shared.mcp.read_resource` for what it asks and what answers it.
   */
  | { readonly mcp_read_resource: read_resource.Request }
  /**
   * Everything the server says on its own account. Tag `5`.
   *
   * One of the five exchanges `shared.mcp` defines. See
   * `shared.mcp.notifications` for what it asks and what answers it.
   */
  | "mcp_notifications"
  /**
   * Stop a stream of notifications. Tag `6`.
   *
   * Carries the number of the channel it stops, as this end chose it
   * when it opened that channel with `mcp_notifications`: a `u32`,
   * big-endian. It is that channel's cancel, as `wire/cancel.ts`
   * states one:
   *
   * 1. It needs no room, and never waits.
   * 2. The civilization acts on it where it arrives: it sends nothing more
   *    on the channel named but its finish, and answers this one with
   *    a bare finish.
   * 3. A cancel that names a channel already finished, or one never
   *    opened, is answered with its finish and changes nothing.
   * 4. A client that lets go of that channel's answer before its
   *    finish sends it by itself.
   */
  | { readonly mcp_notifications_cancel: number }
  /**
   * Hold the tool up. Tag `7`.
   *
   * Carries nothing — the variant is bare. The channel it opens is
   * the hold: the tool is held for as long as the channel is open, as
   * a tool is held by an agent of its own civilization's that holds its
   * tools. The rules:
   *
   * 1. **Answered once the tool runs.** The civilization starts the tool if
   *    it is down and answers exactly one `held` — see
   *    `server.channel_response.hold.Frame` — or exactly one `error`,
   *    then the finish: the tool could not be started, and nothing is
   *    held.
   * 2. **Held while the channel is open.** From its `held` to its
   *    finish the tool is not stopped for want of use. Nothing more
   *    is sent on the channel until the finish.
   * 3. **Let go by its cancel** — `hold_cancel` — or with the scope.
   *    The tool's idle time counts from there.
   * 4. **The civilization may end it.** A finish that no cancel asked for is
   *    the hold over by the civilization's word: the tool's run ended under
   *    it. Whoever still wants the tool held asks again.
   * 5. **Each is its own.** Two holds open on one scope are two
   *    holds, and the tool is held until both are over.
   * 6. **A tool that is always up is held all the same.** A hold on a
   *    tool whose image's mode is `eager` is answered and kept as any
   *    is, and changes nothing: the scope itself holds such a tool. A
   *    client does not need to know which it holds.
   */
  | "hold"
  /**
   * Let a hold go. Tag `8`.
   *
   * Carries the number of the channel it stops, as this end chose it
   * when it opened that channel with `hold`: a `u32`, big-endian. It
   * is that channel's cancel, as `wire/cancel.ts` states one, by the
   * four rules of `mcp_notifications_cancel`: it needs no room, the
   * civilization acts on it where it arrives, one that names no hold still
   * open changes nothing, and a client that lets go of a hold's
   * answer before its finish sends it by itself.
   */
  | { readonly hold_cancel: number };

/** Tag for `disconnect`. */
const DISCONNECT = 0;

/** Tag for `mcp_list_tools`. */
const MCP_LIST_TOOLS = 1;

/** Tag for `mcp_list_resources`. */
const MCP_LIST_RESOURCES = 2;

/** Tag for `mcp_call_tool`. */
const MCP_CALL_TOOL = 3;

/** Tag for `mcp_read_resource`. */
const MCP_READ_RESOURCE = 4;

/** Tag for `mcp_notifications`. */
const MCP_NOTIFICATIONS = 5;

/** Tag for `mcp_notifications_cancel`. */
const MCP_NOTIFICATIONS_CANCEL = 6;

/** Tag for `hold`. */
const HOLD = 7;

/** Tag for `hold_cancel`. */
const HOLD_CANCEL = 8;

/**
 * What the request says of cancels (see `wire/cancel.ts`): the
 * disconnect ends its scope, and each of these channels is stopped by
 * a cancel of its own — a stream of notifications, and a hold.
 */
export const CANCELS: Cancels = withChannels(scope(DISCONNECT), [
  [MCP_NOTIFICATIONS, MCP_NOTIFICATIONS_CANCEL],
  [HOLD, HOLD_CANCEL],
]);

/**
 * A tag, then the exchange's request as it writes itself, if it has
 * one: the tag alone for the disconnect, the notifications and a
 * hold, and the tag and the channel's number for a cancel.
 */
export function encode(frame: Frame): Uint8Array {
  if (frame === "disconnect") {
    return tagged(DISCONNECT);
  }
  if (frame === "mcp_notifications") {
    return tagged(MCP_NOTIFICATIONS, notifications.encode(null));
  }
  if (frame === "hold") {
    return tagged(HOLD);
  }
  if ("mcp_notifications_cancel" in frame) {
    return channelCancel(MCP_NOTIFICATIONS_CANCEL, frame.mcp_notifications_cancel);
  }
  if ("hold_cancel" in frame) {
    return channelCancel(HOLD_CANCEL, frame.hold_cancel);
  }
  if ("mcp_list_tools" in frame) {
    return tagged(MCP_LIST_TOOLS, list_tools.encode(frame.mcp_list_tools));
  }
  if ("mcp_list_resources" in frame) {
    return tagged(MCP_LIST_RESOURCES, list_resources.encode(frame.mcp_list_resources));
  }
  if ("mcp_call_tool" in frame) {
    return tagged(MCP_CALL_TOOL, call_tool.encode(frame.mcp_call_tool));
  }
  return tagged(MCP_READ_RESOURCE, read_resource.encode(frame.mcp_read_resource));
}

/**
 * An ask out of its payload: the tag byte, then the variant's own
 * bytes, read as what the tag promised — nothing for the disconnect
 * and for a hold, the exchange's request for the five MCP exchanges,
 * the channel's number for a cancel. A tag that is none of this
 * frame's nine is the `unexpected_tag` error, and a cancel that holds
 * no channel number `body`.
 */
export function decode(bytes: Uint8Array): Frame {
  const [tag, rest] = splitTag(bytes);
  switch (tag) {
    case DISCONNECT:
      return "disconnect";
    case MCP_LIST_TOOLS:
      return { mcp_list_tools: list_tools.decode(rest) };
    case MCP_LIST_RESOURCES:
      return { mcp_list_resources: list_resources.decode(rest) };
    case MCP_CALL_TOOL:
      return { mcp_call_tool: call_tool.decode(rest) };
    case MCP_READ_RESOURCE:
      return { mcp_read_resource: read_resource.decode(rest) };
    case MCP_NOTIFICATIONS:
      notifications.decode(rest);
      return "mcp_notifications";
    case MCP_NOTIFICATIONS_CANCEL:
      return { mcp_notifications_cancel: cancelled(bytes) };
    case HOLD:
      return "hold";
    case HOLD_CANCEL:
      return { hold_cancel: cancelled(bytes) };
    default:
      throw new DecodeError("unexpected_tag", tag);
  }
}

/** The number of the channel a cancel stops; one that holds none is the `body` error. */
function cancelled(bytes: Uint8Array): number {
  const channel = channelOf(bytes);
  if (channel === undefined) {
    throw new DecodeError("body");
  }
  return channel;
}
