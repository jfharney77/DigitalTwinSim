"""Golden trace digests: today's answers, compared with the accepted ones.

``assert_deterministic`` proves a twin says the same thing twice in one run.
This module proves it says what it said when its answers were last accepted
(DCI-025). For every request static hosting would snapshot (every GET route at
every reading level and scenario, plus the POST bodies known ahead of time;
the enumeration lives here and follows ``scripts/build_static.py``), it keeps
a digest of the canonical answer and enough per-step and per-field digests to
say *where* an answer moved, not only that it did.

The store is one file per component, ``<Component>/backend/tests/golden.json``,
beside the component's ``tests/test_golden.py``, so ``pytest <Component>``
(one CI shard) and the root ``pytest`` both check it.

    python3 scripts/golden.py --check [Component ...]
    python3 scripts/golden.py --accept Component [--route 'GET /api/x?level=3']
    python3 scripts/golden.py --show Component --route 'GET /api/x?level=3'

Canonical form: key-sorted compact JSON, floats rounded to 9 significant
digits (the one normalisation; anything else that varies is a bug in the twin).
Prose is hashed with everything else: a wording change is accepted on purpose.

Pure stdlib + pydantic (through :mod:`twinkit.static_dispatch`). The only IO is
reading ``frontend/static.json`` and the store, in the helpers named so.
"""

from __future__ import annotations

import base64
import hashlib
import itertools
import json
import os
from pathlib import Path
from typing import Any, Iterable

from .static_dispatch import api_routes, body_key, dispatch, route_params

__all__ = [
    "LEVELS", "FORMAT", "normalise", "canonical_json", "digest", "answers",
    "summarise", "record", "build_store", "compare", "check", "load_store", "dump_store", "assert_golden",
    "store_path", "accept_command",
]

#: Reading levels every leveled route is enumerated at (as build_static.py).
LEVELS = ["1", "2", "3", "4", "5"]
#: Bump when the canonical form or the entry shape changes (every pin moves).
FORMAT = 1
#: Short digests for steps, fields and keys: enough to locate a change.
SHORT = 8
#: Keys tried, in order, for the head's one-line description of a step.
HEAD_KEYS = ("phase", "t", "tH", "t_h", "tS", "t_s", "tMs", "time", "step", "id", "label")
#: Per-step digests only locate a change (the full sha256 decides), so they
#: are shorter: a 1-in-16-million collision would misplace the report, not hide it.
ROW = 6
#: At most this many numeric fields of the final step are kept in ``tail``.
TAIL_FIELDS = 12
#: A store larger than this on disk is written packed, without losing anything.
COMPACT_OVER = 256 * 1024
#: The parts of an entry a packed one may give as differences from another.
DELTA_PARTS = ("keys", "fields", "tail")
#: ... and those it leaves out when they are equal.
SAME_PARTS = ("trace", "steps", "head")


# --- canonical form ------------------------------------------------------------

def normalise(value: Any) -> Any:
    """Floats to 9 significant digits (and -0.0 to 0.0); tuples to lists.
    Key order is left to the JSON dump (``sort_keys``). Dispatches on the exact
    type because this runs over every leaf of every answer."""
    t = type(value)
    if t is float:
        r = float(format(value, ".9g"))
        return 0.0 if r == 0 else r
    if t is dict:
        return {k if type(k) is str else str(k): normalise(v) for k, v in value.items()}
    if t is list or t is tuple:
        return [normalise(v) for v in value]
    if isinstance(value, float):  # a float subclass
        return normalise(float(value))
    return value


def canonical_json(value: Any) -> str:
    return json.dumps(normalise(value), sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False)


def digest(value: Any, length: int | None = None) -> str:
    return _hash(normalise(value), length)


def _hash(normalised: Any, length: int | None = None) -> str:
    """sha256 of a value already passed through :func:`normalise`."""
    text = json.dumps(normalised, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    h = hashlib.sha256(text.encode("utf-8")).hexdigest()
    return h[:length] if length else h


# --- enumeration (mirrors scripts/build_static.py) -----------------------------

def static_config(frontend: Path) -> dict[str, Any]:
    path = Path(frontend) / "static.json"
    return json.loads(path.read_text()) if path.exists() else {}


def _find_bodies(value: Any, model: Any, found: list) -> None:
    if isinstance(value, dict):
        for k, v in value.items():
            if isinstance(v, dict) and k.lower() in ("scenario", "body", "request"):
                try:
                    model.model_validate(v)
                    found.append(v)
                except Exception:
                    pass
            _find_bodies(v, model, found)
    elif isinstance(value, list):
        for v in value:
            _find_bodies(v, model, found)


def route_key(method: str, path: str, query: dict[str, str] | None = None,
              body: Any = None) -> str:
    if method == "POST":
        return f"POST {path} body={body_key(body)}"
    q = "&".join(f"{k}={v}" for k, v in sorted((query or {}).items()))
    return f"GET {path}" + (f"?{q}" if q else "")


def answers(app: Any, cfg: dict[str, Any] | None = None) -> list[tuple[str, Any]]:
    """``[(route key, payload)]`` for every request static hosting would answer:
    the same GET product (level x scenario x ``static.json`` params, default
    included), skipping the same prefixes, and the same prebaked POST bodies."""
    cfg = cfg or {}
    # ``goldenSkip`` is for an answer that depends on files git does not track.
    skip = tuple(cfg.get("skip", [])) + tuple(cfg.get("goldenSkip", []))
    enumerated: dict[str, list[str]] = {"level": LEVELS, **cfg.get("params", {})}
    if "scenario" not in enumerated:
        status, listing = dispatch(app, "GET", "/api/scenarios", {})
        if status == 200 and isinstance(listing, list):
            enumerated["scenario"] = [s["id"] for s in listing if isinstance(s, dict) and "id" in s]

    out: list[tuple[str, Any]] = []
    snapshots: list[Any] = []
    for route in api_routes(app):
        if skip and route.path.startswith(skip):
            continue
        if "GET" not in route.methods:
            continue
        params = route_params(route)
        if any(p["kind"] == "path" for p in params.values()):
            continue
        axes, ok = [], True
        for name, spec in params.items():
            values = enumerated.get(name)
            if values is None:
                if spec["required"]:
                    ok = False
                axes.append([(name, None)])
            else:
                head = [] if spec["required"] else [(name, None)]
                axes.append(head + [(name, v) for v in values])
        if not ok:
            continue
        for combo in itertools.product(*axes):
            query = {k: v for k, v in combo if v is not None}
            status, payload = dispatch(app, "GET", route.path, query)
            if status != 200:
                continue
            snapshots.append(payload)
            out.append((route_key("GET", route.path, query), payload))

    for route in api_routes(app):
        if "POST" not in route.methods or (skip and route.path.startswith(skip)):
            continue
        models = [p["type"] for p in route_params(route).values() if p["kind"] == "body"]
        if not models:
            continue
        bodies: list[dict] = list(cfg.get("postBodies", {}).get(route.path, []))
        _find_bodies(snapshots, models[0], bodies)
        seen: set[str] = set()
        for body in bodies:
            key = body_key(body)
            if key in seen:
                continue
            seen.add(key)
            status, payload = dispatch(app, "POST", route.path, {}, body)
            if status == 200:
                out.append((route_key("POST", route.path, body=body), payload))
    return out


# --- one entry per answer -------------------------------------------------------

def _find_trace(payload: Any) -> tuple[str, list] | None:
    """The answer's step list: the payload itself if it is a list of objects,
    else the longest list of objects within two levels (``trace`` wins ties)."""
    def is_steps(v: Any) -> bool:
        return isinstance(v, list) and len(v) >= 2 and all(isinstance(x, dict) for x in v)

    if is_steps(payload):
        return "", payload
    best: tuple[int, int, str, list] | None = None

    def consider(path: str, v: Any) -> None:
        nonlocal best
        if is_steps(v):
            name = path.rsplit(".", 1)[-1]
            rank = (len(v), 1 if name in ("trace", "steps", "states") else 0)
            if best is None or rank > best[:2]:
                best = (rank[0], rank[1], path, v)

    if isinstance(payload, dict):
        for k, v in payload.items():
            consider(k, v)
            if isinstance(v, dict):
                for k2, v2 in v.items():
                    consider(f"{k}.{k2}", v2)
    return (best[2], best[3]) if best else None


def _head_of(step: dict) -> dict:
    return {k: normalise(step[k]) for k in HEAD_KEYS
            if k in step and isinstance(step[k], (str, int, float)) and not isinstance(step[k], bool)}


def summarise(route: str, payload: Any) -> dict[str, Any]:
    payload = normalise(payload)
    entry: dict[str, Any] = {"route": route, "sha256": _hash(payload)}
    if isinstance(payload, dict):
        entry["keys"] = {k: _hash(v, SHORT) for k, v in sorted(payload.items())}
    found = _find_trace(payload)
    if found:
        where, steps = found
        fields = sorted({k for s in steps for k in s})
        entry["trace"] = where
        entry["steps"] = len(steps)
        entry["rows"] = " ".join(_hash(s, ROW) for s in steps)
        entry["fields"] = {f: _hash([s.get(f) for s in steps], SHORT) for f in fields}
        entry["head"] = [_head_of(s) for s in steps[:3]]
        last = steps[-1]
        tail = {k: last[k] for k in sorted(last)
                if isinstance(last[k], (int, float)) and not isinstance(last[k], bool)}
        entry["tail"] = dict(list(tail.items())[:TAIL_FIELDS])
    return entry


def _dedupe(entries: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Sorted by route; an answer byte-identical to an earlier one (a level the
    route does not read, the default spelled out) keeps only its digest and a
    pointer to the first route that gave it."""
    first: dict[str, str] = {}
    out = []
    for e in sorted(entries, key=lambda e: e["route"]):
        if e["sha256"] in first:
            out.append({"route": e["route"], "sha256": e["sha256"], "same": first[e["sha256"]]})
        else:
            first[e["sha256"]] = e["route"]
            out.append(e)
    return out


def _expand(entries: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    by = {e["route"]: e for e in entries}
    return {r: ({**by[e["same"]], "route": r} if "same" in e and e["same"] in by else e)
            for r, e in by.items()}


def record(app: Any, component: str, cfg: dict[str, Any] | None = None,
           routes: Iterable[str] | None = None) -> dict[str, Any]:
    wanted = set(routes) if routes else None
    return build_store(component, [(r, p) for r, p in answers(app, cfg)
                                   if wanted is None or r in wanted])


def build_store(component: str, pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    return {"component": component, "format": FORMAT,
            "routes": _dedupe([summarise(r, p) for r, p in pairs])}


# --- comparison -----------------------------------------------------------------

def _locate(old: dict, new: dict, payload: Any = None) -> list[str]:
    """Where one route's answer moved: keys, first differing step, fields."""
    out: list[str] = []
    ok, nk = old.get("keys", {}), new.get("keys", {})
    moved_keys = sorted(k for k in set(ok) | set(nk) if ok.get(k) != nk.get(k))
    if moved_keys:
        out.append("top-level keys changed: " + ", ".join(moved_keys))
    if "rows" in old and "rows" in new:
        orows, nrows = old["rows"].split(), new["rows"].split()
        if len(orows) != len(nrows):
            out.append(f"steps: {len(orows)} -> {len(nrows)}")
        first = next((i for i, (a, b) in enumerate(zip(orows, nrows)) if a != b),
                     None if len(orows) == len(nrows) else min(len(orows), len(nrows)))
        fields = sorted(f for f in set(old["fields"]) | set(new["fields"])
                        if old["fields"].get(f) != new["fields"].get(f))
        if first is not None:
            where = f" of {new['trace']}" if new.get("trace") else ""
            out.append(f"first differing step{where}: {first}")
        if fields:
            out.append("fields that differ somewhere in the trace: " + ", ".join(fields))
        if first is not None and payload is not None:
            found = _find_trace(payload)
            if found and first < len(found[1]):
                step = found[1][first]
                shown = {f: normalise(step.get(f)) for f in fields[:6]}
                out.append(f"step {first} {canonical_json(_head_of(step))} now reads: "
                           + canonical_json(shown)[:400])
        for f, v in new.get("tail", {}).items():
            if old.get("tail", {}).get(f, v) != v and len(out) < 12:
                out.append(f"final step {f}: {old['tail'][f]} -> {v}")
    return out


def _diff(component: str, old: dict[str, dict], new_digests: dict[str, str],
          entry_for: Any) -> list[str]:
    problems: list[str] = []
    for r in sorted(set(old) - set(new_digests)):
        problems.append(f"{component}: {r}: no longer answered")
    for r in sorted(set(new_digests) - set(old)):
        problems.append(f"{component}: {r}: new route, not in the store")
    groups: dict[tuple[str, str], list[str]] = {}
    for r in sorted(set(old) & set(new_digests)):
        if old[r]["sha256"] != new_digests[r]:
            groups.setdefault((old[r]["sha256"], new_digests[r]), []).append(r)
    for routes in groups.values():
        r = routes[0]
        new, payload = entry_for(r)
        detail = _locate(old[r], new, payload)
        also = f" (and {len(routes) - 1} more that gave the same answer: {', '.join(routes[1:4])}{', ...' if len(routes) > 4 else ''})" if len(routes) > 1 else ""
        problems.append(f"{component}: {r}: answer changed{also}\n    "
                        + "\n    ".join(detail or ["(no step list; the whole answer differs)"]))
    return problems


def compare(stored: dict[str, Any], fresh: dict[str, Any]) -> list[str]:
    """Differences between two stores, empty when they agree."""
    if stored.get("format") != FORMAT:
        return [f"store format {stored.get('format')} != {FORMAT}: re-record every route"]
    new = _expand(fresh.get("routes", []))
    return _diff(fresh.get("component", "?"), _expand(stored.get("routes", [])),
                 {r: e["sha256"] for r, e in new.items()}, lambda r: (new[r], None))


def check(stored: dict[str, Any], component: str, pairs: list[tuple[str, Any]]) -> list[str]:
    """Today's answers against the store. Only the full digest is computed per
    route; the per-step and per-field summary is built only for a route that
    moved, to say where."""
    if stored.get("format") != FORMAT:
        return [f"store format {stored.get('format')} != {FORMAT}: re-record every route"]
    payloads = dict(pairs)
    return _diff(component, _expand(stored.get("routes", [])),
                 {r: digest(p) for r, p in pairs},
                 lambda r: (summarise(r, payloads[r]), payloads[r]))


# --- the store and the per-component test --------------------------------------

def store_path(backend: Path) -> Path:
    return Path(backend) / "tests" / "golden.json"


def load_store(path: Path) -> dict[str, Any]:
    store = json.loads(Path(path).read_text())
    return {**store, "routes": _unpack(store["routes"])} if "routes" in store else store


def _pack(entries: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """The same entries in fewer bytes; :func:`_unpack` gives them back exactly.

    ``rows`` is written as base64 (``rows64``). An entry whose ``keys``,
    ``fields`` or ``tail`` mostly repeat an entry already written in full names
    it (``like``) and keeps only the values that differ. ``like`` and ``same``
    are positions in the list. ``sha256`` is always written, so what a check
    compares does not depend on this."""
    at = {e["route"]: i for i, e in enumerate(entries)}
    full: list[dict[str, Any]] = []
    out = []
    for entry in entries:
        e = dict(entry)
        if "same" in e:
            e["same"] = at[e["same"]]
        if e.get("rows"):
            e["rows64"] = base64.b64encode(bytes.fromhex(e.pop("rows").replace(" ", ""))).decode()
        best, best_size = None, len(json.dumps(e)) * 3 // 4  # worth a pointer only if a quarter goes
        for base in full if "fields" in e else ():
            if any(set(base.get(p, ())) != set(e.get(p, ())) for p in DELTA_PARTS):
                continue
            d = {**e, "like": at[base["route"]]}
            for part in DELTA_PARTS:
                if part in e:
                    d[part] = {k: v for k, v in e[part].items() if base[part][k] != v}
            for part in SAME_PARTS:
                if base[part] == e[part]:
                    del d[part]
            size = len(json.dumps(d))
            if size < best_size:
                best, best_size = d, size
        if best is None and "fields" in e:
            full.append(e)
        out.append(best or e)
    return out


def _unpack(entries: list[dict[str, Any]]) -> list[dict[str, Any]]:
    out = []
    for entry in entries:
        e = dict(entry)
        if isinstance(e.get("same"), int):
            e["same"] = entries[e["same"]]["route"]
        if "like" in e:
            base = entries[e.pop("like")]
            for part in DELTA_PARTS:
                if part in base:
                    e[part] = {**base[part], **e[part]}
            for part in SAME_PARTS:
                e.setdefault(part, base[part])
        if "rows64" in e:
            rows = base64.b64decode(e.pop("rows64")).hex()
            e["rows"] = " ".join(rows[i:i + ROW] for i in range(0, len(rows), ROW))
        out.append(e)
    return out


def _render(store: dict[str, Any]) -> str:
    head = {k: v for k, v in store.items() if k != "routes"}
    lines = [json.dumps(e, separators=(",", ":"), ensure_ascii=False) for e in store["routes"]]
    return json.dumps(head, ensure_ascii=False)[:-1] + ',\n "routes": [\n  ' + ",\n  ".join(lines) + "\n ]\n}\n"


def dump_store(path: Path, store: dict[str, Any]) -> None:
    """One route per line, so the file's diff is the list of what moved. A
    store over ``COMPACT_OVER`` bytes is written packed (:func:`_pack`)."""
    text = _render(store)
    if len(text.encode()) > COMPACT_OVER:
        packed = _pack(store["routes"])
        assert _unpack(packed) == store["routes"]
        text = _render({**store, "routes": packed})
    else:
        assert json.loads(text) == store
    Path(path).write_text(text)


def accept_command(component: str, route: str | None = None) -> str:
    cmd = f"python3 scripts/golden.py --accept {component}"
    return cmd + (f" --route '{route}'" if route else "")


def _load_app(backend: Path) -> Any:
    import importlib

    main = importlib.import_module("app.main")
    app = getattr(main, "app", None)
    if app is None or not hasattr(app, "routes"):
        app = next(v for v in vars(main).values() if hasattr(v, "routes") and hasattr(v, "router"))
    return app


def assert_golden(test_file: Any) -> None:
    """The body of every ``<Component>/backend/tests/test_golden.py``.

    Pass the test item's path (pytest's ``request.path``), not ``__file__``:
    in the root suite's importlib mode, byte-identical test modules in two
    components can resolve to one module object, whose ``__file__`` names
    only the first."""
    backend = Path(test_file).resolve().parent.parent
    component = backend.parent.name
    store = store_path(backend)
    assert store.exists(), f"{component}: no golden store; run {accept_command(component)}"
    cwd = os.getcwd()
    os.chdir(backend)
    try:
        app = _load_app(backend)
        cfg = static_config(backend.parent / "frontend")
        pairs = answers(app, cfg)
    finally:
        os.chdir(cwd)
    problems = check(load_store(store), component, pairs)
    if problems:
        shown = problems[:8] + ([f"... and {len(problems) - 8} more"] if len(problems) > 8 else [])
        raise AssertionError(
            f"{component}: {len(problems)} answer(s) differ from the golden store "
            f"({store.relative_to(backend.parent.parent) if backend.parent.parent in store.parents else store}).\n"
            + "\n".join(shown)
            + f"\nIf the change is intended, accept it: {accept_command(component)}"
            + "\nand commit tests/golden.json with the reason. Otherwise this is a regression."
        )
