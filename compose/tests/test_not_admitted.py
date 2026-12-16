"""Two couplings between the NVIDIA twins were proposed and not admitted.

A coupling needs a real quantity that crosses and an identity across the
seam. These tests pin the facts each refusal rests on, read from the engines
themselves. If one fails, the reason has gone away and the coupling should be
looked at again (compose/README.md, "Proposed and not admitted").
"""

from __future__ import annotations

import inspect

from compose.loader import REPO, load_engine


def _load(component: str):
    # Loaded by path: these engines are read here, not coupled, so they are
    # not on the loader's list of engines the couplings read.
    return load_engine(component, repo=REPO)


# --- Kyber's busbar watts -> PhysicsRackPower ---------------------------------------

def _slot_cap_w(rack) -> float:
    return next(m.le for m in rack.models.RackLoad.model_fields["power_w"].metadata
                if hasattr(m, "le"))


def test_a_megawatt_busbar_does_not_fit_a_rack_pdu_by_any_scaling_the_engines_own():
    kyber, rack = _load("NvidiaKyber800VDC"), load_engine("PhysicsRackPower")
    powered = [s.busbar_watts for s in kyber.engine.simulate() if s.busbar_watts > 0]
    assert powered, "the trace must energise the rack or this proves nothing"
    slots_w = rack.models.LOAD_SLOTS * _slot_cap_w(rack)
    phases_w = 3 * max(rack.models.BREAKER_AMP_TIERS) * rack.C("phase_voltage_v") * rack.C("power_factor")
    # 300 kW at light load against 16 kW of outlets and under 22 kW of breakers.
    assert min(powered) > 10 * slots_w
    assert min(powered) > 10 * phases_w
    # C5 already refuses the busbar-fed XE9712, a rack of about 120 kW.
    assert min(powered) > 120_000


def test_the_800_v_path_has_no_ac_in_the_rack_to_put_on_a_phase():
    kyber = _load("NvidiaKyber800VDC")
    trace = kyber.engine.simulate()
    assert all(s.in_rack_ac_dc_conversions == 0 for s in trace)
    assert {s.bus_volts for s in trace} == {0, 800}
    rack_stages = [s for s in kyber.engine.STAGES_800 if s.zone == "rack"]
    assert rack_stages and all("AC" not in s.from_label for s in rack_stages)
    # The only AC entering a rack is in the 54 V counterfactual, and it is
    # still some twenty times what PhysicsRackPower's outlets carry.
    rows = kyber.engine.ledger(kyber.engine.IDLE_BUSBAR_WATTS, kyber.engine.STAGES_54,
                               kyber.engine.CF_BUS_VOLTS)
    shelf = next(r for r in rows if r.id == "psu-shelf")
    assert "AC" in shelf.from_label and shelf.in_watts > 300_000


# --- Triton's batches -> a NIM's GPU time ---------------------------------------------

def test_the_nim_engine_has_no_gpu_time_for_a_batch_to_land_on():
    nim = _load("NvidiaNIM")
    fields = set(nim.models.StartupState.model_fields)
    serving = {f for f in fields
               if any(w in f for w in ("busy", "batch", "queue", "gpu_seconds", "utili", "latency"))}
    assert serving == set(), serving
    assert list(inspect.signature(nim.engine.run).parameters) == [
        "first", "second", "persistent_cache", "expose_profile"]
    # Its profiles name their own backend, and it is not Triton.
    assert all(nim.engine.describe(*p).startswith("vllm-") for p in nim.engine.MANIFEST)


def test_the_two_engines_do_not_share_a_clock_a_request_could_cross():
    nim, triton = _load("NvidiaNIM"), _load("NvidiaTriton")
    assert list(inspect.signature(triton.engine.run_schedule).parameters) == [
        "arrival_times", "max_batch", "delay_us", "max_queue_size",
        "shapes", "padding_factor"]
    whole_triton_story_s = triton.engine.end_us(triton.engine.dynamic_run()) / 1e6
    first_ready_s = next(s.seconds_to_ready for s in nim.engine.simulate() if s.ready)
    assert whole_triton_story_s < 1.0 < 100.0 < first_ready_s
    # One NIM request is three seconds; one Triton execution is milliseconds.
    assert nim.engine.REQUEST_SECONDS * 1e6 > 100 * triton.engine.exec_us(triton.engine.MAX_BATCH_SIZE)
