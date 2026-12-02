// Which entity on a board a link names.

import type { Link } from "../lib/links";
import type { Subject } from "./model";

/**
 * Whether the thing a link names is the one whose log `subject` is.
 *
 * The rules:
 *
 * 1. A link names a thing once and for all, and a board's entities
 *    carry their subjects that way, so the two are compared member
 *    by member; a subject held by name is never the one.
 * 2. An account is the one of its identity, an administrator's among
 *    them: the link has one form for both.
 * 3. A connected tool is the one of its daemon, the tool there by its
 *    template and index, and its own index.
 * 4. A dependency tool is the one of its template and its owner: the
 *    agent the link names, or nobody where it names none.
 */
export function names(target: Link["target"], subject: Subject): boolean {
  switch (target.type) {
    // Rule 2.
    case "account":
      return (subject.type === "account" || subject.type === "admin") && subject.issuer === target.issuer && subject.subject === target.subject;
    case "agent":
      return subject.type === "agent" && "template" in subject && subject.template === target.template && subject.index === target.index;
    case "standalone_tool":
      return subject.type === "standalone_tool" && "template" in subject && subject.template === target.template && subject.index === target.index;
    // Rule 3.
    case "connected_standalone_tool":
      return (
        subject.type === "connected_standalone_tool" &&
        "daemon" in subject &&
        subject.daemon === target.daemon &&
        subject.index === target.index &&
        "template" in subject.tool &&
        subject.tool.template === target.template &&
        subject.tool.index === target.tool_index
      );
    // Rule 4.
    case "dependency_tool": {
      if (subject.type !== "dependency_tool" || subject.template !== target.template) return false;
      const owner = subject.owner;
      if (owner === "template") return target.agent === undefined;
      const agent = owner.agent;
      return target.agent !== undefined && "template" in agent && agent.template === target.agent.template && agent.index === target.agent.index;
    }
  }
}
