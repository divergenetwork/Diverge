// A provider-held terminal's answers — its id, its output, and done —
// and a frontend request's, which is an API request's too.

import type { Answered } from "../answered.js";
import * as frontend from "../../../../../shared/containers/frontend/output/frame.js";
import * as output from "../../../../../shared/containers/terminal/output.js";
import * as session from "../../../../../shared/containers/terminal/session.js";
import type { Error as Refusal } from "../../../../../shared/error.js";

/** `terminal_open`'s answer: the id. */
export const TerminalOpened: Answered<number, Refusal> = (payload) => {
  const answer = session.decodeOpened(payload);
  return "opened" in answer ? { item: answer.opened } : { refusal: answer.error };
};

/** `terminal_stdin`'s, `terminal_resize`'s and `terminal_close`'s answer: done. */
export const TerminalDone: Answered<void, Refusal> = (payload) => {
  const answer = session.decodeAnswer(payload);
  return answer === "done" ? { item: undefined } : { refusal: answer.error };
};

/** `terminal_attach`'s stream: every frame of the terminal's output an item, its `error` among them. */
export const TerminalOutput: Answered<output.Owned, Refusal> = (payload) => ({ item: output.decode(payload) });

/** A frontend request's stream: every frame of its answer an item, its `error` among them. */
export const FrontendOutput: Answered<frontend.Owned, Refusal> = (payload) => ({ item: frontend.decode(payload) });

/** An API request's stream: a frontend request's, since the two answer in one form. */
export const ApiOutput: Answered<frontend.Owned, Refusal> = FrontendOutput;
