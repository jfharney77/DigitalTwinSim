"""Full-trace invariants for the SafeID engine: assert over the whole
simulate() trace, no HTTP layer. The test names state the claims.

A note on the hero counter. The trace is authored data, so "the counter is
zero" would prove nothing if the zero were typed in. It is not: every step
carries a ledger of holdings, each sitting in one region, and the counter is
recomputed here from that ledger and from the anatomy's geometry (which side
of the link the region is drawn on), independently of the engine's own zone
table. The same function is then run over a host-matched design and must give
a non-zero answer, so the zero is a property of where things are, not of the
function.
"""

from __future__ import annotations

from app.anatomy import ANATOMY
from app.engine import (
    DEVICE_KEY_BYTES,
    FIXED_CV3,
    FIXED_CV3_PLUS,
    HELLO_KEY_BYTES,
    HOST_DRIVE_GB,
    HOST_MEMORY_GB,
    HOST_READABLE,
    IMAGE_BYTES,
    REVAULT_FIRMWARE_CVES,
    REVAULT_WINDOWS_API_CVE,
    SESSION_TOKEN_BYTES,
    TEMPLATE_BYTES,
    ZONES,
    credential_bytes_on_host,
    design_rows,
    simulate,
)
from app.leveling import LEVELS, leveled
from app.models import Holding
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PHASE_ORDER = [
    "idle", "enrol", "store", "capture", "match", "assert", "compromise",
    "limits", "aftermath",
]
PROFILE = TraceProfile(phases=PHASE_ORDER, anatomy=ANATOMY)
BY_ID = {r.id: r for r in ANATOMY.regions}
LINK = BY_ID["usb-link"]
HOST_KINDS = {"application", "os", "hostmemory", "hostdrive"}


def _left_of_link_and_host(region_id: str) -> bool:
    """Host-readable, decided from the drawing: a host-kind region drawn
    left of the link."""
    r = BY_ID[region_id]
    return r.kind in HOST_KINDS and r.x + r.w < LINK.x


def _right_of_link(region_id: str) -> bool:
    return BY_ID[region_id].x > LINK.x + LINK.w


def test_trace_invariants():
    assert_trace_invariants(simulate(), PROFILE)
    assert_deterministic(simulate)


def test_engine_is_pure():
    import app.engine as engine_module

    assert_engine_is_pure(engine_module, also_ban=("random",))


def test_the_trace_is_twelve_steps():
    assert len(simulate()) == 12


# --- the one idea ---------------------------------------------------------


def test_no_credential_byte_is_ever_on_the_host():
    """The hero counter, recomputed from the ledger and the geometry."""
    for s in simulate():
        recomputed = sum(
            h.size_bytes for h in s.holdings
            if h.klass == "credential" and _left_of_link_and_host(h.region_id)
        )
        assert recomputed == 0, s.step
        assert s.credential_bytes_on_host == recomputed, s.step


def test_the_engines_zone_table_agrees_with_the_drawing():
    """The engine decides sides by zone; the zone must be what is drawn."""
    for rid in ZONES:
        assert (rid in HOST_READABLE) == _left_of_link_and_host(rid), rid
        if ZONES[rid] == "vault":
            assert _right_of_link(rid), rid


def test_the_counter_is_not_vacuous():
    """Put the template where a host-matched reader keeps it and the same
    function counts it."""
    on_drive = [Holding(id="template", label="t", region_id="host-drive",
                        size_bytes=TEMPLATE_BYTES, klass="credential")]
    assert credential_bytes_on_host(on_drive) == TEMPLATE_BYTES
    in_memory = [Holding(id="image", label="i", region_id="host-memory",
                         size_bytes=IMAGE_BYTES, klass="credential")]
    assert credential_bytes_on_host(in_memory) == IMAGE_BYTES
    in_vault = [Holding(id="template", label="t", region_id="secure-store",
                        size_bytes=TEMPLATE_BYTES, klass="credential")]
    assert credential_bytes_on_host(in_vault) == 0
    in_tpm = [Holding(id="key", label="k", region_id="tpm",
                      size_bytes=HELLO_KEY_BYTES, klass="credential")]
    assert credential_bytes_on_host(in_tpm) == 0


def test_the_credentials_exist_and_are_somewhere():
    """Zero on the host is only interesting if the bytes are real: once a
    finger is enrolled the template is in the chip, and once Hello is
    provisioned the key is in the TPM."""
    for s in simulate():
        assert s.credential_bytes_in_vault >= DEVICE_KEY_BYTES, s.step
        if s.templates_enrolled:
            assert s.credential_bytes_in_vault >= DEVICE_KEY_BYTES + TEMPLATE_BYTES, s.step
        total = sum(h.size_bytes for h in s.holdings if h.klass == "credential")
        assert total == s.credential_bytes_in_vault + s.credential_bytes_in_tpm, s.step
    last = simulate()[-1]
    assert last.credential_bytes_in_vault == DEVICE_KEY_BYTES + TEMPLATE_BYTES
    assert last.credential_bytes_in_tpm == HELLO_KEY_BYTES


def test_every_holding_sits_in_a_real_region():
    for s in simulate():
        for h in s.holdings:
            assert h.region_id in BY_ID, (s.step, h.id)
        ids = [h.id for h in s.holdings]
        assert len(ids) == len(set(ids)), s.step


def test_the_template_never_leaves_the_credential_store():
    seen = False
    for s in simulate():
        for h in s.holdings:
            if h.id == "template":
                seen = True
                assert h.region_id == "secure-store", s.step
    assert seen
    enrolled = [s.templates_enrolled for s in simulate()]
    assert enrolled == sorted(enrolled) and enrolled[0] == 0 and enrolled[-1] == 1
    for s in simulate():
        has = any(h.id == "template" for h in s.holdings)
        assert has == (s.templates_enrolled == 1), s.step


def test_the_raw_image_is_only_ever_at_the_reader_or_in_the_processor():
    places = set()
    for s in simulate():
        for h in s.holdings:
            if h.id == "fingerprint-image":
                assert h.klass == "credential"
                places.add(h.region_id)
    assert places == {"fingerprint-reader", "secure-processor"}


def test_the_image_is_discarded_once_it_has_been_used():
    trace = simulate()
    with_image = [s.step for s in trace if any(h.id == "fingerprint-image" for h in s.holdings)]
    assert with_image == [2, 5, 6]
    assert trace[3].phase == "store" and trace[7].phase == "assert"


# --- what crosses the link ---------------------------------------------------


def test_no_credential_ever_crosses_towards_the_host():
    total = 0
    for s in simulate():
        for c in s.crossings:
            if c.direction == "to-host":
                assert c.klass == "reference", (s.step, c.label)
            else:
                assert c.klass == "command", (s.step, c.label)
            assert c.klass != "credential"
            total += c.size_bytes if c.klass == "credential" else 0
        assert s.credential_bytes_crossed_to_host == total == 0, s.step


def test_the_link_is_lit_exactly_when_something_crosses_it():
    for s in simulate():
        assert ("usb-link" in s.active_regions) == bool(s.crossings), s.step


def test_nothing_crosses_while_the_match_is_made():
    """The signature step: every lit region is on the chip's side, the link
    is dark, and the crossing list is empty."""
    match = [s for s in simulate() if s.phase == "match"]
    assert len(match) == 1
    s = match[0]
    assert s.label == "Matched inside the chip, against a template that never leaves"
    assert s.crossings == []
    assert all(_right_of_link(rid) for rid in s.active_regions)
    assert {"secure-processor", "secure-store", "cv-firmware", "fingerprint-reader"} == set(s.active_regions)
    assert s.match_result == "none" and s.credential_bytes_on_host == 0


def test_the_host_holds_a_handle_from_enrolment_on():
    trace = simulate()
    first = next(s for s in trace if s.handles_on_host == 1)
    assert first.phase == "store" and first.templates_enrolled == 1
    assert all(s.handles_on_host == 1 for s in trace[first.step:])
    assert all(s.handles_on_host == 0 for s in trace[:first.step])
    for s in trace[first.step:]:
        assert s.reference_bytes_on_host > 0, s.step


def test_the_answer_comes_after_the_match_and_before_the_sign_in():
    trace = simulate()
    match = next(s for s in trace if s.phase == "match")
    answer = next(s for s in trace if s.match_result == "match")
    assert answer.step == match.step + 1 and answer.phase == "assert"
    assert not answer.signed_in
    assert any(c.direction == "to-host" for c in answer.crossings)
    signed = trace[answer.step + 1]
    assert signed.signed_in and "tpm" in signed.active_regions


# --- the two SafeID options -------------------------------------------------


def test_the_hello_key_is_made_in_the_tpm_and_stays_there():
    trace = simulate()
    first = next(s for s in trace if s.credential_bytes_in_tpm > 0)
    assert first.phase == "store" and "tpm" in first.active_regions
    for s in trace[first.step:]:
        assert s.credential_bytes_in_tpm == HELLO_KEY_BYTES, s.step
    for s in trace:
        for h in s.holdings:
            if h.id == "hello-private-key":
                assert h.region_id == "tpm"


def test_the_tpm_is_not_host_readable_and_not_part_of_the_chip():
    assert "tpm" not in HOST_READABLE
    assert ZONES["tpm"] == "tpm"


# --- the honest part: what the host does hold -------------------------------


def test_a_session_token_is_on_the_host_exactly_while_signed_in():
    for s in simulate():
        if s.signed_in:
            assert s.session_bytes_on_host == SESSION_TOKEN_BYTES, s.step
        else:
            assert s.session_bytes_on_host == 0, s.step


def test_the_cold_start_signs_the_user_out():
    trace = simulate()
    signed = [s.signed_in for s in trace]
    assert signed[:5] == [True] * 5
    assert signed[5:8] == [False] * 3
    assert all(signed[8:])


def test_the_malware_reads_the_whole_host_and_finds_no_credential():
    trace = simulate()
    s = next(x for x in trace if x.phase == "compromise")
    assert s.host_compromised and s.signed_in
    assert s.malware_read_gb == HOST_MEMORY_GB + HOST_DRIVE_GB == 544.0
    assert set(s.active_regions) == set(HOST_READABLE)
    assert s.credential_bytes_found == 0
    # ...and the credentials were there to be found, elsewhere.
    assert s.credential_bytes_in_vault > 0 and s.credential_bytes_in_tpm > 0


def test_the_malware_does_find_the_session_token():
    """The copy must not overclaim: a signed-in host holds something worth
    stealing, and the trace says so."""
    s = next(x for x in simulate() if x.phase == "compromise")
    assert s.session_bytes_on_host == SESSION_TOKEN_BYTES > 0
    for level in LEVELS:
        text = leveled(s, level).description.lower()
        assert "session" in text or "tgt" in text, level


def test_compromise_is_never_undone_in_the_trace():
    flags = [s.host_compromised for s in simulate()]
    first = flags.index(True)
    assert all(flags[first:]) and not any(flags[:first])
    for s in simulate():
        assert (s.malware_read_gb > 0) == s.host_compromised, s.step
        if not s.host_compromised:
            assert s.credential_bytes_found == 0


def test_reading_the_host_is_the_longest_stage():
    """Unique max cycleCost: half a terabyte read for nothing. Enrolment,
    the stage a user waits for, is second."""
    trace = simulate()
    costs = [s.cycle_cost for s in trace]
    longest = max(costs)
    assert costs.count(longest) == 1
    assert trace[costs.index(longest)].phase == "compromise"
    second = sorted(costs)[-2]
    assert trace[costs.index(second)].label.startswith("Finger on the sensor")
    assert trace[costs.index(longest)].elapsed_ms - trace[costs.index(longest) - 1].elapsed_ms == max(
        b.elapsed_ms - a.elapsed_ms for a, b in zip(trace, trace[1:])
    )


# --- ReVault ----------------------------------------------------------------


def test_the_limits_step_names_revault_at_every_level():
    s = next(x for x in simulate() if x.phase == "limits")
    assert {"usb-link", "cv-firmware"} <= set(s.active_regions)
    for level in LEVELS:
        assert "ReVault" in leveled(s, level).description, level


def test_the_limits_step_cites_the_cves_the_advisory_and_the_fixed_versions():
    s = next(x for x in simulate() if x.phase == "limits")
    for cve in (*REVAULT_FIRMWARE_CVES, REVAULT_WINDOWS_API_CVE):
        assert cve in s.description, cve
    assert len(REVAULT_FIRMWARE_CVES) == 4
    assert "DSA-2025-053" in s.description
    assert FIXED_CV3 in s.description and FIXED_CV3_PLUS in s.description
    assert "Cisco Talos" in s.description


def test_tamper_proof_is_always_attributed_to_dell():
    """Dell's datasheet says tamper-proof. Wherever the twin repeats the
    word it says whose word it is."""
    from app.catalog import CATALOG
    from app.usecases import USE_CASES

    texts = [leveled(ANATOMY, lv).overview for lv in LEVELS]
    texts += [r.description for r in ANATOMY.regions]
    texts += [leveled(s, lv).description for s in simulate() for lv in LEVELS]
    texts += [o.details for c in CATALOG for o in c.options]
    texts += [p for u in USE_CASES for p in u.narrative]
    hits = [t for t in texts if "tamper-proof" in t]
    assert hits, "the claim should be quoted somewhere"
    for t in hits:
        assert "Dell" in t
    assert not any("unbreakable" in t.lower() for t in texts)


def test_the_host_counter_does_not_see_a_compromised_chip():
    """The unpatched row has the same count as the patched one: the counter
    measures location, and the table says so."""
    rows = {r.id: r for r in design_rows()}
    assert rows["controlvault-unpatched"].credential_bytes_on_host == 0
    assert "does not measure" in rows["controlvault-unpatched"].basis


# --- the contrast -----------------------------------------------------------


def test_a_host_matched_reader_puts_credential_bytes_on_the_host():
    rows = {r.id: r for r in design_rows()}
    assert list(rows) == ["controlvault", "host-matched", "controlvault-unpatched"]
    assert rows["controlvault"].credential_bytes_on_host == 0
    assert rows["host-matched"].credential_bytes_on_host == 2 * TEMPLATE_BYTES > 0
    assert rows["host-matched"].template_region in HOST_READABLE
    assert rows["controlvault"].template_region not in HOST_READABLE
    assert "Microsoft" in rows["host-matched"].basis


def test_illustrative_sizes_are_labelled_in_the_copy():
    trace = simulate()
    for i in (2, 3, 4, 8, 9):
        assert "illustrative" in trace[i].description, i
