"""Every monitor twin carries a mount record for every profile (DCI-405).

The check walks ``components.json``. A component that reads like a monitor
(``LOOKS_LIKE_A_MONITOR`` over its name and description) must be in
``MONITOR_TWINS`` or in ``NOT_MONITORS`` with a reason, so a monitor twin
added later cannot arrive without the data. For each monitor twin it loads
``<Twin>/backend/app/mount.py`` by path (the module imports only
``twinkit.mount``, so no backend's ``app`` package is claimed) and fails when

* a profile the twin names has no record,
* a record's panel weighs more than panel plus stand, or
* a record's source is not on dell.com or delltechnologies.com.

Each twin's own suite (``backend/tests/test_mount.py``) pins ``PROFILE_IDS``
to the profiles it really serves, where it can import them.
"""

from __future__ import annotations

import dataclasses
import importlib.util
import json
import pathlib
import re
import types

import pytest

from twinkit.mount import RECORDS, MountSpec, problems

ROOT = pathlib.Path(__file__).resolve().parents[2]

#: The monitor twins: each has ``backend/app/mount.py``.
MONITOR_TWINS = (
    "Dell27Plus4K",
    "DellAlienware25",
    "DellAlienware27QDOLED",
    "DellAlienwareOLED39",
    "DellProP27Conferencing",
    "DellUltraSharp326K",
    "DellUltraSharp34",
    "DellUltraSharp49",
    "DellUltraSharp52",
    "PhysicsDisplay",
)

#: Components the pattern below matches that hold no monitor profile, and why.
NOT_MONITORS = {
    "DellProMonitorArmMDA20": "holds monitors and reads their records; it is not one",
    "DellConferenceMonitorP5525QC": "a one-idea twin about a room's leads; it holds no monitor profiles to mount",
    "DellMonitorP8624QT": "a one-idea twin about reading distance on a classroom wall; it holds no monitor profiles to mount",
    "DellPortableMonitorP1425": "a one-idea twin about a travel screen's power; it holds no monitor profiles to mount",
    "NvidiaGSync": "six frame-pacing presets on an unnamed panel; no Dell monitor profile",
    "NvidiaIGX": "an edge computer; 'display' is where its video frame ends",
}

LOOKS_LIKE_A_MONITOR = re.compile(r"monitor|display", re.I)


def _components() -> list[dict]:
    return json.loads((ROOT / "components.json").read_text())["components"]


def _load(twin: str) -> types.ModuleType:
    path = ROOT / twin / "backend" / "app" / "mount.py"
    assert path.is_file(), f"{twin} is a monitor twin with no backend/app/mount.py"
    spec = importlib.util.spec_from_file_location(f"_mount_records_{twin}", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def check(profile_ids, mounts) -> list[str]:
    """The three failure conditions, over one twin's profiles and records."""
    out: list[str] = []
    for pid in profile_ids:
        record = mounts.get(pid)
        if record is None:
            out.append(f"profile {pid!r} has no mount record")
            continue
        out += [f"profile {pid!r}: {p}" for p in problems(record)]
    out += [f"record {pid!r} names no profile" for pid in mounts if pid not in set(profile_ids)]
    return out


def test_every_monitor_like_component_is_accounted_for():
    built = {
        c["name"]: c for c in _components()
        if c.get("status") in ("reference", "built", "partial")
    }
    looks = {
        n for n, c in built.items()
        if LOOKS_LIKE_A_MONITOR.search(n + " " + (c.get("description") or ""))
    }
    unaccounted = looks - set(MONITOR_TWINS) - set(NOT_MONITORS)
    assert not unaccounted, (
        f"{sorted(unaccounted)} read like monitor twins: add backend/app/mount.py and "
        "list them in MONITOR_TWINS, or say in NOT_MONITORS why they hold no monitor"
    )
    assert set(MONITOR_TWINS) <= set(built), "a listed monitor twin is not a built component"
    assert not set(MONITOR_TWINS) & set(NOT_MONITORS)


@pytest.mark.parametrize("twin", MONITOR_TWINS)
def test_every_profile_carries_a_clean_dell_sourced_record(twin):
    mod = _load(twin)
    assert mod.PROFILE_IDS, f"{twin} names no monitor profile"
    assert len(set(mod.PROFILE_IDS)) == len(mod.PROFILE_IDS)
    assert check(mod.PROFILE_IDS, mod.MOUNTS) == []
    for record in mod.MOUNTS.values():
        assert isinstance(record, MountSpec)
        assert record is RECORDS[record.model], "twins read the shared table; no local copy"


@pytest.mark.parametrize("twin", MONITOR_TWINS)
def test_each_twin_pins_its_profile_ids_in_its_own_suite(twin):
    test = ROOT / twin / "backend" / "tests" / "test_mount.py"
    assert test.is_file(), f"{twin}/backend/tests/test_mount.py pins PROFILE_IDS to the twin"
    assert "PROFILE_IDS" in test.read_text()


# --- the check fails when it should -------------------------------------------

GOOD = RECORDS["U2724D"]


def test_the_check_passes_a_good_twin():
    assert check(["a"], {"a": GOOD}) == []


def test_the_check_fails_on_a_profile_without_a_record():
    assert check(["a", "b"], {"a": GOOD}) == ["profile 'b' has no mount record"]
    assert check(["a"], {"a": None})


def test_the_check_fails_when_the_panel_outweighs_panel_plus_stand():
    bad = dataclasses.replace(GOOD, panel_kg=6.57)
    assert any("more than with_stand_kg" in p for p in check(["a"], {"a": bad}))


def test_the_check_fails_on_a_source_that_is_not_dells():
    bad = dataclasses.replace(GOOD, source_url="https://www.manualslib.com/manual/1/x.html")
    assert any("source" in p for p in check(["a"], {"a": bad}))


def test_the_check_fails_on_a_record_for_no_profile():
    assert check(["a"], {"a": GOOD, "ghost": GOOD}) == ["record 'ghost' names no profile"]


def test_none_is_allowed():
    """No stand weight and no pattern on the page is a record, not a failure."""
    assert check(["a"], {"a": RECORDS["UP3221Q"]}) == []
