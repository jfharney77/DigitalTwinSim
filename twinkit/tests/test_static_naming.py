"""The Python two thirds of the static file-naming contract.

docs/STATIC_HOSTING.md: a snapshot's file name is computed three times, by
``staticApi.ts`` in the browser, by ``scripts/build_static.py`` when it writes
the file, and by ``twinkit/static_dispatch.py`` for a POST body's key. This
test reads the same fixture list as the package's TypeScript tests
(``fixtures/static-naming.json`` beside this file's package) and checks that
the two Python implementations give the recorded names. The TypeScript tests
check the browser against the same records, so the three agree case by case.

The fixture's ``divergent`` section holds inputs where Python and the browser
disagree today. Those are asserted as they are (each side against its own
recorded value) and the agreement itself is a strict xfail, so a fix on either
side fails here until the case is moved into the agreed lists.

The file finds the repo root by walking up, so it runs unchanged from
``packages/twin-ui/test/`` or from ``twinkit/tests/``.
"""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import pytest


def _repo_root() -> Path:
    for parent in Path(__file__).resolve().parents:
        if (parent / "components.json").exists() and (parent / "twinkit").is_dir():
            return parent
    raise RuntimeError("repo root not found above " + __file__)


REPO = _repo_root()
FIXTURE = REPO / "packages" / "twin-ui" / "test" / "fixtures" / "static-naming.json"
CASES = json.loads(FIXTURE.read_text(encoding="utf-8"))

if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))
from twinkit.static_dispatch import body_key, canonical  # noqa: E402


def _load_builder():
    spec = importlib.util.spec_from_file_location("_build_static_for_naming", REPO / "scripts" / "build_static.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


BUILDER = _load_builder()


def _label(value) -> str:
    return json.dumps(value, ensure_ascii=True, sort_keys=True)[:60]


def test_the_fixture_is_not_empty():
    # A fixture that lost its cases would make every parametrized test vanish.
    assert len(CASES["safe"]) >= 10
    assert len(CASES["queryName"]) >= 10
    assert len(CASES["bodyKey"]) >= 10
    # The value pinned in twinkit/tests/test_static_dispatch.py is in the list.
    assert "c70ea4ab" in {case["key"] for case in CASES["bodyKey"]}


@pytest.mark.parametrize("case", CASES["safe"], ids=lambda c: _label(c["value"]))
def test_build_static_safe_gives_the_shared_name(case):
    assert BUILDER.safe(case["value"]) == case["name"]


@pytest.mark.parametrize("case", CASES["queryName"], ids=lambda c: _label(c["query"]))
def test_build_static_query_name_gives_the_shared_name(case):
    assert BUILDER.query_name(case["query"]) == case["name"]


@pytest.mark.parametrize("case", CASES["bodyKey"], ids=lambda c: _label(c["body"]))
def test_static_dispatch_body_key_gives_the_shared_name(case):
    assert canonical(case["body"]) == case["canonical"]
    assert body_key(case["body"]) == case["key"]


def test_query_name_ignores_the_order_the_parameters_arrive_in():
    for case in CASES["queryName"]:
        reverse = dict(reversed(list(case["query"].items())))
        assert BUILDER.query_name(reverse) == case["name"]


def test_names_are_safe_file_names():
    allowed = set("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789._-")
    for case in CASES["safe"] + CASES["queryName"]:
        assert set(case["name"]) <= allowed, case
    for case in CASES["bodyKey"]:
        assert len(case["key"]) == 8 and set(case["key"]) <= set("0123456789abcdef"), case


# --- where the implementations disagree today ---------------------------------

DIVERGENT = CASES["divergent"]


@pytest.mark.parametrize("case", DIVERGENT["safe"], ids=lambda c: _label(c["value"]))
def test_divergent_safe_python_side_is_as_recorded(case):
    assert BUILDER.safe(case["value"]) == case["python"]
    assert case["python"] != case["browser"]


@pytest.mark.parametrize("case", DIVERGENT["queryName"], ids=lambda c: _label(c["query"]))
def test_divergent_query_name_python_side_is_as_recorded(case):
    assert BUILDER.query_name(case["query"]) == case["python"]
    assert case["python"] != case["browser"]


@pytest.mark.parametrize("case", DIVERGENT["bodyKey"], ids=lambda c: _label(c["body"]))
def test_divergent_body_key_python_side_is_as_recorded(case):
    assert canonical(case["body"]) == case["python"]["canonical"]
    assert body_key(case["body"]) == case["python"]["key"]
    assert case["python"]["key"] != case["browser"]["key"]


@pytest.mark.xfail(strict=True, reason="build_static.safe and staticApi.ts safe disagree on these inputs; see each case's 'why'")
@pytest.mark.parametrize("case", DIVERGENT["safe"], ids=lambda c: _label(c["value"]))
def test_divergent_safe_should_match_the_browser(case):
    assert BUILDER.safe(case["value"]) == case["browser"], case["why"]


@pytest.mark.xfail(strict=True, reason="build_static.query_name and staticApi.ts queryName disagree on these inputs; see each case's 'why'")
@pytest.mark.parametrize("case", DIVERGENT["queryName"], ids=lambda c: _label(c["query"]))
def test_divergent_query_name_should_match_the_browser(case):
    assert BUILDER.query_name(case["query"]) == case["browser"], case["why"]


@pytest.mark.xfail(strict=True, reason="static_dispatch.body_key and staticApi.ts bodyKey disagree on these inputs; see each case's 'why'")
@pytest.mark.parametrize("case", DIVERGENT["bodyKey"], ids=lambda c: _label(c["body"]))
def test_divergent_body_key_should_match_the_browser(case):
    assert body_key(case["body"]) == case["browser"]["key"], case["why"]
