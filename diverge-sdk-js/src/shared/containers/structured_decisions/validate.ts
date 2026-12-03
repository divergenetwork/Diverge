// What a decision's questions are held to.

import type { z } from "zod";
import type { ContentBlockSchema } from "@modelcontextprotocol/core";
import type { Question } from "./question.js";

/**
 * Why a list of questions is not valid: the question it is about, by
 * its id — empty where it is about the list itself — and the reason,
 * in words.
 */
export class Invalid extends Error {
  /** The id of the question at fault, or empty. */
  readonly question: string;
  /** What is wrong with it. */
  readonly reason: string;

  constructor(question: string, reason: string) {
    super(question === "" ? reason : `question \`${question}\`: ${reason}`);
    this.name = "Invalid";
    this.question = question;
    this.reason = reason;
  }
}

/**
 * Whether `content` says anything: at least one part that is not a
 * text part with no text. The rules:
 *
 * 1. A text part whose text is the empty string does not count.
 * 2. A text part with any text counts, whitespace alone included:
 *    nothing is trimmed.
 * 3. Every part that is not text counts — an image, audio, a
 *    resource, a link — whatever it holds.
 */
export function real(content: ReadonlyArray<z.infer<typeof ContentBlockSchema>>): boolean {
  return content.some((block) => block.type !== "text" || block.text !== "");
}

/**
 * Hold `questions` to what a decision's questions must be, throwing
 * the first fault found, as an `Invalid`, in the questions' order.
 * The rules:
 *
 * 1. There is at least one question.
 * 2. No question's id is empty, and no two questions share an id.
 * 3. Every question's instructions are `real`.
 * 4. A choice has at least two options. No option's value is empty,
 *    and no two options of one question share a value: the values key
 *    the answer. An option's description is absent, or `real`.
 * 5. A score has at least two levels, and every level is `real`.
 */
export function validate(questions: ReadonlyArray<Question>): void {
  // Rule 1.
  if (questions.length === 0) {
    throw new Invalid("", "a decision has at least one question");
  }
  const ids = new Set<string>();
  for (const question of questions) {
    // Rule 2.
    if (question.id === "") {
      throw new Invalid("", "a question's id is empty");
    }
    if (ids.has(question.id)) {
      throw new Invalid(question.id, "the id is another question's too");
    }
    ids.add(question.id);
    // Rule 3.
    if (!real(question.instructions)) {
      throw new Invalid(question.id, "the instructions are empty");
    }
    switch (question.type) {
      case "noul":
        break;
      // Rule 4.
      case "choice": {
        if (question.options.length < 2) {
          throw new Invalid(question.id, "a choice has at least two options");
        }
        const values = new Set<string>();
        for (const option of question.options) {
          if (option.value === "") {
            throw new Invalid(question.id, "an option's value is empty");
          }
          if (values.has(option.value)) {
            throw new Invalid(question.id, "two options have the same value");
          }
          values.add(option.value);
          if (option.description !== undefined && !real(option.description)) {
            throw new Invalid(question.id, "an option's description is present and empty");
          }
        }
        break;
      }
      // Rule 5.
      case "score":
        if (question.levels.length < 2) {
          throw new Invalid(question.id, "a score has at least two levels");
        }
        if (question.levels.some((level) => !real(level))) {
          throw new Invalid(question.id, "a level is empty");
        }
        break;
    }
  }
}
