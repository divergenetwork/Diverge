// The servers' notifications, streamed.

import type { z } from "zod";
import type { Answered } from "../answered.js";
import type { ErrorData } from "../../../../../shared/mcp/error_data.js";
import type { Notification } from "../../../../../shared/mcp/notifications/response/notification.js";
import * as frame from "../../../../../shared/mcp/notifications/response/frame.js";

/** One notification per frame for as long as the channel lives; an MCP error is the last thing said. */
export const McpNotifications: Answered<z.infer<typeof Notification>, ErrorData> = (payload) => {
  const answer = frame.decode(payload);
  return "notification" in answer ? { item: answer.notification } : { refusal: answer.error };
};
