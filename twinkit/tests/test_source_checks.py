"""source_checks.json names real twins and pages they still cite (IMP-1290)."""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CHECKS = json.loads((ROOT / "source_checks.json").read_text())


def test_every_check_is_about_a_page_its_twin_still_cites():
    for twin, pages in CHECKS.items():
        cited = {s["url"]: s for s in json.loads((ROOT / twin / "sources.json").read_text())}
        for url, check in pages.items():
            assert url in cited, f"{twin}: {url} was checked but is no longer cited"
            assert check["opened"] or check.get("note"), f"{twin}: {url} could not be read and no reason is given"
            if check["opened"]:
                assert cited[url]["howRead"] == "opened", f"{twin}: run scripts/idea_twins.py"
