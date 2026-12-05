// The speech channel against a stand-in for the browser's speechSynthesis.
// What matters to the tour clock: one utterance per sentence, and onDone
// exactly once however the speech ends.
import { afterEach, beforeEach, test } from "node:test";
import assert from "node:assert/strict";
import { silence, speak, speechSupported } from "../src/components/tour/narration.ts";

class FakeUtterance {
  rate = 1;
  onend: (() => void) | null = null;
  onerror: (() => void) | null = null;
  text: string;
  constructor(text: string) {
    this.text = text;
  }
}

let spoken: FakeUtterance[] = [];
let log: string[] = [];
const g = globalThis as Record<string, unknown>;

function install(): void {
  spoken = [];
  log = [];
  const synth = {
    cancel: () => {
      log.push("cancel");
    },
    speak: (u: FakeUtterance) => {
      log.push("speak");
      spoken.push(u);
    },
  };
  g.window = { speechSynthesis: synth, SpeechSynthesisUtterance: FakeUtterance };
  g.SpeechSynthesisUtterance = FakeUtterance;
}

function uninstall(): void {
  delete g.window;
  delete g.SpeechSynthesisUtterance;
}

beforeEach(install);
afterEach(uninstall);

const counter = () => {
  const c = { n: 0, done: () => void (c.n += 1) };
  return c;
};

test("no speech synthesis: unsupported, and onDone fires at once so the tour is not held", () => {
  uninstall();
  assert.equal(speechSupported(), false);
  const c = counter();
  const cancel = speak("One. Two.", 1, c.done);
  assert.equal(c.n, 1);
  cancel(); // harmless
  assert.equal(c.n, 1);
  silence(); // harmless
});

test("a window without SpeechSynthesisUtterance is unsupported", () => {
  g.window = { speechSynthesis: {} };
  assert.equal(speechSupported(), false);
});

test("one utterance per sentence, in order", () => {
  assert.equal(speechSupported(), true);
  speak("The pump starts first. Is the loop full? It is! Then the busbar goes live", 1, () => {});
  assert.deepEqual(
    spoken.map((u) => u.text),
    ["The pump starts first.", "Is the loop full?", "It is!", "Then the busbar goes live"],
  );
});

test("a decimal point or a version number does not end a sentence", () => {
  speak("The loop carries 1.5 kW at 0.5 K/kW. OneFS 9.10 stripes it.", 1, () => {});
  assert.deepEqual(spoken.map((u) => u.text), ["The loop carries 1.5 kW at 0.5 K/kW.", "OneFS 9.10 stripes it."]);
});

test("newlines and repeated spaces between sentences split once and leave no empty utterance", () => {
  speak("First.\n\nSecond.   Third.  ", 1, () => {});
  assert.deepEqual(spoken.map((u) => u.text), ["First.", "Second.", "Third."]);
});

test("nothing to say: nothing is queued and onDone fires", () => {
  for (const text of ["", "   ", "\n"]) {
    install();
    const c = counter();
    speak(text, 1, c.done);
    assert.equal(spoken.length, 0);
    assert.equal(c.n, 1);
  }
});

test("speaking replaces whatever was being said", () => {
  speak("One. Two.", 1, () => {});
  assert.deepEqual(log, ["cancel", "speak", "speak"]);
});

test("the rate is clamped to what browsers accept", () => {
  for (const [asked, used] of [[0.1, 0.5], [0.75, 0.75], [1, 1], [2, 2], [5, 2]]) {
    install();
    speak("One. Two.", asked, () => {});
    assert.deepEqual(spoken.map((u) => u.rate), [used, used]);
  }
});

test("onDone waits for the last sentence, then fires once", () => {
  const c = counter();
  speak("One. Two. Three.", 1, c.done);
  assert.equal(spoken[0].onend, null);
  assert.equal(spoken[1].onend, null);
  assert.equal(c.n, 0);
  spoken[2].onend!();
  assert.equal(c.n, 1);
  spoken[2].onend!();
  spoken[0].onerror!();
  assert.equal(c.n, 1);
});

test("an error on any sentence ends the narration once", () => {
  const c = counter();
  speak("One. Two. Three.", 1, c.done);
  spoken[0].onerror!();
  assert.equal(c.n, 1);
  spoken[2].onend!();
  assert.equal(c.n, 1);
});

test("cancel stops the voice, detaches the handlers and reports done once", () => {
  const c = counter();
  const cancel = speak("One. Two.", 1, c.done);
  log.length = 0;
  cancel();
  assert.deepEqual(log, ["cancel"]);
  assert.equal(c.n, 1);
  for (const u of spoken) {
    assert.equal(u.onend, null);
    assert.equal(u.onerror, null);
  }
  cancel();
  assert.equal(c.n, 1);
});

test("cancel after the narration ended does not report done again", () => {
  const c = counter();
  const cancel = speak("One.", 1, c.done);
  spoken[0].onend!();
  cancel();
  assert.equal(c.n, 1);
});

test("silence cancels the browser's queue", () => {
  silence();
  assert.deepEqual(log, ["cancel"]);
});
