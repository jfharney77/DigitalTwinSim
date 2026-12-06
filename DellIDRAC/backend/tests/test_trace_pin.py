"""The two traces that existed before the predictive-failure scenario, pinned.

Written before ``app/engine.py`` was edited for DCI-004. Each digest is a
sha256 over the whole trace as the engine returns it (every field, prose
included; unset optional fields are dropped, as the
route drops them) and over the bytes the route serves at each reading level, so the
new scenario cannot move either of them by a single character.
"""

from __future__ import annotations

import hashlib
import json

import pytest
from fastapi.testclient import TestClient

from app.engine import simulate_scenario
from app.main import app

ENGINE_SHA256 = {
    "bring-up": "53b96a58dda3b2314e63347f78116d711e806bf9da7dd9ebb3b67a706a47277e",
    "firmware-update-rollback": "224bc8c7ad7eaa4becff5b75f5ec736399631080783faf1e9a8d6c4cfefa6677",
}

#: sha256 of the concatenated ``trace`` JSON served at levels 1 to 5. The
#: ``viz`` declaration is left out: it is another spec's field.
WIRE_SHA256 = {
    "bring-up": "58bfdf939d99190d6fcbbeaf791f3ff4fcce8b454f2c23f1dba1fd76eaf478d3",
    "firmware-update-rollback": "ea2e94ffc516076903c3f27c7b7b91c52bdc24f02eaea7ea26b75bfb96d71517",
}


def engine_digest(scenario: str) -> str:
    blob = json.dumps(
        [s.model_dump(mode="json", exclude_none=True) for s in simulate_scenario(scenario)],
        sort_keys=True,
        ensure_ascii=False,
    )
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()


def wire_digest(client: TestClient, scenario: str) -> str:
    h = hashlib.sha256()
    for level in (1, 2, 3, 4, 5):
        r = client.get(f"/api/bringup?scenario={scenario}&level={level}")
        assert r.status_code == 200
        h.update(
            json.dumps(r.json()["trace"], sort_keys=True, ensure_ascii=False).encode(
                "utf-8"
            )
        )
    return h.hexdigest()


@pytest.mark.parametrize("scenario", sorted(ENGINE_SHA256))
def test_engine_trace_is_byte_identical(scenario):
    assert engine_digest(scenario) == ENGINE_SHA256[scenario]


@pytest.mark.parametrize("scenario", sorted(WIRE_SHA256))
def test_served_trace_is_byte_identical(scenario):
    assert wire_digest(TestClient(app), scenario) == WIRE_SHA256[scenario]
