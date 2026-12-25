"""Live pictures: the one kind of remote image a twin may show.

``test_images.py`` holds every ordinary photograph to a local, licensed file. A
live picture is the opposite on purpose: the vendor's own figure, shown from the
vendor's server and never copied (docs/IMAGE_PIPELINE.md, "Live pictures"). The
exception is only as good as its edges, so these tests hold the edges: which
hosts, which twins, and that no copy of such a picture is in the repo.
"""

from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path
from urllib.parse import urlparse

import pytest
from pydantic import ValidationError

from twinkit.poweredge import LIVE_PICTURE_HOSTS, LivePicture

ROOT = Path(__file__).resolve().parents[2]
MANIFESTS = sorted(ROOT.glob("*/frontend/smoke.json"))


def _twins_with_live_pictures() -> list[Path]:
    return sorted(p.parents[2] for p in ROOT.glob("*/backend/app/anatomy.py") if "LivePicture(" in p.read_text())


def test_there_are_twins_with_live_pictures():
    assert len(_twins_with_live_pictures()) >= 10


def test_the_browser_run_allows_exactly_the_hosts_the_models_do():
    spec = (ROOT / "e2e" / "smoke.spec.ts").read_text()
    listed = re.search(r"LIVE_HOSTS = new Set\(\[([^\]]*)\]\)", spec)
    assert listed and set(re.findall(r'"([^"]+)"', listed.group(1))) == set(LIVE_PICTURE_HOSTS)


def test_only_twins_with_a_live_picture_open_the_door_for_one():
    opened = {m.parents[1].name for m in MANIFESTS if json.loads(m.read_text()).get("livePictureHosts")}
    assert opened == {p.name for p in _twins_with_live_pictures()}


def test_a_live_picture_cannot_be_marked_as_anything_else():
    good = dict(id="a", label="A", image_url="https://dl.dell.com/x.jpg", page_url="https://www.dell.com/x", page_label="x",
                width=1, height=1, front="left", caption="c", credit="Dell", hotspots=[])
    assert LivePicture(**good).live is True
    with pytest.raises(ValidationError):
        LivePicture(**good, live=False)


def test_no_copy_of_a_live_picture_is_in_the_repo():
    """Shown from Dell means shown from Dell: the file name must not turn up as a tracked file."""
    names = {Path(urlparse(u).path).name for twin in _twins_with_live_pictures()
             for u in re.findall(r"GUID-[0-9A-F-]+-low\.jpg", (twin / "backend/app/anatomy.py").read_text())}
    assert names
    tracked = subprocess.run(["git", "ls-files", "-co", "--exclude-standard"], cwd=ROOT, capture_output=True, text=True)
    if tracked.returncode != 0:
        pytest.skip("not a git checkout")
    held = {Path(line).name for line in tracked.stdout.splitlines()}
    assert not names & held
