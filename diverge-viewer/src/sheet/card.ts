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

/**
 * A run of one kind of item in a log, framed once: the kind and how
 * many it holds, with when it began, over one card or row each.
 */
export class Section {
  readonly blocks: HTMLElement;
  private readonly count: HTMLElement;
  private held = 0;

  constructor(
    body: HTMLElement,
    readonly kind: SectionKind,
    created: string,
  ) {
    const message = document.createElement("article");
    message.className = `message section ${kind}`;
    const head = document.createElement("header");
    const name = document.createElement("span");
    name.className = "label";
    name.textContent = kind;
    this.count = document.createElement("span");
    this.count.className = "count";
    head.append(name, this.count, agoElement(created));
    this.blocks = document.createElement("div");
    this.blocks.className = "blocks";
    message.append(head, this.blocks);
    body.append(message);
  }

  /** One more card or row. */
  add(el: HTMLElement): void {
    this.blocks.append(el);
    this.held += 1;
    this.count.textContent = this.held > 1 ? `· ${this.held}` : "";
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

/** A notification's row: who it is from, and a place for what it says. */
export function notificationRow(from: string, bad = false): { row: HTMLElement; body: HTMLElement } {
  const row = document.createElement("div");
  row.className = bad ? "notice bad" : "notice";
  const who = document.createElement("span");
  who.className = "from";
  who.textContent = from;
  const body = document.createElement("div");
  body.className = "said";
  row.append(who, body);
  return { row, body };
}
