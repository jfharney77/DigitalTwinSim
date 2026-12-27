"""Dell's rules for the R360, one test per rule, each quoting its source."""

from __future__ import annotations

import itertools

import pytest

import app.rules
from app.rules import (
    CARDS,
    CPUS,
    DEFAULT_BUILD,
    MATRICES,
    OUTLETS,
    PSU_COUNTS,
    PSU_TYPES,
    RULES,
    SLOTS,
    Build,
    blocking,
    class_ceiling_c,
    findings,
    highest_class,
    meeting_altitude_m,
    outlet_ok,
    parts_of,
)
from twinkit.testing import assert_engine_is_pure, assert_matrix_sourced

OK = Build("6357P", "riser", False, "none", 2, "600-platinum", 120, 0)


def test_the_rules_module_is_pure():
    assert_engine_is_pure(app.rules)


@pytest.mark.parametrize("reading", ["manual", "guide"])
def test_every_cell_and_class_names_its_source(reading):
    assert_matrix_sourced(MATRICES[reading])


def test_every_rule_quotes_a_dell_page():
    for rule in RULES.values():
        assert rule.quote and rule.source, rule.id
        assert "dell.com" in rule.url or "delltechnologies.com" in rule.url, rule.id
    # Only the technical guide's slopes were not re-read.
    assert [r.id for r in RULES.values() if not r.verified] == ["derate-guide"]


def test_every_finding_cites_a_known_rule():
    for args in itertools.product(["6377P", "6357P"], SLOTS, [False, True], CARDS, PSU_COUNTS, PSU_TYPES, OUTLETS):
        for f in findings(Build(*args, 0)):
            assert f.rule in RULES


def test_the_processor_list_is_the_product_page():
    assert len(CPUS) == 18
    assert sorted({c.tdp_watts for c in CPUS}) == [35, 46, 55, 65, 80, 95]
    assert [c.model for c in CPUS if c.tdp_watts == 95] == ["6349P", "6369P", "6377P", "E-2486"]


@pytest.mark.parametrize("change, part", [
    ({"cpu": "6377P"}, "cpu-95"),          # "CPU TDP greater than 80 W is not supported."
    ({"slot": "boss"}, "slot-boss"),       # "BOSS-N1 (M.2) module is not supported."
    ({"gpu": True}, "gpu-a2"),             # "A2 GPU card is not supported."
    ({"card": "over25"}, "card-over25"),   # "... peripheral cards greater than 25 W are not supported."
    ({"psus": 1}, "psu-1"),                # "Two PSUs are required in redundant mode."
])
def test_each_a3a4_rule_alone_lowers_the_build_to_a2(change, part):
    b = OK._replace(**change)
    assert highest_class(b) == "A2"
    assert blocking(b, "A3") == blocking(b, "A4") == [part]


def test_removing_all_three_restores_a3_and_a4_with_two_supplies():
    worst = OK._replace(cpu="6377P", slot="boss", gpu=True)
    assert highest_class(worst) == "A2" and len(blocking(worst, "A3")) == 3
    assert highest_class(OK) == "A4"
    assert highest_class(OK._replace(psus=1)) == "A2"


def test_80_watts_is_inside_the_limit():
    for c in CPUS:
        b = OK._replace(cpu=c.model)
        assert highest_class(b) == ("A2" if c.tdp_watts > 80 else "A4"), c.model


def test_a_gpu_with_neither_riser_nor_boss_is_refused_everywhere():
    """Table 4: Config 3, without riser and N1-BOSS: Not supported."""
    assert highest_class(OK._replace(gpu=True, slot="none")) == ""
    assert highest_class(OK._replace(gpu=True, slot="riser")) == "A2"


def test_the_700_w_supply_is_refused_on_120_v_and_accepted_on_230_v():
    """Product page: "700W MM HLAC (200-240V ONLY, not for 100-120V outlet)"."""
    t = OK._replace(psu_type="700-titanium")
    assert not outlet_ok(t) and outlet_ok(t._replace(outlet_v=230))
    assert outlet_ok(OK) and outlet_ok(OK._replace(outlet_v=230))
    assert "200-240V ONLY, not for 100-120V outlet" in RULES["psu-700-hlac"].quote


def test_the_table_3_fans_by_configuration():
    assert [MATRICES["manual"].parts[f"slot-{s}"]["A2"].verdict for s in SLOTS] == [
        "fan:4 x STD", "fan:1 x Silver + 3 x STD", "fan:3 x STD"]


def test_the_manual_derates_every_class_by_300_m_per_degree():
    """Tables 1 to 3: "reduced by 1°C/300 m ... above 900 m" on all three, so
    the classes stay 5 °C apart at every altitude and never meet."""
    for alt in (0, 900, 1609, 3048):
        a2, a3, a4 = (class_ceiling_c(k, alt) for k in ("A2", "A3", "A4"))
        assert a3 - a2 == pytest.approx(5) and a4 - a3 == pytest.approx(5)
    assert meeting_altitude_m("A2", "A4", "manual") is None
    assert class_ceiling_c("A2", 3048) == pytest.approx(27.84, abs=0.005)


def test_the_guide_reading_is_dci_102s_numbers_and_is_labelled_unread():
    """As quoted in the spec (not re-read): 175 and 125 m per degree, so at
    2,000 m the ceilings are 31.3 / 33.7 / 36.2 °C and at 3,048 m they meet
    near 27.8 °C."""
    assert [round(class_ceiling_c(k, 2000, "guide"), 1) for k in ("A2", "A3", "A4")] == [31.3, 33.7, 36.2]
    assert [round(class_ceiling_c(k, 3048, "guide"), 1) for k in ("A2", "A3", "A4")] == [27.8, 27.7, 27.8]
    assert meeting_altitude_m("A2", "A3", "guide") == pytest.approx(3000.0)
    assert not RULES["derate-guide"].verified


def test_the_950_m_inconsistency_is_carried_not_hidden():
    """The A3/A4 section says 950 m; Tables 1 to 3 say 900 m. The twin
    derates from 900 and says so between them."""
    assert "950 m" in RULES["derate-950"].quote and "900 m" in RULES["derate-manual"].quote
    b = OK._replace(altitude_m=920)
    assert any(f.rule == "derate-950" for f in findings(b))
    assert class_ceiling_c("A3", 920) < 40


def test_the_default_build_names_both_parts():
    assert parts_of(DEFAULT_BUILD)[:2] == ["cpu-95", "slot-boss"]
    assert blocking(DEFAULT_BUILD, "A3") == ["cpu-95", "slot-boss"]
    blocks = [f for f in findings(DEFAULT_BUILD) if f.verdict == "blocks"]
    assert [f.rule for f in blocks] == ["a3a4-cpu", "a3a4-boss"]
