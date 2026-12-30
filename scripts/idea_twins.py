#!/usr/bin/env python3
"""Write the files of a one-idea twin that only repeat its backend's data.

    python3 scripts/idea_twins.py                 # every one-idea twin
    python3 scripts/idea_twins.py DellPeakShift   # only these
    python3 scripts/idea_twins.py --check         # fail if any is out of date
    python3 scripts/idea_twins.py --list          # which twins these are

    python3 scripts/idea_twins.py --new DellNewThing --title "New Thing" --family network \\
        --act split --about "One sentence on what it shows."

The first four write README.md, sources.json, frontend/smoke.json and the page title from
backend/app/ (see twinkit/oneidea_files.py). Run it after changing a twin's
data and before the repo's other generators, which read some of these files.

--new starts a twin: it takes the next free ports, copies the files that are
the same in every one-idea twin from DellPowerSwitchZ9864F, and adds the rows
in ports.json and gen_components.py. It writes no content. What is left to
write is backend/app/{facts,engine,anatomy,catalog,usecases,tour}.py and
backend/tests/test_idea.py; `--act` is the act's phase name and its route.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent


def idea_twins() -> list[str]:
    return sorted(p.parents[2].name for p in REPO.glob("*/backend/app/facts.py") if "twinkit.oneidea" in p.read_text())


def run(name: str, mode: str) -> tuple[str, list[str] | None, str]:
    backend = REPO / name / "backend"
    env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "PYTHONPATH": os.pathsep.join(filter(None, [str(backend), str(REPO), os.environ.get("PYTHONPATH")]))}
    venv = backend / ".venv/bin/python"
    py = str(venv) if venv.exists() else sys.executable
    out = subprocess.run([py, "-m", "twinkit.oneidea_files", mode, str(REPO / name)], capture_output=True, text=True, env=env, cwd=backend)
    return (name, json.loads(out.stdout.splitlines()[-1]), "") if out.returncode == 0 else (name, None, out.stderr.strip())


def _new_twin_module():
    spec = importlib.util.spec_from_file_location("new_twin", REPO / "scripts/new_twin.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


#: Written for each twin by hand, or by this script and golden.py from what was written.
OWN = {"backend/app/facts.py", "backend/app/engine.py", "backend/app/anatomy.py", "backend/app/catalog.py", "backend/app/usecases.py",
       "backend/app/tour.py", "backend/tests/test_idea.py", "backend/tests/golden.json", "frontend/public/thumb.svg", "frontend/smoke.json",
       "README.md", "sources.json"}
SKIP = {"node_modules", "__pycache__", ".venv", "dist", "dist-static", "logs", ".pytest_cache"}


def new(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(prog="idea_twins.py --new")
    ap.add_argument("name")
    for flag in ("--title", "--family", "--act", "--about"):
        ap.add_argument(flag, required=True)
    a = ap.parse_args(argv)
    nt = _new_twin_module()
    if (REPO / a.name).exists() or not re.fullmatch(r"[A-Z][A-Za-z0-9]+", a.name) or not re.fullmatch(r"[a-z]+(-[a-z]+)*", a.act):
        print(f"{a.name}: exists already, or the name or act is not usable", file=sys.stderr)
        return 2
    template = REPO / TEMPLATE
    with nt.repo_lock(REPO):
        ports = json.loads((REPO / "ports.json").read_text())
        old = ports["twins"][TEMPLATE]
        backend, frontend = nt.allocate_ports(ports)
        old_title = re.search(r'TITLE = "([^"]+)"', (template / "frontend/src/product.ts").read_text()).group(1)
        swaps = [(TEMPLATE, a.name), (nt.kebab(TEMPLATE), nt.kebab(a.name)), (old_title, a.title), (str(old["backend"]), str(backend)),
                 (str(old["frontend"]), str(frontend)), ("/api/split", f"/api/{a.act}"), ('get("/split")', f'get("/{a.act}")'),
                 ("get_split", "get_" + a.act.replace("-", "_")), ("the Z9864F-ON twin", f"the {a.title} twin")]
        for src in sorted(template.rglob("*")):
            rel = src.relative_to(template)
            if src.is_dir() or SKIP & set(rel.parts) or rel.as_posix() in OWN:
                continue
            text = src.read_text()
            for was, now in swaps:
                text = text.replace(was, now)
            dst = REPO / a.name / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_text(text)
            shutil.copymode(src, dst)
        ports["twins"][a.name] = {**old, "backend": backend, "frontend": frontend, "proxyDefault": backend}
        nt.write_atomic(REPO / "ports.json", nt.dump_ports(ports))
        table = REPO / "scripts/gen_components.py"
        nt.write_atomic(table, nt.insert_editorial(table.read_text(), a.name, a.family, "built", a.about, TEMPLATE))
    print(f"{a.name}: backend {backend}, frontend {frontend}. Write its data, then run this script, scripts/golden.py --accept and the generators.")
    return 0


TEMPLATE = "DellPowerSwitchZ9864F"


def main(argv: list[str]) -> int:
    if argv[:1] == ["--new"]:
        return new(argv[1:])
    if {"-h", "--help"} & set(argv):
        print(__doc__)
        return 0
    known = idea_twins()
    names = [a for a in argv if not a.startswith("-")] or known
    if set(names) - set(known) or {a for a in argv if a.startswith("-")} - {"--check", "--list"}:
        print(__doc__, file=sys.stderr)
        return 2
    if "--list" in argv:
        print("\n".join(known))
        return 0
    check = "--check" in argv
    bad = False
    with ThreadPoolExecutor(4) as pool:
        for name, files, error in pool.map(lambda n: run(n, "check" if check else "write"), names):
            if files is None:
                print(f"{name}: {error}", file=sys.stderr)
                bad = True
            elif files:
                print(f"{name}: {', '.join(files)} {'out of date' if check else 'written'}")
                bad = bad or check
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
