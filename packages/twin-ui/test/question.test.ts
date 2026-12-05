// The rules a tour step's question follows (spec 29), as pure functions.
import { test } from "node:test";
import assert from "node:assert/strict";
import {
  correctIndex,
  holdsForQuestion,
  questionOf,
  spokenAnswer,
  spokenQuestion,
  verdict,
} from "../src/components/tour/question.ts";

const QUESTION = {
  prompt: "Which starts first",
  choices: [
    { text: "The busbar", correct: false },
    { text: "The pump.", correct: true },
    { text: "The fans?", correct: false },
  ],
  explanation: "Liquid moves before silicon gets power.",
};
const base = {
  title: "t", script: "s", camera: { x: 0, y: 0, w: 1, h: 1 }, regionIds: [], layerReveal: 0,
  traceCursor: null, durationMs: 1000, photoId: null, audioUrl: null,
};
const PLAIN = { ...base, id: "plain" };
const NULLED = { ...base, id: "nulled", question: null };
const ASKS = { ...base, id: "asks", question: QUESTION };

test("a step from before questions existed has none", () => {
  assert.equal(questionOf(PLAIN), null);
  assert.equal(questionOf(NULLED), null);
  assert.equal(questionOf(undefined), null);
  assert.equal(questionOf(ASKS), QUESTION);
});

test("playback holds only for a question neither answered nor skipped", () => {
  const none = new Set<string>();
  assert.equal(holdsForQuestion(ASKS, {}, none), true);
  assert.equal(holdsForQuestion(ASKS, { asks: 0 }, none), false); // choice 0 is an answer, not "unset"
  assert.equal(holdsForQuestion(ASKS, {}, new Set(["asks"])), false);
  assert.equal(holdsForQuestion(ASKS, { other: 1 }, new Set(["other"])), true);
  assert.equal(holdsForQuestion(PLAIN, {}, none), false);
  assert.equal(holdsForQuestion(NULLED, {}, none), false);
  assert.equal(holdsForQuestion(undefined, {}, none), false);
});

test("the correct choice is found, and a question with none reports -1", () => {
  assert.equal(correctIndex(QUESTION), 1);
  assert.equal(correctIndex({ ...QUESTION, choices: QUESTION.choices.map((c) => ({ ...c, correct: false })) }), -1);
});

test("the verdict names right and wrong", () => {
  assert.equal(verdict(QUESTION, 1), "Right.");
  assert.equal(verdict(QUESTION, 0), "Not quite.");
  assert.equal(verdict(QUESTION, 2), "Not quite.");
});

test("the spoken question is the prompt and every choice as sentences, never the explanation", () => {
  const said = spokenQuestion(QUESTION);
  assert.equal(said, "Which starts first. The busbar. The pump. The fans?");
  assert.ok(!said.includes(QUESTION.explanation));
  // One utterance per sentence in narration.ts: prompt plus three choices.
  assert.equal(said.split(/(?<=[.!?])\s+/).length, 4);
});

test("the spoken answer is the verdict then the explanation", () => {
  assert.equal(spokenAnswer(QUESTION, 1), "Right. Liquid moves before silicon gets power.");
  assert.equal(spokenAnswer(QUESTION, 0), "Not quite. Liquid moves before silicon gets power.");
});
