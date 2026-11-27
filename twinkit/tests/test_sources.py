"""Every source a twin cites is in its sources.json, with how it was read.

The check is scripts/gen_sources.py --check, run here so it rides in the root
suite: a URL added to a twin's data or README without a row fails, and so does
a row nothing cites any more.
"""

from __future__ import annotations

import importlib.util
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("gen_sources", ROOT / "scripts" / "gen_sources.py")
gen_sources = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gen_sources)


def test_every_component_with_a_backend_has_a_sources_file():
    missing = [c["name"] for c in gen_sources.components()
               if not (ROOT / c["directory"] / "sources.json").exists()]
    assert not missing, f"run python3 scripts/gen_sources.py: {missing}"


def test_cited_urls_and_sources_files_agree():
    found = [p for c in gen_sources.components() for p in gen_sources.problems(c)]
    assert not found, "\n".join(found[:20])


def test_how_read_is_never_upgraded_by_the_script():
    """The scanner may say a source was not opened; only a person may say it was."""
    assert gen_sources.how_read("Dell spec sheet (PDF)", "") == "unrecorded"
    assert gen_sources.how_read("TechPowerUp review (not opened: HTTP 403)", "") == "not-opened"
    assert gen_sources.how_read("Tom's Hardware (search excerpt only)", "") == "search-excerpt"
    assert gen_sources.how_read(None, "read from a reseller mirror") == "mirror"
