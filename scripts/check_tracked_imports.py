#!/usr/bin/env python3
"""Every import and every registry entry resolves to a file git tracks (DCI-234).

The other checks read the disk, so a file that was never `git add`ed satisfies
them on the machine it was written on and the commit fails on every other one.
This one resolves against git's file list instead.

    python3 scripts/check_tracked_imports.py               # tracked files, as they are on disk
    python3 scripts/check_tracked_imports.py --index       # exactly what is staged (the pre-commit hook)
    python3 scripts/check_tracked_imports.py --rev COMMIT  # a commit, without checking it out

Checked:
* Python: relative imports, `app.*` against the component's backend/,
  `twinkit.*` and other repo packages against the root, scripts against their
  own directory and scripts/. `from pkg import name` needs the submodule or a
  name the package's __init__.py defines. Third-party modules are ignored, and
  so is an import inside a `try` that catches ImportError.
* TypeScript, JavaScript and CSS: relative `from`, `import()`, `import "..."`
  and `@import`, with the bundler's extension order.
* Registries: directories in components.json, twins in ports.json, components
  in budgets.json, and the `citedIn` files of each sources.json.

Not checked: imports built from strings at run time, files read by path, and
whether a module that exists defines the name asked of it.

A target that is generated rather than committed goes in
scripts/tracked_imports_allow.json as {"target": ..., "reason": ...}; an entry
with no reason fails. Exit status: 0 clean, 1 something is missing, 2 the check
could not run.
"""

from __future__ import annotations

import argparse
import ast
import gc
import json
import os
import pathlib
import posixpath
import re
import subprocess
import sys
import warnings
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor

ROOT = pathlib.Path(__file__).resolve().parent.parent
ALLOW = "scripts/tracked_imports_allow.json"

SCRIPT_EXT = (".ts", ".tsx", ".mts", ".mjs", ".js", ".jsx")
TRY_EXT = (".ts", ".tsx", ".js", ".jsx", ".mjs", ".d.ts", "/index.ts", "/index.tsx", "/index.js")
REL = r"""["'](\.{1,2}(?:/[^"'\n]*)?)["']"""
JS_IMPORT = re.compile(r"\bfrom\s*" + REL + r"|\bimport\s*\(\s*" + REL + r"|\bimport\s*" + REL)
CSS_IMPORT = re.compile(r"@import\s+(?:url\(\s*)?" + REL)
COMMENT_LINE = re.compile(r"^\s*(?://|\*|/\*).*$", re.M)


class Snapshot:
    """The files git knows about, and their contents: from the disk, the index or a commit."""

    def __init__(self, root: pathlib.Path, index: bool = False, rev: str | None = None):
        self.root = root
        self.blobs: dict[str, str] | None = None
        if rev:
            listing = self._git("ls-tree", "-r", "-z", rev)
            entries = [(line.split("\t", 1)[1], line.split()[2]) for line in listing]
        else:
            listing = self._git("ls-files", "-s", "-z", "--cached")
            entries = [(line.split("\t", 1)[1], line.split()[1]) for line in listing]
        if index or rev:
            self.blobs = dict(entries)
        self.files = {path for path, _ in entries}
        self.dirs: set[str] = set()
        self.py_dirs: set[str] = set()  # directories with Python under them
        for path in self.files:
            for group in (self.dirs, self.py_dirs) if path.endswith(".py") else (self.dirs,):
                parent = posixpath.dirname(path)
                while parent and parent not in group:
                    group.add(parent)
                    parent = posixpath.dirname(parent)

    def _git(self, *args: str) -> list[str]:
        out = subprocess.run(["git", "-C", str(self.root), *args], check=True, capture_output=True)
        return [x for x in out.stdout.decode("utf-8", "surrogateescape").split("\0") if x]

    def read_all(self, paths: list[str]) -> dict[str, str]:
        if self.blobs is None:
            # A tracked file deleted on disk is not read; it still counts as tracked.
            return {p: (self.root / p).read_text("utf-8", "replace")
                    for p in paths if (self.root / p).is_file()}
        ids = "".join(self.blobs[p] + "\n" for p in paths).encode()
        data = subprocess.run(["git", "-C", str(self.root), "cat-file", "--batch"],
                              input=ids, check=True, capture_output=True).stdout
        out, at = {}, 0
        for path in paths:
            end = data.index(b"\n", at)
            header = data[at:end].split()
            at = end + 1
            if header[1] == b"missing":
                continue
            size = int(header[2])
            if header[1] == b"blob":
                out[path] = data[at:at + size].decode("utf-8", "replace")
            at += size + 1
        return out


def _catches_import_error(node: ast.Try) -> bool:
    for handler in node.handlers:
        names = {n.id for n in ast.walk(handler.type) if isinstance(n, ast.Name)} if handler.type else {"Exception"}
        if names & {"ImportError", "ModuleNotFoundError", "Exception", "BaseException"}:
            return True
    return False


def python_imports(tree: ast.AST):
    """Every Import/ImportFrom that must succeed."""
    stack = [tree]
    while stack:
        node = stack.pop()
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            yield node
        elif isinstance(node, ast.Try) and _catches_import_error(node):
            stack += [*node.handlers, *node.orelse, *node.finalbody]
        else:
            # Statements only: an import is never inside an expression, and
            # skipping expressions is most of the running time.
            for field in ("body", "orelse", "finalbody", "handlers", "cases"):
                children = getattr(node, field, None)
                if isinstance(children, list):
                    stack += children


def defined_names(tree: ast.AST) -> set[str] | None:
    """Names a package's __init__ binds; None if they cannot be listed."""
    names: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            if node.name == "__getattr__":
                return None
            names.add(node.name)
        elif isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store):
            names.add(node.id)
        elif isinstance(node, ast.Import):
            names |= {(a.asname or a.name).split(".")[0] for a in node.names}
        elif isinstance(node, ast.ImportFrom):
            if any(a.name == "*" for a in node.names):
                return None
            # `from . import x` in an __init__ is how a submodule is named, not
            # proof that it exists, so it does not count as a definition.
            if node.module or not node.level:
                names |= {a.asname or a.name for a in node.names}
    return names


def parse(item: tuple[str, str]) -> tuple[str, list | None, set[str] | None, str]:
    """(path, imports as (level, module, names), names an __init__ binds, error)."""
    path, text = item
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")  # SyntaxWarning: another tool's business
            tree = ast.parse(text)
    except (SyntaxError, ValueError) as err:
        return path, None, None, str(err)
    found = []
    for node in python_imports(tree):
        if isinstance(node, ast.Import):
            found += [(0, alias.name, []) for alias in node.names]
        else:
            found.append((node.level, node.module or "", [a.name for a in node.names]))
    return path, found, defined_names(tree) if path.endswith("/__init__.py") else None, ""


def parse_all(items: list[tuple[str, str]]) -> list:
    # Thousands of syntax trees: collecting the garbage costs more than parsing.
    gc.disable()
    try:
        workers = min(8, os.cpu_count() or 1)
        if len(items) < 200 or workers < 2:
            return [parse(item) for item in items]
        with ProcessPoolExecutor(workers) as pool:
            return list(pool.map(parse, items, chunksize=40))
    finally:
        gc.enable()


class Checker:
    def __init__(self, snap: Snapshot):
        self.snap = snap
        self.missing: dict[str, set[str]] = defaultdict(set)
        self.problems: list[str] = []
        self.defined: dict[str, set[str] | None] = {}  # by package __init__.py
        self.backends = sorted(d for d in snap.dirs if d.count("/") == 1 and d.endswith("/backend"))

    # ---- Python

    def module_at(self, base: str) -> str | None:
        """What is tracked at a module path: its file, its package, or None."""
        for path in (base + ".py", base + "/__init__.py"):
            if path in self.snap.files:
                return path
        return base if base in self.snap.py_dirs else None

    def on_disk(self, base: str) -> str | None:
        for path in (base + ".py", base + "/__init__.py"):
            if (self.snap.root / path).is_file():
                return path
        return None

    def want(self, base: str, importer: str) -> None:
        self.missing[self.on_disk(base) or base + ".py"].add(importer)

    def check_names(self, base: str, names: list[str], importer: str) -> None:
        """`from base import names`, where base is known to be tracked."""
        found = self.module_at(base) if base else ""
        if found and found.endswith(".py") and not found.endswith("/__init__.py"):
            return  # a plain module: the file exists, which is all this checks
        defined: set[str] | None = set()
        if found and found.endswith("/__init__.py"):
            defined = self.defined.get(found)
        if defined is None:
            return
        for name in names:
            sub = f"{base}/{name}" if base else name
            if name != "*" and name not in defined and not self.module_at(sub):
                self.want(sub, importer)

    def check_any_backend(self, path: str, rel: str, names: list[str]) -> None:
        """`app.*` in a root-level tool, which puts some backend on the path at
        run time: one tracked backend that has all of it is enough."""
        subs = [f"{rel}/{n}" for n in names] if rel == "app" else [rel]
        if any(all(self.module_at(f"{b}/{s}") for s in subs) for b in self.backends):
            return
        for sub in subs:
            if not any(self.module_at(f"{b}/{sub}") for b in self.backends):
                disk = [f"{b}/{sub}" for b in self.backends if self.on_disk(f"{b}/{sub}")]
                self.want(disk[0] if disk else f"*/backend/{sub}", path)

    def check_absolute(self, path: str, module: str, names: list[str]) -> None:
        top = module.split(".")[0]
        rel = module.replace(".", "/")
        roots = [posixpath.dirname(path), "", "scripts"]
        component = path.split("/")[0] + "/backend"
        if component in self.snap.dirs:
            roots.insert(0, component)
        elif top == "app":
            self.check_any_backend(path, rel, names)
            return
        bases = [f"{r}/{rel}" if r else rel for r in roots]
        for base in bases:
            if self.module_at(base):
                if names:
                    self.check_names(base, names, path)
                return
        # Ours if a root tracks the top-level name, or has it on disk untracked.
        for root in roots:
            head = f"{root}/{top}" if root else top
            if self.module_at(head) or self.on_disk(head):
                self.want(f"{root}/{rel}" if root else rel, path)
                return

    def check_python(self, path: str, found: list) -> None:
        for level, module, names in found:
            if not level:
                self.check_absolute(path, module, names)
                continue
            base = posixpath.dirname(path)
            for _ in range(level - 1):
                base = posixpath.dirname(base)
            if module:
                base = posixpath.join(base, module.replace(".", "/"))
                if not self.module_at(base):
                    self.want(base, path)
                    continue
            self.check_names(base, names, path)

    # ---- TypeScript, JavaScript, CSS

    def check_script(self, path: str, text: str) -> None:
        css = path.endswith(".css")
        for match in (CSS_IMPORT if css else JS_IMPORT).finditer(COMMENT_LINE.sub("", text)):
            spec = re.split(r"[?#]", next(g for g in match.groups() if g))[0]
            base = posixpath.normpath(posixpath.join(posixpath.dirname(path), spec))
            candidates = [base]
            if not css:
                # A render test hands esbuild an entry written as a string, with
                # frontend/ as its directory.
                home = re.match(r"[^/]+/frontend(?=/test/)", path)
                if home and spec.startswith("./src/"):
                    base = posixpath.normpath(f"{home[0]}/{spec}")
                candidates = [base] + [base + ext for ext in TRY_EXT]
                stem, ext = posixpath.splitext(base)
                if ext in (".js", ".mjs", ".jsx"):  # TypeScript writes the emitted name
                    candidates += [stem + ".ts", stem + ".tsx", stem + ".mts"]
            if any(c in self.snap.files for c in candidates):
                continue
            disk = next((c for c in candidates if (self.snap.root / c).is_file()), None)
            guess = base if posixpath.splitext(base)[1] else base + ".ts"
            self.missing[disk or guess].add(path)

    # ---- registries

    def check_registries(self, texts: dict[str, str]) -> None:
        def load(path: str):
            try:
                return json.loads(texts[path]) if path in texts else {}
            except ValueError as err:
                self.problems.append(f"{path}: not valid JSON ({err})")
                return {}

        directories = [("components.json", c.get("directory")) for c in load("components.json").get("components", [])]
        directories += [("ports.json", name) for name in load("ports.json").get("twins", {})]
        directories += [("budgets.json", name) for name in load("budgets.json").get("components", {})]
        for registry, directory in directories:
            if directory and directory.rstrip("/") not in self.snap.dirs:
                self.missing[directory.rstrip("/") + "/"].add(registry)
        for path in texts:
            if posixpath.basename(path) != "sources.json":
                continue
            rows = load(path)
            for row in rows if isinstance(rows, list) else []:
                for cited in row.get("citedIn") or []:
                    target = posixpath.normpath(posixpath.join(posixpath.dirname(path), cited))
                    if target not in self.snap.files:
                        self.missing[target].add(path)

    def run(self) -> None:
        wanted = sorted(
            p for p in self.snap.files
            if p.endswith((".py", ".css", *SCRIPT_EXT))
            or posixpath.basename(p) == "sources.json"
            or p in ("components.json", "ports.json", "budgets.json")
        )
        texts = self.snap.read_all(wanted)
        parsed = parse_all([(p, t) for p, t in texts.items() if p.endswith(".py")])
        self.defined = {path: defined for path, _, defined, _ in parsed}
        for path, found, _, error in parsed:
            if found is None:
                self.problems.append(f"{path}: cannot be parsed ({error})")
            else:
                self.check_python(path, found)
        for path, text in texts.items():
            if path.endswith((".css", *SCRIPT_EXT)):
                self.check_script(path, text)
        self.check_registries(texts)


def load_allow(root: pathlib.Path) -> tuple[dict[str, str], list[str]]:
    path = root / ALLOW
    if not path.is_file():
        return {}, []
    allowed, problems = {}, []
    for entry in json.loads(path.read_text()):
        target, reason = entry.get("target"), str(entry.get("reason") or "").strip()
        if not target or not reason:
            problems.append(f"{ALLOW}: {target or entry!r} needs a target and a reason")
        else:
            allowed[target] = reason
    return allowed, problems


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Every import resolves to a file git tracks.")
    where = parser.add_mutually_exclusive_group()
    where.add_argument("--index", action="store_true", help="read staged contents, not the disk")
    where.add_argument("--rev", help="read a commit")
    parser.add_argument("--root", type=pathlib.Path, default=ROOT, help=argparse.SUPPRESS)
    args = parser.parse_args(argv)
    root = args.root.resolve()

    try:
        checker = Checker(Snapshot(root, index=args.index, rev=args.rev))
        checker.run()
        allowed, problems = load_allow(root)
    except subprocess.CalledProcessError as err:
        print(f"git failed: {err.stderr.decode(errors='replace').strip()}", file=sys.stderr)
        return 2
    problems += checker.problems
    missing = {t: sorted(by) for t, by in checker.missing.items() if t not in allowed}

    for target in sorted(missing):
        state = "on disk, not tracked" if (root / target).exists() and not args.rev else "not tracked"
        by = missing[target]
        more = f" and {len(by) - 3} more" if len(by) > 3 else ""
        print(f"{target} ({state}) <- {', '.join(by[:3])}{more}")
    for problem in problems:
        print(problem)
    if missing:
        importers = {p for by in missing.values() for p in by}
        print(f"\n{len(missing)} missing targets, named by {len(importers)} tracked files. "
              "git add each file that belongs in the commit.")
    return 1 if missing or problems else 0


if __name__ == "__main__":
    sys.exit(main())
