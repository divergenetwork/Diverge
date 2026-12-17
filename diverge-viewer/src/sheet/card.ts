// A call's card: what was asked, a mark, and the answer beneath. And
// a log's sections: a run of commands, errors or notifications, framed
// once, one card or row each.

import { agoElement } from "./ago";
import { jsonBlock } from "./json";

/** A card's parts: the card, its mark, what was asked, and where the answer goes. */
export type Card = { card: HTMLElement; status: HTMLElement; args: HTMLElement; response: HTMLElement };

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

/** The answer drawn into its card, marked done, or failed and red. */
export function answer(card: Card, drawn: HTMLElement[], failed: boolean): void {
  card.response.replaceChildren(...drawn);
  card.response.hidden = false;
  card.status.textContent = failed ? "✕" : "✓";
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

/** A command's card: its path over its request, marked ✓ when let through, ✕ and red when refused. */
export function commandCard(command: Command): HTMLElement {
  const card = callCard(command.path);
  card.args.replaceChildren(jsonBlock(command.request));
  card.status.textContent = command.allowed ? "✓" : "✕";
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

/** An error's card: what it is in words, closed; opened, the whole of it. */
export function errorCard(label: string, error: unknown): HTMLElement {
  const card = callCard(label === "error" ? errorWords(error) : `${label} · ${errorWords(error)}`);
  card.card.classList.add("error");
  card.status.textContent = "!";
  card.args.replaceChildren(jsonBlock(error));
  return card.card;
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
  status.textContent = bad ? "!" : "•";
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
