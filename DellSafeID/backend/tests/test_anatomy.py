"""Geometry/data invariants for the SafeID credential map. The drawing carries
the lesson, so the lesson is pinned here: one boundary, the host strictly on
one side of it, the chip and all three readers strictly on the other, and the
secure processor between every reader and the link."""

from typing import get_args

from app.anatomy import ANATOMY
from app.models import RegionKind

EXPECTED_KINDS = set(get_args(RegionKind))
BY_ID = {r.id: r for r in ANATOMY.regions}
LINK = BY_ID["usb-link"]
READERS = ["fingerprint-reader", "smartcard-reader", "nfc-reader"]


def _of(kind: str):
    return [r for r in ANATOMY.regions if r.kind == kind]


def _zone(zone: str):
    return [r for r in ANATOMY.regions if r.zone == zone]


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


def test_kinds_are_expected_set_and_there_is_one_of_each():
    kinds = [r.kind for r in ANATOMY.regions]
    assert set(kinds) == EXPECTED_KINDS
    assert len(kinds) == len(set(kinds)), "every kind is drawn exactly once"


def test_zones_partition_the_map():
    assert {r.zone for r in ANATOMY.regions} == {"host", "tpm", "boundary", "vault"}
    assert {r.id for r in _zone("host")} == {"sign-in", "host-os", "host-memory", "host-drive"}
    assert [r.id for r in _zone("boundary")] == ["usb-link"]
    assert [r.id for r in _zone("tpm")] == ["tpm"]
    assert {r.id for r in _zone("vault")} == {
        "secure-processor", "cv-firmware", "secure-store", *READERS,
    }


# --- the boundary -----------------------------------------------------------


def test_the_boundary_is_drawn_and_the_sides_are_separate():
    """Every host region lies strictly left of the link and every chip-side
    region strictly right of it, with a visible gap either side."""
    for r in _zone("host"):
        assert r.x + r.w < LINK.x, r.id
    for r in _zone("vault"):
        assert r.x > LINK.x + LINK.w, r.id


def test_all_three_readers_are_on_the_chip_side():
    """The lesson in one assertion: no reader is on the host's side."""
    for rid in READERS:
        r = BY_ID[rid]
        assert r.zone == "vault", rid
        assert r.x > LINK.x + LINK.w, rid


def test_the_secure_processor_sits_between_every_reader_and_the_link():
    """Nothing a reader captures can reach the link without passing the
    chip: the processor is right of the link and left of every reader, and
    no reader is nearer the link than any part of the chip."""
    cpu = BY_ID["secure-processor"]
    chip_right = max(r.x + r.w for r in ANATOMY.regions
                     if r.kind in {"processor", "firmware", "securestore"})
    assert LINK.x + LINK.w < cpu.x
    for rid in READERS:
        assert BY_ID[rid].x >= chip_right, rid


def test_the_link_is_the_thinnest_shape_and_nothing_goes_round_it():
    """Thin, because it is a connection and not a place; taller than
    everything, so no region on either side has a way past its ends."""
    assert LINK.w == min(r.w for r in ANATOMY.regions)
    for r in ANATOMY.regions:
        assert LINK.y <= r.y and r.y + r.h <= LINK.y + LINK.h, r.id


def test_the_tpm_is_on_the_hosts_board_but_outside_the_host_outline():
    """The TPM is a chip the operating system drives, so it is left of the
    link; host software cannot read keys out of it, so it is not inside the
    box drawn round the host; and it is not part of ControlVault."""
    tpm = BY_ID["tpm"]
    assert tpm.x + tpm.w < LINK.x
    host_bottom = max(r.y + r.h for r in _zone("host"))
    assert tpm.y > host_bottom
    assert tpm.zone not in {"host", "vault"}


def test_the_credential_store_is_the_biggest_block_on_the_chip():
    chip = [r for r in ANATOMY.regions
            if r.kind in {"processor", "firmware", "securestore"}]
    store = BY_ID["secure-store"]
    assert store.w * store.h == max(r.w * r.h for r in chip)


def test_the_three_readers_are_drawn_alike():
    sizes = {(BY_ID[r].w, BY_ID[r].h) for r in READERS}
    assert len(sizes) == 1
    assert len({BY_ID[r].x for r in READERS}) == 1


# --- sources and honesty ----------------------------------------------------


def test_no_product_photos_ship():
    assert ANATOMY.photo is None
    assert all(r.photo is None for r in ANATOMY.regions)


def test_sources_include_dell_talos_and_the_advisory():
    urls = " ".join(s.url for s in ANATOMY.sources)
    assert "dell-safeid-datasheet" in urls
    assert "talosintelligence.com" in urls
    assert "dsa-2025-053" in urls
    for s in ANATOMY.sources:
        assert s.url.startswith("https://") and s.label.strip()


def test_the_overview_names_revault_at_every_level():
    """The copy must not pretend the chip is unbreakable, at any register."""
    from app.leveling import LEVELS, leveled

    for level in LEVELS:
        assert "ReVault" in leveled(ANATOMY, level).overview, level


def test_the_firmware_region_gives_the_fixed_versions():
    text = BY_ID["cv-firmware"].description
    assert "5.15.10.14" in text and "6.2.26.36" in text and "DSA-2025-053" in text


def test_unpublished_figures_are_said_to_be_unpublished():
    values = {s.label: s.value for s in ANATOMY.stats}
    assert "Not published" in values["Template size, storage capacity"]
    assert "not published" in BY_ID["secure-processor"].description
