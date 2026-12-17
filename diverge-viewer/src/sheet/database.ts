// A compartment's tab: its database, explored with SQL, read-only.

import { PostgreSQL, type SQLNamespace, sql } from "@codemirror/lang-sql";
import { HighlightStyle, syntaxHighlighting } from "@codemirror/language";
import { Compartment as Configurable, EditorSelection, Prec } from "@codemirror/state";
import { EditorView, keymap } from "@codemirror/view";
import { daemon } from "@diverge/sdk";
import { tags } from "@lezer/highlight";
import { invoke } from "@tauri-apps/api/core";
import { basicSetup } from "codemirror";
import { type Route, relayed } from "../lib/wire";
import type { Listed } from "./compartments";
import { scopeOf } from "./compartments";

/** A column of an answer: its name and its type's. */
type Column = { name: string; type: string };
/** What the database said was wrong, and where in the text it points (from 1). */
type Failure = { message: string; detail?: string; hint?: string; position?: number; code?: string };
/** A query's answer, as the viewer's own side reads it (`src-tauri/src/compartment.rs`). */
type Answer = { columns: Column[]; rows: (string | null)[][]; truncated: boolean; command?: string; error?: Failure; gone: boolean };

/** What the tree shows of a relation: its kind, its estimated rows, and its columns with their types. */
type Relation = { name: string; kind: string; rows: number; columns: [string, string][] };

/** Every schema the person's SQL would want, but Postgres's own, with its relations and their columns: one query. */
const TREE = `SELECT n.nspname, c.relname, c.relkind, c.reltuples::bigint,
  (SELECT json_agg(json_build_array(a.attname, format_type(a.atttypid, a.atttypmod)) ORDER BY a.attnum)
   FROM pg_attribute a WHERE a.attrelid = c.oid AND a.attnum > 0 AND NOT a.attisdropped)
FROM pg_namespace n
LEFT JOIN pg_class c ON c.relnamespace = n.oid AND c.relkind IN ('r', 'p', 'v', 'm', 'f')
WHERE n.nspname NOT LIKE 'pg\\_%' AND n.nspname <> 'information_schema'
ORDER BY 1, 2`;

/** A relation's kind, in a word. */
const KINDS: Record<string, string> = { r: "table", p: "table", v: "view", m: "materialized view", f: "foreign table" };

/** Types whose values are numbers, drawn to the right. */
const NUMBERS = new Set(["int2", "int4", "int8", "float4", "float8", "numeric", "oid"]);

/** A name as SQL writes it: quoted, every quote doubled. */
const quoted = (name: string) => `"${name.replaceAll('"', '""')}"`;

/** The most characters of a value a table's preview asks for: a value can be megabytes, and every byte crosses the daemon. */
const PREVIEW_CHARS = 2000;

/** Types short by nature, previewed whole. */
const SHORT = new Set(["boolean", "smallint", "integer", "bigint", "real", "double precision", "numeric", "oid", "date", "uuid", "interval"]);

/**
 * A relation's first 100 rows, each long value cut to `PREVIEW_CHARS`
 * in the database, before it is sent: what pressing its name runs. The
 * comment says how to have them whole.
 */
function preview(schema: string, relation: Relation): string {
  const short = (type: string) => SHORT.has(type) || type.startsWith("timestamp") || type.startsWith("time ") || type.startsWith("character(") || type.startsWith("numeric(");
  const cut = relation.columns.filter(([, type]) => !short(type));
  if (cut.length === 0) return `SELECT * FROM ${quoted(schema)}.${quoted(relation.name)} LIMIT 100`;
  const columns = relation.columns.map(([name, type]) => (short(type) ? quoted(name) : `left(${quoted(name)}::text, ${PREVIEW_CHARS}) AS ${quoted(name)}`));
  return `-- Long values are cut to ${PREVIEW_CHARS} characters; SELECT * has them whole.
SELECT ${columns.join(", ")}
FROM ${quoted(schema)}.${quoted(relation.name)} LIMIT 100`;
}

/** What a compartment is shared by, said once at the head. */
function sharedBy(listed: Listed): string {
  switch (scopeOf(listed.compartment)) {
    case "instance":
      return "this container's own";
    case "template":
      return listed.kind === "agent" ? "shared by every agent of this template" : "shared by this tool template's every tool";
    case "image":
      return "shared by every container of this image";
  }
}

/** The editor's look, in the viewer's own roles. */
const look = EditorView.theme(
  {
    "&": { height: "100%", backgroundColor: "var(--bg)", color: "var(--text)", fontSize: "var(--text-sm)" },
    ".cm-scroller": { fontFamily: "var(--font-mono)" },
    ".cm-content": { caretColor: "var(--accent)" },
    ".cm-cursor": { borderLeftColor: "var(--accent)" },
    ".cm-gutters": { backgroundColor: "var(--rail)", color: "var(--text-3)", border: "none" },
    ".cm-activeLine, .cm-activeLineGutter": { backgroundColor: "var(--surface)" },
    "&.cm-focused .cm-selectionBackground, .cm-selectionBackground, ::selection": { backgroundColor: "var(--accent-soft)" },
    ".cm-tooltip": { backgroundColor: "var(--surface)", color: "var(--text)", border: "1px solid var(--line-strong)" },
    ".cm-tooltip-autocomplete > ul > li[aria-selected]": { backgroundColor: "var(--accent-soft)", color: "var(--text)" },
  },
  { dark: true },
);

/** SQL's words, in the viewer's own roles. */
const colours = HighlightStyle.define([
  { tag: [tags.keyword, tags.operatorKeyword], color: "var(--accent)" },
  { tag: [tags.string, tags.special(tags.string)], color: "var(--notice)" },
  { tag: [tags.number, tags.bool, tags.null], color: "var(--tool)" },
  { tag: [tags.comment, tags.lineComment, tags.blockComment], color: "var(--text-3)", fontStyle: "italic" },
  { tag: [tags.typeName, tags.standard(tags.name)], color: "var(--text-2)" },
  { tag: tags.special(tags.name), color: "var(--text)" },
]);

/**
 * One compartment's pane.
 *
 * The rules:
 *
 * 1. It connects to the compartment as it is made (`compartment_open`),
 *    once; a compartment the list does not show is never connected to,
 *    since connecting would make it. The head says which compartment,
 *    its database's name, what shares it, and how the connection
 *    stands.
 * 2. The tree, read at once and again on "refresh", is every schema but
 *    Postgres's own, each opening to its tables and views with their
 *    estimated rows, each opening to its columns with their types.
 *    Pressing a relation's name runs its first 100 rows, every long
 *    value cut in the database to `PREVIEW_CHARS` (`preview`): a value
 *    can be megabytes, and the connection carries a few a second.
 * 3. The editor is CodeMirror's, SQL in Postgres's dialect, completing
 *    the tree's schemas, relations and columns. Ctrl+Enter, or Run,
 *    runs what is selected, or else all of it, as one statement.
 * 4. The answer is a table: each column's name over its type, rows as
 *    the database writes them, NULL a dim `null`, numbers to the right;
 *    above it, the command, how many rows, and how long it took; "the
 *    first 1000" when there were more. An error is the database's own
 *    words, and puts the cursor where it points.
 * 5. Every query is read-only: the viewer's side runs it in a read-only
 *    transaction it then rolls back.
 * 6. Stop ends the connection under a running query, and opens another.
 * 7. A connection that ended is said so, with "reconnect"; a
 *    compartment deleted (`lose`) is said so, and nothing more is done.
 * 8. `dispose` ends the connection.
 */
export class DatabasePane {
  private id: number | null = null;
  private opening: Promise<void> | null = null;
  private disposed = false;
  private deleted = false;
  private running = false;
  /** Rule 4: what was asked for while a query ran, to run next. */
  private queued: { text: string; offset: number } | null = null;
  private readonly state: HTMLElement;
  private readonly tree: HTMLElement;
  private readonly editor: EditorView;
  private readonly schema = new Configurable();
  private readonly run: HTMLButtonElement;
  private readonly stop: HTMLButtonElement;
  private readonly status: HTMLElement;
  private readonly results: HTMLElement;

  constructor(
    private readonly pane: HTMLElement,
    readonly listed: Listed,
    private readonly route: Route,
  ) {
    // Rule 1: the head.
    const head = document.createElement("header");
    head.className = "db-head";
    const scope = document.createElement("span");
    scope.className = "db-scope";
    scope.textContent = scopeOf(listed.compartment);
    const name = document.createElement("span");
    name.className = "db-name";
    const shared = document.createElement("span");
    shared.className = "db-shared";
    shared.textContent = sharedBy(listed);
    this.state = document.createElement("span");
    this.state.className = "db-state";
    const refresh = document.createElement("button");
    refresh.type = "button";
    refresh.textContent = "refresh";
    refresh.title = "Read the tree again";
    refresh.addEventListener("click", () => void this.loadTree());
    head.append(scope, name, shared, this.state, refresh);
    void daemon.endpoints.postgres.compartments.name(listed.compartment).then((named) => {
      name.textContent = named;
    });
    // Rule 2.
    this.tree = document.createElement("nav");
    this.tree.className = "db-tree";
    // Rule 3.
    const edit = document.createElement("div");
    edit.className = "db-editor";
    this.editor = new EditorView({
      doc: "",
      parent: edit,
      extensions: [
        basicSetup,
        this.schema.of(sql({ dialect: PostgreSQL })),
        look,
        syntaxHighlighting(colours),
        Prec.highest(keymap.of([{ key: "Mod-Enter", run: () => (void this.runSelected(), true) }])),
      ],
    });
    const bar = document.createElement("div");
    bar.className = "db-bar";
    this.run = document.createElement("button");
    this.run.type = "button";
    this.run.className = "go";
    this.run.textContent = "Run";
    this.run.title = "Run what is selected, or all of it (Ctrl+Enter)";
    this.run.addEventListener("click", () => void this.runSelected());
    this.stop = document.createElement("button");
    this.stop.type = "button";
    this.stop.textContent = "Stop";
    this.stop.hidden = true;
    this.stop.addEventListener("click", () => void this.halt());
    this.status = document.createElement("span");
    this.status.className = "db-status";
    const readOnly = document.createElement("span");
    readOnly.className = "db-readonly";
    readOnly.textContent = "read-only";
    bar.append(this.run, this.stop, this.status, readOnly);
    // Rule 4.
    this.results = document.createElement("div");
    this.results.className = "db-results";
    const main = document.createElement("div");
    main.className = "db-main";
    main.append(edit, bar, this.results);
    const body = document.createElement("div");
    body.className = "db-body";
    body.append(this.tree, main);
    pane.replaceChildren(head, body);
    void this.connect();
  }

  /** Whether the compartment was deleted while shown. */
  get gone(): boolean {
    return this.deleted;
  }

  /** Rule 7: the compartment was deleted. */
  lose(): void {
    this.deleted = true;
    this.say("deleted", true);
    this.status.textContent = "This compartment was deleted.";
    this.run.disabled = true;
    void this.end();
  }

  /** Rule 8. */
  dispose(): void {
    this.disposed = true;
    this.editor.destroy();
    void this.end();
    this.pane.replaceChildren();
  }

  private say(words: string, bad = false): void {
    this.state.textContent = words;
    this.state.classList.toggle("bad", bad);
  }

  /** Rule 1. */
  private async connect(): Promise<void> {
    if (this.deleted || this.disposed || this.opening) return this.opening ?? undefined;
    this.say("connecting…");
    this.opening = (async () => {
      try {
        const opened = await invoke<{ id: number }>("compartment_open", { compartment: this.listed.compartment, ...relayed(this.route) });
        if (this.disposed || this.deleted) {
          await invoke("compartment_close", { id: opened.id });
          return;
        }
        this.id = opened.id;
        this.say("connected");
        this.run.disabled = false;
        void this.loadTree();
      } catch (error) {
        this.say(`could not connect: ${error}`, true);
        this.offerReconnect();
      } finally {
        this.opening = null;
      }
    })();
    return this.opening;
  }

  private async end(): Promise<void> {
    const id = this.id;
    this.id = null;
    if (id !== null) await invoke("compartment_close", { id }).catch(() => undefined);
  }

  /** Rule 7: a button that connects again, while the compartment is not known deleted. */
  private offerReconnect(): void {
    if (this.deleted || this.disposed) return;
    const again = document.createElement("button");
    again.type = "button";
    again.textContent = "reconnect";
    again.addEventListener("click", () => {
      again.remove();
      void this.connect();
    });
    this.state.after(again);
  }

  /** One query on the connection; `null` when there is none. */
  private async query(text: string): Promise<Answer | null> {
    if (this.id === null) return null;
    const answer = await invoke<Answer>("compartment_query", { id: this.id, sql: text });
    if (answer.gone && !this.deleted && !this.disposed) {
      this.id = null;
      this.say("the connection ended", true);
      this.offerReconnect();
    }
    return answer;
  }

  /** Rule 2. */
  private async loadTree(): Promise<void> {
    const answer = await this.query(TREE).catch(() => null);
    if (!answer || answer.error) {
      const note = document.createElement("p");
      note.className = "note";
      note.textContent = answer?.error ? `The tree could not be read: ${answer.error.message}` : "The tree could not be read.";
      this.tree.replaceChildren(note);
      return;
    }
    const schemas = new Map<string, Relation[]>();
    for (const [schema, name, kind, rows, columns] of answer.rows) {
      if (schema === null) continue;
      const relations = schemas.get(schema) ?? [];
      schemas.set(schema, relations);
      if (name !== null) relations.push({ name, kind: KINDS[kind ?? ""] ?? "relation", rows: Number(rows ?? -1), columns: columns ? (JSON.parse(columns) as [string, string][]) : [] });
    }
    // Rule 3: what the editor completes.
    const namespace: Record<string, Record<string, string[]>> = {};
    for (const [schema, relations] of schemas) namespace[schema] = Object.fromEntries(relations.map((relation) => [relation.name, relation.columns.map(([column]) => column)]));
    this.editor.dispatch({ effects: this.schema.reconfigure(sql({ dialect: PostgreSQL, schema: namespace as SQLNamespace, defaultSchema: "public" })) });
    const nodes: HTMLElement[] = [];
    for (const [schema, relations] of schemas) {
      const group = document.createElement("details");
      group.className = "db-schema";
      group.open = schemas.size <= 3;
      const summary = document.createElement("summary");
      summary.textContent = schema;
      const count = document.createElement("span");
      count.className = "db-count";
      count.textContent = String(relations.length);
      summary.append(count);
      group.append(summary, ...relations.map((relation) => this.relationNode(schema, relation)));
      if (relations.length === 0) {
        const empty = document.createElement("p");
        empty.className = "db-empty";
        empty.textContent = "empty";
        group.append(empty);
      }
      nodes.push(group);
    }
    if (nodes.length === 0) {
      const note = document.createElement("p");
      note.className = "note";
      note.textContent = "Nothing here yet.";
      nodes.push(note);
    }
    this.tree.replaceChildren(...nodes);
  }

  /** Rule 2: one relation, opening to its columns; its name runs its first rows. */
  private relationNode(schema: string, relation: Relation): HTMLElement {
    const node = document.createElement("details");
    node.className = "db-relation";
    const summary = document.createElement("summary");
    const name = document.createElement("button");
    name.type = "button";
    name.className = "db-relname";
    name.textContent = relation.name;
    name.title = `${relation.kind}: run its first 100 rows`;
    name.addEventListener("click", (event) => {
      event.preventDefault();
      const text = preview(schema, relation);
      this.editor.dispatch({ changes: { from: 0, to: this.editor.state.doc.length, insert: text } });
      void this.runText(text, 0);
    });
    const about = document.createElement("span");
    about.className = "db-about";
    about.textContent = relation.kind === "table" ? (relation.rows >= 0 ? `~${relation.rows}` : "") : relation.kind;
    summary.append(name, about);
    const columns = document.createElement("ul");
    columns.className = "db-columns";
    for (const [column, type] of relation.columns) {
      const item = document.createElement("li");
      const label = document.createElement("span");
      label.textContent = column;
      const kind = document.createElement("span");
      kind.className = "db-type";
      kind.textContent = type;
      item.append(label, kind);
      columns.append(item);
    }
    node.append(summary, columns);
    return node;
  }

  /** Rule 3: what is selected, or all of it. */
  private async runSelected(): Promise<void> {
    const { state } = this.editor;
    const range = state.selection.main;
    const selected = !range.empty;
    const text = selected ? state.sliceDoc(range.from, range.to) : state.doc.toString();
    await this.runText(text, selected ? range.from : 0);
  }

  /** Rules 4 and 5: `text`, which begins at `offset` in the editor. */
  private async runText(text: string, offset: number): Promise<void> {
    if (text.trim() === "") return;
    // One at a time: one asked for meanwhile runs next, the last asked for alone.
    if (this.running) {
      this.queued = { text, offset };
      return;
    }
    this.running = true;
    this.run.disabled = true;
    this.stop.hidden = false;
    this.status.textContent = "running…";
    this.status.classList.remove("bad");
    const began = performance.now();
    try {
      if (this.id === null) await this.connect();
      const answer = await this.query(text);
      if (!answer) {
        this.status.textContent = "Not connected: reconnect, then run it again.";
        this.status.classList.add("bad");
        return;
      }
      const took = Math.round(performance.now() - began);
      if (answer.error) {
        this.fail(answer.error, offset, answer.gone);
        return;
      }
      const shown = answer.rows.length;
      const counted = `${shown} row${shown === 1 ? "" : "s"}${answer.truncated ? `, the first ${shown}` : ""}`;
      this.status.textContent = [answer.command, counted, `${took} ms`].filter(Boolean).join(" · ");
      this.results.replaceChildren(this.table(answer));
    } catch (error) {
      this.status.textContent = String(error);
      this.status.classList.add("bad");
    } finally {
      this.running = false;
      this.run.disabled = this.id === null;
      this.stop.hidden = true;
      const next = this.queued;
      this.queued = null;
      if (next) void this.runText(next.text, next.offset);
    }
  }

  /** Rule 4: the database's words, the cursor where they point. */
  private fail(error: Failure, offset: number, gone: boolean): void {
    this.status.textContent = error.code ? `${error.code}: ${error.message}` : error.message;
    this.status.classList.add("bad");
    const said = document.createElement("div");
    said.className = "db-error";
    for (const line of [error.message, error.detail, error.hint && `hint: ${error.hint}`]) {
      if (!line) continue;
      const p = document.createElement("p");
      p.textContent = line;
      said.append(p);
    }
    this.results.replaceChildren(said);
    if (error.position !== undefined && !gone) {
      const at = Math.min(this.editor.state.doc.length, offset + error.position - 1);
      this.editor.dispatch({ selection: EditorSelection.cursor(at), scrollIntoView: true });
      this.editor.focus();
    }
  }

  /** Rule 4: an answer, as a table. */
  private table(answer: Answer): HTMLElement {
    if (answer.columns.length === 0) {
      const note = document.createElement("p");
      note.className = "note";
      note.textContent = answer.command ?? "No rows.";
      return note;
    }
    const table = document.createElement("table");
    const head = table.createTHead().insertRow();
    for (const column of answer.columns) {
      const cell = document.createElement("th");
      const name = document.createElement("span");
      name.textContent = column.name;
      const type = document.createElement("span");
      type.className = "db-type";
      type.textContent = column.type;
      cell.append(name, type);
      head.append(cell);
    }
    const body = table.createTBody();
    for (const row of answer.rows) {
      const line = body.insertRow();
      row.forEach((value, index) => {
        const cell = line.insertCell();
        if (value === null) {
          cell.className = "null";
          cell.textContent = "null";
          return;
        }
        if (NUMBERS.has(answer.columns[index]?.type ?? "")) cell.className = "number";
        cell.textContent = value;
        if (value.length > 60) cell.title = value.slice(0, 4000);
      });
    }
    return table;
  }

  /** Rule 6. */
  private async halt(): Promise<void> {
    this.status.textContent = "stopping…";
    await this.end();
    await this.connect();
  }
}
