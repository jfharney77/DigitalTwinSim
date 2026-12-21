"""The hash drawn on the map (DCI-336, app/evidence.py).

The counts are recomputed here with ``hashlib`` directly, sharing no code
with the module, and the catalog item's own figures are pinned beside them.
"""

from __future__ import annotations

import hashlib
import random

import pytest
from fastapi.testclient import TestClient

from app import evidence
from app.engine import (
    BLOCKS,
    IMPLANT_BYTES,
    REFERENCE,
    REPORTER_PATCH_BYTES,
    differing_bytes,
    measure,
    released_image,
    simulate,
    tampered_image,
)
from app.evidence import (
    bits_differing,
    block_changes,
    cells_differing,
    evidence_for,
)
from app.main import app
from app.scenarios import SCENARIO_IDS, simulate_scenario
from twinkit.testing import assert_engine_is_pure

client = TestClient(app)


def _sha(image: dict[str, bytes]) -> bytes:
    return hashlib.sha512(b"".join(image[name] for name, _ in BLOCKS)).digest()


def _bits(a: bytes, b: bytes) -> int:
    return sum(bin(x ^ y).count("1") for x, y in zip(a, b))


def _cells(a: bytes, b: bytes) -> int:
    return sum(1 for x, y in zip(a.hex(), b.hex()) if x != y)


def test_the_module_is_pure():
    assert_engine_is_pure(evidence)


def test_the_image_is_544_bytes_and_the_attack_changes_54():
    assert evidence.IMAGE_BYTES == 544
    changes = {c.name: c for c in block_changes(tampered_image())}
    assert changes["dxe-core"].changed == list(range(IMPLANT_BYTES))
    assert changes["status-reporter"].changed == list(range(REPORTER_PATCH_BYTES))
    assert [len(c.changed) for c in block_changes(tampered_image())] == [0, 48, 0, 6, 0]
    assert sum(len(c.changed) for c in changes.values()) == 54 == differing_bytes(tampered_image())
    assert round(100 * 54 / 544, 1) == 9.9
    assert all(c.changed == [] for c in block_changes(released_image()))


def test_the_items_digest_counts_are_the_hashes():
    good, bad = _sha(released_image()), _sha(tampered_image())
    assert good.hex() == REFERENCE
    # The item: 122 of 128 characters, 260 of 512 bits.
    assert (_cells(good, bad), _bits(good, bad)) == (122, 260)
    assert cells_differing(measure(tampered_image()), REFERENCE) == 122
    assert bits_differing(measure(tampered_image()), REFERENCE) == 260
    assert round(100 * 260 / 512, 1) == 50.8


def test_one_flipped_byte_and_the_reporter_patch_alone():
    one = released_image()
    one["dxe-core"] = bytes([one["dxe-core"][0] ^ 0xFF]) + one["dxe-core"][1:]
    assert (_cells(_sha(released_image()), _sha(one)), _bits(_sha(released_image()), _sha(one))) == (118, 254)
    assert cells_differing(measure(one), REFERENCE) == 118
    assert bits_differing(measure(one), REFERENCE) == 254
    patch = released_image()
    block = patch["status-reporter"]
    patch["status-reporter"] = bytes(b ^ 0xFF for b in block[:6]) + block[6:]
    # The item gives 125 characters and no bit count; the bits are 270.
    assert cells_differing(measure(patch), REFERENCE) == 125
    assert bits_differing(measure(patch), REFERENCE) == 270


def test_any_single_byte_flips_about_half_the_bits():
    rng = random.Random(336)
    good = _sha(released_image())
    for _ in range(50):
        image = released_image()
        name, size = rng.choice(BLOCKS)
        at = rng.randrange(size)
        block = bytearray(image[name])
        block[at] ^= 1 << rng.randrange(8)
        image[name] = bytes(block)
        bits = bits_differing(measure(image), REFERENCE)
        assert bits == _bits(good, _sha(image))
        # 256 +/- 5 standard deviations of a fair hash (sigma = 11.3).
        assert 200 <= bits <= 312


@pytest.mark.parametrize("scenario", SCENARIO_IDS)
def test_every_step_has_evidence_that_agrees_with_its_trace_step(scenario):
    trace = simulate_scenario(scenario)
    rows = evidence_for(trace)
    assert [r.step for r in rows] == [s.step for s in trace]
    for state, row in zip(trace, rows):
        assert row.phase == state.phase
        assert row.bytes_changed == state.tampered_bytes
        assert row.reference_digest_full == REFERENCE
        assert row.reference_digest_full.startswith(state.reference_digest)
        assert row.measured_digest_full.startswith(state.measured_digest)
        assert len(row.measured_digest_full) in (0, 128)
        assert (row.digest_cells, row.digest_bits) == (128, 512)


def test_the_default_trace_step_by_step():
    by_phase = {r.phase: r for r in evidence_for(simulate())}
    assert by_phase["idle"].measured_digest_full == ""
    for phase in ("measure", "send", "compare", "verdict"):
        row = by_phase[phase]
        assert (row.bytes_changed, row.digest_cells_differing, row.digest_bits_differing) == (0, 0, 0)
        assert row.measured_digest_full == REFERENCE
    # Altered, and the last measurement is still the clean one.
    for phase in ("tamper", "selfreport"):
        row = by_phase[phase]
        assert row.bytes_changed == 54
        assert row.measured_digest_full == REFERENCE
        assert row.digest_bits_differing == 0
    for phase in ("remeasure", "mismatch", "capture", "notify"):
        row = by_phase[phase]
        assert row.bytes_changed == 54
        assert row.digest_cells_differing == 122
        assert row.digest_bits_differing == 260


def test_a_trace_the_module_cannot_explain_raises():
    state = simulate()[1]
    with pytest.raises(ValueError):
        evidence.step_evidence(state.model_copy(update={"tampered_bytes": 7}))
    with pytest.raises(ValueError):
        evidence.step_evidence(state.model_copy(update={"measured_digest": "zzzz"}))
    with pytest.raises(ValueError):
        cells_differing("ab", "abc")


def test_the_route_serves_it_and_the_trace_is_unchanged():
    body = client.get("/api/evidence").json()
    assert len(body["steps"]) == len(simulate())
    last = body["steps"][-1]
    assert last["digestCellsDiffering"] == 122
    assert last["digestBitsDiffering"] == 260
    assert last["imageBytes"] == 544 and last["bytesChanged"] == 54
    assert [b["name"] for b in last["blockChanges"]] == [n for n, _ in BLOCKS]
    assert len(last["measuredDigestFull"]) == 128
    assert "illustrative" in body["note"]
    offline = client.get("/api/evidence?scenario=offline-laptop").json()
    assert len(offline["steps"]) == len(simulate_scenario("offline-laptop"))
    assert client.get("/api/evidence?scenario=nope").status_code == 404
    # The trace still carries only the 12-character digests.
    for state in client.get("/api/verify").json()["trace"]:
        assert len(state["measuredDigest"]) in (0, 12)
        assert "blockChanges" not in state and "measuredDigestFull" not in state
