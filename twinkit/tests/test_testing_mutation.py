"""Mutation coverage for ``twinkit/testing.py``: no check can be switched off quietly.

``test_testing_negative.py`` claims a case for every rule the shared helpers
enforce. This file proves the claim mechanically instead of by reading. It
parses ``twinkit/testing.py``, and for every ``assert`` (and the one bare
``raise AssertionError``) builds two mutants:

* **deleted** — the check is replaced by ``pass``;
* **inverted** — the check asserts the opposite condition; and
* **weakened** — one clause of a compound condition is dropped: one operand of
  an ``and`` / ``or``, or one link of a chained comparison such as
  ``0 <= x < n``. A rule written ``a and b`` is two rules, and each needs its
  own broken fixture.

Each mutant module is run against the whole case table. A mutant "survives"
if every case still behaves — every good fixture still passes and every broken
fixture still raises its own rule's message. A survivor is a check that could
be removed or inverted with every test staying green, which is exactly the
failure this file exists to rule out, so it fails the build.

Run by itself it takes a few seconds; it needs no component backend running.
"""

from __future__ import annotations

import ast
import copy
import pathlib
import sys
import types
from dataclasses import dataclass

import pytest

import twinkit.testing as real_kit
from twinkit.tests.test_testing_negative import CASES, behaves

SOURCE_PATH = pathlib.Path(real_kit.__file__)
SOURCE = SOURCE_PATH.read_text(encoding="utf-8")


def _is_check(node: ast.AST) -> bool:
    if isinstance(node, ast.Assert):
        return True
    return (
        isinstance(node, ast.Raise)
        and isinstance(node.exc, ast.Call)
        and getattr(node.exc.func, "id", None) == "AssertionError"
    )


def _checks(tree: ast.AST) -> list[tuple[ast.AST, str]]:
    """Every check in the module, with the function it lives in."""
    found: list[tuple[ast.AST, str]] = []

    def walk(node: ast.AST, owner: str) -> None:
        for child in ast.iter_child_nodes(node):
            name = owner
            if isinstance(child, (ast.FunctionDef, ast.ClassDef)):
                name = f"{owner}.{child.name}" if owner else child.name
            if _is_check(child):
                found.append((child, owner))
            walk(child, name)

    walk(tree, "")
    return found


def _clauses(test: ast.AST) -> list[tuple[ast.AST, int]]:
    """Every droppable clause inside a condition: (compound node, which part)."""
    out: list[tuple[ast.AST, int]] = []
    for node in ast.walk(test):
        if isinstance(node, ast.BoolOp):
            out.extend((node, i) for i in range(len(node.values)))
        elif isinstance(node, ast.Compare) and len(node.ops) > 1:
            out.extend((node, i) for i in range(len(node.ops)))
    return out


def _drop(node: ast.AST, part: int) -> ast.AST:
    """``node`` with one clause removed."""
    if isinstance(node, ast.BoolOp):
        rest = [v for i, v in enumerate(node.values) if i != part]
        return rest[0] if len(rest) == 1 else ast.BoolOp(op=node.op, values=rest)
    terms = [node.left, *node.comparators]
    links = [
        ast.Compare(left=terms[i], ops=[op], comparators=[terms[i + 1]])
        for i, op in enumerate(node.ops) if i != part
    ]
    return links[0] if len(links) == 1 else ast.BoolOp(op=ast.And(), values=links)


@dataclass(frozen=True)
class Mutant:
    index: int      # which check, in source order
    kind: str       # "deleted" | "inverted" | "weakened"
    owner: str
    lineno: int
    clause: int = -1   # for "weakened": which clause of the condition is dropped

    @property
    def id(self) -> str:
        suffix = f"-clause{self.clause}" if self.clause >= 0 else ""
        return f"{self.owner}:L{self.lineno}:{self.kind}{suffix}"


def _mutants() -> list[Mutant]:
    out: list[Mutant] = []
    for index, (node, owner) in enumerate(_checks(ast.parse(SOURCE))):
        out.append(Mutant(index, "deleted", owner, node.lineno))
        if isinstance(node, ast.Assert):
            out.append(Mutant(index, "inverted", owner, node.lineno))
            for clause in range(len(_clauses(node.test))):
                out.append(Mutant(index, "weakened", owner, node.lineno, clause))
    return out


MUTANTS = _mutants()


class _Swap(ast.NodeTransformer):
    """Replace one node, found by identity, with another."""

    def __init__(self, old: ast.AST, new: ast.AST) -> None:
        self.old, self.new = old, new

    def visit(self, node: ast.AST) -> ast.AST:
        if node is self.old:
            return ast.copy_location(self.new, node)
        return super().generic_visit(node)


def _mutate(tree: ast.AST, mutant: Mutant) -> ast.AST:
    target = _checks(tree)[mutant.index][0]
    if mutant.kind == "deleted":
        new: ast.AST = ast.Pass()
        old = target
    elif mutant.kind == "inverted":
        old, new = target.test, ast.UnaryOp(op=ast.Not(), operand=target.test)
    else:
        old, part = _clauses(target.test)[mutant.clause]
        new = _drop(old, part)
    return ast.fix_missing_locations(_Swap(old, new).visit(tree))


def build(mutant: Mutant | None) -> types.ModuleType:
    """``twinkit.testing`` compiled from source, with one check mutated.
    ``None`` builds it unmutated, to prove the harness itself is sound."""
    tree = ast.parse(SOURCE)
    if mutant is not None:
        tree = _mutate(tree, mutant)
    name = "twinkit._testing_mutant"
    module = types.ModuleType(name)
    module.__package__ = "twinkit"          # so ``from .tour import ...`` resolves
    module.__file__ = str(SOURCE_PATH)
    sys.modules[name] = module              # dataclasses looks its module up here
    try:
        exec(compile(tree, str(SOURCE_PATH), "exec"), module.__dict__)
    finally:
        del sys.modules[name]
    return module


def test_the_helpers_have_checks_to_mutate():
    owners = {m.owner for m in MUTANTS}
    for name in (
        "TraceProfile.__post_init__", "assert_trace_invariants", "assert_deterministic",
        "assert_engine_is_pure", "assert_tour_invariants", "assert_lab_invariants",
    ):
        assert name in owners, f"found no checks in {name} — did the walker miss it?"
    assert len(MUTANTS) > 150


def test_the_unmutated_copy_behaves():
    """The control: a module rebuilt from source with nothing changed must
    satisfy every case, or a "killed" mutant below proves nothing."""
    kit = build(None)
    misbehaving = [case.id for case in CASES if not behaves(kit, case)]
    assert not misbehaving, misbehaving


@pytest.mark.parametrize("mutant", MUTANTS, ids=[m.id for m in MUTANTS])
def test_no_check_can_be_switched_off_quietly(mutant: Mutant):
    kit = build(mutant)
    # Cases for the mutated helper first: they are the likeliest to notice.
    helper = mutant.owner.split(".")[0]
    ordered = sorted(CASES, key=lambda case: case.helper != helper)
    assert any(not behaves(kit, case) for case in ordered), (
        f"twinkit/testing.py line {mutant.lineno} ({mutant.owner}): the check can be "
        f"{mutant.kind} and every case in test_testing_negative.py still behaves. "
        "Add a fixture that breaks only this rule."
    )
