// A compartment's tab: what it is, explored.

import type { Route } from "../lib/wire";
import type { Listed } from "./compartments";

/** One compartment's pane. */
export class DatabasePane {
  private deleted = false;

  constructor(
    private readonly pane: HTMLElement,
    readonly listed: Listed,
    readonly route: Route,
  ) {
    const note = document.createElement("p");
    note.className = "note";
    note.textContent = `compartment ${JSON.stringify(listed.compartment)}`;
    pane.replaceChildren(note);
  }

  /** Whether the compartment was deleted while shown. */
  get gone(): boolean {
    return this.deleted;
  }

  /** The compartment was deleted: say so. */
  lose(): void {
    this.deleted = true;
    const note = document.createElement("p");
    note.className = "note";
    note.textContent = "This compartment was deleted.";
    this.pane.replaceChildren(note);
  }

  dispose(): void {
    this.pane.replaceChildren();
  }
}
