#!/usr/bin/env python3
"""Evaluate "Ask the twin" (future_enhancements/31) against the live model.

For each pilot twin, a fixed set of questions is put to the assistant through
the same code path the backend route uses (``twinkit.ask``). An answer passes
when it cites at least one step id that exists in the twin's trace and cites
no step or source id that does not exist. An answer that quotes a figure
without calling it illustrative is reported as a caution.

Every number an answer quotes is also looked up in the step or source its
sentence cites (DCI-060, ``twinkit.ask_numbers``). Per twin the report gives
the quantities read and how many were grounded (in what was cited), derived
(a difference, sum, ratio or percentage of cited figures), unchecked (nothing
held to check against) and flagged (in another step, in an uncited section,
or nowhere). Under ``--strict`` any flag at all fails the question.

    python3 scripts/eval_ask.py                    # all three pilots
    python3 scripts/eval_ask.py DellIR7000         # one
    python3 scripts/eval_ask.py --dry-run          # build the requests, send nothing
    python3 scripts/eval_ask.py --json out.json    # keep the answers
    python3 scripts/eval_ask.py --answers out.json # check kept answers again, send nothing

This calls the Claude API and costs money: 12 requests, each carrying one
twin's content (about 10,000 to 15,000 input tokens, cached after the first
request per twin). It needs ``ANTHROPIC_API_KEY`` and the ``anthropic``
package in each pilot's ``backend/.venv`` (``pip install -r requirements.txt``).
Without a key it exits 2 and says so; ``--dry-run`` needs neither, and nor
does ``--answers``, which reads answers from a file instead of asking for
them: either a ``--json`` file from an earlier run or
``{"<twin>": {"<question>": "<answer>"}}``. A question the file has no answer
for fails as an error.

Exit status: 0 every question passed, 1 at least one failed, 2 not run.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent

#: twin -> [(step the reader is on, question, step ids a good answer could cite)].
#: The third item is reported, not required: the pass rule is a citation to
#: any existing step.
QUESTIONS: dict[str, list[tuple[int | None, str, list[int]]]] = {
    "DellPowerStore": [
        (1, "Why is there no power button?", [1]),
        (7, "Why does the write cache need a battery?", [2, 7]),
        (6, "What does it mean that both nodes see every drive?", [6]),
        (None, "At which step does the array start serving hosts, and what has to be true first?", [11, 13]),
    ],
    "DellPowerEdgeR760": [
        (1, "Why is the server drawing power before I press the button?", [1, 2]),
        (5, "Why do the fans go to full speed here?", [5]),
        (8, "Why does memory training take so long?", [8]),
        (None, "How many watts does the server draw at steady state?", [14]),
    ],
    "DellIR7000": [
        (3, "Why is the leak check the longest step?", [3]),
        (1, "Why is the coolant not plain water?", [1]),
        (7, "How much of the heat leaves in liquid and how much in air at full load?", [7]),
        (None, "What would change if the rack had no rear-door heat exchanger?", [4, 7]),
    ],
}


def load_answers(path: str) -> dict[str, dict[str, str]]:
    """``{twin: {question: answer}}`` from a ``--json`` results file or from
    a plain mapping of that shape."""
    loaded = json.loads(Path(path).read_text(encoding="utf-8"))
    if isinstance(loaded, list):
        return {
            result["twin"]: {
                row["question"]: row["answer"] for row in result.get("rows", []) if row.get("answer")
            }
            for result in loaded
        }
    return {twin: dict(answers) for twin, answers in loaded.items() if isinstance(answers, dict)}


class RecordedClient:
    """Stands in for the API client when answers are replayed from a file:
    it returns the recorded text and sends nothing anywhere."""

    def __init__(self, text: str) -> None:
        from types import SimpleNamespace

        def create(**_request):
            return SimpleNamespace(
                stop_reason="end_turn",
                model="recorded",
                content=[SimpleNamespace(type="text", text=text)],
            )

        self.beta = SimpleNamespace(messages=SimpleNamespace(create=create))


def run_one(twin: str, dry_run: bool, answers: dict[str, str] | None = None) -> dict:
    """Runs inside the pilot's own interpreter: import its app, ask, check."""
    backend = REPO / twin / "backend"
    sys.path[:0] = [str(backend), str(REPO)]
    os.chdir(backend)

    import app.main  # noqa: F401  (mounts the twin in twinkit.ask.MOUNTED)
    from twinkit import ask, ask_numbers

    mounted = ask.MOUNTED[twin]
    rows = []
    for step, question, expected in QUESTIONS[twin]:
        row: dict = {"step": step, "question": question, "expected": expected}
        context = mounted.context(3)
        if dry_run:
            request = ask.build_request(context, question, step=step, level=3)
            row["request"] = {
                "model": request["model"],
                "systemChars": sum(len(block["text"]) for block in request["system"]),
                "user": request["messages"][0]["content"],
                "keys": sorted(request),
            }
            rows.append(row)
            continue
        try:
            if answers is None:
                result = ask.answer_question(context, question, step=step, level=3)
            elif question not in answers:
                raise ask.AskError(404, "no recorded answer for this question")
            else:
                result = ask.answer_question(
                    context, question, step=step, level=3, client=RecordedClient(answers[question])
                )
        except ask.AskError as exc:
            row.update(passed=False, error=f"{exc.status_code}: {exc.detail}")
            rows.append(row)
            continue
        codes = [flag["code"] for flag in result["flags"]]
        cited = result["citations"]["steps"]
        row.update(
            answer=result["answer"],
            cited=cited,
            sources=result["citations"]["sources"],
            flags=result["flags"],
            figures=result["figures"],
            numbers=ask_numbers.summarise(result["figures"]),
            citesExpected=bool(set(cited) & set(expected)),
            passed=bool(cited) and "unknown_step" not in codes and "unknown_source" not in codes,
            caution="unlabelled_figure" in codes,
        )
        rows.append(row)
    return {"twin": twin, "stepIds": list(mounted.context(3).step_ids), "rows": rows}


def numbers_line(numbers: dict[str, int]) -> str:
    return (
        f"{numbers['quantities']} quantities read, {numbers['grounded']} grounded, "
        f"{numbers['derived']} derived, {numbers['unchecked']} unchecked, {numbers['flagged']} flagged"
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("twins", nargs="*", help=f"default: {' '.join(QUESTIONS)}")
    parser.add_argument("--dry-run", action="store_true", help="build the requests and send nothing")
    parser.add_argument("--strict", action="store_true", help="any flag fails the question")
    parser.add_argument("--answers", metavar="PATH",
                        help="check the answers in this file instead of asking; sends nothing")
    parser.add_argument("--json", metavar="PATH", help="write the full results here")
    parser.add_argument("--one", metavar="TWIN", help=argparse.SUPPRESS)
    args = parser.parse_args()

    if args.one:  # the child process, already in the pilot's interpreter
        answers = load_answers(args.answers).get(args.one, {}) if args.answers else None
        print("EVAL_ASK_RESULT " + json.dumps(run_one(args.one, args.dry_run, answers)))
        return 0

    twins = args.twins or list(QUESTIONS)
    unknown = [t for t in twins if t not in QUESTIONS]
    if unknown:
        print(f"no question set for: {', '.join(unknown)}", file=sys.stderr)
        return 2
    if args.answers and not Path(args.answers).is_file():
        print(f"NOT RUN: no answers file at {args.answers}", file=sys.stderr)
        return 2
    if not args.dry_run and not args.answers and not os.environ.get("ANTHROPIC_API_KEY", "").strip():
        print(
            "NOT RUN: ANTHROPIC_API_KEY is not set, so no question was sent and nothing "
            "was evaluated. Set the key, or use --dry-run to see the requests.",
            file=sys.stderr,
        )
        return 2

    results = []
    for twin in twins:
        python = REPO / twin / "backend" / ".venv" / "bin" / "python"
        if not python.exists():
            print(f"NOT RUN: {twin} has no backend/.venv", file=sys.stderr)
            return 2
        command = [str(python), str(Path(__file__).resolve()), "--one", twin]
        if args.dry_run:
            command.append("--dry-run")
        if args.answers:
            command += ["--answers", str(Path(args.answers).resolve())]
        out = subprocess.run(command, capture_output=True, text=True)
        line = next((l for l in out.stdout.splitlines() if l.startswith("EVAL_ASK_RESULT ")), None)
        if out.returncode != 0 or line is None:
            print(f"NOT RUN: {twin} could not be loaded\n{out.stderr}", file=sys.stderr)
            return 2
        results.append(json.loads(line[len("EVAL_ASK_RESULT "):]))

    if args.json:
        Path(args.json).write_text(json.dumps(results, indent=1, ensure_ascii=False))

    if args.dry_run:
        for result in results:
            for row in result["rows"]:
                request = row["request"]
                print(f"{result['twin']}: {request['model']}, system {request['systemChars']} chars, "
                      f"keys {request['keys']}")
                print("  " + request["user"].replace("\n", "\n  "))
        print("\nDRY RUN: nothing was sent and nothing was evaluated.")
        return 2

    if args.answers:
        print(f"REPLAY: answers read from {args.answers}; nothing was sent to any model.")

    failed = 0
    totals = {"quantities": 0, "grounded": 0, "derived": 0, "unchecked": 0, "flagged": 0}
    for result in results:
        print(f"\n{result['twin']} (step ids {result['stepIds'][0]} to {result['stepIds'][-1]})")
        twin_numbers = dict.fromkeys(totals, 0)
        for row in result["rows"]:
            ok = row["passed"] and not (args.strict and row.get("flags"))
            failed += 0 if ok else 1
            where = "any step" if row["step"] is None else f"step {row['step']}"
            print(f"  {'PASS' if ok else 'FAIL'}  [{where}] {row['question']}")
            if "error" in row:
                print(f"        error: {row['error']}")
                continue
            print(f"        cites steps {row['cited']} sources {row['sources']}"
                  f"{'' if row['citesExpected'] else '  (none of the expected ' + str(row['expected']) + ')'}")
            for flag in row["flags"]:
                print(f"        flag {flag['code']}: {flag['detail']}")
            for key in twin_numbers:
                twin_numbers[key] += row["numbers"][key]
            derived = [f for f in row["figures"] if f["status"] == "derived"]
            for figure in derived:
                print(f"        derived \"{figure['text']}\": {figure['key']}")
        print("  numbers: " + numbers_line(twin_numbers))
        for key in totals:
            totals[key] += twin_numbers[key]
    total = sum(len(r["rows"]) for r in results)
    print(f"\n{total - failed} of {total} questions passed{' (strict: no flags)' if args.strict else ''}.")
    print("All twins, numbers: " + numbers_line(totals))
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
