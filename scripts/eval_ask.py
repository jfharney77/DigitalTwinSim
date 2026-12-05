#!/usr/bin/env python3
"""Evaluate "Ask the twin" (future_enhancements/31) against the live model.

For each pilot twin, a fixed set of questions is put to the assistant through
the same code path the backend route uses (``twinkit.ask``). An answer passes
when it cites at least one step id that exists in the twin's trace and cites
no step or source id that does not exist. An answer that quotes a figure
without calling it illustrative is reported as a caution, and fails only
under ``--strict``.

    python3 scripts/eval_ask.py                    # all three pilots
    python3 scripts/eval_ask.py DellIR7000         # one
    python3 scripts/eval_ask.py --dry-run          # build the requests, send nothing
    python3 scripts/eval_ask.py --json out.json    # keep the answers

This calls the Claude API and costs money: 12 requests, each carrying one
twin's content (about 10,000 to 15,000 input tokens, cached after the first
request per twin). It needs ``ANTHROPIC_API_KEY`` and the ``anthropic``
package in each pilot's ``backend/.venv`` (``pip install -r requirements.txt``).
Without a key it exits 2 and says so; ``--dry-run`` needs neither.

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


def run_one(twin: str, dry_run: bool) -> dict:
    """Runs inside the pilot's own interpreter: import its app, ask, check."""
    backend = REPO / twin / "backend"
    sys.path[:0] = [str(backend), str(REPO)]
    os.chdir(backend)

    import app.main  # noqa: F401  (mounts the twin in twinkit.ask.MOUNTED)
    from twinkit import ask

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
            result = ask.answer_question(context, question, step=step, level=3)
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
            citesExpected=bool(set(cited) & set(expected)),
            passed=bool(cited) and "unknown_step" not in codes and "unknown_source" not in codes,
            caution="unlabelled_figure" in codes,
        )
        rows.append(row)
    return {"twin": twin, "stepIds": list(mounted.context(3).step_ids), "rows": rows}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("twins", nargs="*", help=f"default: {' '.join(QUESTIONS)}")
    parser.add_argument("--dry-run", action="store_true", help="build the requests and send nothing")
    parser.add_argument("--strict", action="store_true", help="an unlabelled figure fails the question")
    parser.add_argument("--json", metavar="PATH", help="write the full results here")
    parser.add_argument("--one", metavar="TWIN", help=argparse.SUPPRESS)
    args = parser.parse_args()

    if args.one:  # the child process, already in the pilot's interpreter
        print("EVAL_ASK_RESULT " + json.dumps(run_one(args.one, args.dry_run)))
        return 0

    twins = args.twins or list(QUESTIONS)
    unknown = [t for t in twins if t not in QUESTIONS]
    if unknown:
        print(f"no question set for: {', '.join(unknown)}", file=sys.stderr)
        return 2
    if not args.dry_run and not os.environ.get("ANTHROPIC_API_KEY", "").strip():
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

    failed = 0
    for result in results:
        print(f"\n{result['twin']} (step ids {result['stepIds'][0]} to {result['stepIds'][-1]})")
        for row in result["rows"]:
            ok = row["passed"] and not (args.strict and row.get("caution"))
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
    total = sum(len(r["rows"]) for r in results)
    print(f"\n{total - failed} of {total} questions passed.")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
