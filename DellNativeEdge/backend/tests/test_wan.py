"""DCI-265: the provision step over a slow or failing WAN."""

from __future__ import annotations

import itertools

import pytest
from fastapi.testclient import TestClient

from twinkit.testing import assert_engine_is_pure

from app import wan
from app.engine import simulate
from app.main import app
from app.models import WanRequest


def test_module_is_pure():
    assert_engine_is_pure(wan)


def test_the_trace_step_is_the_one_modelled():
    by_phase = {s.phase: s.elapsed_seconds for s in simulate()}
    assert by_phase["provision"] - by_phase["onboard"] == wan.TRACE_PROVISION_S


def test_the_defaults_reproduce_the_trace_at_one_gigabit():
    assert wan.clean_s(wan.DEFAULTS, 1000) == pytest.approx(wan.TRACE_PROVISION_S)
    assert wan.implied_link_mbps(wan.DEFAULTS) == pytest.approx(1000)


def test_the_worked_table():
    got = [
        (r.link_mbps, round(r.clean_min, 1), round(r.resume_min, 1), round(r.restart_min, 1))
        for r in wan.table()
    ]
    assert got == [
        (1000, 4.0, 4.2, 4.2),
        (100, 32.8, 34.6, 37.6),
        (50, 64.8, 68.3, 81.1),
        (20, 160.8, 169.6, 265.7),
        (10, 320.8, 338.5, 880.6),
    ]


def test_resume_is_never_slower_than_restart():
    for link, up, down, reconnect in itertools.product(
        (10, 100, 10_000), (30, 190, 100_000), (0, 10, 1_440), (0, 600)
    ):
        q = WanRequest(up_min=up, down_min=down, reconnect_s=reconnect)
        clean, resume, restart = (
            f(q, link) for f in (wan.clean_s, wan.resume_s, wan.restart_s)
        )
        assert clean <= resume + 1e-9
        assert resume <= restart + 1e-6


def test_without_outages_both_equal_the_clean_time():
    q = WanRequest.model_construct(**{**wan.DEFAULTS.model_dump(), "up_min": 1e12})
    for link in wan.LINKS_MBPS:
        assert wan.resume_s(q, link) == pytest.approx(wan.clean_s(q, link))
        assert wan.restart_s(q, link) == pytest.approx(wan.clean_s(q, link))


def test_every_input_is_labelled_illustrative():
    assert {i.basis for i in wan.build().inputs} == {"illustrative"}


def test_endpoint_get_and_post_agree_and_bounds_hold():
    client = TestClient(app)
    got = client.get("/api/wan", params={"linkMbps": 20, "upMin": 60}).json()
    assert got == client.post("/api/wan", json={"linkMbps": 20, "upMin": 60}).json()
    assert got["selected"]["linkMbps"] == 20
    assert client.get("/api/wan", params={"linkMbps": 0}).status_code == 422
    worst = {"endpoints": 16, "imageGb": 50, "linkMbps": 10, "upMin": 30}
    assert client.post("/api/wan", json=worst).status_code == 200
