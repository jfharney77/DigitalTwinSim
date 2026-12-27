// DCI-306: the address cards on ChassisView. Run with `npm test`
// (node --test). The traces, the address book and the map are saved from the
// engine and kept current by backend/tests/test_addresses.py.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import {
  cardFor,
  cardWords,
  cardsFor,
  ghostFor,
  shortAddress,
  tieRows,
  tieTargets,
} from "../src/addressCard.ts";
import type { AddressBook, SlotsState } from "../src/addressCard.ts";

type Step = SlotsState & { step: number; phase: string; slotStates: string[] };
type Region = { id: string; kind: string; x: number; y: number; w: number; h: number };
const fx = JSON.parse(
  readFileSync(new URL("./fixtures/addresses.json", import.meta.url), "utf8"),
) as { addresses: AddressBook; traces: Record<string, Step[]>; regions: Region[] };
const book = fx.addresses;
const BASE = fx.traces.replacement;
const on = (scenario: string, i: number) => book.profileOnSled[scenario][i];
const at = (phase: string) => BASE.findIndex((s) => s.phase === phase);
const texts = (ls: { text: string }[]) => ls.map((l) => l.text);
const looks = (ls: { look: string }[]) => [...new Set(ls.map((l) => l.look))];

test("every slot's card shows the same four strings on every step of every scenario", () => {
  for (const [id, trace] of Object.entries(fx.traces)) {
    for (const s of trace) {
      for (let slot = 1; slot <= 4; slot++) {
        assert.deepEqual(texts(cardFor(slot, s, book)), texts(cardFor(slot, trace[0], book)), `${id} ${s.step}`);
        assert.deepEqual(texts(cardFor(slot, s, book)), book.reserved[slot - 1]);
      }
    }
  }
  assert.deepEqual(texts(cardFor(3, BASE[0], book)), [
    "02:4d:58:00:03:01", "02:4d:58:00:03:02",
    "20:00:02:4d:58:00:03:01", "20:00:02:4d:58:00:03:02",
  ]);
  assert.deepEqual(cardFor(3, BASE[0], book).map((l) => [l.role, l.port]), [
    ["vmac", 1], ["vmac", 2], ["vwwpn", 1], ["vwwpn", 2],
  ]);
});

test("slot 3 at the empty step: four held lines, no ghost", () => {
  const i = at("pulled");
  assert.equal(BASE[i].slotStates[2], "empty");
  assert.deepEqual(looks(cardFor(3, BASE[i], book)), ["held"]);
  assert.deepEqual(ghostFor(3, BASE[i], book, on("replacement", i)), []);
});

test("seated, not yet deployed: four held lines and four ghost lines from the new sled", () => {
  for (const phase of ["inserted", "inventory", "deploy"]) {
    const i = at(phase);
    assert.deepEqual(looks(cardFor(3, BASE[i], book)), ["held"], phase);
    const ghost = ghostFor(3, BASE[i], book, on("replacement", i));
    assert.deepEqual(texts(ghost), [
      "f4:02:70:06:46:01", "f4:02:70:06:46:02",
      "20:01:f4:02:70:06:46:01", "20:01:f4:02:70:06:46:02",
    ], phase);
    assert.deepEqual(looks(ghost), ["factory-ghost"]);
  }
});

test("slot 3 is hollow from the fault to the deploy and solid again from the login", () => {
  const held = BASE.map((s) => cardsFor(s, book, on("replacement", s.step))[2].held);
  assert.deepEqual(held, [false, true, true, true, true, true, false, false, false]);
  const boot = at("boot");
  assert.deepEqual(cardFor(3, BASE[boot], book), cardFor(3, BASE[0], book));
});

test("the ghost shows only between seating MXB2077 and the deploy completing", () => {
  const ghosted = BASE.map((s) => cardsFor(s, book, on("replacement", s.step)).map((c) => c.ghostTag));
  assert.deepEqual(
    ghosted.map((g) => g[2]),
    [null, null, null, "MXB2077", "MXB2077", "MXB2077", null, null, null],
  );
  for (const g of ghosted) assert.deepEqual([g[0], g[1], g[3]], [null, null, null]);
});

test("slots 1, 2 and 4 never change look in the replacement", () => {
  for (const s of BASE) {
    for (const slot of [1, 2, 4]) {
      assert.deepEqual(looks(cardFor(slot, s, book)), ["presented"], `step ${s.step} slot ${slot}`);
    }
  }
});

test("test by swapping: the borrowed sled is ghosted in whichever bay has not deployed to it", () => {
  const swap = fx.traces["test-by-swapping"];
  const ghosts = swap.map((s) => cardsFor(s, book, on("test-by-swapping", s.step)).map((c) => c.ghostTag));
  assert.deepEqual(ghosts.map((g) => g[2]), [
    null, null, null, null, "MXA1004", "MXA1004", null, null, null, null, null, "MXB2077", null,
  ]);
  assert.deepEqual(ghosts.map((g) => g[3]), [
    null, null, null, null, null, null, null, null, null, "MXA1004", null, null, null,
  ]);
  // Its ghost is its own addresses, whichever bay it sits in.
  const inBay3 = cardsFor(swap[4], book, on("test-by-swapping", 4))[2].ghost;
  const inBay4 = cardsFor(swap[9], book, on("test-by-swapping", 9))[3].ghost;
  assert.deepEqual(texts(inBay3), texts(inBay4));
  assert.deepEqual(texts(inBay3), book.factory.MXA1004);
});

test("a ghost never shares a string with any slot's card", () => {
  const pool = new Set(book.reserved.flat());
  for (const list of Object.values(book.factory)) for (const a of list) assert.ok(!pool.has(a));
});

test("the short form keeps what tells the addresses apart", () => {
  assert.equal(shortAddress("02:4d:58:00:03:01"), "02:4d:58…03:01");
  assert.equal(shortAddress("20:00:02:4d:58:00:03:02"), "20:00:02…03:02");
  assert.equal(shortAddress("f4:02:70:06:46:01"), "f4:02:70…46:01");
  const all = [...book.reserved.flat(), ...Object.values(book.factory).flat()];
  for (const role of ["mac", "wwpn"]) {
    const mine = all.filter((a) => (a.split(":").length === 6) === (role === "mac"));
    assert.equal(new Set(mine.map(shortAddress)).size, mine.length, role);
  }
});

test("the words a screen reader hears", () => {
  const i = at("pulled");
  const card = cardsFor(BASE[i], book, on("replacement", i))[2];
  assert.ok(cardWords(card).startsWith("slot 3 addresses, held by the slot: 02:4d:58:00:03:01"));
  const j = at("inserted");
  assert.match(cardWords(cardsFor(BASE[j], book, on("replacement", j))[2]), /sled MXB2077's own addresses, not used: f4:02:70:06:46:01/);
  assert.ok(cardWords(cardsFor(BASE[0], book, on("replacement", 0))[0]).startsWith("slot 1 addresses, presented to the fabrics"));
});

test("ties end on Fabric A and Fabric C and miss the modules' labels", () => {
  const t = tieTargets(fx.regions);
  assert.deepEqual(t.vmac.map((r) => r.id), ["iom-a1", "iom-a2"]);
  assert.deepEqual(t.vwwpn.map((r) => r.id), ["iom-c1", "iom-c2"]);
  const mid = t.vmac[0].y + t.vmac[0].h / 2;
  for (let slot = 1; slot <= 4; slot++) {
    const sled = fx.regions.find((r) => r.id === `sled-s${slot}`)!;
    const rows = tieRows(sled, t.vmac);
    assert.equal(rows.length, 2);
    for (const y of rows) {
      assert.ok(y > sled.y && y < sled.y + sled.h, `slot ${slot} inside its lane`);
      // A module's rotated label is at most 11 map units long, centred.
      assert.ok(Math.abs(y - mid) > 5.6, `slot ${slot} tie at ${y} clear of the label`);
    }
  }
});
