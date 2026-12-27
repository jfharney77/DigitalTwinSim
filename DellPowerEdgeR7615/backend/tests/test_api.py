"""The HTTP surface: every route answers, and the verdict route refuses unknown ids."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.main import app as api
from app.rules import DIMM_LABELS_MTS

client = TestClient(api)


@pytest.mark.parametrize("path", ["/api/health", "/api/anatomy", "/api/assemble", "/api/options",
                                  "/api/catalog", "/api/usecases", "/api/tour", "/api/levels"])
def test_routes_answer(path):
    assert client.get(path).status_code == 200


def test_options_default_is_the_page_default():
    o = client.get("/api/options").json()
    assert o["dimmMts"] == list(DIMM_LABELS_MTS)
    assert o["default"]["dimmMts"] == 5600 and o["default"]["cpu"] == "9124"


def test_verdict_for_the_default_build():
    v = client.post("/api/verdict", json={}).json()
    assert v["dimmRunMts"] == 4800 and v["peakBandwidthGbs"] == 460.8 and v["legal"]


def test_verdict_for_a_refused_gpu_build():
    v = client.post("/api/verdict", json={"chassis": "12x35", "gpu": "a40", "gpuCount": 1}).json()
    assert not v["legal"] and v["rule"] == "no-gpu-with-12x35-or-rear"


@pytest.mark.parametrize("body", [{"dimmMts": 7200}, {"riser": "rc9"}, {"gpu": "a2"}, {"cpu": "9654"}])
def test_unknown_ids_are_404(body):
    assert client.post("/api/verdict", json=body).status_code == 404
