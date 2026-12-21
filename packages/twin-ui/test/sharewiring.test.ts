// DCI-080, per app: a link is the app's whole `scenario` object, so opening
// one must load every field that object is built from. This reads each
// scenario app's App.tsx and checks that every state the `scenario` memo
// depends on has its setter called where a link is applied (the lab-start
// loader the apply reuses, or the apply itself). A field added to the request
// later, without a line here, fails this test instead of silently dropping
// out of shared links. An app may instead share a `body`: the scenario plus an
// opt-in extra (PhysicsDataDomain's cleaning policy, DCI-294). Then every state
// `body` adds must be loaded too, and its `run` must go through `simulate`.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync, readdirSync, existsSync } from "node:fs";

const REPO = new URL("../../../", import.meta.url);
const APPS = [
  ...readdirSync(REPO).filter((d) => d.startsWith("Physics") && existsSync(new URL(`${d}/frontend/src/App.tsx`, REPO))),
  "DellPowerEdgeR760Thermal",
].sort();

function between(src: string, start: RegExp, end: string): string {
  const m = start.exec(src);
  assert.ok(m, `no match for ${start}`);
  const stop = src.indexOf(end, m.index + m[0].length);
  assert.ok(stop > 0, `no end after ${start}`);
  return src.slice(m.index, stop + end.length);
}

test("there are seventeen scenario apps, each mounting the tools and the hook", () => {
  assert.equal(APPS.length, 17);
  for (const app of APPS) {
    const src = readFileSync(new URL(`${app}/frontend/src/App.tsx`, REPO), "utf8");
    assert.match(src, /import \{ RunTools, useSharedRun \} from "@twinsim\/twin-ui";/, app);
    assert.ok(src.includes(`twin="${app}"`), `${app}: RunTools twin name`);
    assert.match(src, /scenario=\{(scenario|body)\}\s+trace=\{(trace|csvTrace)\}\s+cursor=\{cursor\}/, app);
    if (/scenario=\{body\}/.test(src)) {
      assert.match(src, /validate: run,/, `${app}: a link must go through the app's own run`);
      assert.match(between(src, /const run = useCallback\(/, "\n  );"), /: simulate\(b\)/, app);
    } else {
      assert.match(src, /validate: simulate,/, `${app}: a link must go through the app's own simulate`);
    }
  }
});

for (const app of APPS) {
  test(`${app}: opening a link loads every field of the request`, () => {
    const src = readFileSync(new URL(`${app}/frontend/src/App.tsx`, REPO), "utf8");
    const memo = between(src, /const scenario: Scenario = useMemo\(/, "\n  );");
    const deps = /\[([^\]]*)\],?\s*\)\s*;?\s*$/.exec(memo.replace(/\n  \);$/, ")"));
    assert.ok(deps, `${app}: scenario memo dependencies`);
    const names = deps[1].split(",").map((s) => s.trim()).filter(Boolean);
    assert.ok(names.length >= 3, `${app}: ${names}`);
    if (/scenario=\{body\}/.test(src)) {
      const bodyMemo = between(src, /const body: \w+ = useMemo\(/, "\n  );");
      const extra = /\[([^\]]*)\],?\s*\)\s*;?\s*$/.exec(bodyMemo);
      assert.ok(extra, `${app}: body memo dependencies`);
      const added = extra[1].split(",").map((s) => s.trim()).filter(Boolean);
      assert.ok(added.includes("scenario"), `${app}: body is built from scenario`);
      // Read from the link itself: the lab loader may only clear it.
      const linked = between(src, /const shared = useSharedRun<\w*Scenario>\(\{/, "\n  });");
      for (const n of added.filter((x) => x !== "scenario")) {
        const call = `set${n[0].toUpperCase()}${n.slice(1)}(body.${n}`;
        assert.ok(linked.includes(call), `${app}: ${call}…) is not called when a link is applied`);
      }
    }
    const loader = between(src, /const loadLabStart = useCallback\(\(lab: Lab\) => \{/, "\n  }, []);");
    const apply = between(src, /const shared = useSharedRun<\w*Scenario>\(\{/, "\n  });");
    assert.match(apply, /loadLabStart\(\{ start: body \} as Lab\);/, app);
    // Never into a lab: the panel is closed and no lab stays selected.
    assert.match(apply, /setLabsOpen\(false\);\s+setActiveLabId\(null\);/, app);
    for (const name of names) {
      const setter = `set${name[0].toUpperCase()}${name.slice(1)}(`;
      assert.ok(loader.includes(setter) || apply.includes(setter), `${app}: ${setter}…) is not called when a link is applied`);
    }
  });
}
