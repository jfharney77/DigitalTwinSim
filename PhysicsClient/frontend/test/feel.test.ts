// DCI-064 and DCI-105: the loudness wording and the feels-like labels,
// checked without a DOM against frames saved from the engine
// (backend/tests/test_feel_fixture.py keeps the file current).
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import {
  SKIN_CAP_C,
  fanAloneDba,
  feelsC,
  feelsPhrase,
  governedC,
  loudnessPhrase,
  loudnessRatio,
  skinZoneLabel,
} from "../src/feel.ts";
import type { SimState } from "../src/types.ts";

const FX = JSON.parse(
  readFileSync(new URL("./fixtures/feel-frames.json", import.meta.url), "utf8"),
) as { roomDba: number; skinCapC: number; frames: Record<string, SimState[]> };
const F = FX.frames;
const ROOM = FX.roomDba;

test("the cap the page prints is the engine's", () => {
  assert.equal(SKIN_CAP_C, FX.skinCapC);
});

test("10 dB above the room is twice as loud, 20 dB four times", () => {
  assert.equal(loudnessRatio(30, 20), 2);
  assert.equal(loudnessRatio(40, 20), 4);
  assert.equal(loudnessRatio(20, 20), 1);
});

test("the loudness phrase names the rule of thumb and never claims less than the room", () => {
  // Balanced gaming, 37.1 dB(A) in a 20 dB(A) room.
  const loud = loudnessPhrase(F["quiet-cost"][1].noiseDba, ROOM);
  assert.equal(loud, "about 3.3× as loud as the room, by the 10 dB rule of thumb");
  // Quiet mode, 32.4 dB(A).
  assert.match(loudnessPhrase(F["quiet-cost"][2].noiseDba, ROOM), /^about 2\.4× as loud/);
  // The fan floor: 21.8 dB(A), 1.8 dB over the room.
  assert.match(loudnessPhrase(F["default"][0].noiseDba, ROOM), /^about 1\.1× as loud/);
  // A machine that is off reads the room.
  assert.equal(loudnessPhrase(F["dark"][0].noiseDba, ROOM), "the room alone");
  assert.equal(loudnessPhrase(20.4, 20), "barely above the room");
  // The same fan in an open office is hardly above it.
  assert.equal(loudnessPhrase(35.1, 35), "barely above the room");
});

test("taking the room back out recovers the fan-law level", () => {
  // 20% speed: 52 + 50·log10(0.2) = 17.05 dB(A); the trace rounds the sum to 21.8.
  const fan = fanAloneDba(F["default"][0].noiseDba, ROOM);
  assert.ok(fan !== null && Math.abs(fan - 17.05) < 0.4, String(fan));
  // 50.1%: 52 + 50·log10(0.501) = 36.99.
  const mid = fanAloneDba(F["quiet-cost"][1].noiseDba, ROOM);
  assert.ok(mid !== null && Math.abs(mid - 36.99) < 0.1, String(mid));
  assert.equal(fanAloneDba(20, 20), null);
});

test("no material stated: no feels-like number, and the label says why", () => {
  const s = F["default"][1];
  assert.equal(feelsC(s), null);
  assert.equal(skinZoneLabel(s), "surface 43° · shell material not stated");
  assert.equal(feelsPhrase(s), "material not stated");
  assert.equal(governedC(s, "contact"), s.skinTempC);
});

test("the same surface feels different on aluminium and on ABS", () => {
  const al = F["aluminium"][1];
  const abs = F["abs"][0];
  assert.equal(al.t, abs.t);
  assert.equal(al.skinTempC, abs.skinTempC);
  assert.equal(skinZoneLabel(al), "surface 47° · feels 46° to a short touch");
  assert.equal(skinZoneLabel(abs), "surface 47° · feels 37° to a short touch");
  assert.equal(feelsPhrase(abs), "37.1 °C, short touch of the palm rest");
});

test("in contact mode the cap reads what the hand feels, in surface mode the surface", () => {
  const before = F["aluminium"][0];
  const at = F["aluminium"][1];
  assert.ok(governedC(before, "contact") <= SKIN_CAP_C && before.plState !== "skin-limited");
  assert.ok(governedC(at, "contact") > SKIN_CAP_C && at.plState === "skin-limited");
  assert.equal(governedC(at, "surface"), at.skinTempC);
  // ABS at 49.5 °C on the thermometer is nowhere near the cap to the hand.
  const end = F["abs"][1];
  assert.ok(end.skinTempC > SKIN_CAP_C + 3 && governedC(end, "contact") < SKIN_CAP_C - 8);
  assert.notEqual(end.plState, "skin-limited");
});

test("on a lap the long-contact value is used, whatever the shell", () => {
  const s = F["abs-on-lap"][0];
  assert.ok(s.onLap);
  assert.equal(feelsC(s), s.skinTempC);
  assert.equal(governedC(s, "contact"), s.skinTempC);
  assert.equal(skinZoneLabel(s), "surface 45° · on a lap it feels the same, 45°");
  assert.equal(feelsPhrase(s), "44.8 °C, long contact on a lap");
});
