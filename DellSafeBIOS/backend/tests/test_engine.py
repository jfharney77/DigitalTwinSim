"""Full-trace invariants for the SafeBIOS verification engine: assert over
the whole simulate() trace, no HTTP layer.

This is an adversarial twin, like DellCyberDetect. Its central invariant
holds because something is being fooled, so the tests assert both halves:
the alteration is demonstrably present, and the machine's own report is
green."""

from __future__ import annotations

import hashlib

from app.anatomy import ANATOMY
from app.engine import (
    BLOCKS,
    CHECK_INTERVAL_MINUTES,
    CODE_FAIL,
    CODE_NETWORK_ERROR,
    CODE_PASS,
    DECIDER,
    DEVICE_SIDE,
    FIRST_CHECK_MINUTES,
    IMPLANT_BYTES,
    REFERENCE,
    REPORTER_PATCH_BYTES,
    differing_bytes,
    measure,
    off_host_check,
    released_image,
    self_report,
    simulate,
    tampered_image,
    verdicts_decided_on_host,
)
from app.models import DEVICE_KINDS, OFF_HOST_KINDS
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PHASE_ORDER = [
    "idle", "measure", "send", "compare", "verdict", "tamper", "selfreport",
    "remeasure", "mismatch", "capture", "notify",
]

PROFILE = TraceProfile(phases=PHASE_ORDER, anatomy=ANATOMY)

KIND = {r.id: r.kind for r in ANATOMY.regions}
BOX = {r.id: r for r in ANATOMY.regions}


def _at(trace, phase):
    return next(s for s in trace if s.phase == phase)


def test_trace_invariants():
    """Steps from zero, phases in order and all reached, the clock advancing,
    only real regions lit, every step at least one cycle, and deterministic.
    The shared definitions live in twinkit.testing."""
    assert_trace_invariants(simulate(), PROFILE)
    assert_deterministic(simulate)


def test_engine_is_pure():
    import app.engine as engine_module

    assert_engine_is_pure(engine_module)


# --- the hero counter -----------------------------------------------------

def test_no_verdict_is_ever_decided_on_the_host():
    """The hero counter exists to be zero, and it is derived: it counts the
    verdicts whose decider is a region on the device."""
    trace = simulate()
    for s in trace:
        assert s.verdicts_decided_on_host == 0, s.step
        if s.verdicts_issued:
            assert s.verdict_decided_by == DECIDER, s.step
        else:
            assert s.verdict_decided_by is None and s.off_host_verdict == "none"
    assert trace[-1].verdicts_issued == 2


def test_the_decider_is_drawn_off_the_device():
    """Not asserted in a vacuum: the engine's idea of 'on the device' is the
    map's. DEVICE_SIDE is exactly the regions left of the device's edge, and
    the decider lies right of it."""
    edge = BOX["device-edge"]
    left = {r.id for r in ANATOMY.regions if r.x + r.w < edge.x}
    assert DEVICE_SIDE == left
    assert DEVICE_SIDE == {r.id for r in ANATOMY.regions if r.kind in DEVICE_KINDS}
    assert BOX[DECIDER].x > edge.x + edge.w
    assert KIND[DECIDER] == "verifier" and KIND[DECIDER] in OFF_HOST_KINDS


def test_the_counter_would_catch_a_verdict_decided_on_the_device():
    """Not a constant: had the firmware's own check or the agent decided,
    the counter would show it."""
    assert verdicts_decided_on_host([DECIDER, DECIDER]) == 0
    assert verdicts_decided_on_host(["self-check"]) == 1
    assert verdicts_decided_on_host([DECIDER, "dtd-agent", "self-check"]) == 2


# --- the model: measurement and comparison --------------------------------

def test_the_measurement_is_a_real_sha512_of_the_image():
    for image in (released_image(), tampered_image()):
        blob = b"".join(image[name] for name, _ in BLOCKS)
        assert measure(image) == hashlib.sha512(blob).hexdigest()
    assert REFERENCE == measure(released_image())
    assert sum(size for _, size in BLOCKS) == 544


def test_one_changed_byte_changes_the_verdict():
    image = released_image()
    assert off_host_check(measure(image), REFERENCE) == ("pass", CODE_PASS)
    block = bytearray(image["setup"])
    block[17] ^= 0x01
    image["setup"] = bytes(block)
    assert differing_bytes(image) == 1
    assert off_host_check(measure(image), REFERENCE) == ("fail", CODE_FAIL)


def test_no_connection_is_no_verdict_and_never_a_pass():
    """Dell documents a network error (code 13) when the cloud cannot be
    reached. Offline, a clean image and a tampered one get the same answer:
    none."""
    for image in (released_image(), tampered_image()):
        assert off_host_check(measure(image), REFERENCE, online=False) == (
            "none", CODE_NETWORK_ERROR,
        )


def test_every_verdict_in_the_trace_is_the_comparison_recomputed():
    """The verdict at each step equals what comparing that step's measured
    digest with the reference gives, and the ground truth agrees with it at
    the moment it is issued."""
    trace = simulate()
    assert all(s.reference_digest == REFERENCE[:12] for s in trace)
    for phase, image, want, code in (
        ("compare", released_image(), "pass", CODE_PASS),
        ("mismatch", tampered_image(), "fail", CODE_FAIL),
    ):
        s = _at(trace, phase)
        assert s.measured_digest == measure(image)[:12]
        assert (s.off_host_verdict, s.result_code) == (want, code)
        assert (s.measured_digest == s.reference_digest) == (want == "pass")
        assert (s.tampered_bytes == 0) == (want == "pass")


def test_tampered_bytes_is_ground_truth_computed_from_the_image():
    assert differing_bytes(released_image()) == 0
    assert differing_bytes(tampered_image()) == IMPLANT_BYTES + REPORTER_PATCH_BYTES == 54
    trace = simulate()
    tamper = _at(trace, "tamper").step
    for s in trace:
        assert s.tampered_bytes == (0 if s.step < tamper else 54), s.step


# --- the adversarial invariant --------------------------------------------

def test_a_patched_reporter_says_healthy_whatever_is_true():
    """The firmware cannot vouch for itself. An honest status block would
    notice an implant; one that has been patched along with it says healthy.
    The self-report cannot tell the clean image from the tampered one."""
    assert self_report(released_image()) == "healthy"
    # Implant only, status block untouched: the honest reporter notices.
    implant_only = released_image()
    implant_only["dxe-core"] = tampered_image()["dxe-core"]
    assert self_report(implant_only) == "unhealthy"
    # The modelled attack patches the reporter too.
    assert self_report(tampered_image()) == "healthy"
    assert self_report(tampered_image()) == self_report(released_image())
    assert measure(tampered_image()) != measure(released_image())


def test_the_machine_reports_itself_healthy_while_tampering_is_present():
    """Both halves, on the blind step and on every step until detection:
    the alteration is demonstrably there AND every sign on record is green.
    Silence proves nothing unless damage is happening."""
    trace = simulate()
    blind = _at(trace, "selfreport")
    assert blind.tampered_bytes > 0, "no tampering: the green report would be honest"
    assert blind.local_self_report == "healthy"
    assert blind.off_host_verdict == "pass", "the stale verdict is the other green sign"
    assert blind.verdict_age_minutes > 0
    assert blind.console_alerts == 0 and blind.images_captured == 0
    tamper = _at(trace, "tamper").step
    mismatch = _at(trace, "mismatch").step
    for s in trace[tamper:mismatch]:
        assert s.tampered_bytes > 0 and s.local_self_report == "healthy", s.step
        assert s.off_host_verdict == "pass", s.step


def test_the_self_report_never_changes_and_the_off_host_verdict_does():
    """The local report reads healthy on every step, before and after the
    alteration. The only signal that moves is the one from outside."""
    trace = simulate()
    assert {s.local_self_report for s in trace} == {"healthy"}
    verdicts = [s.off_host_verdict for s in trace]
    assert verdicts[0] == "none" and "pass" in verdicts and verdicts[-1] == "fail"
    final = trace[-1]
    assert final.tampered_bytes > 0
    assert final.local_self_report == "healthy" and final.off_host_verdict == "fail"


def test_the_clean_check_passes():
    """No false alarm: with nothing altered the verdict is a pass and
    nobody is alerted."""
    trace = simulate()
    for phase in ("compare", "verdict"):
        s = _at(trace, phase)
        assert s.tampered_bytes == 0 and s.off_host_verdict == "pass"
        assert s.console_alerts == 0 and s.images_captured == 0


# --- order ----------------------------------------------------------------

def test_a_measurement_crosses_the_edge_before_every_verdict():
    trace = simulate()
    for a, b in zip(trace, trace[1:]):
        if b.verdicts_issued > a.verdicts_issued:
            assert a.measurements_sent == b.verdicts_issued, b.step
            assert "device-edge" in a.active_regions, a.step
    for s in trace:
        assert s.verdicts_issued <= s.measurements_sent, s.step


def test_the_reference_and_the_verifier_light_only_to_compare():
    """The reference is used in exactly the two comparison steps, always
    with the verifier, and no device region is lit beside it except the
    record the result lands in."""
    for s in simulate():
        lit = set(s.active_regions)
        if "known-good" in lit:
            assert s.phase in {"compare", "mismatch"}, s.step
            assert "verifier" in lit
            assert {KIND[r] for r in lit} <= {"reference", "verifier", "link", "record"}
        else:
            assert s.phase not in {"compare", "mismatch"}


def test_the_self_check_never_feeds_the_record_or_the_console():
    """The firmware's own report is lit on the blind step only, and never
    alongside the result record, the verifier or the console."""
    lit_in = [s for s in simulate() if "self-check" in s.active_regions]
    assert [s.phase for s in lit_in] == ["selfreport"]
    assert not {KIND[r] for r in lit_in[0].active_regions} & (
        OFF_HOST_KINDS | {"record", "link"}
    )


def test_nothing_reaches_off_host_without_the_edge():
    """Any step that lights a device region and an off-host region lights
    the edge between them."""
    for s in simulate():
        kinds = {KIND[r] for r in s.active_regions}
        if kinds & DEVICE_KINDS and kinds & OFF_HOST_KINDS:
            assert "link" in kinds, s.step


def test_capture_and_alert_follow_the_failed_verdict_and_nothing_else():
    """Dell: a failed off-host verification triggers the capture. Images
    and alerts are zero until the fail, then exactly one of each, in that
    order: evidence first, then the alert."""
    trace = simulate()
    fail = _at(trace, "mismatch").step
    capture = _at(trace, "capture").step
    notify = _at(trace, "notify").step
    assert fail < capture < notify
    for s in trace:
        assert s.images_captured == (1 if s.step >= capture else 0), s.step
        assert s.console_alerts == (1 if s.step >= notify else 0), s.step
    assert "image-capture" in trace[capture].active_regions
    assert "bios-image" in trace[capture].active_regions
    assert "fleet-console" in trace[notify].active_regions
    assert all(
        "fleet-console" not in s.active_regions for s in trace[:notify]
    )


def test_detection_is_not_repair():
    """Nothing in the trace fixes the firmware: it is still altered at the
    end. The copy says so."""
    trace = simulate()
    assert trace[-1].tampered_bytes == 54
    assert "still altered" in _at(trace, "capture").description or (
        "nothing in this trace repairs" in _at(trace, "capture").description
    )


# --- the honest cost ------------------------------------------------------

def test_the_blind_window_is_the_longest_stage():
    """Exactly one longest stage, and it is the wait between the alteration
    and the next scheduled check. It is also the longest in illustrative
    minutes: the gap that follows the blind step dwarfs every other."""
    trace = simulate()
    top = max(s.cycle_cost for s in trace)
    longest = [s for s in trace if s.cycle_cost == top]
    assert len(longest) == 1
    assert longest[0].phase == "selfreport"
    assert longest[0].label == "The machine reports itself healthy"
    gaps = {a.step: b.elapsed_minutes - a.elapsed_minutes for a, b in zip(trace, trace[1:])}
    assert max(gaps, key=lambda k: gaps[k]) == longest[0].step
    assert all(s.cycle_cost == 1 for s in trace if s is not longest[0])


def test_detection_waits_for_the_schedule_and_is_bounded_by_it():
    """The second check runs one default interval after the first, the
    alteration goes unseen for a nonzero time, and never for longer than
    the interval."""
    trace = simulate()
    first, second = _at(trace, "measure"), _at(trace, "remeasure")
    assert first.elapsed_minutes == FIRST_CHECK_MINUTES == 15
    assert second.elapsed_minutes - first.elapsed_minutes == CHECK_INTERVAL_MINUTES == 1440
    tamper, fail = _at(trace, "tamper"), _at(trace, "mismatch")
    assert first.elapsed_minutes < tamper.elapsed_minutes < second.elapsed_minutes
    window = fail.elapsed_minutes - tamper.elapsed_minutes
    assert 0 < window <= CHECK_INTERVAL_MINUTES
    assert fail.undetected_tamper_minutes == window == 1057
    # It climbs while blind and stops at detection.
    for s in trace:
        if s.step < tamper.step:
            assert s.undetected_tamper_minutes == 0
        elif s.step < fail.step:
            assert s.undetected_tamper_minutes == s.elapsed_minutes - tamper.elapsed_minutes
        else:
            assert s.undetected_tamper_minutes == window


def test_the_stale_verdict_ages_until_it_is_replaced():
    trace = simulate()
    issued = _at(trace, "compare")
    fail = _at(trace, "mismatch")
    assert issued.verdict_age_minutes == 0 and fail.verdict_age_minutes == 0
    for s in trace[issued.step:fail.step]:
        assert s.verdict_age_minutes == s.elapsed_minutes - issued.elapsed_minutes
    assert _at(trace, "remeasure").verdict_age_minutes > 23 * 60


def test_counters_never_run_backwards():
    trace = simulate()
    for name in (
        "measurements_sent", "verdicts_issued", "images_captured",
        "console_alerts", "tampered_bytes", "undetected_tamper_minutes",
    ):
        values = [getattr(s, name) for s in trace]
        assert values == sorted(values), name
    assert trace[-1].measurements_sent == 2


def test_the_trace_says_what_is_illustrative_and_what_is_unpublished():
    trace = simulate()
    assert "illustration" in _at(trace, "tamper").description
    assert "does not publish" in _at(trace, "remeasure").description
    assert "worst case" in _at(trace, "selfreport").description
