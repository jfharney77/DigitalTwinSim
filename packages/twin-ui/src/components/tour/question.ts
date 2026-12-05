// Pure helpers for a tour step's question (spec 29). No DOM, no React: the
// rules the player follows are here so they can be unit-tested with node.

import type { TourQuestion, TourStep } from "./types";

/** The step's question, or null. Tours from before spec 29 carry none. */
export function questionOf(step: TourStep | undefined): TourQuestion | null {
  return step?.question ?? null;
}

/** Index of the one correct choice, or -1 for a malformed question. */
export function correctIndex(question: TourQuestion): number {
  return question.choices.findIndex((c) => c.correct);
}

/**
 * Must playback stop at the end of this step? Only for a question the reader
 * has neither answered nor skipped. A step without a question never holds.
 */
export function holdsForQuestion(
  step: TourStep | undefined,
  answers: Readonly<Record<string, number>>,
  skipped: ReadonlySet<string>,
): boolean {
  if (!step || !questionOf(step)) return false;
  return answers[step.id] === undefined && !skipped.has(step.id);
}

/** What the narrator says when the tour stops to ask: never the explanation. */
export function spokenQuestion(question: TourQuestion): string {
  const options = question.choices.map((c) => endSentence(c.text)).join(" ");
  return `${endSentence(question.prompt)} ${options}`;
}

/** What the narrator says once the reader has committed to `choice`. */
export function spokenAnswer(question: TourQuestion, choice: number): string {
  return `${verdict(question, choice)} ${question.explanation}`;
}

export function verdict(question: TourQuestion, choice: number): string {
  return choice === correctIndex(question) ? "Right." : "Not quite.";
}

function endSentence(text: string): string {
  const t = text.trim();
  return /[.!?]$/.test(t) ? t : `${t}.`;
}
