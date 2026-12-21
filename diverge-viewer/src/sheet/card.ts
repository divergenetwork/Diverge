// A call's card: what was asked, a mark, and the answer beneath. And
// a log's sections: a run of commands, errors or notifications, framed
// once, one card or row each.

import { agoElement } from "./ago";
import { jsonBlock } from "./json";

/**
 * A card's parts: the card, its mark, what was asked, and where the
 * answer goes; a tool call's also its closed line's previews of what
 * was asked and what came back.
 */
export type Card = { card: HTMLElement; status: HTMLElement; args: HTMLElement; response: HTMLElement; asked?: HTMLElement; answered?: HTMLElement };

/** The marks a card may wear, each a stroked path on a 24-unit square. */
const ICONS = {
  /** A tool call's. */
  wrench: ["M14.7 6.3a1 1 0 0 0 0 1.4l1.6 1.6a1 1 0 0 0 1.4 0l3.77-3.77a6 6 0 0 1-7.94 7.94l-6.91 6.91a2.12 2.12 0 0 1-3-3l6.91-6.91a6 6 0 0 1 7.94-7.94l-3.76 3.76z"],
  /** A command's: a prompt, `>_`. */
  prompt: ["M4 17l6-6-6-6", "M12 19h8"],
  /** A notification's: a bell. */
  bell: ["M6 8a6 6 0 0 1 12 0c0 7 3 9 3 9H3s3-2 3-9", "M10.3 21a1.94 1.94 0 0 0 3.4 0"],
};

/** A mark, in the words' colour. */
function icon(name: keyof typeof ICONS): SVGSVGElement {
  const ns = "http://www.w3.org/2000/svg";
  const svg = document.createElementNS(ns, "svg");
  svg.setAttribute("viewBox", "0 0 24 24");
  svg.setAttribute("aria-hidden", "true");
  svg.classList.add("icon", name);
  for (const d of ICONS[name]) {
    const path = document.createElementNS(ns, "path");
    path.setAttribute("d", d);
    svg.append(path);
  }
  return svg;
}

/** One line of what something says, cut to `most` characters. */
function line(text: string, most = 120): string {
  const one = text.replace(/\s+/g, " ").trim();
  return one.length > most ? `${one.slice(0, most - 1)}…` : one;
}

/** What was asked, in a line: each member and its value, or the value itself. */
export function argumentsLine(parsed: unknown): string {
  if (parsed !== null && typeof parsed === "object" && !Array.isArray(parsed)) {
    return line(Object.entries(parsed as Record<string, unknown>).map(([key, value]) => `${key}: ${JSON.stringify(value)}`).join(" · "));
  }
  return line(JSON.stringify(parsed) ?? "");
}

/**
 * A tool call's card, closed until opened: a wrench — dim while it
 * runs, then done or failed — the tool's name, its prefix (the server's
 * own name) dimmed where it has one, and a line of what was asked and,
 * once answered, of what came back; opened, the arguments and the
 * result.
 */
export function toolCallCard(name: string, prefix: string | null): Card {
  const card = document.createElement("details");
  card.className = "call tool";
  const head = document.createElement("summary");
  const status = document.createElement("span");
  status.className = "status";
  status.append(icon("wrench"));
  const title = document.createElement("span");
  title.className = "call-name";
  if (prefix !== null && name.startsWith(prefix)) {
    const server = document.createElement("span");
    server.className = "server";
    server.textContent = prefix;
    title.append(server, name.slice(prefix.length));
  } else {
    title.textContent = name;
  }
  const asked = document.createElement("span");
  asked.className = "asked";
  const answered = document.createElement("span");
  answered.className = "answered";
  head.append(status, title, asked, answered);
  const args = document.createElement("div");
  args.className = "args";
  const response = document.createElement("div");
  response.className = "response";
  response.hidden = true;
  card.append(head, args, response);
  return { card, status, args, response, asked, answered };
}

/** The prefix of a tool name an agent sees, `<server>_`: up to its first `_`, or none. */
export function serverPrefix(name: string): string | null {
  const at = name.indexOf("_");
  return at > 0 && at < name.length - 1 ? name.slice(0, at + 1) : null;
}

/**
 * A card, closed until opened: its mark — pending until answered — and
 * `title`, over what was asked and the answer, hidden until there is one.
 */
export function callCard(title: string): Card {
  const card = document.createElement("details");
  card.className = "call";
  const head = document.createElement("summary");
  const status = document.createElement("span");
  status.className = "status";
  status.textContent = "…";
  const name = document.createElement("span");
  name.className = "call-name";
  name.textContent = title;
  head.append(status, name);
  const args = document.createElement("div");
  args.className = "args";
  const response = document.createElement("div");
  response.className = "response";
  response.hidden = true;
  card.append(head, args, response);
  return { card, status, args, response };
}

/** The answer drawn into its card, marked done, or failed and red; a tool call keeps its wrench, and says the answer's first line closed. */
export function answer(card: Card, drawn: HTMLElement[], failed: boolean): void {
  card.response.replaceChildren(...drawn);
  card.response.hidden = false;
  if (card.answered) {
    const said = drawn.map((el) => el.textContent ?? "").join(" ");
    card.answered.textContent = said.trim() === "" ? "" : `→ ${line(said, 80)}`;
  } else {
    card.status.textContent = failed ? "✕" : "✓";
  }
  card.card.classList.toggle("failed", failed);
  card.card.classList.toggle("done", !failed);
}

/** What a section holds. */
export type SectionKind = "commands" | "errors" | "notifications";

/** The longest quiet, in milliseconds, inside one section: an item later than this after the last starts a new one. */
export const SECTION_GAP = 5 * 60 * 1000;

/**
 * A run of one kind of item in a log, framed once: the kind, with when
 * it began, over one card or row each. A section holds one stretch of
 * time: an item more than `SECTION_GAP` after its last is not its.
 */
export class Section {
  readonly blocks: HTMLElement;
  private last: number;

  constructor(
    body: HTMLElement,
    readonly kind: SectionKind,
    created: string,
  ) {
    this.last = Date.parse(created);
    const message = document.createElement("article");
    message.className = `message section ${kind}`;
    const head = document.createElement("header");
    const name = document.createElement("span");
    name.className = "label";
    name.textContent = kind;
    head.append(name, agoElement(created));
    this.blocks = document.createElement("div");
    this.blocks.className = "blocks";
    message.append(head, this.blocks);
    body.append(message);
  }

  /** Whether an item of `kind`, made at `created`, belongs here. */
  takes(kind: SectionKind, created: string): boolean {
    return kind === this.kind && Date.parse(created) - this.last <= SECTION_GAP;
  }

  /** One more card or row, made at `created`. */
  add(el: HTMLElement, created: string): void {
    this.blocks.append(el);
    this.last = Math.max(this.last, Date.parse(created));
  }
}

/** A command a log holds: a request put to the daemon, and whether it let it through. */
export type Command = { path: string; request: unknown; allowed: boolean };

/** A command's card: a prompt, its path over its request; grey when let through, red when refused. */
export function commandCard(command: Command): HTMLElement {
  const card = callCard(command.path);
  card.card.classList.add("command");
  card.args.replaceChildren(jsonBlock(command.request));
  card.status.replaceChildren(icon("prompt"));
  card.card.classList.toggle("failed", !command.allowed);
  card.card.classList.toggle("done", command.allowed);
  return card.card;
}

/** An error in a line of words: `kind: error` where it has that shape, else its JSON. */
export function errorWords(error: unknown): string {
  if (typeof error === "string") return error;
  if (error !== null && typeof error === "object") {
    const { kind, error: inner } = error as { kind?: unknown; error?: unknown };
    if (typeof kind === "string" && inner !== undefined) return `${kind}: ${typeof inner === "string" ? inner : JSON.stringify(inner)}`;
  }
  return JSON.stringify(error);
}

/**
 * An error's card: what it is in words, closed; opened, the whole of
 * it. `count` is how many times in a row the log kept it, said after
 * the words as `×count` where it is more than one (`errorCount`).
 */
export function errorCard(label: string, error: unknown, count = 1): HTMLElement {
  const card = callCard(label === "error" ? errorWords(error) : `${label} · ${errorWords(error)}`);
  card.card.classList.add("error");
  card.status.textContent = "!";
  const times = document.createElement("span");
  times.className = "count";
  card.card.querySelector("summary")?.append(times);
  card.args.replaceChildren(jsonBlock(error));
  errorCount(card.card, count);
  return card.card;
}

/** An error's card told how many times in a row the log kept it: `×count`, or nothing for once. */
export function errorCount(card: HTMLElement, count: number): void {
  const times = card.querySelector<HTMLElement>(":scope > summary > .count");
  if (!times) return;
  times.hidden = count <= 1;
  times.textContent = count > 1 ? `×${count}` : "";
}

/** A notification's card: who it is from and its first line, closed; opened, the whole of it. */
export type NotificationCard = { card: HTMLElement; body: HTMLElement; summarize: (said: string) => void };

/** A notification's card, closed until opened: `from` and the first line of what it says, over all of it. */
export function notificationCard(from: string, bad = false): NotificationCard {
  const card = document.createElement("details");
  card.className = bad ? "call notification failed" : "call notification";
  const head = document.createElement("summary");
  const status = document.createElement("span");
  status.className = "status";
  status.append(icon("bell"));
  const name = document.createElement("span");
  name.className = "call-name";
  name.textContent = from;
  head.append(status, name);
  const body = document.createElement("div");
  body.className = "said";
  card.append(head, body);
  const summarize = (said: string) => {
    const first = said.split("\n").find((line) => line.trim() !== "" && !/^<[^>]+>$/.test(line.trim()));
    name.textContent = first === undefined ? from : `${from} · ${first.trim()}`;
  };
  return { card, body, summarize };
}
