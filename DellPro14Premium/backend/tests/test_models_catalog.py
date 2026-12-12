"""Which builds can be reached (DCI-222): the transcribed cards, the engine's
verdict on each, and the trace it runs."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.engine import FLEET, reachable, simulate
from app.leveling import LEVELS
from app.main import app as api
from app.models_catalog import (
    PLUS_CONFIGS,
    READ_DATE,
    VPRO,
    config_by_id,
)
from app.models_view import build_models
from twinkit.testing import assert_trace_invariants

from .test_engine import PATHS, PROFILE

CARDS = {c.id: c for c in PLUS_CONFIGS}
IDS = list(CARDS)


def test_fifteen_cards_eleven_labelled():
    """The catalogue spec recorded ten labelled and five not, with the $1,764
    235U card unlabelled. The page read on 2026-12-11 shows the label on that
    card, so the count here is eleven and four."""
    assert len(PLUS_CONFIGS) == len(CARDS) == 15
    assert sum(c.vpro for c in PLUS_CONFIGS) == 11
    u = [c for c in PLUS_CONFIGS if c.family == "200U"]
    v = [c for c in PLUS_CONFIGS if c.family == "200V"]
    assert (len(u), sum(c.vpro for c in u)) == (4, 4)
    assert (len(v), sum(c.vpro for c in v)) == (11, 7)
    assert CARDS["pb14250_so_27"].price == "$1,764.00" and CARDS["pb14250_so_27"].vpro


def test_every_card_keeps_its_strings():
    assert READ_DATE == "2026-12-11"
    for c in PLUS_CONFIGS:
        assert c.processor.startswith("Intel® Core™ Ultra"), c.id
        assert c.price.startswith("$") and c.storage.endswith("SSD"), c.id
        assert c.display.startswith('14" '), c.id
        assert c.vpro == (c.vpro_label == VPRO), c.id
        assert ("LPDDR5X" in c.memory) == (c.family == "200V"), c.id
        assert c.rj45 == (c.family == "200U"), c.id


def test_two_cards_at_one_price_differ_only_in_the_label():
    a, b = CARDS["pb14250_so_3"], CARDS["pb14250_so_56"]
    for field in ("processor", "memory", "storage", "display", "price"):
        assert getattr(a, field) == getattr(b, field), field
    assert a.vpro and not b.vpro


def test_the_266v_pair_is_not_a_price_for_vpro_alone():
    """$228 apart, but the displays differ too."""
    a, b = CARDS["pb14250_so_54"], CARDS["pb14250_so_8"]
    assert a.display != b.display and not a.vpro and b.vpro


@pytest.mark.parametrize("card_id", IDS)
def test_the_label_decides_whether_the_laptop_ships(card_id):
    card = CARDS[card_id]
    trace = simulate("pb14250", card_id)
    assert_trace_invariants(trace, PROFILE)
    assert [s.phase for s in trace] == [s.phase for s in simulate()]
    assert trace[-1].devices_shipped == (0 if card.vpro else 1)
    for s in trace:
        assert s.in_band_reachable == s.os_running
        assert s.out_of_band_reachable == card.vpro
        assert s.shipped_without_oob == (1 if s.step >= 3 else 0)
        if s.channel == "none":
            assert s.active_path is None and s.os_hops_on_path == 0
        else:
            path = PATHS[s.active_path]
            assert path.kind == s.channel
        if not card.vpro:
            assert s.channel != "out-of-band" and not s.kvm_session_open
            assert "csme" not in s.active_regions
    if not card.vpro:
        assert trace[3].devices_shipped == 1 and trace[2].devices_shipped == 0
        assert "Intel vPro label" in trace[3].description
        assert trace[-1].user_actions == 2
        assert trace[-1].elapsed_minutes > 5 * 8 * 60


def test_a_labelled_card_runs_the_premiums_steps():
    premium = simulate()
    plus = simulate("pb14250", "pb14250_so_4")
    drop = {"description"}
    assert [s.model_dump(exclude=drop) for s in plus] == [
        s.model_dump(exclude=drop) for s in premium
    ]
    assert "no RJ45" not in " ".join(s.description for s in plus)


def test_unknown_models_and_configs():
    for args in (("pa14260", "pb14250_so_27"), ("pb14250", None),
                 ("pb14250", "nope"), ("xps", None)):
        with pytest.raises(KeyError):
            simulate(*args)


# -- the truth table with vPro and a cable ----------------------------------

_BOOLS = (True, False)
_NETWORKS = ("wifi", "ethernet", "cellular", "none")


@pytest.mark.parametrize("vpro", _BOOLS)
@pytest.mark.parametrize("network", _NETWORKS)
def test_reachability_over_every_case(vpro, network):
    for provisioned in _BOOLS:
        for host_on in _BOOLS:
            for os_running in _BOOLS:
                for on_ac in _BOOLS:
                    in_band, oob = reachable(
                        provisioned=provisioned, host_on=host_on,
                        os_running=os_running, on_ac=on_ac, network=network,
                        vpro=vpro,
                    )
                    assert in_band == (os_running and network != "none")
                    assert oob == (
                        vpro and provisioned and network in ("wifi", "ethernet")
                        and (host_on or on_ac)
                    )


def test_vpro_defaults_to_true():
    kw = dict(host_on=False, os_running=False, **FLEET)
    assert reachable(**kw) == reachable(**kw, vpro=True)


# -- the endpoints ----------------------------------------------------------

def test_the_models_endpoint():
    client = TestClient(api)
    body = client.get("/api/models").json()
    premium, plus = body["models"]
    assert premium["id"] == "pa14260" and premium["configs"] == []
    assert plus["id"] == "pb14250" and len(plus["configs"]) == 15
    assert [c["devicesShipped"] for c in plus["configs"]] == [
        0 if c.vpro else 1 for c in PLUS_CONFIGS
    ]
    assert body["countLine"].startswith("11 of 15 listed builds can be repaired remotely")
    assert any("names no tier" in n for n in body["notes"])
    assert build_models().read_date == READ_DATE


def test_the_repair_endpoint_takes_a_model_and_a_config():
    client = TestClient(api)
    default = client.get("/api/repair").json()
    assert client.get("/api/repair?model=pa14260").json() == default
    for card_id in IDS:
        for level in LEVELS:
            r = client.get(f"/api/repair?model=pb14250&config={card_id}&level={level}")
            assert r.status_code == 200, (card_id, level)
        body = r.json()
        assert body["trace"][-1]["devicesShipped"] == (0 if config_by_id(card_id).vpro else 1)
        assert "Pro 14 Plus" in body["introTitle"]
    assert client.get("/api/repair?model=pb14250").status_code == 404
    assert client.get("/api/repair?model=nope").status_code == 404
