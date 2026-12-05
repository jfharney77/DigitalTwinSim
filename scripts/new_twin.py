#!/usr/bin/env python3
"""Start a new twin as a renamed, registered copy of an existing one.

Every twin began as a copy of another: rename a package, change two ports in
five files, delete a stale lockfile, add a row to three registries. Parallel
agents collided on ports and workspace names in every round. This does the
copy in one step and under one lock.

    python3 scripts/new_twin.py DellNewThing --template DellPowerStore
    python3 scripts/new_twin.py DellNewThing --template DellPowerStore --dry-run
    python3 scripts/new_twin.py DellNewThing --template DellPowerStore --repo /path/to/checkout

What it does, in order, holding an exclusive lock on the repository directory:

1. Allocates the next free backend and frontend ports from ``ports.json``.
2. Copies the template, leaving out what must not be copied: virtualenvs,
   ``node_modules``, build output, caches, lockfiles, the template's
   photographs and their lock entries, its generated thumbnail and
   ``sources.json``, and its Markdown (README, specs, verification record).
3. Renames: the directory name wherever it is written, the npm workspace name,
   both ports in every file that carries them, the page and API title.
4. Removes the template's signature tour id (a placeholder id takes its
   place, in ``tour.py``, the tests and the smoke manifest) and strips the
   code that referred to the uncopied photographs.
5. Writes a README stub that opens with ``## What's missing`` and
   ``backend/tests/test_new_twin_placeholders.py``, whose tests fail until the
   template's claims have been replaced. Tests that checked the uncopied
   photographs become failing placeholders too.
6. Registers the twin: ``ports.json``, an ``EDITORIAL`` row in
   ``scripts/gen_components.py``, the generated ``backend/conftest.py``, then
   the repository's own generators (components, thumbnail, sources, Open
   Graph tags, CI lists, doc tables), each only if the repository has it.

If anything fails before registration is complete, the copy is removed and the
registries are put back as they were.

What it deliberately does not do is listed by ``--help`` and printed after a
run. The short version: it writes no engine, no anatomy and no prose; it does
not install anything; it does not touch the course, the buying scenarios, the
customer setups, ``status_watch.json`` or the signature-id list in CLAUDE.md.
"""

from __future__ import annotations

import argparse
import ast
import contextlib
import hashlib
import importlib.util
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import time

try:  # POSIX only; the repository is developed on Linux and built on Linux CI.
    import fcntl
except ImportError:  # pragma: no cover
    fcntl = None

DEFAULT_REPO = pathlib.Path(__file__).resolve().parent.parent

#: Directory and file names never copied, wherever they are in the template.
DROP_NAMES = {
    # environments, build output, caches, runtime output
    ".venv", "venv", "node_modules", "dist", "dist-static", "dist-gallery",
    "__pycache__", ".pytest_cache", ".hypothesis", ".mypy_cache", ".ruff_cache",
    ".vite", "logs", "media", "test-results", ".env",
    # lockfiles: the workspace name inside them is the template's
    "package-lock.json", "npm-shrinkwrap.json", "yarn.lock", "pnpm-lock.yaml",
    # photographs and their provenance: they illustrate the template's product
    "photos.lock.json", "images.json",
    # generated from the template; regenerated for the new twin
    "sources.json", "thumb.svg", "og.png",
}
DROP_SUFFIXES = (".pyc", ".pyo", ".tsbuildinfo", ".log")
#: Paths relative to the template that are dropped whole.
DROP_PATHS = {"frontend/public/photos", "backend/sessions"}
#: Raster files under frontend/public are photographs (the drawn schematics are
#: SVG). twinkit/tests/test_images.py refuses one with no lock entry, and the
#: lock is the template's, so none is copied.
RASTER_SUFFIXES = (".jpg", ".jpeg", ".png", ".webp", ".gif", ".avif")

#: The id the template's signature tour step is renamed to. Deep links, the
#: course and CLAUDE.md key on signature ids, so the template's must not ship
#: under a second name.
PLACEHOLDER_SIGNATURE = "placeholder-{kebab}-signature-step"

PLACEHOLDER_TEST = "test_new_twin_placeholders.py"
README_MARKER = "<!-- new_twin.py: generated stub. Delete this line when the README is written. -->"
DESCRIPTION_PREFIX = "TODO"

#: Backend modules whose text is the template's claims: the placeholder test
#: fails for each one that is still byte-identical to the generated copy.
CLAIM_MODULES = ("engine", "anatomy", "catalog", "usecases", "tour", "presets", "scenarios", "labs")

#: Files where a bare number equal to a template port is the port. Elsewhere
#: only a number written as a port (``localhost:8001``, ``port=8001``) is
#: changed, so an engine constant that happens to equal a port is left alone.
PORT_FILES = re.compile(
    r"(^|/)(vite\.config\.[cm]?[jt]s|package\.json|smoke\.json|index\.html|Dockerfile[^/]*|\.env[^/]*)$"
    r"|^scripts/|^backend/app/main\.py$|\.(sh|ya?ml|toml|ini|cfg)$"
)
PORT_CONTEXT = r"((?:localhost|127\.0\.0\.1|0\.0\.0\.0|\bhost)\s*:\s*|\bports?\s*[=:]\s*|\bport\s+)"

NOT_DONE = """\
Deliberately not done:
  - No engine, anatomy, catalog, tour or prose is written. The copy still
    makes the template's claims, and the placeholder tests fail until each
    content module has been changed.
  - Nothing is installed: no backend/.venv, no npm install. The root
    package-lock.json does not know the new workspace until `npm install`
    is run at the repository root.
  - No photographs: none are copied, fetched or locked. Add them through
    images.json and scripts/fetch_images.py.
  - The course (Learn/), the buying scenarios (scenarios/prices.json), the
    customer setups, compose/, status_watch.json, crossrefs.json and the
    signature-id list in CLAUDE.md are not touched. Add the twin to each
    when it has something true to say there.
  - No per-component CLAUDE.md, spec or VERIFICATION.md is written, and the
    template's are not copied.
  - sources.json, if generated, lists the template's URLs as `unrecorded`;
    it is not evidence that anybody read them for this product.
  - File names inside the twin are not renamed, and prose that names the
    template's product is left for the author (the run lists where).
  - No git operation, no server start, no test run, no port probe: a port
    is free when ports.json says so.
"""


class NewTwinError(Exception):
    """A refusal with a message for the person running the script."""


# ---------------------------------------------------------------------------
# small helpers
# ---------------------------------------------------------------------------

def kebab(name: str) -> str:
    """``DellPowerEdgeXE9712`` -> ``dell-power-edge-xe9712``."""
    s = re.sub(r"([a-z0-9])([A-Z])", r"\1-\2", name)
    s = re.sub(r"([A-Z]+)([A-Z][a-z])", r"\1-\2", s)
    return s.lower()


def spaced(name: str) -> str:
    """``DellPowerEdgeXE9712`` -> ``Dell Power Edge XE9712``: a default title."""
    s = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", name)
    return re.sub(r"([A-Z]+)([A-Z][a-z])", r"\1 \2", s)


def read_text(path: pathlib.Path) -> str | None:
    """The file as UTF-8 text, or None for a binary file."""
    try:
        data = path.read_bytes()
    except OSError:
        return None
    if b"\0" in data:
        return None
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        return None


def write_atomic(path: pathlib.Path, text: str) -> None:
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix="." + path.name + ".")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(text)
        if path.exists():
            shutil.copymode(path, tmp)
        else:
            os.chmod(tmp, 0o644)
        os.replace(tmp, path)
    except BaseException:
        with contextlib.suppress(OSError):
            os.unlink(tmp)
        raise


@contextlib.contextmanager
def repo_lock(repo: pathlib.Path):
    """An exclusive lock every run against this repository shares.

    The lock is on the repository directory itself, so it needs no lock file,
    leaves nothing behind, and cannot be replaced out from under a waiter the
    way a rewritten ``ports.json`` would be.
    """
    if fcntl is None:  # pragma: no cover
        raise NewTwinError("new_twin.py needs fcntl (POSIX) for its port lock")
    fd = os.open(repo, os.O_RDONLY)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)
        yield
    finally:
        with contextlib.suppress(OSError):
            fcntl.flock(fd, fcntl.LOCK_UN)
        os.close(fd)


# ---------------------------------------------------------------------------
# ports
# ---------------------------------------------------------------------------

def allocate_ports(registry: dict) -> tuple[int, int]:
    """The next free ``(backend, frontend)`` pair: one above the highest
    registered, skipping anything any twin or reservation already holds."""
    twins = registry.get("twins", {})
    taken: set[int] = set()
    for entry in twins.values():
        taken.update(v for v in entry.values() if isinstance(v, int))
    taken.update(v for v in registry.get("reserved", {}).values() if isinstance(v, int))
    backends = [e["backend"] for e in twins.values() if isinstance(e.get("backend"), int)]
    frontends = [e["frontend"] for e in twins.values() if isinstance(e.get("frontend"), int)]
    if not backends or not frontends:
        raise NewTwinError("ports.json registers no twin to count on from")
    backend = max(backends) + 1
    while backend in taken:
        backend += 1
    taken.add(backend)
    frontend = max(frontends) + 1
    while frontend in taken:
        frontend += 1
    return backend, frontend


def dump_ports(registry: dict) -> str:
    return json.dumps(registry, indent=1) + "\n"


def replace_ports(rel: str, text: str, mapping: dict[int, int]) -> tuple[str, list[int]]:
    """Rewrite the template's ports in one file.

    Returns the new text and the template ports that still appear as bare
    numbers (left alone because the file is not a configuration file and the
    number is not written as a port).
    """
    everywhere = bool(PORT_FILES.search(rel))
    left = []
    for old, new in mapping.items():
        if everywhere:
            text = re.sub(rf"(?<![\w.]){old}(?![\w]|\.\d)", str(new), text)
        else:
            text = re.sub(rf"{PORT_CONTEXT}{old}(?!\d)", lambda m: m.group(1) + str(new), text, flags=re.I)
            if re.search(rf"(?<![\w.]){old}(?![\w]|\.\d)", text):
                left.append(old)
    return text, left


# ---------------------------------------------------------------------------
# registration in scripts/gen_components.py
# ---------------------------------------------------------------------------

def insert_editorial(text: str, name: str, family: str, status: str, description: str, template: str) -> str:
    """Add one row at the end of the ``EDITORIAL`` table."""
    head = re.search(r"^EDITORIAL\b[^\n]*=\s*\{\s*$", text, flags=re.M)
    if not head:
        raise NewTwinError("scripts/gen_components.py has no EDITORIAL table to add a row to")
    close = re.compile(r"^\}\s*$", flags=re.M).search(text, head.end())
    if not close:
        raise NewTwinError("scripts/gen_components.py: the EDITORIAL table is never closed")
    if re.search(rf'^\s*"{re.escape(name)}"\s*:', text[head.end():close.start()], flags=re.M):
        raise NewTwinError(f"{name} already has an EDITORIAL row in scripts/gen_components.py")
    row = (
        f"\n    # --- generated by scripts/new_twin.py from {template}: write the description ---\n"
        f"    {json.dumps(name)}: ({json.dumps(family)}, {json.dumps(status)},\n"
        f"            {json.dumps(description)}),\n"
    )
    before = text[:close.start()]
    if not before.endswith("\n"):
        before += "\n"
    return before.rstrip("\n") + "\n" + row + text[close.start():]


def editorial_names(text: str) -> set[str]:
    head = re.search(r"^EDITORIAL\b[^\n]*=\s*\{\s*$", text, flags=re.M)
    if not head:
        return set()
    close = re.compile(r"^\}\s*$", flags=re.M).search(text, head.end())
    body = text[head.end():close.start() if close else len(text)]
    return set(re.findall(r'^\s*"([A-Za-z0-9_]+)"\s*:', body, flags=re.M))


# ---------------------------------------------------------------------------
# photographs: strip the code that pointed at files that were not copied
# ---------------------------------------------------------------------------

def _offsets(source: bytes) -> list[int]:
    starts = [0]
    for line in source.splitlines(keepends=True):
        starts.append(starts[-1] + len(line))
    return starts


def _span(node: ast.AST, starts: list[int]) -> tuple[int, int]:
    return (starts[node.lineno - 1] + node.col_offset, starts[node.end_lineno - 1] + node.end_col_offset)


def _apply(source: bytes, edits: list[tuple[int, int, bytes]]) -> bytes:
    """Apply non-overlapping edits; an edit inside another is dropped."""
    edits = sorted(edits, key=lambda e: (e[0], -(e[1])))
    kept: list[tuple[int, int, bytes]] = []
    for e in edits:
        if kept and e[0] < kept[-1][1]:
            continue
        kept.append(e)
    for start, end, new in reversed(kept):
        source = source[:start] + new + source[end:]
    return source


def is_photo_url(value: object, urls: frozenset[str] = frozenset()) -> bool:
    return isinstance(value, str) and (value.startswith("/photos/") or value in urls)


def _string_names(tree: ast.AST) -> dict[str, str]:
    """Module-level ``NAME = "text"``: what an f-string url may interpolate."""
    env: dict[str, str] = {}
    for node in getattr(tree, "body", []):
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name) \
                and isinstance(node.value, ast.Constant) and isinstance(node.value.value, str):
            env[node.targets[0].id] = node.value.value
    return env


def _text(node: ast.AST, env: dict[str, str]) -> str | None:
    """The string a literal or a simple f-string (``f"{_PHOTOS}/a.webp"``) is."""
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    if isinstance(node, ast.JoinedStr):
        parts = []
        for v in node.values:
            if isinstance(v, ast.Constant) and isinstance(v.value, str):
                parts.append(v.value)
            elif isinstance(v, ast.FormattedValue) and isinstance(v.value, ast.Name) and v.value.id in env \
                    and v.format_spec is None and v.conversion == -1:
                parts.append(env[v.value.id])
            else:
                return None
        return "".join(parts)
    return None


def _is_photo_call(node: ast.AST, urls: frozenset[str], env: dict[str, str]) -> bool:
    if not isinstance(node, ast.Call):
        return False
    return any(kw.arg in ("url", "src") and is_photo_url(_text(kw.value, env), urls) for kw in node.keywords)


def photo_literals(source: bytes, urls: frozenset[str]) -> list[str]:
    """Strings in a module that still name an uncopied photograph."""
    tree = ast.parse(source)
    env = _string_names(tree)
    found = {_text(n, env) for n in ast.walk(tree) if isinstance(n, (ast.Constant, ast.JoinedStr))}
    return sorted(t for t in found if is_photo_url(t, urls) and t.rsplit("/", 1)[-1])


def _rebuild_sequence(node, drop: set[int], source: bytes, starts: list[int]) -> bytes:
    opener, closer = (b"[", b"]") if isinstance(node, ast.List) else (b"(", b")")
    kept = [source[slice(*_span(e, starts))] for e in node.elts if id(e) not in drop]
    if isinstance(node, ast.Tuple) and len(kept) == 1:
        return opener + kept[0] + b"," + closer
    return opener + b", ".join(kept) + closer


def _rebuild_dict(node: ast.Dict, drop: set[int], source: bytes, starts: list[int]) -> bytes:
    pairs = []
    for k, v in zip(node.keys, node.values):
        if id(v) in drop:
            continue
        value = source[slice(*_span(v, starts))]
        pairs.append(b"**" + value if k is None else source[slice(*_span(k, starts))] + b": " + value)
    return b"{" + b", ".join(pairs) + b"}"


def strip_photos_source(source: bytes, urls: frozenset[str] = frozenset()) -> tuple[bytes, set[str]]:
    """Remove references to uncopied photographs from one Python module.

    ``urls`` are the served paths of the files that were not copied; anything
    under ``/photos/`` counts as well. A constructor call carrying such a
    ``url=`` is removed from the list
    or dict that holds it, or becomes ``None`` where it was assigned or passed.
    Then every ``photo_id="<removed id>"`` becomes ``None`` and every dict
    entry keyed by a removed id is removed. Returns the new source and the
    removed photo ids.
    """
    removed: set[str] = set()

    def first_pass(src: bytes) -> bytes:
        tree = ast.parse(src)
        env = _string_names(tree)
        starts = _offsets(src)
        parents = {child: parent for parent in ast.walk(tree) for child in ast.iter_child_nodes(parent)}
        by_container: dict[int, tuple[ast.AST, set[int]]] = {}
        edits = []
        for node in ast.walk(tree):
            if not _is_photo_call(node, urls, env):
                continue
            for kw in node.keywords:
                if kw.arg == "id" and isinstance(kw.value, ast.Constant) and isinstance(kw.value.value, str):
                    removed.add(kw.value.value)
            parent = parents.get(node)
            if isinstance(parent, (ast.List, ast.Tuple)) or (isinstance(parent, ast.Dict) and node in parent.values):
                by_container.setdefault(id(parent), (parent, set()))[1].add(id(node))
            else:
                edits.append((*_span(node, starts), b"None"))
        for container, drop in by_container.values():
            if not hasattr(container, "end_lineno"):
                continue
            new = (_rebuild_dict if isinstance(container, ast.Dict) else _rebuild_sequence)(container, drop, src, starts)
            edits.append((*_span(container, starts), new))
        return _apply(src, edits)

    out = first_pass(source)
    if removed:
        out = _second_only(out, removed)
    ast.parse(out)  # never write a module this broke
    return out, removed


def local_image_urls(source: bytes) -> set[str]:
    """Served paths (``url="/x.svg"``) a module still hands to a constructor."""
    return {
        kw.value.value
        for node in ast.walk(ast.parse(source)) if isinstance(node, ast.Call)
        for kw in node.keywords
        if kw.arg in ("url", "src") and isinstance(kw.value, ast.Constant)
        and isinstance(kw.value.value, str) and kw.value.value.startswith("/")
    }


def empty_photo_regions(source: bytes) -> bytes:
    """``PHOTO_REGIONS = {...}`` -> ``{}``: with no picture left in the twin,
    the table of what each tour photo shows has nothing true to say."""
    tree = ast.parse(source)
    starts = _offsets(source)
    edits = []
    for node in tree.body:
        target = None
        if isinstance(node, ast.Assign) and len(node.targets) == 1:
            target = node.targets[0]
        elif isinstance(node, ast.AnnAssign):
            target = node.target
        if isinstance(target, ast.Name) and target.id == "PHOTO_REGIONS" \
                and isinstance(node.value, ast.Dict) and node.value.keys:
            edits.append((*_span(node.value, starts), b"{}"))
    out = _apply(source, edits)
    ast.parse(out)
    return out


def photo_test_pattern(removed: set[str]) -> re.Pattern:
    """What marks a test as one about the photographs: it says "photo"
    anywhere, or names a removed photo id or file. Deliberately
    broad: a test that would still have passed is a smaller loss than a
    failure nobody can tell from a real one, and each is listed by name."""
    names = [r"photo", r"images\.json"]
    names += [rf"(?<![\w-]){re.escape(i)}(?![\w-])" for i in sorted(removed)]
    return re.compile("|".join(names), flags=re.I)


def placeholder_photo_tests(source: str, removed: set[str], template: str) -> tuple[str, list[str]]:
    """Turn each test that checked the uncopied photographs into a named,
    failing placeholder, with its body kept below the failure for whoever adds
    photographs back. Returns the new source and the original test names."""
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return source, []
    pattern = photo_test_pattern(removed)
    lines = source.splitlines(keepends=True)
    renamed: list[str] = []
    inserts: list[tuple[int, str]] = []
    for node in tree.body:
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) or not node.name.startswith("test_"):
            continue
        segment = "".join(lines[node.lineno - 1:node.end_lineno])
        # Handing PHOTO_REGIONS to the shared tour check is not a photo test.
        segment = re.sub(r"photo_regions\s*=\s*[\w.]+", "", segment)
        if not pattern.search(segment):
            continue
        body = node.body
        first = body[0]
        is_doc = isinstance(first, ast.Expr) and isinstance(getattr(first, "value", None), ast.Constant) \
            and isinstance(first.value.value, str)
        anchor = body[1] if is_doc and len(body) > 1 else first
        after_doc_only = is_doc and len(body) == 1
        indent = " " * anchor.col_offset
        message = (
            f"PLACEHOLDER (scripts/new_twin.py): this test checked {template}'s photographs, which were "
            f"not copied. Add this twin's own (images.json, scripts/fetch_images.py) and restore the "
            f"test as {node.name}, or delete it."
        )
        line = f"{indent}raise AssertionError({message!r})\n"
        at = first.end_lineno if after_doc_only else anchor.lineno - 1
        inserts.append((at, line))
        def_line = node.lineno - 1
        lines[def_line] = re.sub(
            rf"\bdef {re.escape(node.name)}\b", f"def test_placeholder_photos__{node.name[5:]}", lines[def_line], count=1
        )
        renamed.append(node.name)
    for at, line in sorted(inserts, reverse=True):
        lines.insert(at, line)
    out = "".join(lines)
    if renamed:
        ast.parse(out)
    return out, renamed


# ---------------------------------------------------------------------------
# the files this writes
# ---------------------------------------------------------------------------

def readme_stub(p: "Plan") -> str:
    return f"""# {p.name}

## What's missing

Everything that makes this a twin of its own. It is a renamed copy of `{p.template}` made by `scripts/new_twin.py`: the engine, the map, the catalog, the tour and every sentence still describe `{p.template}`. `backend/tests/{PLACEHOLDER_TEST}` fails until that has changed.

{README_MARKER}

## Start it

```bash
scripts/dev.sh {p.name}        # backend :{p.backend_port}, frontend :{p.frontend_port}
```

## Before the status can move from `partial` to `built`

- Replace the engine, anatomy, catalog, use cases and tour. Each one is listed in the placeholder test until its text differs from the copy.
- Name the signature tour step. It is `{p.signature_placeholder}` now, in `backend/app/tour.py`, `backend/tests/test_tour.py` and `frontend/smoke.json`.
- Write the one-line description in the `EDITORIAL` table of `scripts/gen_components.py`, then run `python3 scripts/gen_components.py` and `python3 scripts/gen_docs.py`.
- Add photographs through `images.json` and `scripts/fetch_images.py` if the twin shows any. None were copied.
- Rewrite this README: the invariant list, and the split between sourced, illustrative and unpublished numbers. Then delete the `## What's missing` block.
- Run `npm install` at the repository root so the lockfile learns the `{p.package_name}` workspace.
- Delete `backend/tests/{PLACEHOLDER_TEST}` when none of its tests fails.
"""


def placeholder_tests(p: "Plan", hashes: dict[str, str]) -> str:
    return f'''"""Placeholders left by scripts/new_twin.py. Every test here fails on purpose.

{p.name} was generated on {time.strftime("%Y-%m-%d")} as a renamed copy of {p.template}. Until the work
below is done it makes {p.template}'s claims under a new name, and these tests
keep it from being shipped that way. Each one says what to do. Delete this file
when none of them fails; do not weaken them one at a time.
"""

from __future__ import annotations

import hashlib
import json
import pathlib

import pytest

NAME = {p.name!r}
TEMPLATE = {p.template!r}
SIGNATURE_PLACEHOLDER = {p.signature_placeholder!r}
README_MARKER = {README_MARKER!r}

BACKEND = pathlib.Path(__file__).resolve().parent.parent
TWIN = BACKEND.parent
REPO = TWIN.parent

#: sha256 of each content module as it was copied from the template.
COPIED = {json.dumps(hashes, indent=4)}


@pytest.mark.parametrize("module", sorted(COPIED))
def test_placeholder_module_still_makes_the_templates_claims(module):
    path = BACKEND / "app" / module
    if not path.exists():
        return  # the module was removed, which is a decision
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    assert digest != COPIED[module], (
        f"PLACEHOLDER: backend/app/{{module}} is byte-identical to the copy made from {{TEMPLATE}}. "
        f"Write {{NAME}}'s own, or delete the module if {{NAME}} has no use for it."
    )


def test_placeholder_signature_tour_step_has_no_name_yet():
    tour = BACKEND / "app" / "tour.py"
    smoke = TWIN / "frontend" / "smoke.json"
    found = [p.name for p in (tour, smoke) if p.exists() and SIGNATURE_PLACEHOLDER in p.read_text()]
    assert not found, (
        f"PLACEHOLDER: the signature tour step is still {{SIGNATURE_PLACEHOLDER!r}} in {{found}}. "
        f"Name the step that carries {{NAME}}'s one idea, pin it in tests/test_tour.py against the trace "
        f"step making the same claim, and add it to the signature-id list in the root CLAUDE.md."
    )


def test_placeholder_readme_is_the_generator_stub():
    readme = TWIN / "README.md"
    assert readme.exists() and README_MARKER not in readme.read_text(), (
        f"PLACEHOLDER: README.md is the stub scripts/new_twin.py wrote. Write {{NAME}}'s README: what it "
        f"is, its invariants, and which numbers are sourced, illustrative or unpublished."
    )


def test_placeholder_description_is_still_todo():
    index = REPO / "components.json"
    assert index.exists(), "PLACEHOLDER: no components.json at the repository root; register the twin"
    mine = [c for c in json.loads(index.read_text())["components"] if c["name"] == NAME]
    assert mine, (
        f"PLACEHOLDER: {{NAME}} is not in components.json. Add its EDITORIAL row in "
        f"scripts/gen_components.py and run the script."
    )
    assert not mine[0]["description"].startswith({DESCRIPTION_PREFIX!r}), (
        f"PLACEHOLDER: {{NAME}}'s one-line description is still the stub. Write it in the EDITORIAL "
        f"table of scripts/gen_components.py, then run gen_components.py and gen_docs.py."
    )
'''


# ---------------------------------------------------------------------------
# the plan and the run
# ---------------------------------------------------------------------------

class Plan:
    """Everything decided before a byte is written."""

    def __init__(self, repo: pathlib.Path, name: str, template: str, *, title: str | None,
                 family: str | None, status: str, description: str | None):
        self.repo = repo
        self.name = name
        self.template = template
        self.status = status
        self.src = repo / template
        self.dst = repo / name
        self.warnings: list[str] = []

        if not re.fullmatch(r"[A-Z][A-Za-z0-9]*", name):
            raise NewTwinError(f"{name!r} is not a component name: CamelCase letters and digits, capital first")
        if status not in ("partial", "built"):
            raise NewTwinError("a generated twin starts as partial (or built, if you insist); nothing else fits")
        if not (self.src / "backend").is_dir() or not (self.src / "frontend" / "package.json").is_file():
            raise NewTwinError(f"{template} is not a twin with a backend/ and a frontend/package.json under {repo}")
        for clash in (self.dst, repo / "archive" / name):
            if clash.exists():
                raise NewTwinError(f"{clash.relative_to(repo)} already exists")

        ports_path = repo / "ports.json"
        if not ports_path.is_file():
            raise NewTwinError(f"no ports.json in {repo}")
        self.registry = json.loads(ports_path.read_text())
        twins = self.registry.setdefault("twins", {})
        if name in twins:
            raise NewTwinError(f"{name} already has ports in ports.json")
        if template not in twins:
            raise NewTwinError(f"{template} has no entry in ports.json, so its ports cannot be found and renamed")
        self.old = twins[template]
        self.backend_port, self.frontend_port = allocate_ports(self.registry)
        self.port_map: dict[int, int] = {}
        for key, new in (("backend", self.backend_port), ("proxyDefault", self.backend_port),
                         ("frontend", self.frontend_port)):
            if isinstance(self.old.get(key), int):
                self.port_map[self.old[key]] = new

        components = {}
        index = repo / "components.json"
        if index.is_file():
            components = {c["name"]: c for c in json.loads(index.read_text()).get("components", [])}
        for c in components.values():
            if name == c["name"] or name in c.get("aliases", []):
                raise NewTwinError(f"{name} is already a component name or alias in components.json")
        self.family = family or components.get(template, {}).get("family") or "platform"

        self.gen_components = repo / "scripts" / "gen_components.py"
        if self.gen_components.is_file() and name in editorial_names(self.gen_components.read_text()):
            raise NewTwinError(f"{name} already has an EDITORIAL row in scripts/gen_components.py")

        pkg = json.loads((self.src / "frontend" / "package.json").read_text())
        self.old_package = pkg.get("name", "")
        taken = set()
        for other in repo.glob("*/frontend/package.json"):
            with contextlib.suppress(Exception):
                taken.add(json.loads(other.read_text()).get("name"))
        for other in repo.glob("packages/*/package.json"):
            with contextlib.suppress(Exception):
                taken.add(json.loads(other.read_text()).get("name"))
        base = kebab(name)
        candidate, n = f"{base}-frontend", 1
        while candidate in taken:
            n += 1
            candidate = f"{base}-{n}-frontend"
        self.package_name = candidate

        index_html = read_text(self.src / "frontend" / "index.html") or ""
        m = re.search(r"<title>(.*?)</title>", index_html, flags=re.S)
        self.old_title = m.group(1).strip() if m else ""
        self.title = title or spaced(name)
        self.description = description or (
            f"{DESCRIPTION_PREFIX}: one sentence on what {name} shows. Generated from {template} by "
            f"scripts/new_twin.py; nothing here is {name}'s own yet."
        )
        self.signature_placeholder = PLACEHOLDER_SIGNATURE.format(kebab=base)
        tour = read_text(self.src / "backend" / "app" / "tour.py") or ""
        m = re.search(r'^SIGNATURE_STEP_ID\s*(?::[^=]+)?=\s*["\']([^"\']+)["\']', tour, flags=re.M)
        self.old_signature = m.group(1) if m else None

        # Photographs: whatever the template's lock lists, and every raster
        # file it serves. Neither is copied; the code that named them is stripped.
        self.locked: set[str] = set()
        lock = self.src / "photos.lock.json"
        if lock.is_file():
            with contextlib.suppress(Exception):
                for image in json.loads(lock.read_text()).get("images", []):
                    self.locked.update(f["path"] for f in image.get("files", []) if isinstance(f.get("path"), str))
        self.copied: list[str] = []
        self.dropped: list[str] = []
        self.photo_placeholders: list[str] = []
        self._walk()
        public = "frontend/public/"
        self.photo_urls = frozenset(
            "/" + d[len(public):] for d in self.dropped
            if d.startswith(public) and d.lower().endswith(RASTER_SUFFIXES)
        )
        # Files outside the twin that a copied file names by path and that
        # carry the template's name (a test fixture under packages/, say).
        # Each gets a renamed copy, or the copied test would read a file
        # that does not exist.
        self.external: list[tuple[pathlib.Path, pathlib.Path]] = []
        path_like = re.compile(rf"(?:[\w.-]+/)+[\w.-]*(?<![A-Za-z0-9_]){re.escape(template)}(?![A-Za-z0-9_])[\w.-]*")
        seen: set[str] = set()
        for rel in self.copied:
            if not rel.startswith("backend/"):
                continue
            for hit in path_like.findall(read_text(self.src / rel) or ""):
                source = repo / hit
                if hit in seen or not source.is_file() or self.src in source.resolve().parents:
                    continue
                seen.add(hit)
                target = repo / re.sub(rf"(?<![A-Za-z0-9_]){re.escape(template)}(?![A-Za-z0-9_])", name, hit)
                if target.exists():
                    raise NewTwinError(f"{target.relative_to(repo)} already exists")
                self.external.append((source, target))
        self.had_photos = bool(self.photo_urls) or lock.is_file() or (self.src / "frontend/public/photos").is_dir()

    def _dropped(self, rel: str, name: str, top_level: bool) -> bool:
        if name in DROP_NAMES or name.endswith(DROP_SUFFIXES) or rel in DROP_PATHS or rel in self.locked:
            return True
        if rel.startswith("frontend/public/") and name.lower().endswith(RASTER_SUFFIXES):
            return True
        # The template's prose about itself: README, specs, verification record,
        # per-component CLAUDE.md. A stub README is written instead.
        return top_level and name.lower().endswith(".md")

    def _walk(self) -> None:
        for root, dirs, files in os.walk(self.src):
            rel_root = pathlib.Path(root).relative_to(self.src)
            top = rel_root == pathlib.Path(".")
            for d in sorted(dirs):
                rel = (rel_root / d).as_posix()
                if self._dropped(rel, d, top) or (pathlib.Path(root) / d).is_symlink():
                    self.dropped.append(rel + "/")
            dirs[:] = sorted(
                d for d in dirs
                if not self._dropped((rel_root / d).as_posix(), d, top) and not (pathlib.Path(root) / d).is_symlink()
            )
            for f in sorted(files):
                rel = (rel_root / f).as_posix()
                if self._dropped(rel, f, top) or (pathlib.Path(root) / f).is_symlink():
                    self.dropped.append(rel)
                else:
                    self.copied.append(rel)

    def summary(self) -> str:
        return "\n".join([
            f"{self.name}  (from {self.template}, in {self.repo})",
            f"  backend port   {self.backend_port}   (template {self.old.get('backend')})",
            f"  frontend port  {self.frontend_port}   (template {self.old.get('frontend')})",
            f"  workspace      {self.package_name}   (template {self.old_package})",
            f"  title          {self.title}   (template {self.old_title or 'none found'})",
            f"  family/status  {self.family} / {self.status}",
            f"  signature id   {self.old_signature or 'none found'} -> {self.signature_placeholder}",
            f"  files          {len(self.copied)} copied, {len(self.dropped)} paths left out",
        ] + [
            f"  also copies    {s.relative_to(self.repo)} -> {t.relative_to(self.repo)}" for s, t in self.external
        ])


def transform(p: Plan, rel: str, text: str) -> str:
    """Every rename that applies to one copied text file."""
    text = re.sub(rf"(?<![A-Za-z0-9_]){re.escape(p.template)}(?![A-Za-z0-9_])", p.name, text)
    if p.old_package and p.old_package != p.package_name:
        text = re.sub(rf"(?<![\w-]){re.escape(p.old_package)}(?![\w-])", p.package_name, text)
    text, left = replace_ports(rel, text, p.port_map)
    if left:
        p.warnings.append(f"{rel}: the number {', '.join(map(str, left))} is left alone (not written as a port)")
    if p.old_signature:
        text = re.sub(rf"(?<![\w-]){re.escape(p.old_signature)}(?![\w-])", p.signature_placeholder, text)
    if p.old_title and p.old_title != p.title and (
        rel in ("frontend/index.html", "backend/app/main.py") or rel.startswith("frontend/src/")
    ):
        if rel == "frontend/index.html":
            text = re.sub(r"<title>.*?</title>", lambda m: f"<title>{p.title}</title>", text, count=1, flags=re.S)
        else:
            text = text.replace(f'"{p.old_title}"', json.dumps(p.title)).replace(f">{p.old_title}<", f">{p.title}<")
    if rel == "frontend/index.html":
        text = re.sub(
            r'(property="og:description"\s+content=")[^"]*(")',
            lambda m: m.group(1) + p.description.replace('"', "&quot;") + m.group(2), text,
        )
    if rel == "frontend/package.json":
        with contextlib.suppress(ValueError):
            pkg = json.loads(text)
            pkg["name"] = p.package_name
            text = json.dumps(pkg, indent=2, ensure_ascii=False) + "\n"
    return text


def build_copy(p: Plan, stage: pathlib.Path) -> None:
    """Write the renamed copy into ``stage`` (a hidden directory in the repo)."""
    for rel in p.copied:
        src, dst = p.src / rel, stage / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        text = read_text(src)
        if text is None:
            shutil.copy2(src, dst)
            continue
        dst.write_text(transform(p, rel, text), encoding="utf-8")
        shutil.copymode(src, dst)

    app, tests = stage / "backend" / "app", stage / "backend" / "tests"

    # Photographs were not copied: strip what pointed at them.
    removed: set[str] = set()
    if p.had_photos and app.is_dir():
        modules = sorted(app.glob("*.py"))
        for path in modules:
            source = path.read_bytes()
            try:
                if not photo_literals(source, p.photo_urls):
                    continue
                new, ids = strip_photos_source(source, p.photo_urls)
            except SyntaxError as exc:
                p.warnings.append(f"backend/app/{path.name}: photo references not stripped ({exc.msg})")
                continue
            removed |= ids
            if new != source:
                path.write_bytes(new)
        if removed:  # ids cross modules: tour.py lists the regions anatomy.py draws
            for path in modules:
                source = path.read_bytes()
                if not any(i.encode() in source for i in removed):
                    continue
                with contextlib.suppress(SyntaxError):
                    again = _second_only(source, removed)
                    if again != source:
                        path.write_bytes(again)
        # A tour that builds its photo list from the anatomy (``_photos()``)
        # keeps a static PHOTO_REGIONS table. With no picture left anywhere
        # in the backend, that table names photos the tour no longer carries.
        with contextlib.suppress(SyntaxError):
            if not any(local_image_urls(path.read_bytes()) for path in modules):
                for path in modules:
                    source = path.read_bytes()
                    new = empty_photo_regions(source)
                    if new != source:
                        path.write_bytes(new)
            elif any(b"PHOTO_REGIONS" in path.read_bytes() for path in modules):
                p.warnings.append(
                    "backend/app still serves a drawn image, so PHOTO_REGIONS was left as it was; "
                    "check it names nothing that was not copied"
                )
        for path in modules:
            with contextlib.suppress(SyntaxError):
                left = photo_literals(path.read_bytes(), p.photo_urls)
                if left:
                    p.warnings.append(
                        f"backend/app/{path.name}: still names {', '.join(left)}, which was not copied"
                    )
        if tests.is_dir():
            gone = removed | set(p.photo_urls) | {u.rsplit("/", 1)[-1] for u in p.photo_urls}
            for path in sorted(tests.glob("test_*.py")):
                new, names = placeholder_photo_tests(path.read_text(), gone, p.template)
                if names:
                    path.write_text(new)
                    p.photo_placeholders += [f"{path.name}::{n}" for n in names]

    # The smoke manifest: nothing to do beyond the renames; say what it still asserts.
    smoke = stage / "frontend" / "smoke.json"
    if smoke.is_file():
        p.warnings.append("frontend/smoke.json still asserts the template's page text; update it with the copy")

    # Course links and other pointers at the template's place in the repo.
    for rel in p.copied:
        text = read_text(stage / rel)
        if text and re.search(r"Learn/|localhost:5172|course\.js", text):
            p.warnings.append(f"{rel}: mentions the course (Learn/); the new twin has no module there")

    (stage / "README.md").write_text(readme_stub(p), encoding="utf-8")

    if tests.is_dir():
        hashes = {
            f"{m}.py": hashlib.sha256((app / f"{m}.py").read_bytes()).hexdigest()
            for m in CLAIM_MODULES if (app / f"{m}.py").is_file()
        }
        (tests / PLACEHOLDER_TEST).write_text(placeholder_tests(p, hashes), encoding="utf-8")
        # The conftest the root suite needs, from the generator that owns it.
        gen = p.repo / "scripts" / "gen_root_pytest.py"
        if gen.is_file():
            spec = importlib.util.spec_from_file_location("_new_twin_gen_root_pytest", gen)
            module = importlib.util.module_from_spec(spec)
            try:
                spec.loader.exec_module(module)
                (stage / "backend" / "conftest.py").write_text(module.TEMPLATE)
            except Exception as exc:  # the copied conftest stays
                p.warnings.append(f"backend/conftest.py is the template's copy (gen_root_pytest.py: {exc})")
    else:
        p.warnings.append("the template has no backend/tests, so no placeholder tests were written")

    # What still names the template's product, for the author.
    stem = re.sub(r"^(Dell|Nvidia|Physics)", "", p.template)
    if len(stem) >= 4:
        hits = []
        for rel in p.copied:
            text = read_text(stage / rel)
            if text:
                n = len(re.findall(re.escape(stem), text, flags=re.I))
                if n:
                    hits.append((n, rel))
        if hits:
            hits.sort(reverse=True)
            total = sum(n for n, _ in hits)
            most = ", ".join(f"{rel} ({n})" for n, rel in hits[:5])
            p.warnings.append(f"\"{stem}\" still appears {total} times in {len(hits)} files, most in: {most}")


def _second_only(source: bytes, removed: set[str]) -> bytes:
    """``photo_id`` and id-keyed dict entries for ids removed in another module."""
    tree = ast.parse(source)
    starts = _offsets(source)
    edits = []
    for node in ast.walk(tree):
        if isinstance(node, ast.keyword) and node.arg == "photo_id" \
                and isinstance(node.value, ast.Constant) and node.value.value in removed:
            edits.append((*_span(node.value, starts), b"None"))
        if isinstance(node, ast.Dict) and node.keys:
            drop = {
                id(v) for k, v in zip(node.keys, node.values)
                if isinstance(k, ast.Constant) and isinstance(k.value, str) and k.value in removed
            }
            if drop:
                edits.append((*_span(node, starts), _rebuild_dict(node, drop, source, starts)))
    out = _apply(source, edits)
    ast.parse(out)
    return out


#: The repository's own generators, run after registration when present.
#: (script, arguments, fatal). ``{name}`` is the new twin.
GENERATORS = [
    ("gen_components.py", [], True),
    ("gen_thumbnails.py", ["{name}"], False),
    ("gen_components.py", [], True),      # picks up the thumbnail just drawn
    ("gen_sources.py", [], False),
    ("gen_og_tags.py", [], False),
    ("gen_ci.py", [], False),
    ("gen_docs.py", [], False),
]


def run_generators(p: Plan) -> list[str]:
    ran = []
    for script, args, fatal in GENERATORS:
        path = p.repo / "scripts" / script
        if not path.is_file():
            continue
        cmd = [sys.executable, str(path)] + [a.format(name=p.name) for a in args]
        proc = subprocess.run(cmd, cwd=p.repo, capture_output=True, text=True)
        label = " ".join(["scripts/" + script] + cmd[2:])
        if proc.returncode != 0:
            detail = (proc.stderr.strip() or proc.stdout.strip()).splitlines()[-3:]
            if fatal:
                raise NewTwinError(f"{label} failed:\n  " + "\n  ".join(detail))
            p.warnings.append(f"{label} failed; run it by hand: " + " | ".join(detail))
        else:
            ran.append(label)
    return ran


def create(repo: pathlib.Path, name: str, template: str, *, dry_run: bool = False, title: str | None = None,
           family: str | None = None, status: str = "partial", description: str | None = None,
           generators: bool = True, out=print) -> Plan:
    repo = repo.resolve()
    if not repo.is_dir():
        raise NewTwinError(f"{repo} is not a directory")
    with repo_lock(repo):
        p = Plan(repo, name, template, title=title, family=family, status=status, description=description)
        out(("Would create " if dry_run else "Creating ") + p.summary())
        if dry_run:
            out("  left out:      " + ", ".join(sorted({d.split("/")[-2] + "/" if d.endswith("/") else d.split("/")[-1]
                                                          for d in p.dropped})) or "nothing")
            out("  would register: ports.json"
                + (", scripts/gen_components.py (EDITORIAL)" if p.gen_components.is_file() else "")
                + "".join(f", scripts/{s}" for s in dict.fromkeys(g[0] for g in GENERATORS)
                          if (repo / "scripts" / s).is_file()))
            out("Dry run: nothing was written.")
            return p

        hold = float(os.environ.get("NEW_TWIN_HOLD_SECONDS", "0") or 0)  # test hook: widen the race window
        ports_path = repo / "ports.json"
        ports_before = ports_path.read_text()
        editorial_before = p.gen_components.read_text() if p.gen_components.is_file() else None
        stage = pathlib.Path(tempfile.mkdtemp(dir=repo, prefix=f".new_twin-{name}-"))
        try:
            build_copy(p, stage)
            if hold:
                time.sleep(hold)
            os.rename(stage, p.dst)
            os.chmod(p.dst, 0o755)
            for source, target in p.external:
                text = read_text(source)
                if text is None:
                    shutil.copy2(source, target)
                else:
                    target.write_text(transform(p, "", text), encoding="utf-8")
            p.registry["twins"][name] = {
                "frontend": p.frontend_port, "proxyDefault": p.backend_port, "backend": p.backend_port,
            }
            write_atomic(ports_path, dump_ports(p.registry))
            if editorial_before is not None:
                write_atomic(p.gen_components, insert_editorial(
                    editorial_before, name, p.family, p.status, p.description, template))
            else:
                p.warnings.append("no scripts/gen_components.py here: components.json was not updated")
            ran = run_generators(p) if generators else []
        except BaseException:
            shutil.rmtree(stage, ignore_errors=True)
            shutil.rmtree(p.dst, ignore_errors=True)
            for _, target in p.external:
                with contextlib.suppress(OSError):
                    target.unlink()
            if ports_path.read_text() != ports_before:
                write_atomic(ports_path, ports_before)
            if editorial_before is not None and p.gen_components.read_text() != editorial_before:
                write_atomic(p.gen_components, editorial_before)
            if editorial_before is not None and generators:
                # put components.json back in step with the restored table
                subprocess.run([sys.executable, str(p.gen_components)], cwd=repo, capture_output=True)
            raise

    out(f"Created {p.dst.relative_to(repo)}/ and registered it" + (": " + ", ".join(ran) if ran else "."))
    if p.photo_placeholders:
        out("Photo tests turned into failing placeholders:")
        for t in p.photo_placeholders:
            out(f"  {t}")
    if p.warnings:
        out("For the author:")
        for w in p.warnings:
            out(f"  - {w}")
    out(f"Its tests fail only in backend/tests/{PLACEHOLDER_TEST}"
        + (" and the photo placeholders" if p.photo_placeholders else "") + ", until the copy is replaced.")
    out("")
    out(NOT_DONE.rstrip())
    return p


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Start a new twin as a renamed, registered copy of an existing one.",
        epilog=NOT_DONE, formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("name", help="the new component's directory name, e.g. DellNewThing")
    parser.add_argument("--template", required=True, help="the twin to copy, e.g. DellPowerStore")
    parser.add_argument("--repo", type=pathlib.Path, default=DEFAULT_REPO,
                        help="the checkout to work in (default: the one this script is in)")
    parser.add_argument("--dry-run", action="store_true", help="say what would happen and write nothing")
    parser.add_argument("--title", help="page and API title (default: the name with spaces)")
    parser.add_argument("--family", help="hardware family for components.json (default: the template's)")
    parser.add_argument("--status", default="partial", choices=["partial", "built"],
                        help="lifecycle status to register (default: partial)")
    parser.add_argument("--description", help="one-line description (default: a TODO stub a placeholder test rejects)")
    parser.add_argument("--no-generators", action="store_true",
                        help="register in ports.json and EDITORIAL but do not run the gen_*.py scripts")
    args = parser.parse_args(argv)
    try:
        create(args.repo, args.name, args.template, dry_run=args.dry_run, title=args.title, family=args.family,
               status=args.status, description=args.description, generators=not args.no_generators)
    except NewTwinError as exc:
        print(f"new_twin.py: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
