#!/usr/bin/env python3
"""Cross-twin contract linter.

Every twin in this repo follows one pattern: a pure-engine FastAPI backend, a
React/Vite frontend in the Dell clean-design skin, four lifecycle scripts, the
shared reading-level mechanism, and a registered port pair. Individual twins
test their own invariants; nothing tests the pattern itself — a new twin can
silently ship without a stop script or with an unregistered port. This linter
locks the pattern in.

Run: python3 tools/check_twins.py   (exit 0 = every twin conforms)
"""

import ast
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

BACKEND_MODULES = ("models.py", "engine.py", "main.py", "leveling.py")
SCRIPTS = ("start_backend.sh", "start_frontend.sh", "start_all.sh", "stop_all.sh")
# Modules a pure engine must never import (the twins' own AST tests go
# further; this is the pattern-level echo so a twin without that test
# still gets caught).
IMPURE = {"fastapi", "uvicorn", "time", "asyncio", "threading", "socket", "requests"}
# compose runs other twins' engines: it has no engine, models or reading levels
# of its own under backend/app, and its tests are in compose/tests.
COMPOSITIONS = {"compose": ("models.py", "engine.py", "leveling.py")}
# Components nothing imports, kept on purpose or as listed debt: each
# "Twin/Component" key carries the reason (DCI-340).
UNUSED_COMPONENTS = Path(__file__).resolve().parent / "unused_components.json"


def _is_test(path):
    return ".test." in path.name or ".spec." in path.name


def unimported_components(src):
    """Names in src/components/*.tsx that no other file under src/ imports.

    Text matching on import lines, so no TypeScript toolchain is needed. A
    test file does not count as an importer, and neither does a commented-out
    import. A barrel (index.ts) would count as one; no twin has one today.
    """
    texts = {}
    for path in src.rglob("*"):
        if path.suffix in (".ts", ".tsx") and not _is_test(path):
            texts[path] = re.sub(r"^\s*//.*$", "", path.read_text(), flags=re.M)
    dead = []
    for path in sorted((src / "components").glob("*.tsx")):
        if _is_test(path):
            continue
        # from "./X", import "../components/X", import("./X")
        imports = re.compile(
            r"""\b(?:from|import)\s*\(?\s*["'][^"'\n]*/%s(?:\.tsx|\.js)?["']"""
            % re.escape(path.stem)
        )
        if not any(imports.search(t) for p, t in texts.items() if p != path):
            dead.append(path.stem)
    return dead


def check_components(root, twins, allowed, problems):
    """Every component is imported or allow-listed, and no entry is stale."""
    dead = set()
    for name in sorted(twins):
        for comp in unimported_components(root / name / "frontend" / "src"):
            key = f"{name}/{comp}"
            dead.add(key)
            if key not in allowed:
                problems.append(
                    f"{name}: frontend/src/components/{comp}.tsx is imported by "
                    f"nothing; import it, delete it, or list it with a reason "
                    f"in tools/unused_components.json"
                )
    for key, reason in sorted(allowed.items()):
        name, _, comp = key.partition("/")
        if not (isinstance(reason, str) and reason.strip()):
            problems.append(f"unused_components.json: {key} has no reason")
        if not (root / name / "frontend" / "src" / "components" / f"{comp}.tsx").exists():
            problems.append(f"unused_components.json: {key} is stale, the file is gone")
        elif key not in dead:
            problems.append(f"unused_components.json: {key} is stale, it is imported now")


def check_twin(name, ports, problems):
    twin = ROOT / name
    backend = twin / "backend"
    frontend = twin / "frontend"

    for mod in BACKEND_MODULES:
        if mod not in COMPOSITIONS.get(name, ()) and not (backend / "app" / mod).exists():
            problems.append(f"{name}: missing backend/app/{mod}")
    tests = list(((twin if name in COMPOSITIONS else backend) / "tests").glob("test_*.py"))
    if not tests:
        problems.append(f"{name}: no backend tests")

    engine = backend / "app" / "engine.py"
    if engine.exists():
        try:
            tree = ast.parse(engine.read_text())
        except SyntaxError as e:
            problems.append(f"{name}: engine.py does not parse ({e})")
        else:
            for node in ast.walk(tree):
                mods = []
                if isinstance(node, ast.Import):
                    mods = [a.name.split(".")[0] for a in node.names]
                elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
                    mods = [node.module.split(".")[0]]
                for m in mods:
                    if m in IMPURE:
                        problems.append(f"{name}: engine.py imports {m} — engines are pure")

    for script in SCRIPTS:
        path = twin / "scripts" / script
        if not path.exists():
            problems.append(f"{name}: missing scripts/{script}")
        elif not path.stat().st_mode & 0o111:
            problems.append(f"{name}: scripts/{script} is not executable")

    vite = frontend / "vite.config.ts"
    if not vite.exists():
        problems.append(f"{name}: missing frontend/vite.config.ts")
    else:
        t = vite.read_text()
        m = re.search(r"port:\s*(?:Number\(process\.env\.PORT \?\? )?(\d+)", t)
        if not m or int(m.group(1)) != ports.get("frontend"):
            problems.append(
                f"{name}: vite port {m.group(1) if m else '?'} != "
                f"registry {ports.get('frontend')}"
            )
    if not (frontend / "src" / "level.ts").exists():
        problems.append(f"{name}: missing frontend/src/level.ts (reading-level store)")
    if not (frontend / "src" / "components" / "LevelControl.tsx").exists():
        problems.append(f"{name}: missing LevelControl.tsx")

    back_script = twin / "scripts" / "start_backend.sh"
    if back_script.exists():
        m = re.search(r"--port\s+(\d+)", back_script.read_text())
        if not m or int(m.group(1)) != ports.get("backend"):
            problems.append(
                f"{name}: backend port {m.group(1) if m else '?'} != "
                f"registry {ports.get('backend')}"
            )


def check_hub(root, registry, problems):
    """The landing page shows every twin, because it reads components.json and that has them all."""
    hub = root / "index.html"
    if not hub.exists():
        problems.append("repo-root index.html (landing hub) missing")
        return
    if not re.search(r"""fetch\(\s*["']components\.json["']""", hub.read_text()):
        problems.append("index.html: the hub does not load components.json, so its list cannot be checked")
    listed = {c["name"] for c in json.loads((root / "components.json").read_text())["components"]}
    for name in sorted(set(registry) - listed):
        problems.append(f"{name}: in ports.json but not in components.json, so the hub does not show it")


def main():
    problems = []
    reg_path = ROOT / "ports.json"
    if not reg_path.exists():
        print("FAIL: ports.json missing")
        return 1
    registry = json.loads(reg_path.read_text())["twins"]

    # Every twin directory with a backend must be in the registry, and
    # vice versa — the registry and the filesystem describe the same repo.
    on_disk = {
        d.name for d in ROOT.iterdir()
        if d.is_dir() and (d / "backend" / "app").is_dir() and d.name != "CustomerSetup"
    }
    for name in sorted(on_disk - set(registry)):
        problems.append(f"{name}: built twin not in ports.json")
    for name in sorted(set(registry) - on_disk):
        problems.append(f"{name}: in ports.json but no backend on disk")

    for name in sorted(registry):
        if name in on_disk:
            check_twin(name, registry[name], problems)
    allowed = json.loads(UNUSED_COMPONENTS.read_text())["allow"]
    check_components(ROOT, set(registry) & on_disk, allowed, problems)
    check_hub(ROOT, registry, problems)

    if problems:
        print(f"FAIL — {len(problems)} problem(s):")
        for p in problems:
            print(f"  {p}")
        return 1
    print(f"ok — {len(on_disk)} twins conform to the pattern")
    return 0


if __name__ == "__main__":
    sys.exit(main())
