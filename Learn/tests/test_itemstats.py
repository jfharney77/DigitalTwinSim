"""Tests for the tour-question item analysis (Learn/itemstats.js, DCI-059).

As in test_progress.py, the statistics are not reimplemented: every test
calls Learn/itemstats.js under node, the file the teacher page loads. The
fixture's expected values were worked out by hand (shown beside each) and are
compared to three decimals.

Run with either:
    python3 Learn/tests/test_itemstats.py
    pytest -q Learn/tests/test_itemstats.py
"""

import json
import re
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LEARN = ROOT / "Learn"

HARNESS = r"""
const fs = require("fs"), path = require("path");
const S = require(path.join(process.argv[1], "itemstats.js"));
const calls = JSON.parse(fs.readFileSync(0, "utf8"));
const out = calls.map(([fn, args]) => { const r = S[fn](...args); return r === undefined ? null : r; });
process.stdout.write(JSON.stringify(out));
"""


def _node():
    node = shutil.which("node")
    if node is None:
        try:
            import pytest
        except ImportError:
            raise SystemExit("node is required to run Learn/itemstats.js")
        pytest.skip("node is required to run Learn/itemstats.js")
    return node


def calls(*batch):
    done = subprocess.run([_node(), "-e", HARNESS, str(LEARN)], input=json.dumps(batch),
                          capture_output=True, text=True)
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout)


def call(fn, *args):
    return calls([fn, list(args)])[0]


# ---- the fixture: eight readers, four questions ----------------------------------
#
# Each cell is the choice the reader made; KEYS holds each question's correct
# choice. Right (1) and wrong (0):
#
#          Q1 Q2 Q3 Q4   rest score for Q1 (the other three)
#     R1    1  0  1  1   2/3
#     R2    1  1  1  1   3/3
#     R3    1  0  0  1   1/3
#     R4    0  0  0  1   1/3
#     R5    0  1  0  1   2/3
#     R6    0  1  0  1   2/3
#     R7    0  1  0  1   2/3
#     R8    0  0  0  1   1/3
#
# Q1: p = 3/8 = 0.375, SE = sqrt(0.375 * 0.625 / 8) = 0.171.
#     M1 = (2/3 + 1 + 1/3) / 3 = 0.667; M0 = (1/3 + 3 * 2/3 + 1/3) / 5 = 0.533.
#     Rest scores have mean 14/24 = 0.583 and population SD
#     sqrt((4 * (1/12)^2 + (5/12)^2 + 3 * (1/4)^2) / 8) = 0.2205.
#     r = (0.667 - 0.533) / 0.2205 * sqrt(0.375 * 0.625) = 0.293.
#     Counts [3, 4, 1]: the wrong choice 1 draws four, the key three. Flag: wrong-wins.
# Q2: p = 4/8 = 0.5, SE = 0.177. M1 = (1 + 3 * 1/3) / 4 = 0.5 (R2 and R5-R7),
#     M0 = (1 + 2/3 + 1/3 + 1/3) / 4 = 0.583 (R1, R3, R4, R8), s = 0.2857,
#     r = (0.5 - 0.583) / 0.2857 * 0.5 = -0.146. Counts [2, 4, 2]. Flag: negative-r.
# Q3: p = 2/8 = 0.25, SE = sqrt(0.25 * 0.75 / 8) = 0.153. M1 = (2/3 + 1) / 2 = 0.833 (R1, R2),
#     M0 = (2/3 + 1/3 + 2/3 + 2/3 + 2/3 + 1/3) / 6 = 0.556 (R3-R8), s = 0.1998,
#     r = (0.833 - 0.556) / 0.1998 * sqrt(0.1875) = 0.602. Counts [2, 2, 2, 2]: no
#     wrong choice beats the key's two. Flag: hard.
# Q4: everyone right, p = 1, SE = 0, r undefined. Counts [8, 0]. Flag: easy.

RIGHT = {
    "R1": [1, 0, 1, 1], "R2": [1, 1, 1, 1], "R3": [1, 0, 0, 1], "R4": [0, 0, 0, 1],
    "R5": [0, 1, 0, 1], "R6": [0, 1, 0, 1], "R7": [0, 1, 0, 1], "R8": [0, 0, 0, 1],
}
CHOICES = {
    "R1": [0, 0, 2, 0], "R2": [0, 1, 2, 0], "R3": [0, 0, 0, 0], "R4": [1, 2, 0, 0],
    "R5": [1, 1, 1, 0], "R6": [1, 1, 1, 0], "R7": [1, 1, 3, 0], "R8": [2, 2, 3, 0],
}
KEYS = [0, 1, 2, 0]
OPTIONS = [["A", "B", "C"], ["A", "B", "C"], ["A", "B", "C", "D"], ["A", "B"]]
QHASH = ["00000001", "00000002", "00000003", "00000004"]


def entry(q, choice, at="2026-12-08", twin="DellPowerStore"):
    return {"twin": twin, "tourId": "powerstore-tour", "stepId": f"q{q + 1}", "qhash": QHASH[q],
            "choice": choice, "correct": choice == KEYS[q], "at": at, "prompt": f"Question {q + 1}?",
            "choices": OPTIONS[q], "key": KEYS[q]}


def fixture():
    readers = []
    for r in RIGHT:
        row = [entry(q, CHOICES[r][q]) for q in range(4)]
        assert [int(e["correct"]) for e in row] == RIGHT[r], f"fixture: {r}'s choices disagree with its scores"
        readers.append(row)
    return readers


FIXTURE_OPTS = {"minAnswers": 8, "minRest": 3}
EXPECTED = {  # step: (n, p, se, r, counts, flags)
    "q1": (8, 0.375, 0.171, 0.293, [3, 4, 1], ["wrong-wins"]),
    "q2": (8, 0.500, 0.177, -0.146, [2, 4, 2], ["negative-r"]),
    "q3": (8, 0.250, 0.153, 0.602, [2, 2, 2, 2], ["hard"]),
    "q4": (8, 1.000, 0.000, None, [8, 0], ["easy"]),
}


def test_every_statistic_matches_the_hand_computation():
    result = call("analyse", fixture(), FIXTURE_OPTS)
    assert result["readers"] == 8
    rows = {q["stepId"]: q for q in result["questions"]}
    assert set(rows) == set(EXPECTED)
    for step, (n, p, se, r, counts, flags) in EXPECTED.items():
        q = rows[step]
        assert q["n"] == n and q["counts"] == counts, step
        assert round(q["p"], 3) == p, (step, q["p"])
        assert round(q["se"], 3) == se, (step, q["se"])
        assert (q["r"] is None) if r is None else round(q["r"], 3) == r, (step, q["r"])
        assert q["restN"] == 8 and q["restLeftOut"] == 0, step


def test_the_four_flags_fire_exactly_where_the_fixture_says():
    result = call("analyse", fixture(), FIXTURE_OPTS)
    got = {q["stepId"]: q["flags"] for q in result["questions"]}
    assert got == {step: e[5] for step, e in EXPECTED.items()}
    # Sorted by flag (wrong-wins, negative-r, hard, easy), then by p.
    assert [q["stepId"] for q in result["questions"]] == ["q1", "q2", "q3", "q4"]


def test_the_point_biserial_is_pearsons_r():
    """The formula with a population SD is the Pearson correlation of the 0/1
    item score with the rest score; check that against Python on Q3."""
    rest = [(sum(RIGHT[r]) - RIGHT[r][2]) / 3 for r in RIGHT]
    item = [RIGHT[r][2] for r in RIGHT]
    n = len(rest)
    mx, my = sum(item) / n, sum(rest) / n
    cov = sum((x - mx) * (y - my) for x, y in zip(item, rest)) / n
    sx = (sum((x - mx) ** 2 for x in item) / n) ** 0.5
    sy = (sum((y - my) ** 2 for y in rest) / n) ** 0.5
    pairs = [{"right": bool(x), "rest": y} for x, y in zip(item, rest)]
    assert abs(call("pointBiserial", pairs) - cov / (sx * sy)) < 1e-12


def test_with_fewer_than_ten_answers_a_question_shows_no_flag():
    """At the page's own thresholds the fixture's eight readers are too few,
    and four questions leave every reader short of five others for r."""
    result = call("analyse", fixture(), {})
    for q in result["questions"]:
        assert q["tooFew"] and q["flags"] == [], q["stepId"]
        assert q["r"] is None and q["restN"] == 0 and q["restLeftOut"] == 8
        assert q["p"] is not None, "difficulty is still shown"


def test_the_floor_is_ten_answers():
    """Ten readers who all miss one question in the same way: flagged. Nine: not."""
    def readers(k):
        return [[entry(2, 0, twin="T")] for _ in range(k)]
    ten, nine = calls(["analyse", [readers(10), {}]], ["analyse", [readers(9), {}]])
    assert ten["questions"][0]["flags"] == ["wrong-wins", "hard"] and not ten["questions"][0]["tooFew"]
    assert nine["questions"][0]["flags"] == [] and nine["questions"][0]["tooFew"]


def test_a_reader_counts_once_per_question_with_the_earlier_answer():
    """The same reader answered in development (localhost:5175) and later on
    the hosted site: one answer, the earlier one, under the directory name."""
    port_map = call("portMapFrom", json.loads((ROOT / "components.json").read_text()))
    assert port_map["localhost:5175"] == "DellPowerStore"
    # No two components share a port since the E3200 left 5178 (DCI-310)...
    assert port_map["localhost:5178"] == "DellPowerMax"
    # ...and a port that two do share must still not be given a name.
    shared = call("portMapFrom", {"components": [
        {"directory": "A", "frontendPort": 5999}, {"directory": "B", "frontendPort": 5999},
        {"directory": "C", "frontendPort": 5998}]})
    assert shared == {"localhost:5998": "C"}, "a shared port must not be given a name"
    reader = [entry(0, 1, at="2026-12-01", twin="localhost:5175"), entry(0, 0, at="2026-12-05")]
    result = call("analyse", [reader], {"portMap": port_map})
    (q,) = result["questions"]
    assert q["twin"] == "DellPowerStore" and q["n"] == 1 and q["counts"] == [0, 1, 0]
    # Without the map they are two questions, as they would be in the raw files.
    assert len(call("analyse", [reader], {})["questions"]) == 2


def test_an_edited_question_is_a_separate_row():
    old, new = entry(0, 0), dict(entry(0, 0), qhash="0000abcd", prompt="Question 1, reworded?")
    result = call("analyse", [[old], [new]], {})
    assert sorted(q["prompt"] for q in result["questions"]) == ["Question 1, reworded?", "Question 1?"]


def test_the_csv_names_each_question_and_quotes_safely():
    rows = fixture()
    rows[0][0] = dict(rows[0][0])
    for r in rows:
        for e in r:
            if e["stepId"] == "q1":
                e["prompt"] = '=SUM(A1), "quoted", and more'
    text = call("toCsv", call("analyse", rows, FIXTURE_OPTS))
    lines = text.split("\r\n")
    assert lines[0].startswith("twin,tour,step,prompt,n,correct,p,se,r,")
    assert lines[1].startswith('DellPowerStore,powerstore-tour,q1,"\'=SUM(A1), ""quoted"", and more",8,3,0.38,0.17,0.29,')
    assert "*A = 3; B = 4; C = 1" in lines[1]
    assert "A wrong answer wins" in lines[1]
    assert lines[-1] == "" and len(lines) == 6


def test_the_pure_module_stays_pure():
    src = re.sub(r"//[^\n]*", "", (LEARN / "itemstats.js").read_text())
    for banned in ("document.", "localStorage", "fetch(", "XMLHttpRequest", "new Date", "Date.now", "Math.random",
                   "window."):
        assert banned not in src, f"itemstats.js uses {banned}"


def test_the_teacher_page_loads_the_analysis_and_says_it_shows_questions_not_names():
    html = (LEARN / "teacher.html").read_text()
    order = [html.find(s) for s in ('src="course.js"', 'src="progress.js"', 'src="itemstats.js"',
                                    'src="progress-page.js"', "CustomerSetup/shared/setup.js")]
    assert -1 not in order and order == sorted(order)
    js = (LEARN / "progress-page.js").read_text()
    assert "questions, not readers" in js
    assert "—" not in js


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
