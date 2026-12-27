// DCI-356: the one question and the four pipes. The fixtures are kept equal
// to the backend by backend/tests/test_stripe_fixtures.py.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import {
  DELL_READ_LINE_GBPS,
  DELL_READ_LINE_TB_PER_S,
  describeStripes,
  flowDirection,
  flowHopsFor,
  gbpsText,
  metadataTag,
  pipeWidth,
  pipes,
  questionToken,
  sumBar,
} from "../src/stripeGlyphs.ts";
import type { DataState, PlatformAnatomy, PlatformRegion } from "../src/types.ts";

const fixture = (name: string) =>
  JSON.parse(readFileSync(new URL(`./fixtures/${name}.json`, import.meta.url), "utf8"));
const anatomy = fixture("anatomy") as PlatformAnatomy;
const trace = fixture("trace") as DataState[];
const at = (phase: string) => trace.find((s) => s.phase === phase)!;
const region = (id: string) => anatomy.regions.find((r) => r.id === id) as PlatformRegion;
const PHASES = ["idle", "mount", "layout", "stripe", "feed", "checkpoint", "tier", "steady"];

test("no pipe before bulk data moves, four on every bulk step", () => {
  assert.deepEqual(
    PHASES.map((p) => pipes(at(p), anatomy).length),
    [0, 0, 0, 4, 4, 4, 4, 4],
  );
  assert.deepEqual(pipes(null, anatomy), []);
});

test("each pipe is the throughput over the servers streaming", () => {
  const share = (p: string) => pipes(at(p), anatomy).map((x) => x.widthGbps);
  assert.deepEqual(share("stripe"), [3000, 3000, 3000, 3000]);
  assert.deepEqual(share("feed"), [12000, 12000, 12000, 12000]);
  assert.deepEqual(share("checkpoint"), [9000, 9000, 9000, 9000]);
  assert.deepEqual(share("tier"), [2000, 2000, 2000, 2000]);
  assert.deepEqual(share("steady"), [12000, 12000, 12000, 12000]);
  for (const p of PHASES.slice(3)) {
    const sum = pipes(at(p), anatomy).reduce((a, x) => a + x.widthGbps, 0);
    assert.equal(sum, at(p).throughputGbps, p);
  }
});

test("width is linear in the share, with a floor that keeps thin pipes visible", () => {
  assert.equal(pipeWidth(12000), 2.4);
  assert.ok(Math.abs(pipeWidth(9000) - 1.8) < 1e-12);
  assert.ok(Math.abs(pipeWidth(3000) - 0.6) < 1e-12);
  assert.ok(Math.abs(pipeWidth(2000) - 0.4) < 1e-12);
  assert.equal(pipeWidth(100), 0.3);
  const feed = pipes(at("feed"), anatomy)[0].width;
  const checkpoint = pipes(at("checkpoint"), anatomy)[0].width;
  assert.ok(Math.abs(checkpoint / feed - 0.75) < 1e-12);
});

test("only the checkpoint writes, and only tiering goes to the object engine", () => {
  assert.deepEqual(
    PHASES.map((p) => flowDirection(p as DataState["phase"])),
    [null, null, null, "read", "read", "write", "tier", "read"],
  );
  const clients = region("clients");
  const object = region("protocol-object");
  const inside = ([x, y]: [number, number], r: PlatformRegion) =>
    x > r.x && x < r.x + r.w && y > r.y && y < r.y + r.h;
  for (const p of ["stripe", "feed", "steady"]) {
    for (const pipe of pipes(at(p), anatomy)) {
      assert.ok(inside(pipe.points[0], region(pipe.server)), "a read starts in its server");
      assert.ok(inside(pipe.points.at(-1)!, clients), "and ends in the clients");
    }
  }
  for (const pipe of pipes(at("checkpoint"), anatomy)) {
    assert.ok(inside(pipe.points[0], clients), "a write starts in the clients");
    assert.ok(inside(pipe.points.at(-1)!, region(pipe.server)), "and ends in its server");
  }
  for (const pipe of pipes(at("tier"), anatomy)) {
    assert.ok(inside(pipe.points[0], region(pipe.server)));
    assert.ok(inside(pipe.points.at(-1)!, object), "tiering ends in the object engine");
  }
});

// Every segment is horizontal or vertical or the short slant into the
// fan-out, so a bounding box per segment is enough for these checks.
function segments(points: [number, number][]) {
  return points.slice(1).map((b, i) => ({ a: points[i], b }));
}

test("no pipe, at its full width, touches the metadata server", () => {
  const m = region("metadata");
  for (const p of PHASES) {
    for (const pipe of pipes(at(p), anatomy)) {
      for (const [, y] of pipe.points) {
        assert.ok(y - pipe.width / 2 > m.y + m.h, `${p} ${pipe.server}`);
      }
    }
  }
});

test("pipes on one step do not overlap, and tiered pipes never cross", () => {
  for (const p of ["stripe", "feed", "checkpoint", "steady"]) {
    const ys = pipes(at(p), anatomy).map((x) => ({ y: x.points.at(-1)![1], w: x.width }));
    const ends = pipes(at(p), anatomy).map((x) =>
      x.direction === "write" ? x.points[0][1] : x.points.at(-1)![1],
    );
    for (let i = 1; i < ends.length; i++) {
      assert.ok(ends[i] - ends[i - 1] >= ys[i].w, `${p}: rows ${i - 1} and ${i} overlap`);
    }
  }
  const tier = pipes(at("tier"), anatomy);
  for (let i = 0; i < tier.length; i++) {
    for (let j = i + 1; j < tier.length; j++) {
      for (const s of segments(tier[i].points)) {
        for (const t of segments(tier[j].points)) {
          const sv = s.a[0] === s.b[0];
          const tv = t.a[0] === t.b[0];
          if (sv === tv) continue; // parallel runs sit in their own lanes
          const [v, h] = sv ? [s, t] : [t, s];
          if (h.a[1] !== h.b[1]) continue; // the slant stays inside the fan-out
          const x = v.a[0];
          const y = h.a[1];
          const within = (q: number, a: number, b: number) =>
            q > Math.min(a, b) && q < Math.max(a, b);
          assert.ok(
            !(within(x, h.a[0], h.b[0]) && within(y, v.a[1], v.b[1])),
            `tier pipes ${i} and ${j} cross`,
          );
        }
      }
    }
  }
});

test("the pipes run along the flow hops the backend serves", () => {
  const hops = anatomy.flowPaths!;
  for (const pipe of pipes(at("feed"), anatomy)) {
    const n = pipe.server.replace("data-", "");
    const stripe = hops.find((h) => h.id === `stripe-${n}`)!;
    const clients = hops.find((h) => h.id === `clients-${n}`)!;
    assert.deepEqual(pipe.points[0], stripe.points[0]);
    assert.deepEqual(pipe.points[1], stripe.points[1]);
    assert.deepEqual(pipe.points[2], clients.points[1]);
  }
});

test("the question travels on the layout step only, and the badge stays", () => {
  assert.deepEqual(
    PHASES.map((p) => questionToken(at(p), anatomy)!.travelling),
    [false, false, true, false, false, false, false, false],
  );
  assert.deepEqual(
    PHASES.map((p) => questionToken(at(p), anatomy)!.badge),
    PHASES.map((p) => at(p).layoutHeld),
  );
  assert.deepEqual(
    PHASES.map((p) => questionToken(at(p), anatomy)!.badge),
    [false, false, true, true, true, true, true, true],
  );
  const token = questionToken(at("layout"), anatomy)!;
  const m = region("metadata");
  const c = region("clients");
  const [x0, y0] = token.path[0];
  const [x1, y1] = token.path.at(-1)!;
  assert.ok(x0 > c.x && x0 < c.x + c.w && y0 > c.y && y0 < c.y + c.h);
  assert.ok(x1 > m.x && x1 < m.x + m.w && y1 > m.y && y1 < m.y + m.h);
  // The badge sits between the first two pipes, clear of both.
  const rows = pipes(at("feed"), anatomy).map((p) => p.points.at(-1)![1]);
  assert.ok(token.restAt[1] - 2 > rows[0] + 1.2 && token.restAt[1] + 2 < rows[1] - 1.2);
});

test("the metadata server is tagged with no data on all five bulk steps", () => {
  assert.deepEqual(
    PHASES.map((p) => metadataTag(at(p))),
    [null, null, null, ...Array(5).fill("0 Gb/s of data")],
  );
});

test("the sum bar meets Dell's line on reads at 48,000 Gb/s and nowhere else", () => {
  assert.equal(DELL_READ_LINE_GBPS, 48000);
  assert.equal(DELL_READ_LINE_TB_PER_S, 6);
  assert.deepEqual(
    PHASES.map((p) => sumBar(at(p)).percent),
    [0, 0, 0, 25, 100, 75, 17, 100],
  );
  assert.deepEqual(
    PHASES.map((p) => sumBar(at(p)).meetsReadLine),
    [false, false, false, false, true, false, false, true],
  );
  // A write as large as the read line would still not "meet" a read claim.
  assert.equal(sumBar({ ...at("checkpoint"), throughputGbps: 48000 }).meetsReadLine, false);
  assert.equal(sumBar(null).percent, 0);
});

test("the flow markers follow the direction, or step aside", () => {
  const hops = anatomy.flowPaths!;
  assert.equal(flowHopsFor("read", hops), hops);
  assert.equal(flowHopsFor(null, hops), hops);
  // Tiering: every hop is still there, and none runs to the clients.
  const tierPipes = pipes(at("tier"), anatomy);
  const tiered = flowHopsFor("tier", hops, tierPipes)!;
  assert.deepEqual(tiered.map((h) => h.id), hops.map((h) => h.id));
  assert.equal(tiered[0].label, "File data (tiering to object drawn)");
  const clients = region("clients");
  const object = region("protocol-object");
  for (const h of tiered) {
    for (const [x, y] of h.points) {
      assert.ok(!(x > clients.x && x < clients.x + clients.w && y > clients.y && y < clients.y + clients.h), h.id);
    }
    if (h.id.startsWith("clients-")) {
      const [x, y] = h.points.at(-1)!;
      assert.ok(x > object.x && x < object.x + object.w && y > object.y && y < object.y + object.h, h.id);
      const pipe = tierPipes.find((p) => p.server === `data-${h.id.split("-")[1]}`)!;
      assert.deepEqual(h.points.at(-1), pipe.points.at(-1));
    }
    if (h.id.startsWith("media-") || h.id.startsWith("stripe-")) {
      assert.deepEqual(h.points, hops.find((o) => o.id === h.id)!.points);
    }
  }
  const back = flowHopsFor("write", hops)!;
  assert.equal(back.length, hops.length);
  assert.deepEqual(back[0].points, [...hops[0].points].reverse());
  assert.equal(back[0].label, "File data (write direction drawn)");
  assert.equal(hops[0].label, "File data (read direction drawn)");
});

test("the overlay says itself in words", () => {
  assert.equal(gbpsText(12000), "12,000 Gb/s");
  assert.equal(describeStripes(at("idle"), anatomy), "");
  assert.match(describeStripes(at("layout"), anatomy), /one question/);
  const feed = describeStripes(at("feed"), anatomy);
  assert.match(feed, /4 pipes, each 12,000 Gb\/s, run from the data servers to the GPU clients/);
  assert.match(feed, /equal share of the rack/);
  assert.match(feed, /0 Gb\/s of data/);
  assert.match(describeStripes(at("checkpoint"), anatomy), /each 9,000 Gb\/s, run from the GPU clients to the data servers/);
  assert.match(describeStripes(at("tier"), anatomy), /to the object engine/);
});
