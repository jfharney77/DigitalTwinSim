#!/usr/bin/env python3
"""Budgets for what a reader downloads: each frontend's bundle and each trace.

Two figures per component, both measured, neither estimated:

* **bundle**: the gzip size of every `.js` and `.css` file under the built
  `<Component>/frontend/dist/`, summed. gzip level 9, the same bytes on every
  machine. Nothing is built here; build first (`scripts/build_frontends.sh`).
* **trace**: the size in bytes of the body the component's trace endpoint
  (`traceEndpoint` in components.json) returns for its default request,
  serialized as FastAPI serializes it. The endpoint is called in-process
  through `twinkit.static_dispatch`, one subprocess per component (every
  backend's package is called `app`), under the component's own
  `backend/.venv` when it has one and this interpreter otherwise.

    python3 scripts/check_budgets.py                  # measure and print the tables
    python3 scripts/check_budgets.py --check          # ...and fail on anything over its ceiling
    python3 scripts/check_budgets.py --update         # rewrite budgets.json from what was measured
    python3 scripts/check_budgets.py GPU DellIR7000   # only these components
    python3 scripts/check_budgets.py --check --report budgets-report.txt   # what CI publishes

`budgets.json` holds, per component and per figure, the value measured at the
last `--update` and a ceiling above it: 20% more, or 2 KiB more where 20% is
less than that (a 1 kB trace would otherwise fail on one added sentence).
`--check` compares against the ceiling only. When a twin legitimately grows,
rerun `--update` for it and commit the new row; the diff is the review.

What `--check` fails on: a figure over its ceiling, a component with no row or
a row with no ceiling for a figure that was measured, a row for a component
that no longer exists, a trace endpoint that could not be read, and a frontend
with no `dist/` (so a missing build is never a pass). `--allow-missing-dist`
turns that last one into a note, for a pipeline that built only some frontends.

A trace endpoint that only answers POST needs a body. It is taken from
`traceRequests` in budgets.json when the component has an entry there (hand
written, kept across `--update`; DellAlienware's is the page's opening state),
else from `frontend/static.json` (`postBodies`, the bodies the static build
prebakes), else from the first object the component's own GET routes serve
that validates as the body model, else `{}`. The table names which.
"""

from __future__ import annotations

import argparse
import gzip
import json
import math
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
BUDGETS = REPO / "budgets.json"
LIVE = ("reference", "built", "partial")

HEADROOM = 1.2          # a ceiling is this multiple of the measured value...
MIN_SLACK_BYTES = 2048  # ...and never closer than this to it

BUNDLE = "bundleGzipBytes"
TRACE = "traceBytes"
FIGURES = {BUNDLE: "bundle", TRACE: "trace"}

COMMENT = (
    "Written by scripts/check_budgets.py --update; checked by --check. "
    "bundleGzipBytes is the gzip size of every .js and .css under frontend/dist; "
    "traceBytes is the size of the default response of the component's trace endpoint. "
    "current is what was measured, ceiling is what fails the check."
)


# Bodies for trace endpoints that only answer POST and serve no default body
# anywhere. Seeds budgets.json's `traceRequests`, which is then the source.
DEFAULT_TRACE_REQUESTS = {
    "DellAlienware": {
        "note": "The page's opening state: the default profile on its default adapter.",
        "body": {"scenario": {
            "profileId": "m18-r2", "adapterId": "barrel-280", "startBatteryPct": 30,
            "thermalMode": "balanced", "workload": "gaming",
        }},
    },
}


# ---- measuring ----------------------------------------------------------------

def gzip_size(data: bytes) -> int:
    return len(gzip.compress(data, compresslevel=9, mtime=0))


def bundle_gzip_bytes(dist: Path) -> dict | None:
    """`{"js": n, "css": n, "total": n}` for a built dist/, or None when there
    is no build (no directory, or one with no JS in it)."""
    if not dist.is_dir():
        return None
    sizes = {"js": 0, "css": 0}
    for p in sorted(dist.rglob("*")):
        if p.is_file() and p.suffix in (".js", ".css"):
            sizes[p.suffix[1:]] += gzip_size(p.read_bytes())
    if sizes["js"] == 0:
        return None
    return {**sizes, "total": sizes["js"] + sizes["css"]}


def payload_bytes(payload) -> int:
    """The size of a response body as FastAPI's JSONResponse would send it."""
    return len(json.dumps(payload, separators=(",", ":"), ensure_ascii=False).encode("utf-8"))


def ceiling_for(current: int) -> int:
    return max(math.ceil(current * HEADROOM), current + MIN_SLACK_BYTES)


# ---- the worker: one component's trace, in that component's interpreter ----------

def _first_valid_body(value, model):
    if isinstance(value, dict):
        if value:
            try:
                model.model_validate(value)
                return value
            except Exception:
                pass
        for v in value.values():
            found = _first_valid_body(v, model)
            if found is not None:
                return found
    elif isinstance(value, list):
        for v in value:
            found = _first_valid_body(v, model)
            if found is not None:
                return found
    return None


def _worker(directory: str, endpoint: str, request: dict | None = None) -> dict:
    backend = REPO / directory / "backend"
    sys.path[:0] = [str(backend), str(REPO)]
    os.chdir(backend)
    from twinkit.static_dispatch import api_routes, dispatch, route_params
    from app.main import app

    routes = [r for r in api_routes(app) if r.path == endpoint]
    methods = set().union(*(r.methods or set() for r in routes)) if routes else set()
    if "GET" in methods:
        method, body, source = "GET", None, ""
    elif "POST" in methods:
        method, body, source = "POST", {}, "empty body"
        route = next(r for r in routes if "POST" in (r.methods or set()))
        models = [p["type"] for p in route_params(route).values() if p["kind"] == "body"]
        cfg_path = REPO / directory / "frontend" / "static.json"
        cfg = json.loads(cfg_path.read_text()) if cfg_path.exists() else {}
        prebaked = cfg.get("postBodies", {}).get(endpoint, [])
        if request and "body" in request:
            body, source = request["body"], "budgets.json traceRequests"
        elif prebaked:
            body, source = prebaked[0], "static.json postBodies"
        elif models:
            for r in sorted(api_routes(app), key=lambda r: r.path):
                if "GET" not in (r.methods or set()) or "{" in r.path:
                    continue
                if any(p["required"] for p in route_params(r).values()):
                    continue
                try:
                    status, served = dispatch(app, "GET", r.path, {})
                except Exception:
                    continue
                found = _first_valid_body(served, models[0]) if status == 200 else None
                if found is not None:
                    body, source = found, f"first valid body in GET {r.path}"
                    break
    else:
        return {"error": f"no GET or POST route at {endpoint}"}

    status, payload = dispatch(app, method, endpoint, {}, body)
    if status != 200:
        return {"error": f"{method} {endpoint} answered {status}: {json.dumps(payload)[:200]}"}
    raw = json.dumps(payload, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    return {"bytes": len(raw), "gzip": gzip_size(raw), "method": method, "body": source}


def read_trace(component: dict, request: dict | None = None) -> dict:
    """Run the worker for one component. Never raises: a failure is a row."""
    directory = component["directory"]
    if not (REPO / directory / "backend" / "app" / "main.py").is_file():
        return {"error": "no backend/app/main.py"}
    venv = REPO / directory / "backend" / ".venv" / "bin" / "python"
    py = str(venv) if venv.exists() else sys.executable
    try:
        out = subprocess.run(
            [py, str(Path(__file__).resolve()), "--worker", directory, component["traceEndpoint"],
             json.dumps(request or {})],
            capture_output=True, text=True, timeout=300,
            env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"},
        )
    except subprocess.TimeoutExpired:
        return {"error": "timed out after 300 s"}
    if out.returncode != 0:
        tail = (out.stderr.strip().splitlines() or ["no output"])[-1]
        return {"error": f"worker failed: {tail[:200]}"}
    return json.loads(out.stdout.strip().splitlines()[-1])


def measure(components: list[dict], jobs: int = 8, requests: dict | None = None) -> dict[str, dict]:
    """`{name: {"bundle": {...}|None, "trace": {...}}}` for each component."""
    requests = requests or {}
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        traces = list(pool.map(lambda c: read_trace(c, requests.get(c["name"])), components))
    return {
        c["name"]: {
            "bundle": bundle_gzip_bytes(REPO / c["directory"] / "frontend" / "dist"),
            "trace": t,
        }
        for c, t in zip(components, traces)
    }


def figures_of(measured: dict[str, dict]) -> dict[str, dict]:
    """The two budgeted numbers per component; None where one was not measured."""
    return {
        name: {
            BUNDLE: m["bundle"]["total"] if m.get("bundle") else None,
            TRACE: m["trace"].get("bytes") if m.get("trace") else None,
        }
        for name, m in measured.items()
    }


# ---- checking (pure: no disk, no subprocess; twinkit/tests/test_budgets.py) ------

def check(figures: dict[str, dict], budgets: dict, *, expect_all_rows: bool = True) -> list[dict]:
    """Compare measured figures with the budget rows. Returns problems, each
    `{"component", "kind", "figure", "message"}`; an empty list is a pass.

    kinds: `over` (a figure above its ceiling), `no-row` (a measured component
    budgets.json does not list), `no-ceiling` (a row without that figure),
    `not-measured` (a figure that could not be measured), `stale-row` (a row
    for a component that was not measured; only with `expect_all_rows`)."""
    rows = budgets.get("components", {})
    problems: list[dict] = []

    def add(component, kind, figure, message):
        problems.append({"component": component, "kind": kind, "figure": figure, "message": message})

    for name in sorted(figures):
        row = rows.get(name)
        if row is None:
            add(name, "no-row", None, "no row in budgets.json: run scripts/check_budgets.py --update " + name)
        for key, label in FIGURES.items():
            value = figures[name].get(key)
            if value is None:
                add(name, "not-measured", key, f"{label} was not measured")
                continue
            if row is None:
                continue
            limit = (row.get(key) or {}).get("ceiling")
            if limit is None:
                add(name, "no-ceiling", key, f"the row has no {label} ceiling: run --update {name}")
            elif value > limit:
                over = 100.0 * (value - limit) / limit
                add(name, "over", key,
                    f"{label} is {value:,} bytes, over its ceiling of {limit:,} by {over:.1f}%")
    if expect_all_rows:
        for name in sorted(set(rows) - set(figures)):
            add(name, "stale-row", None, "a row in budgets.json for a component that is not live")
    return problems


def updated_budgets(figures: dict[str, dict], previous: dict, *, replace_all: bool) -> dict:
    """budgets.json after an --update. A figure that was not measured keeps the
    row it had (so an unbuilt frontend does not lose its budget)."""
    old = previous.get("components", {})
    rows = {} if replace_all else dict(old)
    for name, f in figures.items():
        row = dict(old.get(name, {}))
        for key in FIGURES:
            if f.get(key) is not None:
                row[key] = {"current": f[key], "ceiling": ceiling_for(f[key])}
        rows[name] = {k: row[k] for k in FIGURES if k in row}
    return {
        "_comment": COMMENT,
        "headroom": HEADROOM,
        "minSlackBytes": MIN_SLACK_BYTES,
        "traceRequests": previous.get("traceRequests", DEFAULT_TRACE_REQUESTS),
        "components": {k: rows[k] for k in sorted(rows)},
    }


# ---- reporting ------------------------------------------------------------------

def _kb(n: int | None) -> str:
    return "-" if n is None else f"{n / 1024:,.1f}"


def _pct(value: int | None, limit: int | None) -> str:
    return "-" if value is None or not limit else f"{100.0 * value / limit:.0f}%"


def _table(headers: list[str], rows: list[list[str]]) -> list[str]:
    widths = [max(len(h), *(len(r[i]) for r in rows)) if rows else len(h) for i, h in enumerate(headers)]
    def line(cells):
        return "  ".join(
            c.ljust(w) if i == 0 or headers[i] == "request" else c.rjust(w)
            for i, (c, w) in enumerate(zip(cells, widths))
        ).rstrip()
    return [line(headers), line(["-" * w for w in widths]), *(line(r) for r in rows)]


def report(measured: dict[str, dict], budgets: dict, problems: list[dict]) -> str:
    rows = budgets.get("components", {})
    over = {(p["component"], p["figure"]) for p in problems if p["kind"] == "over"}

    def limit(name, key):
        return ((rows.get(name) or {}).get(key) or {}).get("ceiling")

    bundles, unbuilt = [], []
    for name, m in measured.items():
        if m["bundle"] is None:
            unbuilt.append(name)
        else:
            bundles.append((m["bundle"]["total"], name, m["bundle"]))
    bundles.sort(key=lambda t: (-t[0], t[1]))
    lines = [f"Frontend bundles, gzip of every .js and .css in dist/ ({len(bundles)} built), largest first", ""]
    lines += _table(
        ["component", "gzip kB", "js kB", "css kB", "ceiling kB", "of ceiling", ""],
        [[name, _kb(total), _kb(b["js"]), _kb(b["css"]), _kb(limit(name, BUNDLE)),
          _pct(total, limit(name, BUNDLE)), "OVER" if (name, BUNDLE) in over else ""]
         for total, name, b in bundles],
    )
    if unbuilt:
        lines += ["", f"No dist/ ({len(unbuilt)}), bundle not measured: " + ", ".join(sorted(unbuilt))]

    traces, failed = [], []
    for name, m in measured.items():
        if "bytes" in m["trace"]:
            traces.append((m["trace"]["bytes"], name, m["trace"]))
        else:
            failed.append((name, m["trace"].get("error", "unknown")))
    traces.sort(key=lambda t: (-t[0], t[1]))
    lines += ["", f"Trace responses, bytes of the default response ({len(traces)} read), largest first", ""]
    lines += _table(
        ["component", "kB", "gzip kB", "ceiling kB", "of ceiling", "", "request"],
        [[name, _kb(size), _kb(t["gzip"]), _kb(limit(name, TRACE)), _pct(size, limit(name, TRACE)),
          "OVER" if (name, TRACE) in over else "",
          t["method"] + (f" ({t['body']})" if t.get("body") else "")]
         for size, name, t in traces],
    )
    for name, why in sorted(failed):
        lines.append(f"  {name}: trace not read: {why}")

    lines.append("")
    if problems:
        lines.append(f"{len(problems)} problem(s):")
        lines += [f"  {p['component']}: {p['message']}" for p in problems]
    else:
        lines.append("Every measured figure is within its ceiling.")
    return "\n".join(lines) + "\n"


# ---- command line -----------------------------------------------------------------

def live_components() -> list[dict]:
    data = json.loads((REPO / "components.json").read_text())
    return sorted(
        (c for c in data["components"] if c["status"] in LIVE and c.get("traceEndpoint")),
        key=lambda c: c["name"],
    )


def load_budgets(path: Path) -> dict:
    if path.exists():
        return json.loads(path.read_text())
    return {"traceRequests": DEFAULT_TRACE_REQUESTS, "components": {}}


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if argv[:1] == ["--worker"]:
        print(json.dumps(_worker(argv[1], argv[2], json.loads(argv[3]) if len(argv) > 3 else None)))
        return 0

    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("components", nargs="*", help="only these (default: every live component)")
    ap.add_argument("--check", action="store_true", help="exit 1 on any problem")
    ap.add_argument("--update", action="store_true", help="rewrite budgets.json from the measurements")
    ap.add_argument("--allow-missing-dist", action="store_true",
                    help="a frontend with no dist/ is a note, not a failure")
    ap.add_argument("--report", metavar="FILE", help="also write the tables to FILE")
    ap.add_argument("--budgets", metavar="FILE", default=str(BUDGETS),
                    help="the budgets file to read and, with --update, write (default: budgets.json)")
    ap.add_argument("--jobs", type=int, default=8)
    args = ap.parse_args(argv)
    if args.check and args.update:
        ap.error("--check and --update do different things; run one")

    components = live_components()
    if args.components:
        wanted = {n.strip("/") for n in args.components}
        unknown = wanted - {c["name"] for c in components}
        if unknown:
            ap.error("not a live component with a trace endpoint: " + ", ".join(sorted(unknown)))
        components = [c for c in components if c["name"] in wanted]
    whole = not args.components

    budgets_path = Path(args.budgets)
    budgets = load_budgets(budgets_path)
    measured = measure(components, args.jobs, budgets.get("traceRequests"))
    figures = figures_of(measured)

    if args.update:
        budgets = updated_budgets(figures, budgets, replace_all=whole)
        budgets_path.write_text(json.dumps(budgets, indent=1) + "\n")

    problems = check(figures, budgets, expect_all_rows=whole)
    notes = []
    if args.allow_missing_dist:
        notes = [p for p in problems if p["kind"] == "not-measured" and p["figure"] == BUNDLE]
        problems = [p for p in problems if p not in notes]

    text = report(measured, budgets, problems)
    if notes:
        text += f"Allowed: {len(notes)} frontend(s) with no dist/ were not checked.\n"
    if args.update:
        text += f"Rewrote {budgets_path.name}: {len(budgets['components'])} rows.\n"
    sys.stdout.write(text)
    if args.report:
        Path(args.report).write_text(text)

    if args.update:
        # A trace that cannot be read is a failure even here: its row was not written.
        return 1 if any(p["kind"] == "not-measured" and p["figure"] == TRACE for p in problems) else 0
    return 1 if args.check and problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
