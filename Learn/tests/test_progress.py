"""Tests for portable progress (Learn/progress.js).

The record logic is not reimplemented here: each test calls the functions of
Learn/progress.js itself under node, the file the pages load, so what is
tested is what a reader's browser runs. Python only builds the inputs, makes
the comparisons, and checks the two hashes independently with hashlib.

Run with either:
    python3 Learn/tests/test_progress.py
    pytest -q Learn/tests/test_progress.py
"""

import copy
import hashlib
import json
import re
import shutil
import subprocess
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LEARN = ROOT / "Learn"
PREFIX = "window.COURSE = "
COURSE = "@course"  # stands for the course in front of the reader, in a call's arguments

# Runs a list of [function, args] calls against progress.js and prints the
# results. An argument equal to "@course" is replaced by the parsed course.js;
# {"@courseOf": {...}} is replaced by that object (an edited course).
HARNESS = r"""
const fs = require("fs"), path = require("path");
const dir = process.argv[1];
const P = require(path.join(dir, "progress.js"));
const text = fs.readFileSync(path.join(dir, "course.js"), "utf8");
const course = JSON.parse(text.slice(text.indexOf("window.COURSE = ") + 16).trim().replace(/;$/, ""));
const calls = JSON.parse(fs.readFileSync(0, "utf8"));
const arg = (a) => (a === "@course" ? course : a);
const out = calls.map(([fn, args]) => {
  const r = P[fn](...args.map(arg));
  return r === undefined ? null : r;
});
out.push(Object.prototype.polluted === undefined ? "clean" : "polluted");
process.stdout.write(JSON.stringify(out));
"""


def _node():
    node = shutil.which("node")
    if node is None:
        try:
            import pytest
        except ImportError:
            raise SystemExit("node is required to run Learn/progress.js")
        pytest.skip("node is required to run Learn/progress.js")
    return node


def calls(*batch):
    """Run several progress.js calls in one node process; return their results."""
    done = subprocess.run([_node(), "-e", HARNESS, str(LEARN)], input=json.dumps(batch),
                          capture_output=True, text=True)
    assert done.returncode == 0, done.stderr
    out = json.loads(done.stdout)
    assert out.pop() == "clean", "a call polluted Object.prototype"
    return out


def call(fn, *args):
    return calls([fn, list(args)])[0]


@lru_cache(maxsize=None)
def _course_text():
    return (LEARN / "course.js").read_text()


def course():
    text = _course_text()
    body = text[text.index(PREFIX) + len(PREFIX):].rstrip()
    return json.loads(body[:-1] if body.endswith(";") else body)


def sample_state(c=None):
    """Progress in the shape learn.js writes it: a finished module with dates,
    one only opened (the empty objects learn.js leaves behind), a failure stop,
    and a lab with a score when the course has one."""
    c = c or course()
    first, second = c["modules"][0], c["modules"][1]
    state = {
        "track": "full",
        "learner": "Ada Example",
        "modules": {
            first["id"]: {
                "checks": {str(i): ("got" if i % 2 == 0 else "missed") for i in range(len(first["checks"]))},
                "predicted": 1, "at": "2026-11-30", "revealed": True, "done": True, "doneAt": "2026-12-01",
            },
            second["id"]: {"checks": {}, "done": False},
        },
    }
    for m in c["modules"]:
        s = state["modules"].setdefault(m["id"], {"checks": {}}) if (m.get("lab") or m.get("failures")) else None
        if m.get("lab"):
            s["labs"] = {m["lab"]["id"]: {"attempted": True, "passed": True, "score": 85, "at": "2026-12-02"}}
        if m.get("failures"):
            s["failures"] = {m["failures"][0]["scenario"]: {"predicted": 0, "revealed": True}}
            if len(m["failures"]) > 1:
                s["failures"][m["failures"][1]["scenario"]] = {}
    return state


def older_course():
    """An earlier course version: one module the current course does not have,
    and one question worded differently."""
    old = copy.deepcopy(course())
    retired = copy.deepcopy(old["modules"][0])
    retired["id"], retired["title"] = "X9", "A module since retired"
    retired.pop("lab", None)
    retired.pop("failures", None)
    old["modules"].append(retired)
    old["version"] = 0
    return old


def export(state, c=COURSE, **opts):
    opts.setdefault("now", "2026-12-05T10:00:00.000Z")
    return call("exportRecord", c, state, opts)


def text_of(record):
    return call("serialise", record)


# ---- the hashes -------------------------------------------------------------

def test_sha256_matches_hashlib():
    """The page's own SHA-256 against Python's, on the standard vectors, on
    text outside ASCII and the BMP, and on the whole canonical course."""
    samples = ["", "abc", "a" * 55, "a" * 56, "a" * 64, "naïve — ☃ 𝄞", "x" * 100000]
    got = calls(*[["sha256Hex", [s]] for s in samples], ["canonical", [COURSE]], ["courseHash", [COURSE]])
    for s, h in zip(samples, got):
        assert h == hashlib.sha256(s.encode("utf-8")).hexdigest(), repr(s[:20])
    canonical, course_hash = got[-2], got[-1]
    assert json.loads(canonical) == course(), "canonical JSON does not parse back to the course"
    assert course_hash == "sha256:" + hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def test_course_hash_names_the_version_not_the_formatting():
    """Reordering keys does not change the course hash; changing one word of
    one question does."""
    c = course()
    reordered = json.loads(json.dumps(c, sort_keys=True))
    edited = copy.deepcopy(c)
    edited["modules"][0]["title"] += "!"
    same, again, other = calls(["courseHash", [COURSE]], ["courseHash", [reordered]], ["courseHash", [edited]])
    assert same == again
    assert other != same


def test_record_states_the_course_it_was_earned_on():
    record = export(sample_state())
    c = course()
    assert record["format"] == "learn-progress" and record["formatVersion"] == 2
    assert "tourAnswers" not in record, "a reader with no tour answers exports no tourAnswers field"
    assert record["course"]["hash"] == call("courseHash", COURSE)
    assert record["course"]["version"] == c["version"]
    assert record["course"]["moduleCount"] == len(c["modules"])
    assert record["exportedAt"] == "2026-12-05T10:00:00.000Z"
    assert record["learner"] == "Ada Example"
    assert record["titles"][c["modules"][0]["id"]] == c["modules"][0]["title"]
    # The content hash is the hash of everything else in the record.
    body = {k: v for k, v in record.items() if k != "contentHash"}
    assert record["contentHash"] == call("hashOf", body)
    canonical = call("canonical", body)
    assert record["contentHash"] == "sha256:" + hashlib.sha256(canonical.encode("utf-8")).hexdigest()


# ---- acceptance: export then import on a clean state ---------------------------

def test_export_then_import_on_a_clean_state_restores_the_same_state():
    state = sample_state()
    text = text_of(export(state))
    report = call("readRecord", text, COURSE)
    assert report["ok"] and report["intact"] and report["sameCourse"], report["errors"]
    assert report["unknown"] == [] and report["dropped"] == []
    restored = call("applyImport", {}, {}, report)
    assert restored["progress"] == state
    assert restored["titles"] == {}
    assert call("sameState", restored["progress"], state)
    # And a second export of the restored state is the same record.
    assert export(restored["progress"]) == export(state)


def test_a_record_survives_reformatting():
    """The content hash is over canonical JSON, so a file that was
    pretty-printed differently or had its keys reordered is still intact."""
    record = export(sample_state())
    for text in (json.dumps(record), json.dumps(record, indent=4, sort_keys=True)):
        report = call("readRecord", text, COURSE)
        assert report["ok"] and report["intact"]


def test_an_empty_browser_exports_and_imports():
    record = export({})
    report = call("readRecord", text_of(record), COURSE)
    assert report["ok"] and report["intact"]
    assert call("applyImport", {}, {}, report)["progress"] == {}


# ---- acceptance: a tampered file is reported ----------------------------------

def test_a_tampered_file_is_reported():
    c = course()
    record = export(sample_state())
    lab_module = next(m for m in c["modules"] if m.get("lab"))

    raised = copy.deepcopy(record)
    raised["progress"]["modules"][lab_module["id"]]["labs"][lab_module["lab"]["id"]]["score"] = 100
    added = copy.deepcopy(record)
    added["progress"]["modules"][c["modules"][2]["id"]] = {"revealed": True, "done": True, "checks": {}}
    renamed = dict(record, learner="Someone Else")
    redated = dict(record, exportedAt="2025-01-01T00:00:00.000Z")
    recoursed = copy.deepcopy(record)
    recoursed["course"]["hash"] = "sha256:" + "0" * 64
    unsigned = {k: v for k, v in record.items() if k != "contentHash"}

    cases = {"score raised": raised, "module added": added, "name changed": renamed,
             "date changed": redated, "course hash changed": recoursed, "hash removed": unsigned}
    reports = calls(*[["readRecord", [json.dumps(v), COURSE]] for v in cases.values()])
    for name, report in zip(cases, reports):
        assert report["ok"], f"{name}: the file should still be readable, so it can be shown"
        assert report["intact"] is False, f"{name}: not reported as changed"
    # The untouched file, for contrast.
    assert call("readRecord", json.dumps(record), COURSE)["intact"] is True


def test_files_that_are_not_progress_records_are_refused():
    record = export(sample_state())
    cases = {
        "": "empty",
        "not json {": "not valid JSON",
        "[1, 2, 3]": "not a Learn progress file",
        json.dumps({"format": "something-else"}): "not a Learn progress file",
        json.dumps(dict(record, formatVersion=99)): "newer version",
        json.dumps(dict(record, progress=[1])): "no progress",
        json.dumps({k: v for k, v in record.items() if k != "formatVersion"}): "format version",
    }
    reports = calls(*[["readRecord", [t, COURSE]] for t in cases])
    for (text, want), report in zip(cases.items(), reports):
        assert report["ok"] is False, text[:40]
        assert any(want in e for e in report["errors"]), (text[:40], report["errors"])
        assert report["progress"] == {}


def test_fields_the_course_does_not_write_are_left_out_and_named():
    """An import is foreign input. Anything that is not a field learn.js
    writes, with the type it writes, is left out and its path reported, and a
    key that would reach Object.prototype is never copied."""
    c = course()
    mid = c["modules"][0]["id"]
    text = ('{"track":"full","surprise":1,"modules":{"%s":{"predicted":"1","revealed":true,'
            '"checks":{"0":"got","1":"maybe"},"labs":{"a-lab":{"score":250,"passed":true}},'
            '"__proto__":{"polluted":true}},"__proto__":{"polluted":true},"bad id!":{}}}') % mid
    out = call("normalise", json.loads(text))
    assert out["progress"] == {"track": "full", "modules": {mid: {
        "revealed": True, "checks": {"0": "got"}, "labs": {"a-lab": {"passed": True}}}}}
    assert set(out["dropped"]) == {
        "surprise", f"modules.{mid}.predicted", f"modules.{mid}.checks.1", f"modules.{mid}.labs.a-lab.score",
        f"modules.{mid}.__proto__", "modules.__proto__", "modules.bad id!"}
    # The same through a whole record: readable, and the report says what was left out.
    record = export({})
    record["progress"] = json.loads(text)
    report = call("readRecord", json.dumps(record), COURSE)
    assert report["ok"] and not report["intact"] and len(report["dropped"]) == 7


# ---- acceptance: an older course version keeps its unknown modules ---------------

def test_a_file_from_an_older_course_keeps_its_unknown_modules():
    old = older_course()
    state = sample_state(old)
    state["modules"]["X9"] = {"checks": {"0": "got"}, "predicted": 2, "at": "2026-06-01", "revealed": True,
                              "done": True, "doneAt": "2026-06-02",
                              "labs": {"retired-lab": {"attempted": True, "passed": True, "score": 72, "at": "2026-06-03"}}}
    record = export(state, old)
    assert record["titles"]["X9"] == "A module since retired"
    assert record["course"]["version"] == 0

    report = call("readRecord", text_of(record), COURSE)
    assert report["ok"] and report["intact"]
    assert report["sameCourse"] is False, "a different course version must be said to be different"
    assert report["course"]["hash"] == record["course"]["hash"] != call("courseHash", COURSE)
    assert report["unknown"] == [{"id": "X9", "title": "A module since retired"}]
    assert "X9" not in report["known"] and course()["modules"][0]["id"] in report["known"]

    restored = call("applyImport", {}, {}, report)
    assert restored["progress"] == state, "the unknown module's progress was changed or dropped"
    assert restored["titles"] == {"X9": "A module since retired"}

    # The summary lists it, apart from the modules of this course.
    summary = call("summarise", COURSE, restored["progress"], restored["titles"])
    assert [r["id"] for r in summary["rows"]] == [m["id"] for m in course()["modules"]]
    assert summary["unknown"] == [{
        "id": "X9", "title": "A module since retired", "status": "done", "predictedAt": "2026-06-01",
        "doneAt": "2026-06-02", "checksMarked": 1,
        "labs": [{"id": "retired-lab", "passed": True, "score": 72, "at": "2026-06-03"}]}]

    # Exported again from this course, it is still there, with its title.
    again = export(restored["progress"], titles=restored["titles"])
    assert again["progress"]["modules"]["X9"] == state["modules"]["X9"]
    assert again["titles"]["X9"] == "A module since retired"
    assert again["course"]["hash"] == call("courseHash", COURSE)


# ---- merge ----------------------------------------------------------------------

def test_an_import_never_undoes_what_was_done_here():
    c = course()
    a, b, d = (m["id"] for m in c["modules"][:3])
    local = {"track": "labs", "learner": "Local Name", "modules": {
        a: {"predicted": 0, "at": "2026-12-04", "checks": {"0": "missed"}},
        b: {"revealed": True, "done": True, "checks": {}, "labs": {"l": {"passed": True, "score": 90, "at": "2026-12-04"}}},
    }}
    incoming = {"track": "full", "learner": "File Name", "modules": {
        a: {"predicted": 2, "at": "2026-11-01", "revealed": True, "checks": {"0": "got", "1": "got"},
            "failures": {"f": {"predicted": 1, "revealed": True}}},
        b: {"revealed": False, "done": False, "checks": {}, "labs": {"l": {"attempted": True, "score": 70}}},
        d: {"predicted": 1, "checks": {}},
    }}
    merged = call("merge", local, incoming)
    assert merged == {"track": "labs", "learner": "Local Name", "modules": {
        a: {"predicted": 0, "at": "2026-12-04", "revealed": True, "checks": {"0": "missed", "1": "got"},
            "failures": {"f": {"predicted": 1, "revealed": True}}},
        b: {"revealed": True, "done": True, "checks": {},
            "labs": {"l": {"attempted": True, "passed": True, "score": 90, "at": "2026-12-04"}}},
        d: {"predicted": 1, "checks": {}},
    }}
    # Loading the same file twice changes nothing more.
    assert call("merge", merged, incoming) == merged


# ---- the summary ------------------------------------------------------------------

def test_summary_counts_against_the_course():
    c = course()
    state = sample_state()
    summary = call("summarise", COURSE, state, {})
    rows = {r["id"]: r for r in summary["rows"]}
    first = c["modules"][0]
    assert rows[first["id"]]["status"] == "done"
    assert rows[first["id"]]["doneAt"] == "2026-12-01" and rows[first["id"]]["predictedAt"] == "2026-11-30"
    assert rows[first["id"]]["checksMarked"] == rows[first["id"]]["checksTotal"] == len(first["checks"])
    labs = [m for m in c["modules"] if m.get("lab")]
    assert summary["counts"]["labs"] == summary["counts"]["labsPassed"] == len(labs) > 0
    for m in labs:
        assert rows[m["id"]]["lab"] == {"id": m["lab"]["id"], "title": rows[m["id"]]["lab"]["title"],
                                        "attempted": True, "passed": True, "score": 85, "at": "2026-12-02"}
    assert summary["counts"]["modules"] == len(c["modules"])
    assert summary["counts"]["finished"] == sum(1 for r in summary["rows"] if r["status"] == "done") >= 1
    assert summary["counts"]["failures"] == sum(len(m.get("failures", [])) for m in c["modules"])
    assert summary["counts"]["failuresRevealed"] == sum(1 for m in c["modules"] if m.get("failures"))
    assert summary["unknown"] == []
    # Nothing done: every module is new and nothing is counted.
    empty = call("summarise", COURSE, {}, {})
    assert {r["status"] for r in empty["rows"]} == {"new"}
    assert empty["counts"]["finished"] == empty["counts"]["started"] == empty["counts"]["labsPassed"] == 0


def test_file_name_carries_the_name_and_the_date():
    record = export(sample_state())
    assert call("fileName", record) == "learn-progress-ada-example-2026-12-05.json"
    assert call("fileName", export({})) == "learn-progress-2026-12-05.json"


# ---- tour answers (DCI-059) ---------------------------------------------------------

def tour_answer(twin="DellPowerStore", step="mirrored-ack", choice=1, at="2026-12-08", qhash="1a2b3c4d"):
    return {"twin": twin, "tourId": "powerstore-tour", "stepId": step, "qhash": qhash, "choice": choice,
            "correct": choice == 1, "at": at, "prompt": "Which node must hold the write?",
            "choices": ["Only the one that received it", "Both nodes", "Neither"], "key": 1}


def key_of(e):
    return f"{e['twin']}/{e['tourId']}/{e['stepId']}@{e['qhash']}"


def test_tour_answers_travel_in_the_progress_file():
    """Export, clear, import: the same answers come back, as the map the twins store."""
    answers = [tour_answer(), tour_answer(step="front-bezel", choice=0), tour_answer(twin="localhost:5175")]
    held = {key_of(e): e for e in answers}
    record = export(sample_state(), tourAnswers=held)
    assert record["formatVersion"] == 2
    assert record["tourAnswers"] == sorted(answers, key=key_of)
    report = call("readRecord", text_of(record), COURSE)
    assert report["ok"] and report["intact"] and report["kind"] == "progress"
    assert report["tourAnswers"] == record["tourAnswers"] and report["tourAnswersDropped"] == 0
    restored = call("applyImport", {}, {}, report, {})
    assert restored["tourAnswers"] == held, "the answers did not come back as they were"
    assert restored["progress"] == sample_state()
    # An array and a map export the same record.
    assert export(sample_state(), tourAnswers=answers) == record
    # Any change to the answers is a change to the file.
    tampered = copy.deepcopy(record)
    tampered["tourAnswers"][0]["choice"] = 2  # front-bezel's first answer was 0
    assert call("readRecord", json.dumps(tampered), COURSE)["intact"] is False


def test_an_older_progress_file_imports_unchanged():
    """A format-1 file, as exported before tour answers existed, reads and
    applies exactly as it did, and leaves the answers held here alone."""
    record = export(sample_state())
    record["formatVersion"] = 1
    body = {k: v for k, v in record.items() if k != "contentHash"}
    record["contentHash"] = call("hashOf", body)
    report = call("readRecord", json.dumps(record), COURSE)
    assert report["ok"] and report["intact"] and report["tourAnswers"] == []
    here = {key_of(tour_answer()): tour_answer()}
    restored = call("applyImport", {}, {}, report, here)
    assert restored["progress"] == sample_state()
    assert restored["tourAnswers"] == here
    assert call("applyImport", {}, {}, report)["tourAnswers"] == {}


def test_the_first_answer_survives_a_merge():
    """For one question the earlier day is kept, whichever side holds it; on
    the same day the answer already here stays."""
    early, late = tour_answer(choice=0, at="2026-12-01"), tour_answer(choice=1, at="2026-12-05")
    same_day = tour_answer(choice=2, at="2026-12-01")
    assert call("mergeTourAnswers", [late], [early]) == [early]
    assert call("mergeTourAnswers", [early], [late]) == [early]
    assert call("mergeTourAnswers", [early], [same_day]) == [early]
    # A changed question (another qhash) is another entry.
    other = tour_answer(qhash="ffff0000")
    assert len(call("mergeTourAnswers", [early], [other])) == 2


def test_malformed_tour_answers_are_left_out_and_counted():
    good = tour_answer()
    bad = [
        dict(good, twin="../etc"), dict(good, twin="__proto__"), dict(good, qhash="xyz"), dict(good, choice=7),
        dict(good, correct=False), dict(good, at="yesterday"), dict(good, choices="Both"),
        dict(good, prompt=None), dict(good, stepId="bad id!"), "not an entry",
    ]
    out = call("normaliseTourAnswers", [good] + bad)
    assert out == {"list": [good], "dropped": len(bad)}
    extra = dict(good, learner="Ada", time="10:42")
    assert call("normaliseTourAnswers", [extra])["list"] == [good], "fields the player does not write are left out"


def test_a_saved_answers_file_from_a_twin_imports():
    """In development each twin is its own origin; its "Save my answers"
    file is read by the same import, as answers with no progress."""
    answers = [tour_answer(twin="localhost:5175"), tour_answer(twin="localhost:5175", step="front-bezel")]
    text = json.dumps({"format": "twinsim-tour-answers", "formatVersion": 1, "savedAt": "2026-12-10",
                       "tourAnswers": answers})
    report = call("readRecord", text, COURSE)
    assert report["ok"] and report["kind"] == "tour-answers" and report["progress"] == {}
    assert report["intact"] is False, "a saved answers file carries no fingerprint and must not claim one"
    restored = call("applyImport", sample_state(), {}, report, {})
    assert restored["progress"] == sample_state(), "an answers file changes no module progress"
    assert restored["tourAnswers"] == {key_of(e): e for e in answers}
    for broken in ({"format": "twinsim-tour-answers", "formatVersion": 9, "tourAnswers": []},
                   {"format": "twinsim-tour-answers", "formatVersion": 1}):
        assert call("readRecord", json.dumps(broken), COURSE)["ok"] is False


def test_the_tour_answers_key_matches_the_tour_player():
    ts = (ROOT / "packages/twin-ui/src/components/tour/tourAnswers.ts").read_text()
    pure = (LEARN / "progress.js").read_text()
    for name in ("TOUR_ANSWERS_KEY", "TOUR_ANSWERS_FORMAT"):
        ts_value = re.search(name + r' = "([^"]+)"', ts).group(1)
        assert f'"{ts_value}"' in pure, f"{name} differs between the tour player and progress.js"


# ---- the pages ----------------------------------------------------------------------

def test_pages_are_wired_like_the_course_pages():
    """progress.html and teacher.html load course.js, the pure module, the
    page script and the shared setup.js in that order (setup.js fills the
    reading-level control once the page is drawn), every relative link
    resolves, and the course home links both."""
    problems = []
    for name in ("progress.html", "teacher.html"):
        html = (LEARN / name).read_text()
        order = [html.find(s) for s in ('src="course.js"', 'src="progress.js"', 'src="progress-page.js"',
                                        "CustomerSetup/shared/setup.js")]
        if -1 in order or order != sorted(order):
            problems.append(f"{name}: must load course.js, progress.js, progress-page.js, setup.js in that order")
        if "CustomerSetup/shared/setup.css" not in html or "learn.css" not in html:
            problems.append(f"{name}: must link setup.css and learn.css")
        if 'name="viewport"' not in html:
            problems.append(f"{name}: no viewport meta")
        for ref in re.findall(r'(?:href|src)="([^"#:]+)(?:#[^"]*)?"', html):
            if not (LEARN / ref).resolve().exists():
                problems.append(f"{name}: broken relative link {ref}")
        if f'href: "{name}"' not in (LEARN / "learn.js").read_text():
            problems.append(f"learn.js does not link {name} from the course home")
    assert not problems, "\n".join(problems)


def test_the_pages_and_the_course_share_one_storage_key():
    learn = (LEARN / "learn.js").read_text()
    key = re.search(r'var PROGRESS_KEY = "([^"]+)"', learn).group(1)
    pure = (LEARN / "progress.js").read_text()
    assert re.search(r'var STORAGE_KEY = "([^"]+)"', pure).group(1) == key


def test_the_pure_module_stays_pure():
    """progress.js is data in, data out: no DOM, storage, network or clock.
    The pages own those."""
    src = re.sub(r"//[^\n]*", "", (LEARN / "progress.js").read_text())
    for banned in ("document.", "localStorage", "fetch(", "XMLHttpRequest", "new Date", "Date.now", "Math.random",
                   "window."):
        assert banned not in src, f"progress.js uses {banned}"


def test_the_pages_say_it_is_a_record_not_a_credential():
    """Both registers, on both pages (one shared note), and on the printed summary."""
    js = (LEARN / "progress-page.js").read_text()
    assert "This is a record, not a credential." in js
    assert "This is a record, not a certificate." in js
    assert "not a credential" in js.split("print-only", 1)[1][:300]
    assert js.count("recordNote()") >= 3, "the note must be on both pages"
    assert "—" not in js, "no em dashes in new copy"


TESTS = [v for k, v in sorted(globals().items()) if k.startswith("test_")]

if __name__ == "__main__":
    failed = 0
    for test in TESTS:
        try:
            test()
            print(f"ok   {test.__name__}")
        except AssertionError as exc:
            failed += 1
            print(f"FAIL {test.__name__}: {exc}")
    raise SystemExit(1 if failed else 0)
