"""Geometry/data invariants for the Pro 14 Premium management map."""

from typing import get_args

from app.anatomy import ANATOMY
from app.models import RegionKind

EXPECTED_KINDS = set(get_args(RegionKind))
BY_ID = {r.id: r for r in ANATOMY.regions}
PATHS = {p.id: p for p in ANATOMY.paths}


def _of(kind: str):
    return [r for r in ANATOMY.regions if r.kind == kind]


def _zone(zone: str):
    return [r for r in ANATOMY.regions if r.zone == zone]


def _band(zone: str) -> tuple[float, float]:
    rs = _zone(zone)
    return min(r.y for r in rs), max(r.y + r.h for r in rs)


def test_region_ids_unique():
    ids = [r.id for r in ANATOMY.regions]
    assert len(ids) == len(set(ids))


def test_regions_within_bounds():
    for r in ANATOMY.regions:
        assert 0 <= r.x and r.x + r.w <= ANATOMY.width, r.id
        assert 0 <= r.y and r.y + r.h <= ANATOMY.height, r.id


def test_regions_positive_size():
    for r in ANATOMY.regions:
        assert r.w > 0 and r.h > 0, r.id


def test_regions_do_not_overlap():
    rs = ANATOMY.regions
    for i, a in enumerate(rs):
        for b in rs[i + 1:]:
            disjoint = (
                a.x + a.w <= b.x
                or b.x + b.w <= a.x
                or a.y + a.h <= b.y
                or b.y + b.h <= a.y
            )
            assert disjoint, f"{a.id} overlaps {b.id}"


def test_every_region_described():
    for r in ANATOMY.regions:
        assert r.description.strip(), r.id


def test_kinds_are_expected_set_and_one_of_each():
    kinds = [r.kind for r in ANATOMY.regions]
    assert set(kinds) == EXPECTED_KINDS
    assert len(kinds) == len(set(kinds)), "one region per kind"


def test_the_laptop_is_two_bands_with_a_gap():
    """The host band sits strictly above the always-on band, with a visible
    gap: they are two computers in one chassis."""
    _, host_bottom = _band("host")
    standby_top, _ = _band("standby")
    assert standby_top >= host_bottom + 3


def test_the_management_engine_is_in_the_always_on_band():
    """The management engine, its flash and the power parts sit below every
    host region; the cores, memory, SSD and Windows sit above."""
    _, host_bottom = _band("host")
    for rid in ("csme", "me-flash", "ec", "ac-adapter", "battery"):
        assert BY_ID[rid].zone == "standby"
        assert BY_ID[rid].y >= host_bottom + 3, rid
    for rid in ("cores", "memory", "ssd", "windows", "wwan"):
        assert BY_ID[rid].zone == "host", rid


def test_only_the_radio_and_the_screen_span_both_bands():
    """The twin's geometry lesson. Exactly two regions reach across both
    bands: the Wi-Fi card on the network side and the screen and keyboard
    on the human side — the two things the management engine borrows."""
    host_top, host_bottom = _band("host")
    standby_top, standby_bottom = _band("standby")
    spanning = {
        r.id
        for r in ANATOMY.regions
        if r.zone != "outside"
        and r.y <= host_top and r.y + r.h >= standby_bottom
    }
    assert spanning == {"wifi", "panel"}
    assert {r.id for r in _zone("shared")} == {"wifi", "panel"}
    left = min(r.x for r in _zone("host") + _zone("standby"))
    right = max(r.x + r.w for r in _zone("host") + _zone("standby"))
    assert BY_ID["wifi"].x + BY_ID["wifi"].w <= left, "radio on the network side"
    assert BY_ID["panel"].x >= right, "screen on the human side"
    assert host_bottom < standby_top


def test_the_modem_belongs_to_the_host_only():
    """The 5G modem is drawn inside the host band and reaches nowhere near
    the always-on band: nothing below Windows can drive it."""
    _, host_bottom = _band("host")
    modem = BY_ID["wwan"]
    assert modem.zone == "host"
    assert modem.y + modem.h <= host_bottom
    for path in ANATOMY.paths:
        assert "wwan" not in path.hops, path.id


def test_everything_outside_the_laptop_is_left_of_it():
    edge = BY_ID["wifi"].x
    for r in _zone("outside"):
        assert r.x + r.w <= edge, r.id
    for r in ANATOMY.regions:
        if r.zone != "outside":
            assert r.x >= edge, r.id


def test_paths_resolve_and_start_at_the_console():
    for path in ANATOMY.paths:
        assert path.hops[0] == "it-console", path.id
        assert len(path.hops) == len(set(path.hops)), path.id
        for hop in path.hops:
            assert hop in BY_ID, (path.id, hop)


def test_every_path_crosses_the_radio():
    """In-band or out-of-band, the only way into this laptop is the Wi-Fi
    card: there is no Ethernet port and no path through the modem."""
    for path in ANATOMY.paths:
        assert "wifi" in path.hops, path.id
        assert path.hops.index("home-router") < path.hops.index("wifi")


def test_out_of_band_paths_never_touch_windows_or_its_disk():
    """Out-of-band is a property of the path data: after the radio the
    route goes to the management engine, never through the OS or the SSD.
    The in-band path ends in Windows, so the claim is not vacuous."""
    oob = [p for p in ANATOMY.paths if p.kind == "out-of-band"]
    assert len(oob) == 2
    for path in oob:
        kinds = {BY_ID[h].kind for h in path.hops}
        assert not kinds & {"os", "storage", "cpu", "memory"}, path.id
        assert path.hops[path.hops.index("wifi") + 1] == "csme", path.id
    assert PATHS["in-band"].hops[-1] == "windows"
    assert "csme" not in PATHS["in-band"].hops


def test_the_two_out_of_band_ends_are_power_and_screen():
    assert PATHS["oob-control"].hops[-1] == "ec"
    assert PATHS["oob-kvm"].hops[-1] == "panel"


def test_photos_have_credit_when_present():
    photos = [ANATOMY.photo] + [r.photo for r in ANATOMY.regions]
    for p in photos:
        if p is not None:
            assert p.credit.strip()


def test_stats_and_sources_nonempty():
    assert ANATOMY.stats
    assert ANATOMY.sources
    assert ANATOMY.overview.strip()


def test_the_limits_are_in_the_stats():
    """The honest limits ride with the headline facts, not in a footnote."""
    by_label = {s.label: s.value for s in ANATOMY.stats}
    assert by_label["Out-of-band over 5G"].startswith("No")
    assert "AC" in by_label["Out-of-band when off"]
    assert "not available at launch" in by_label["Tandem OLED"]


def test_camel_case_wire_format():
    data = ANATOMY.model_dump(by_alias=True)
    assert "formFactor" in data
    assert "zone" in data["regions"][0]
    assert data["paths"][0]["hops"]
