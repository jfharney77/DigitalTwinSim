#!/usr/bin/env python3
"""Check that every key a component serves follows the camelCase wire contract.

``twinkit/models.py`` holds the one serialization rule: Python is snake_case,
the wire is camelCase (``CamelModel`` and pydantic's ``to_camel``), and the
React frontends read the wire keys directly from hand-written ``types.ts``
files. ``to_camel`` title-cases each word, so a letter after a digit comes out
capitalised (``p_loss_5y`` is served as ``pLoss5Y``) and the frontend that
declares ``pLoss5y`` reads ``undefined``. TypeScript cannot see it. This check
can (DCI-380).

    python3 tools/check_wire_keys.py                 # every component in components.json
    python3 tools/check_wire_keys.py PhysicsME5      # just these
    python3 tools/check_wire_keys.py --answers GPU   # also walk every served answer
    python3 tools/check_wire_keys.py --json
    python3 tools/check_wire_keys.py --missing       # list wire keys no frontend type declares

What is read, per component:

* **The models.** ``app.main`` is imported in a separate interpreter, one
  component at a time (every backend's package is called ``app``), and every
  pydantic model defined under ``app`` or ``twinkit`` is walked. The key is
  what pydantic will write: the field's serialization alias, its alias, or its
  name. Aliases, inheritance and ``camel(...)`` are therefore real, not
  guessed from the source.
* **The golden store.** ``backend/tests/golden.json`` lists the top-level keys
  and the trace-row fields of every route the component answers, as served.
  That catches a key built by hand in a ``dict`` that no model describes.
* **The frontend types.** Property names inside every ``interface`` and
  ``type X = {`` block under ``frontend/src`` (tests left out), plus the
  shared ones in ``packages/twin-ui/src``.
* With ``--answers``, **every answer itself**: each route is called through
  ``twinkit.golden.answers`` and every object key at any depth is read. It
  runs every route of every component (about three minutes); the default run
  (about one) does not do it. An answer cannot say whether a key is a field
  name or data, so a dictionary keyed by name on purpose (``/api/constants``
  is keyed by the Python constant's name) is allowed by route.

Two rules fail the check:

* ``case``: a served key is not declared by the frontend, and a declared key
  differs from it only in letter case. The frontend reads a key that is not
  there.
* ``snake``: a served key is snake_case (``stream_gbps``).

A served key the frontend does not declare at all is not an error (many fields
are served and not drawn); ``--missing`` lists them.

``tools/wire_keys_allow.json`` holds the violations that are known, each with
a reason: an entry names a component, a rule and a key, or (for keys read from
answers) a route. An entry that no longer matches anything is itself an error, so the
list cannot go stale. A component whose ``app.main`` cannot be imported fails
the check: nothing was read, so nothing was checked.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

#: Where the components are. A test points this at a fixture tree.
REPO = Path(__file__).resolve().parents[1]
#: Where ``twinkit`` is: always this checkout.
HOME = Path(__file__).resolve().parents[1]
ALLOWLIST = Path(__file__).with_name("wire_keys_allow.json")
LIVE = ("reference", "built", "partial")

#: A snake_case identifier: lower-case words joined by underscores.
SNAKE = re.compile(r"[a-z][a-z0-9]*(?:_[a-z0-9]+)+")
#: Something that could be a field name at all. A key that is not (``ipsblack-40``,
#: ``A``, ``2026-12``) is data: an id used as a dictionary key.
IDENTIFIER = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")


@dataclass(frozen=True)
class Finding:
    component: str
    rule: str        # "case" | "snake" | "import"
    key: str         # the served key
    where: str       # Model.field, or "GET /api/x" for a key read from an answer
    expected: str = ""   # for "case": what the frontend declares
    status: str = "error"  # "error" | "allowed"
    reason: str = ""


# --- frontend: the property names the types declare ----------------------------

_BLOCK = re.compile(r"\b(?:interface\s+\w+[^{;=]*|type\s+\w+(?:<[^>]*>)?\s*=[^{;]*?)\{")
_PROP = re.compile(r"""(?:^|[{;,\n])\s*(?:readonly\s+)?(?:(\w+)|"([^"]+)"|'([^']+)')\s*\??\s*:""")
_COMMENT = re.compile(r"/\*.*?\*/|//[^\n]*", re.S)


def ts_keys(text: str) -> set[str]:
    """Property names inside ``interface X {...}`` and ``type X = {...}`` blocks.

    A small tokenizer, not a TypeScript parser: braces are matched from the
    opening one, so nested object types are included. Keys declared through
    mapped types or generics are not seen; the worst that does is leave a
    served key "not declared", which is not an error.
    """
    text = _COMMENT.sub("", text)
    keys: set[str] = set()
    for m in _BLOCK.finditer(text):
        depth, i = 1, m.end()
        while i < len(text) and depth:
            depth += {"{": 1, "}": -1}.get(text[i], 0)
            i += 1
        body = text[m.end() - 1:i]
        for p in _PROP.finditer(body):
            keys.add(p.group(1) or p.group(2) or p.group(3))
    return keys


def _is_test(path: Path) -> bool:
    return ".test." in path.name or ".spec." in path.name or "test" in path.parts


def frontend_keys(src: Path) -> set[str]:
    keys: set[str] = set()
    if not src.is_dir():
        return keys
    for path in sorted(src.rglob("*")):
        if path.suffix in (".ts", ".tsx") and "node_modules" not in path.parts and not _is_test(path):
            keys |= ts_keys(path.read_text(encoding="utf-8", errors="replace"))
    return keys


# --- backend: one component, in its own interpreter ----------------------------

def route_path(route: str) -> str:
    """``GET /api/run?chain=x`` and ``POST /api/simulate body=1f`` without the
    query and the body digest: the route an allowlist entry names."""
    return route.split("?")[0].split(" body=")[0]


def walk_keys(value, route: str, out: dict[str, list[str]]) -> None:
    """Every object key in a JSON answer, with each route it was seen on."""
    if isinstance(value, dict):
        for k, v in value.items():
            routes = out.setdefault(str(k), [])
            if route not in routes:
                routes.append(route)
            walk_keys(v, route, out)
    elif isinstance(value, list):
        for v in value:
            walk_keys(v, route, out)


def worker(component: str, answers: bool) -> int:
    """Print what ``component`` serves as JSON: model fields, and with
    ``answers`` every key of every answer."""
    backend = REPO / component / "backend"
    sys.path[:0] = [str(backend), str(HOME)]
    os.chdir(backend)
    real_stdout = sys.stdout
    sys.stdout = sys.stderr          # anything a backend prints at import is not the result
    import importlib

    import pydantic

    importlib.import_module("app.main")

    seen: set[type] = set()
    stack = list(pydantic.BaseModel.__subclasses__())
    fields = []
    while stack:
        cls = stack.pop()
        if cls in seen:
            continue
        seen.add(cls)
        stack.extend(cls.__subclasses__())
        module = cls.__module__ or ""
        if not (module == "app" or module.startswith("app.") or module.startswith("twinkit")):
            continue
        for name, info in cls.model_fields.items():
            fields.append({
                "where": f"{cls.__name__}.{name}",
                "key": info.serialization_alias or info.alias or name,
            })
    result = {"fields": sorted(fields, key=lambda f: f["where"]), "served": {}}
    if answers:
        from twinkit import golden

        served: dict[str, list[str]] = {}
        for route, payload in golden.answers(golden._load_app(backend),
                                             golden.static_config(REPO / component / "frontend")):
            walk_keys(payload, route_path(route), served)
        result["served"] = served
    json.dump(result, real_stdout)
    return 0


def read_backend(component: str, answers: bool) -> tuple[dict | None, str]:
    cmd = [sys.executable, str(Path(__file__).resolve()), "--worker", component,
           "--root", str(REPO)]
    if answers:
        cmd.append("--answers")
    p = subprocess.run(cmd, capture_output=True, text=True)
    if p.returncode != 0:
        tail = (p.stderr.strip().splitlines() or ["no output"])[-1]
        return None, tail
    return json.loads(p.stdout), ""


def golden_keys(component: str) -> dict[str, str]:
    """Top-level keys and trace-row fields of every recorded route."""
    store = REPO / component / "backend" / "tests" / "golden.json"
    out: dict[str, str] = {}
    if store.exists():
        for entry in json.loads(store.read_text(encoding="utf-8")).get("routes", []):
            for group in ("keys", "fields"):
                for key in entry.get(group) or {}:
                    out.setdefault(key, route_path(entry.get("route", "golden.json")))
    return out


# --- the rules -----------------------------------------------------------------

def judge(component: str, served: list[tuple[str, str]], declared: set[str]) -> list[Finding]:
    """Apply both rules to ``served``, a list of (key, where)."""
    by_lower: dict[str, set[str]] = {}
    for d in declared:
        by_lower.setdefault(d.lower(), set()).add(d)
    found: dict[tuple[str, str], tuple[list[str], str]] = {}
    for key, where in served:
        if not IDENTIFIER.fullmatch(key):
            continue
        if SNAKE.fullmatch(key):
            found.setdefault(("snake", key), ([], ""))[0].append(where)
        elif key not in declared and key.lower() in by_lower:
            expected = ", ".join(sorted(by_lower[key.lower()]))
            found.setdefault(("case", key), ([], expected))[0].append(where)
    # one finding per key; every place that serves it is named
    return [Finding(component, rule, key, ", ".join(dict.fromkeys(wheres)), expected)
            for (rule, key), (wheres, expected) in found.items()]


def missing(served: list[tuple[str, str]], declared: set[str]) -> list[str]:
    lowered = {d.lower() for d in declared}
    return sorted({k for k, _ in served
                   if IDENTIFIER.fullmatch(k) and k not in declared and k.lower() not in lowered})


def load_allowlist(path: Path = ALLOWLIST) -> list[dict]:
    if not path.exists():
        return []
    entries = json.loads(path.read_text(encoding="utf-8")).get("allow", [])
    for e in entries:
        if not (all(e.get(k) for k in ("component", "rule", "reason")) and (e.get("key") or e.get("route"))):
            raise SystemExit(f"{path.name}: every entry needs component, rule, reason "
                             f"and a key or a route: {e}")
    return entries


def _is_route(where: str) -> bool:
    return where.split(" ")[0] in ("GET", "POST", "PUT", "PATCH", "DELETE")


def _matches(entry: dict, f: Finding) -> bool:
    """A key entry allows one key of one component wherever it is served. A
    route entry allows the keys read from that route's answers (every key, or
    the one it names), for one component or for ``*``; it never covers a model
    field, so a key that a model also serves is still an error."""
    if entry["rule"] != f.rule or entry["component"] not in (f.component, "*"):
        return False
    if "route" in entry:
        wheres = f.where.split(", ")
        return entry.get("key", f.key) == f.key and all(_is_route(w) for w in wheres) \
            and entry["route"] in wheres
    return entry["key"] == f.key


def apply_allowlist(findings: list[Finding], allow: list[dict], read: set[str],
                    answers: bool = False) -> tuple[list[Finding], list[dict]]:
    """Mark allowed findings; return them with the entries that matched nothing.

    A finding read from several routes is allowed when entries cover all of
    them. An entry for a component that was not read this run is not stale,
    and neither is a route entry on a run without ``--answers``."""
    used: set[int] = set()
    out = []
    for f in findings:
        hits = [i for i, e in enumerate(allow) if _matches(e, f)]
        keyed = [i for i in hits if "route" not in allow[i]]
        covered = {allow[i]["route"] for i in hits if "route" in allow[i]}
        if keyed or (hits and covered >= set(f.where.split(", "))):
            used.update(hits)
            reason = allow[(keyed or hits)[0]]["reason"]
            f = Finding(**{**asdict(f), "status": "allowed", "reason": reason})
        out.append(f)
    stale = []
    for i, e in enumerate(allow):
        if i in used:
            continue
        if "route" in e:
            if answers and (e["component"] in read or (e["component"] == "*" and read)):
                stale.append(e)
        elif e["component"] in read:
            stale.append(e)
    return out, stale


def components() -> list[str]:
    data = json.loads((REPO / "components.json").read_text(encoding="utf-8"))["components"]
    return sorted(c["directory"] for c in data
                  if c["status"] in LIVE
                  and (REPO / c["directory"] / "backend" / "app" / "main.py").exists())


def check_component(component: str, shared: set[str], answers: bool,
                    progress=None) -> tuple[list[Finding], dict]:
    declared = frontend_keys(REPO / component / "frontend" / "src") | shared
    data, error = read_backend(component, answers)
    stats = {"fields": 0, "goldenKeys": 0, "answerKeys": 0, "declared": len(declared), "missing": []}
    if data is None:
        return [Finding(component, "import", "app.main", "backend/app/main.py", reason=error)], stats
    served = [(f["key"], f["where"]) for f in data["fields"]]
    stats["fields"] = len(served)
    stored = golden_keys(component)
    stats["goldenKeys"] = len(stored)
    served += sorted(stored.items())
    stats["answerKeys"] = len(data["served"])
    served += [(key, route) for key, routes in sorted(data["served"].items()) for route in routes]
    stats["missing"] = missing(served, declared)
    return judge(component, served, declared), stats


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("components", nargs="*", metavar="COMPONENT")
    ap.add_argument("--answers", action="store_true", help="also call every route and read every key (slow)")
    ap.add_argument("--missing", action="store_true", help="list served keys no frontend type declares")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--worker", metavar="COMPONENT", help=argparse.SUPPRESS)
    ap.add_argument("--root", help=argparse.SUPPRESS)
    args = ap.parse_args(argv)
    if args.worker:
        if args.root:
            global REPO
            REPO = Path(args.root)
        return worker(args.worker, args.answers)

    known = components()
    targets = [c.strip("/") for c in args.components] or known
    bad = [c for c in targets if c not in known]
    if bad:
        ap.error(f"not a live component with a backend: {bad}")

    shared = frontend_keys(REPO / "packages" / "twin-ui" / "src")
    findings: list[Finding] = []
    stats: dict[str, dict] = {}
    for c in targets:                       # one at a time: each import is a whole backend
        found, stats[c] = check_component(c, shared, args.answers)
        findings += found
    findings, stale = apply_allowlist(findings, load_allowlist(), set(targets), args.answers)
    if args.components:                     # "*" entries are only judged on a whole-repo run
        stale = [e for e in stale if e["component"] != "*"]
    errors = [f for f in findings if f.status == "error"]
    allowed = [f for f in findings if f.status == "allowed"]

    if args.json:
        print(json.dumps({"findings": [asdict(f) for f in findings], "stale": stale,
                          "stats": stats}, indent=1))
        return 1 if errors or stale else 0

    for f in findings:
        if f.rule == "import":
            line = f"{f.component}: could not import app.main, nothing read ({f.reason})"
        elif f.rule == "case":
            line = (f"{f.component}: {f.where} is served as {f.key!r}; "
                    f"the frontend declares {f.expected!r}")
        else:
            line = f"{f.component}: {f.where} is served as snake_case {f.key!r}"
        print(("allowed  " if f.status == "allowed" else "ERROR    ") + line)
    for e in stale:
        print(f"STALE    {ALLOWLIST.name}: {e['component']} {e['rule']} "
              f"{e.get('key') or e.get('route')!r} matches nothing; remove it")
    if args.missing:
        for c in targets:
            if stats[c]["missing"]:
                print(f"{c}: {len(stats[c]['missing'])} served key(s) no type declares: "
                      + ", ".join(stats[c]["missing"]))
    total = lambda k: sum(s[k] for s in stats.values())  # noqa: E731
    print(f"{len(targets)} components, {total('fields')} model fields, "
          f"{total('goldenKeys')} golden-store keys"
          + (f", {total('answerKeys')} keys in served answers" if args.answers else "")
          + f": {len(errors)} error(s), {len(allowed)} allowed, {len(stale)} stale allow entr"
          + ("y" if len(stale) == 1 else "ies"))
    return 1 if errors or stale else 0


if __name__ == "__main__":
    raise SystemExit(main())
