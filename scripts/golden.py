#!/usr/bin/env python3
"""Golden trace digests for every twin (DCI-025): record, check, accept, show.

    python3 scripts/golden.py --check                       # every component with a store
    python3 scripts/golden.py --check PhysicsCDU NvidiaMIG  # just these
    python3 scripts/golden.py --accept PhysicsCDU           # an intended change: re-pin one component
    python3 scripts/golden.py --accept PhysicsCDU --route 'GET /api/simulate?level=3'
    python3 scripts/golden.py --show PhysicsCDU --route 'GET /api/simulate?level=3'

Each component runs in its own interpreter (every backend's package is called
``app``), in parallel. The store is ``<Component>/backend/tests/golden.json``;
``<Component>/backend/tests/test_golden.py`` runs the same check inside
``pytest``. ``--accept`` records each answer twice and refuses to write if the
two runs differ: nondeterminism is a bug to fix in the twin, not to pin.

``--accept`` rewrites only the named component's store (with ``--route``, only
those entries in it). Commit the store beside the code change and say why the
answers moved: the ``golden.json`` diff is the reviewable list of what moved.
The mechanism is in ``twinkit/golden.py``.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
TEST_TEMPLATE = '''"""Every route this twin answers, pinned by digest (DCI-025, twinkit/golden.py).

The store is ``golden.json`` beside this file. When an answer changes on
purpose, re-pin it with ``python3 scripts/golden.py --accept {component}`` and
commit the store with the reason; otherwise the failure is a regression, and
its message names the route, the first differing step and the fields.
"""

from twinkit.golden import assert_golden


def test_every_route_matches_its_golden_digest(request):
    assert_golden(request.path)
'''


def components() -> list[str]:
    data = json.loads((REPO / "components.json").read_text())["components"]
    return sorted(c["directory"] for c in data
                  if c["status"] in ("reference", "built", "partial")
                  and (REPO / c["directory"] / "backend" / "app" / "main.py").exists())


# --- worker: one component, in its own interpreter -----------------------------

def worker(mode: str, component: str, routes: list[str]) -> int:
    backend = REPO / component / "backend"
    sys.path[:0] = [str(backend), str(REPO)]
    os.chdir(backend)
    from twinkit import golden

    app = golden._load_app(backend)
    cfg = golden.static_config(REPO / component / "frontend")
    store_file = golden.store_path(backend)

    if mode == "show":
        for r, p in golden.answers(app, cfg):
            if r in routes:
                print(json.dumps(golden.normalise(p), indent=1, sort_keys=True, ensure_ascii=False))
                return 0
        print(f"{component}: no such route: {routes}", file=sys.stderr)
        return 2

    pairs = golden.answers(app, cfg)
    if mode == "accept":
        fresh = golden.record(app, component, cfg)  # second, independent run
        first = {r: golden.digest(p) for r, p in pairs}
        unstable = [e["route"] for e in fresh["routes"] if first.get(e["route"]) != e["sha256"]]
        if unstable:
            print(f"{component}: nondeterministic, not written: " + ", ".join(unstable[:5]))
            return 1
        if routes:
            known = {e["route"] for e in fresh["routes"]}
            missing = [r for r in routes if r not in known]
            if missing:
                print(f"{component}: no such route: {missing}")
                return 2
            old = golden.load_store(store_file) if store_file.exists() else \
                {"component": component, "format": golden.FORMAT, "routes": []}
            keep = golden._expand(old["routes"])
            keep.update({r: e for r, e in golden._expand(fresh["routes"]).items() if r in routes})
            fresh = {**old, "format": golden.FORMAT,
                     "routes": golden._dedupe([{k: v for k, v in e.items() if k != "same"}
                                               for e in keep.values()])}
        before = store_file.read_text() if store_file.exists() else None
        golden.dump_store(store_file, fresh)
        test_file = backend / "tests" / "test_golden.py"
        if not test_file.exists() or test_file.read_text() != TEST_TEMPLATE.format(component=component):
            test_file.write_text(TEST_TEMPLATE.format(component=component))
        moved = 0 if before is None else len(golden.compare(json.loads(before), fresh))
        size = store_file.stat().st_size
        print(f"{component}: accepted {len(fresh['routes'])} routes"
              f" ({'new store' if before is None else f'{moved} changed'}), {size // 1024} KiB")
        return 0

    # check
    if not store_file.exists():
        print(f"{component}: no store (run {golden.accept_command(component)})")
        return 3
    problems = golden.check(golden.load_store(store_file), component, pairs)
    if problems:
        print(f"{component}: {len(problems)} answer(s) differ")
        for p in problems:
            print("  " + p)
        print(f"  accept on purpose with: {golden.accept_command(component)}")
        return 1
    print(f"{component}: ok ({len(pairs)} routes)")
    return 0


def run_one(mode: str, component: str, routes: list[str]) -> tuple[str, int, str]:
    cmd = [sys.executable, str(Path(__file__).resolve()), "--worker", mode, component]
    for r in routes:
        cmd += ["--route", r]
    p = subprocess.run(cmd, capture_output=True, text=True)
    return component, p.returncode, (p.stdout + p.stderr).rstrip()


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--check", nargs="*", metavar="COMPONENT")
    g.add_argument("--accept", nargs="+", metavar="COMPONENT")
    g.add_argument("--show", metavar="COMPONENT")
    g.add_argument("--worker", nargs=2, metavar=("MODE", "COMPONENT"), help=argparse.SUPPRESS)
    ap.add_argument("--route", action="append", default=[])
    ap.add_argument("--jobs", type=int, default=min(8, os.cpu_count() or 2))
    args = ap.parse_args()

    if args.worker:
        return worker(args.worker[0], args.worker[1], args.route)
    if args.show:
        if len(args.route) != 1:
            ap.error("--show needs exactly one --route")
        _, code, out = run_one("show", args.show.strip("/"), args.route)
        print(out)
        return code

    known = set(components())
    if args.accept:
        targets = [c.strip("/") for c in args.accept]
        mode = "accept"
    else:
        targets = [c.strip("/") for c in args.check] or sorted(
            c for c in known if (REPO / c / "backend" / "tests" / "golden.json").exists())
        mode = "check"
    bad = [c for c in targets if c not in known]
    if bad:
        ap.error(f"not a built component with a backend: {bad}")
    if args.route and len(targets) != 1:
        ap.error("--route needs exactly one component")

    failed = 0
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        for component, code, out in pool.map(lambda c: run_one(mode, c, args.route), targets):
            print(out)
            failed += code != 0
    if mode == "check":
        missing = sorted(known - set(targets)) if not args.check else []
        if missing:
            print(f"not recorded ({len(missing)}): {', '.join(missing)}")
        print(f"{len(targets) - failed}/{len(targets)} components match their golden store")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
