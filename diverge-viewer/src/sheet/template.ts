// An agent's or a tool's template, shown as JSON.

import { daemon } from "@diverge/sdk";
import { handle, relayed, type Route } from "../lib/wire";
import type { Template } from "../world/model";
import { jsonBlock } from "./json";

/** What a get of either family answers, as far as this pane reads it: the template found, or why not. */
type Answer = { found: { template: unknown } } | "not_found" | "forbidden" | { error: unknown };

/** One template asked for, of its family: an agent's of `agents templates get`, a tool's of `tools templates get`. */
function get(template: Template, withArguments: boolean, route: Route): Promise<Answer> {
  const frame = { id: template.id, arguments: withArguments, ...relayed(route) };
  return template.kind === "agent"
    ? daemon.endpoints.agents.templates.get.client.execute(handle, frame)
    : daemon.endpoints.tools.templates.get.client.execute(handle, frame);
}

/**
 * The template tab: the template an agent or a tool was made from, as
 * JSON.
 *
 * The rules:
 *
 * 1. It is asked of the daemon the route reaches, by its id, once: the
 *    first time the tab is shown. A template's id is the hash of the
 *    template, so what the id names never changes, and nothing is
 *    followed.
 * 2. It is asked with its arguments. An account that may read the
 *    template and not its arguments is answered `forbidden`: it is
 *    then asked without them, and a line above says they are left
 *    out.
 * 3. What is shown is the template alone — its image, its arguments,
 *    and every other member it was made with — and not when it was
 *    made, who made it or its tags, which are its record's. It is
 *    drawn by `jsonBlock`, coloured: pretty, one member a line, each
 *    line hanging under its own indent, and its keys, strings,
 *    numbers and marks each in a colour of their own.
 * 4. A template that is not there, that the account may not read, or
 *    that could not be asked for is a line saying so, and nothing
 *    else.
 * 5. `dispose` — the sheet closed, or swapped to another node —
 *    empties the pane; an answer that comes after is dropped.
 */
export class TemplatePane {
  private gone = false;

  constructor(
    private readonly pane: HTMLElement,
    template: Template,
    route: Route,
  ) {
    this.say("Reading the template…");
    void this.read(template, route);
  }

  /** Rules 1, 2 and 4. */
  private async read(template: Template, route: Route): Promise<void> {
    try {
      let answer = await get(template, true, route);
      // Rule 2.
      const without = answer === "forbidden";
      if (without) answer = await get(template, false, route);
      if (this.gone) return;
      if (answer === "not_found") return this.say("This template is not on the daemon.");
      if (answer === "forbidden") return this.say("This account may not read the template.");
      if ("error" in answer) return this.say("The daemon could not read the template.");
      // Rule 3.
      this.pane.replaceChildren(...(without ? [this.line("Shown without its arguments: this account may not read them.")] : []), jsonBlock(answer.found.template, true));
    } catch (error) {
      if (!this.gone) this.say(`The template could not be asked for: ${error instanceof Error ? error.message : String(error)}`);
    }
  }

  /** A line of the pane's own. */
  private line(words: string): HTMLElement {
    const note = document.createElement("p");
    note.className = "note";
    note.textContent = words;
    return note;
  }

  /** Rule 4: a line, and nothing else. */
  private say(words: string): void {
    this.pane.replaceChildren(this.line(words));
  }

  /** Rule 5. */
  dispose(): void {
    this.gone = true;
    this.pane.replaceChildren();
  }
}
