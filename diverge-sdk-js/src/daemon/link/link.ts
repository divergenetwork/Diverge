// A link, written and read.

import { z } from "zod";
import { DaemonId } from "../endpoints/daemons/id.js";
import { Tab } from "./tab.js";
import { FAMILY, has, Target } from "./target.js";
import { LinkError } from "./error.js";

/** The scheme and what follows it: what every link begins with. */
export const PREFIX = "diverge://";

/** One tab of one thing: see the rules at the head of this folder. */
export const Link = z.strictObject({ target: Target, tab: Tab });
export type Link = z.infer<typeof Link>;

/** A link read, or why the string is none: the `LinkError`, and its message as `why`. */
export type Parsed = { ok: true; link: Link } | { ok: false; why: string; error: LinkError };

const encoder = new TextEncoder();
const decoder = new TextDecoder("utf-8", { fatal: true });

/** Whether the byte is written as itself: a letter, a digit, `-`, `.`, `_` or `~`. */
const unreserved = (byte: number) =>
  (byte >= 0x30 && byte <= 0x39) || (byte >= 0x41 && byte <= 0x5a) || (byte >= 0x61 && byte <= 0x7a) || byte === 0x2d || byte === 0x2e || byte === 0x5f || byte === 0x7e;

/** Rule 5: the part, percent-encoded. */
function write(part: string): string {
  let written = "";
  for (const byte of encoder.encode(part)) {
    written += unreserved(byte) ? String.fromCharCode(byte) : `%${byte.toString(16).toUpperCase().padStart(2, "0")}`;
  }
  return written;
}

/** Rule 5: the part a written one is, or `null` — empty, a byte written neither way, or no UTF-8 once read. */
function read(written: string | undefined): string | null {
  if (written === undefined) return null;
  const bytes: number[] = [];
  for (let at = 0; at < written.length; ) {
    const code = written.charCodeAt(at);
    if (code < 0x80 && unreserved(code)) {
      bytes.push(code);
      at += 1;
      continue;
    }
    const digits = written.slice(at + 1, at + 3);
    if (written[at] !== "%" || !/^[0-9A-Fa-f]{2}$/.test(digits)) return null;
    bytes.push(Number.parseInt(digits, 16));
    at += 3;
  }
  if (bytes.length === 0) return null;
  try {
    return decoder.decode(new Uint8Array(bytes));
  } catch {
    return null;
  }
}

/** Rule 5: the index a written one is, or `null` — anything but decimal digits with no leading zero, or past what a number holds exactly. */
function index(written: string | undefined): number | null {
  if (written === undefined || !/^(0|[1-9][0-9]*)$/.test(written)) return null;
  const value = Number(written);
  return Number.isSafeInteger(value) ? value : null;
}

/** The one spelling the link has. A link to a tab its kind has not is written all the same, and `parse` does not read it. */
export function format(link: Link): string {
  const { target, tab } = link;
  const named = (() => {
    switch (target.type) {
      case "account":
        return [write(target.issuer), write(target.subject)];
      case "agent":
      case "standalone_tool":
        return [write(target.template), String(target.index)];
      case "connected_standalone_tool":
        return [target.daemon, write(target.template), String(target.tool_index), String(target.index)];
      case "dependency_tool":
        return target.agent ? [write(target.template), write(target.agent.template), String(target.agent.index)] : [write(target.template)];
    }
  })();
  return `${PREFIX}${[FAMILY[target.type], ...named, tab].join("/")}`;
}

/** The link the string is, by the rules, or why it is none. */
export function parse(written: string): Parsed {
  const no = (error: LinkError): Parsed => ({ ok: false, why: error.message, error });
  if (!written.startsWith(PREFIX)) return no(new LinkError("scheme"));
  const rest = written.slice(PREFIX.length);
  const parts = rest.split("/");
  if (parts.length < 2) return no(new LinkError("family", rest));
  const family = parts[0] as string;
  const named = parts.slice(1, -1);
  const last = parts[parts.length - 1];
  const shape = () => no(new LinkError("parts", family));
  const part = (at: number) => read(named[at]);
  // The first part that is not written as rule 5 writes one.
  const badPart = () => no(new LinkError("part", named.find((written) => read(written) === null) ?? ""));
  let target: Target;
  switch (family) {
    case "accounts": {
      if (named.length !== 2) return shape();
      const issuer = part(0);
      const subject = part(1);
      if (issuer === null || subject === null) return badPart();
      target = { type: "account", issuer, subject };
      break;
    }
    case "agents":
    case "standalone-tools": {
      if (named.length !== 2) return shape();
      const template = part(0);
      const at = index(named[1]);
      if (template === null) return badPart();
      if (at === null) return no(new LinkError("index", named[1]));
      target = { type: family === "agents" ? "agent" : "standalone_tool", template, index: at };
      break;
    }
    case "connected-standalone-tools": {
      if (named.length !== 4) return shape();
      const daemon = DaemonId.safeParse(named[0]);
      const template = part(1);
      const toolIndex = index(named[2]);
      const at = index(named[3]);
      if (!daemon.success) return no(new LinkError("daemon", named[0]));
      if (template === null) return badPart();
      if (toolIndex === null) return no(new LinkError("index", named[2]));
      if (at === null) return no(new LinkError("index", named[3]));
      target = { type: "connected_standalone_tool", daemon: daemon.data, template, tool_index: toolIndex, index: at };
      break;
    }
    case "dependency-tools": {
      if (named.length !== 1 && named.length !== 3) return shape();
      const template = part(0);
      if (template === null) return badPart();
      if (named.length === 1) {
        target = { type: "dependency_tool", template };
        break;
      }
      const agent = part(1);
      const at = index(named[2]);
      if (agent === null) return badPart();
      if (at === null) return no(new LinkError("index", named[2]));
      target = { type: "dependency_tool", template, agent: { template: agent, index: at } };
      break;
    }
    default:
      return no(new LinkError("family", family));
  }
  const tab = Tab.safeParse(last);
  if (!tab.success) return no(new LinkError("tab", last));
  if (!has(target, tab.data)) return no(new LinkError("no_such_tab", family, tab.data));
  return { ok: true, link: { target, tab: tab.data } };
}
