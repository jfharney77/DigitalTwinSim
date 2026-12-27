// DCI-059: the first answer to each tour question, kept per browser.
import { test } from "node:test";
import assert from "node:assert/strict";
import {
  TOUR_ANSWERS_KEY,
  answerKey,
  answerList,
  answersFile,
  fnv1a,
  makeAnswer,
  qhash,
  recordFirstAnswer,
  storageAnswerStore,
  twinFromLocation,
} from "../src/components/tour/tourAnswers.ts";
import type { TourAnswerMap, TourAnswerStore } from "../src/components/tour/tourAnswers.ts";

const QUESTION = {
  prompt: "Which node must hold the write before it is acknowledged?",
  choices: [
    { text: "Only the node that received it", correct: false },
    { text: "Both nodes", correct: true },
  ],
  explanation: "The acknowledgement waits for the mirror.",
};

function memory(): TourAnswerStore & { all: TourAnswerMap } {
  const box = { all: {} as TourAnswerMap };
  return {
    get all() {
      return box.all;
    },
    read: () => box.all,
    write: (all) => void (box.all = all),
  };
}

/** A Storage stand-in: a plain map, or one that throws on every call. */
function fakeStorage(throws = false): Storage {
  const m = new Map<string, string>();
  const fail = () => {
    throw new Error("SecurityError: storage is blocked");
  };
  return {
    get length() {
      return m.size;
    },
    clear: () => (throws ? fail() : m.clear()),
    getItem: (k: string) => (throws ? fail() : m.get(k) ?? null),
    key: (i: number) => [...m.keys()][i] ?? null,
    removeItem: (k: string) => (throws ? fail() : void m.delete(k)),
    setItem: (k: string, v: string) => (throws ? fail() : void m.set(k, v)),
  } as Storage;
}

test("fnv1a is the standard 32-bit FNV-1a", () => {
  assert.equal(fnv1a(""), "811c9dc5");
  assert.equal(fnv1a("a"), "e40c292c");
  assert.equal(fnv1a("foobar"), "bf9cf968");
});

test("an entry names the twin, tour, step, question, choice and day, and nothing else", () => {
  const e = makeAnswer("DellPowerStore", "powerstore-tour", "mirrored-ack", QUESTION, 0, "2026-12-10T14:03:00Z");
  assert.deepEqual(e, {
    twin: "DellPowerStore", tourId: "powerstore-tour", stepId: "mirrored-ack", qhash: qhash(QUESTION),
    choice: 0, correct: false, at: "2026-12-10",
    prompt: QUESTION.prompt, choices: ["Only the node that received it", "Both nodes"], key: 1,
  });
  assert.equal(answerKey(e), `DellPowerStore/powerstore-tour/mirrored-ack@${qhash(QUESTION)}`);
  assert.equal(makeAnswer("T", "t", "s", QUESTION, 1, "2026-12-10").correct, true);
});

test("the first answer wins: a second answer to the same question is not written", () => {
  const store = memory();
  const first = makeAnswer("T", "t", "s", QUESTION, 0, "2026-12-10");
  const second = makeAnswer("T", "t", "s", QUESTION, 1, "2026-12-11");
  assert.equal(recordFirstAnswer(store, first), true);
  assert.equal(recordFirstAnswer(store, second), false);
  assert.deepEqual(answerList(store.all), [first]);
});

test("an edited question gets a new key, so its answers do not mix with the old", () => {
  const store = memory();
  const edited = { ...QUESTION, choices: [QUESTION.choices[0], { text: "Both nodes, mirrored", correct: true }] };
  const reworded = { ...QUESTION, prompt: QUESTION.prompt.replace("must", "has to") };
  const reordered = { ...QUESTION, choices: [QUESTION.choices[1], QUESTION.choices[0]] };
  const explained = { ...QUESTION, explanation: "Another explanation." };
  assert.notEqual(qhash(edited), qhash(QUESTION));
  assert.notEqual(qhash(reworded), qhash(QUESTION));
  assert.notEqual(qhash(reordered), qhash(QUESTION));
  assert.equal(qhash(explained), qhash(QUESTION), "the explanation is not part of the question asked");
  recordFirstAnswer(store, makeAnswer("T", "t", "s", QUESTION, 0, "2026-12-10"));
  assert.equal(recordFirstAnswer(store, makeAnswer("T", "t", "s", edited, 1, "2026-12-11")), true);
  assert.equal(Object.keys(store.all).length, 2);
});

test("the same step in two twins is two questions", () => {
  const store = memory();
  recordFirstAnswer(store, makeAnswer("A", "t", "s", QUESTION, 0, "2026-12-10"));
  assert.equal(recordFirstAnswer(store, makeAnswer("B", "t", "s", QUESTION, 0, "2026-12-10")), true);
});

test("localStorage round trip under the shared key", () => {
  const storage = fakeStorage();
  const store = storageAnswerStore(storage);
  const e = makeAnswer("T", "t", "s", QUESTION, 1, "2026-12-10");
  assert.equal(recordFirstAnswer(store, e), true);
  assert.deepEqual(JSON.parse(storage.getItem(TOUR_ANSWERS_KEY)!), { [answerKey(e)]: e });
  assert.deepEqual(storageAnswerStore(storage).read(), { [answerKey(e)]: e });
});

test("a throwing or absent storage changes nothing and throws nothing", () => {
  const e = makeAnswer("T", "t", "s", QUESTION, 1, "2026-12-10");
  for (const storage of [fakeStorage(true), null]) {
    const store = storageAnswerStore(storage);
    assert.deepEqual(store.read(), {});
    assert.doesNotThrow(() => recordFirstAnswer(store, e));
  }
  const raw: TourAnswerStore = {
    read: () => {
      throw new Error("blocked");
    },
    write: () => {
      throw new Error("blocked");
    },
  };
  assert.equal(recordFirstAnswer(raw, e), false);
  const writeFails: TourAnswerStore = { read: () => ({}), write: () => { throw new Error("full"); } };
  assert.equal(recordFirstAnswer(writeFails, e), false);
});

test("garbage in storage reads as empty", () => {
  const storage = fakeStorage();
  for (const junk of ["not json", "[1,2]", "null", "7"]) {
    storage.setItem(TOUR_ANSWERS_KEY, junk);
    assert.deepEqual(storageAnswerStore(storage).read(), {});
  }
});

test("the saved file carries the entries sorted by key", () => {
  const store = memory();
  const b = makeAnswer("B", "t", "s", QUESTION, 0, "2026-12-10");
  const a = makeAnswer("A", "t", "s", QUESTION, 1, "2026-12-10");
  recordFirstAnswer(store, b);
  recordFirstAnswer(store, a);
  const file = JSON.parse(answersFile(store.all, "2026-12-10"));
  assert.deepEqual(file, { format: "twinsim-tour-answers", formatVersion: 1, savedAt: "2026-12-10", tourAnswers: [a, b] });
});

test("the twin is the hosted directory, or host:port in development", () => {
  assert.equal(twinFromLocation("https://x.gitlab.io/DigitalTwinSim/DellPowerStore/#tour", true), "DellPowerStore");
  assert.equal(twinFromLocation("https://twins.test/site/NvidiaMIG/index.html#tour/x", true), "NvidiaMIG");
  assert.equal(twinFromLocation("http://localhost:5175/#tour", false), "localhost:5175");
  assert.equal(twinFromLocation("not a url", false), "unknown");
});
