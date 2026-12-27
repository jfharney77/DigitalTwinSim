"""DCI-178: the drive-heat scenarios on the R7725, and that the memory trace
without them is untouched."""

import pytest
from fastapi.testclient import TestClient

from app import engine, thermal
from app.main import app
from twinkit import nvme_thermal as nv
from twinkit.testing import assert_engine_is_pure

client = TestClient(app)
IDS = list(thermal.AMBIENTS)


def test_the_module_is_pure():
    assert_engine_is_pure(thermal)


def test_the_default_answer_has_no_thermal_field_at_all():
    for url in ("/api/memory", "/api/memory?scenario=memory-tiering"):
        body = client.get(url).json()
        assert "thermalSummary" not in body
        assert not any("thermal" in s for s in body["trace"])


@pytest.mark.parametrize("sid", IDS)
def test_the_scenario_is_the_memory_trace_plus_a_block(sid):
    plain = client.get("/api/memory").json()["trace"]
    hot = client.get(f"/api/memory?scenario={sid}").json()["trace"]
    assert [{k: v for k, v in s.items() if k != "thermal"} for s in hot] == plain
    assert [s["phase"] for s in hot if "thermal" not in s] == ["off", "power"]


@pytest.mark.parametrize("sid", IDS)
def test_the_binding_part_switches_at_the_checkpoint(sid):
    steps = {s.phase: s.thermal for s in thermal.simulate_thermal(thermal.AMBIENTS[sid]) if s.thermal}
    for phase, block in steps.items():
        above = block.drive_demand_watts > block.crossover_watts
        assert above == (phase == "steady")
        assert block.cool_drives.binds == ("drives" if above else "processors")
        assert block.hold_fans.throttled == above
        if above:
            assert block.hold_fans.drive_watts == block.crossover_watts
            assert block.hold_fans.fan_watts < block.cool_drives.fan_watts
        else:
            assert block.hold_fans.model_dump() == block.cool_drives.model_dump()


def test_the_figures_the_copy_quotes():
    cool, hot = thermal.thermal_summary(25.0), thermal.thermal_summary(35.0)
    assert (cool.crossover_watts, hot.crossover_watts) == (18.25, 16.48)
    assert (hot.fan_ratio, hot.fan_ratio_laminar) == (2.31, 3.81)
    # A warmer room moves the crossover down, and the switch is not robust.
    assert hot.crossover_watts < cool.crossover_watts
    for s in (cool, hot):
        assert 0.3 < s.binds_fraction_15w < s.binds_fraction_20w < 0.7


def test_every_constant_is_sourced_or_labelled_an_estimate():
    for c in thermal.CONSTANTS:
        assert c.basis.startswith("estimate") or "KIOXIA" in c.basis or "Dell" in c.basis, c.name
    fields = sum(len(x.__dict__) for x in (thermal.ROW, thermal.SINKS, thermal.FANS))
    assert len(thermal.CONSTANTS) == fields
    assert "assumed proportional to f" in thermal.thermal_summary(25.0).assumption
    assert thermal.ROW.n == 40 and nv.W_PER_K_PER_CFM == pytest.approx(0.5512, abs=1e-4)


def test_drive_heat_does_not_touch_the_servers_power_counter():
    assert [s.power_watts for s in thermal.simulate_thermal(35.0)] == [
        s.power_watts for s in engine.simulate()]


def test_scenarios_are_listed_leveled_and_unknown_ids_are_404():
    listed = client.get("/api/scenarios").json()
    assert [s["id"] for s in listed] == ["memory-tiering", *IDS]
    assert client.get("/api/memory?scenario=nope").status_code == 404
    a = client.get(f"/api/memory?scenario={IDS[0]}&level=1").json()["thermalSummary"]
    b = client.get(f"/api/memory?scenario={IDS[0]}&level=5").json()["thermalSummary"]
    assert len(a["finding"]) > len(b["finding"])
    assert a["crossoverWatts"] == b["crossoverWatts"]
