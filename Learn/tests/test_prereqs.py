"""Tests for what a track skips (DCI-335): Learn/prereqs.js and its gates.

A track is an ordered subset of the course, so it can leave out a module a
later stop builds on. Two things are pinned here:

- **order**: no track may teach a module after a stop that builds on it;
- **the skipped table**: which prerequisites each track takes for granted,
  computed here in Python from course.js, pinned as a literal, and compared
  with what Learn/prereqs.js (the file the pages load, run under node)
  computes from the same course.

The rest covers the gate a reader meets: which skipped modules' questions
open a module, the cap of two, the tracks that only link, what the progress
store keeps, and that a record from before the field existed still loads.

Run with either:
    python3 Learn/tests/test_prereqs.py
    pytest -q Learn/tests/test_prereqs.py
"""

import json
import re
import shutil
import subprocess
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LEARN = ROOT / "Learn"
PREFIX = "window.COURSE = "
COURSE = "@course"

HARNESS = r"""
const fs = require("fs"), path = require("path");
const dir = process.argv[1];
const mods = { prereqs: require(path.join(dir, "prereqs.js")), progress: require(path.join(dir, "progress.js")) };
const text = fs.readFileSync(path.join(dir, "course.js"), "utf8");
const course = JSON.parse(text.slice(text.indexOf("window.COURSE = ") + 16).trim().replace(/;$/, ""));
const calls = JSON.parse(fs.readFileSync(0, "utf8"));
const arg = (a) => (a === "@course" ? course : a);
const out = calls.map(([mod, fn, args]) => {
  const r = mods[mod][fn](...args.map(arg));
  return r === undefined ? null : r;
});
process.stdout.write(JSON.stringify(out));
"""


def _node():
    node = shutil.which("node")
    if node is None:
        try:
            import pytest
        except ImportError:
            raise SystemExit("node is required to run Learn/prereqs.js")
        pytest.skip("node is required to run Learn/prereqs.js")
    return node


def calls(*batch):
    done = subprocess.run([_node(), "-e", HARNESS, str(LEARN)], input=json.dumps(batch),
                          capture_output=True, text=True)
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout)


def pre(fn, *args):
    return calls(["prereqs", fn, list(args)])[0]


def prog(fn, *args):
    return calls(["progress", fn, list(args)])[0]


@lru_cache(maxsize=None)
def _course_text():
    return (LEARN / "course.js").read_text()


def course():
    text = _course_text()
    return json.loads(text[text.index(PREFIX) + len(PREFIX):].rstrip()[:-1])


def tracks():
    return {t["id"]: t for t in course()["tracks"]}


def by_id():
    return {m["id"]: m for m in course()["modules"]}


# ---- the Python mirror: written from the definition, sharing no code with prereqs.js

def skipped(track):
    """{stop: [prerequisites the track does not include]} for one track."""
    ids = [s["module"] for s in track["steps"]]
    mods = by_id()
    out = {}
    for mid in ids:
        missing = [p for p in mods[mid]["prereqs"] if p not in ids]
        if missing:
            out[mid] = missing
    return out


def late(track):
    """{stop: [prerequisites the track includes only after the stop]}."""
    ids = [s["module"] for s in track["steps"]]
    mods = by_id()
    out = {}
    for at, mid in enumerate(ids):
        after = [p for p in mods[mid]["prereqs"] if p in ids and ids.index(p) > at]
        if after:
            out[mid] = after
    return out


# What each track takes for granted today. A change to a track's steps or to
# a module's prerequisites moves this table, and should move it on purpose:
# every row is a question some reader is now asked, or no longer asked.
SKIPPED = {
    "full": {},
    "ai-infrastructure": {"M4": ["M2", "M3"], "M5": ["M3"], "M7": ["M6"]},
    "storage-admin": {"M10": ["M2"], "M12": ["M4", "M5", "M8"]},
    "datacenter-facilities": {"M12": ["M7", "M8"]},
    "security": {"M9": ["M6"], "M10": ["M7"], "M8": ["M4", "M7"]},
    "operations": {"M7": ["M6"], "M9": ["M6"]},
    "executive-overview": {"M4": ["M2", "M3"], "M7": ["M6"], "M9": ["M6"], "M12": ["M5", "M8"]},
    "what-goes-wrong": {"M4": ["M3"], "M5": ["M3"], "M8": ["M7"], "M10": ["M7"]},
    "nvidia": {"N7": ["M8"], "N8": ["M4"]},
    "electives": {"N7": ["M8"], "N8": ["M4"]},
    "labs": {"M3": ["M2"], "M4": ["M2"], "M10": ["M2"], "M11": ["M1"]},
}


def test_no_track_puts_a_module_before_its_own_prerequisite():
    """Within a track, a module the track includes must come before every
    stop that builds on it. A track may leave a prerequisite out (the gate
    asks about it); it may not teach it afterwards."""
    problems = []
    for tid, t in tracks().items():
        for stop, after in late(t).items():
            problems.append(f"track {tid}: {stop} comes before its own prerequisite {', '.join(after)}")
    assert not problems, "\n".join(problems)


def test_the_order_test_would_catch_the_two_orderings_it_was_written_for():
    """The two orderings the course shipped with until DCI-335: Power and
    cooling read M5 before M4, Platform operations M10 before M7. Put back,
    each is reported, by the mirror and by prereqs.js."""
    t = tracks()
    was = {"datacenter-facilities": (["M2", "M3", "M5", "M4", "E1", "M12"], {"M5": ["M4"]}),
           "operations": (["M2", "M10", "M7", "M9"], {"M10": ["M7"]})}
    for tid, (order, want) in was.items():
        steps = {s["module"]: s for s in t[tid]["steps"]}
        assert sorted(steps) == sorted(order), f"{tid} no longer holds the same modules"
        old = dict(t[tid], steps=[steps[m] for m in order])
        assert late(old) == want
        assert {r["module"]: r["late"] for r in pre("latePrereqs", COURSE, old)} == want


def test_the_skipped_prerequisite_table_is_pinned():
    have = {tid: skipped(t) for tid, t in tracks().items()}
    assert have == SKIPPED, "the table of skipped prerequisites moved: update SKIPPED on purpose"
    # The catalog's own count: 26 skipped modules across 10 tracks, once per track.
    once = {tid: sorted({p for missing in row.values() for p in missing}) for tid, row in have.items()}
    assert sum(len(v) for v in once.values()) == 26
    assert sum(1 for v in once.values() if v) == 10


def test_prereqs_js_computes_the_same_table():
    """The page's own code, under node, against the Python mirror."""
    ts = list(tracks().values())
    got = calls(*[["prereqs", "skippedPrereqs", [COURSE, t]] for t in ts],
                *[["prereqs", "latePrereqs", [COURSE, t]] for t in ts],
                *[["prereqs", "assumed", [COURSE, t]] for t in ts])
    order = [m["id"] for m in course()["modules"]]
    for i, t in enumerate(ts):
        assert {r["module"]: r["missing"] for r in got[i]} == skipped(t), t["id"]
        assert [r["module"] for r in got[i]] == [s["module"] for s in t["steps"] if s["module"] in skipped(t)]
        assert got[len(ts) + i] == [], t["id"]
        want = sorted({p for missing in skipped(t).values() for p in missing}, key=order.index)
        assert [r["module"] for r in got[2 * len(ts) + i]] == want, t["id"]
        for r in got[2 * len(ts) + i]:
            assert r["neededBy"] == [s for s, missing in skipped(t).items() if r["module"] in missing]


def test_the_short_version_opens_m4_with_m2_and_m3():
    """The acceptance case: a decision maker meets M4 with no M2 or M3."""
    t = tracks()["executive-overview"]
    assert pre("gatesFor", COURSE, t, "M4") == {"ask": ["M2", "M3"], "link": []}
    assert pre("gatesFor", COURSE, t, "M1") == {"ask": [], "link": []}


def test_a_module_opens_with_at_most_two_questions():
    """Where a stop skips three prerequisites, the two closest to it in the
    prerequisite graph are asked and the third stays a link. Storage's M12
    skips M4, M5 and M8; M5 and M8 both rest on M4, so M4 is the one left."""
    cap = pre("gatesFor", COURSE, tracks()["storage-admin"], "M12")
    assert cap == {"ask": ["M5", "M8"], "link": ["M4"]}
    batch = [["prereqs", "gatesFor", [COURSE, t, s["module"]]] for t in tracks().values() for s in t["steps"]]
    keys = [(t["id"], s["module"]) for t in tracks().values() for s in t["steps"]]
    for (tid, mid), g in zip(keys, calls(*batch)):
        assert len(g["ask"]) <= 2, (tid, mid)
        assert sorted(g["ask"] + g["link"]) == sorted(SKIPPED[tid].get(mid, [])), (tid, mid)


def test_tracks_without_predictions_link_and_do_not_ask():
    for tid in ("what-goes-wrong", "labs"):
        t = tracks()[tid]
        assert t.get("failuresOnly") or t.get("labsOnly")
        for mid, missing in SKIPPED[tid].items():
            g = pre("gatesFor", COURSE, t, mid)
            assert g["ask"] == [] and sorted(g["link"]) == sorted(missing), (tid, mid)


def test_what_the_reader_holds_is_read_from_the_store():
    m2 = by_id()["M2"]
    right, wrong = m2["predict"]["answer"], (m2["predict"]["answer"] + 1) % len(m2["predict"]["options"])
    cases = [
        ({}, "unasked"),
        ({"modules": {"M4": {"checks": {}}}}, "unasked"),            # a record from before `gates`
        ({"gates": {"executive-overview": {"M2": {"predicted": right, "right": True}}}}, "right"),
        ({"gates": {"executive-overview": {"M2": {"predicted": wrong, "right": False}}}}, "wrong"),
        ({"gates": {"labs": {"M2": {"predicted": right, "right": True}}}}, "unasked"),  # another track's gate
        ({"modules": {"M2": {"predicted": right}}}, "right"),         # the module's own prediction counts
        ({"modules": {"M2": {"predicted": wrong}}}, "wrong"),
    ]
    got = calls(*[["prereqs", "held", [COURSE, state, "executive-overview", "M2"]] for state, _ in cases])
    assert got == [want for _, want in cases]


def test_the_progress_record_keeps_gates_and_old_records_still_load():
    gates = {"executive-overview": {"M2": {"predicted": 1, "right": False}, "M3": {"predicted": 0, "right": True}}}
    state = {"track": "executive-overview", "modules": {"M4": {"predicted": 2, "checks": {}}}, "gates": gates}
    old = {"track": "full", "modules": {"M1": {"predicted": 0, "revealed": True, "checks": {"0": "got"}}}}
    bad = {"gates": {"executive-overview": {"M2": {"predicted": "1", "right": True},
                                             "M3": {"predicted": 0, "right": True, "extra": 1}},
                     "bad id!": {}, "labs": 3}}
    n_new, n_old, n_bad, merged, merged_old = calls(
        ["progress", "normalise", [state]], ["progress", "normalise", [old]], ["progress", "normalise", [bad]],
        ["progress", "merge", [{"gates": {"executive-overview": {"M2": {"predicted": 0, "right": True}}}}, state]],
        ["progress", "merge", [old, state]])
    assert n_new["progress"]["gates"] == gates and n_new["dropped"] == []
    assert n_old["progress"] == old and n_old["dropped"] == [], "a record with no gates must load as it did"
    assert n_bad["progress"] == {"gates": {"executive-overview": {"M3": {"predicted": 0, "right": True}}}}
    assert set(n_bad["dropped"]) == {"gates.executive-overview.M2", "gates.executive-overview.M3.extra",
                                     "gates.bad id!", "gates.labs"}
    # An answer already given here stays; one only the file holds is added.
    assert merged["gates"]["executive-overview"] == {"M2": {"predicted": 0, "right": True},
                                                     "M3": {"predicted": 0, "right": True}}
    assert merged_old["gates"] == gates and merged_old["modules"]["M1"] == old["modules"]["M1"]
    # Through a whole record and back.
    record = prog("exportRecord", COURSE, state, {"now": "2026-12-19T00:00:00Z"})
    report = prog("readRecord", json.dumps(record), COURSE)
    assert report["ok"] and report["intact"] and report["progress"]["gates"] == gates


def test_the_pure_module_stays_pure():
    src = re.sub(r"//[^\n]*", "", (LEARN / "prereqs.js").read_text())
    for banned in ("document.", "localStorage", "fetch(", "XMLHttpRequest", "new Date", "Date.now", "Math.random",
                   "window."):
        assert banned not in src, f"prereqs.js uses {banned}"


def test_every_course_page_loads_prereqs_before_learn():
    pages = [LEARN / "index.html"] + sorted((LEARN / "modules").glob("*.html"))
    assert len(pages) == 1 + len(course()["modules"])
    for page in pages:
        html = page.read_text()
        a, b, c = html.find("course.js"), html.find("prereqs.js"), html.find("learn.js")
        assert -1 < a < b < c, f"{page.name}: must load course.js, prereqs.js, learn.js in that order"


def test_learn_js_asks_before_the_objectives_and_reads_out_on_the_track_page():
    """The renderer's wiring: gates come before the objectives, the two
    question-less track views get links, the track page gets its read-out,
    and the answer is kept under progress.gates[track][module]."""
    js = (LEARN / "learn.js").read_text()
    body = js[js.index("function renderModule("):js.index("function renderNav(")]
    assert -1 < body.find("renderGates(m, track)") < body.find('"What you will be able to do"')
    assert body.count("renderGateLinks(m, track)") == 2
    home = js[js.index("function renderHome("):]
    assert "renderAssumed(track)" in home
    assert "progress.gates[track.id][id] = { predicted: predicted, right: right }" in js
    for text in ("This idea comes from ", "you answered its question right", "not yet asked"):
        assert text in js


if __name__ == "__main__":
    import sys
    failed = 0
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            try:
                fn()
                print("ok  ", name)
            except AssertionError as e:
                failed += 1
                print("FAIL", name, "\n    ", e)
    sys.exit(1 if failed else 0)
