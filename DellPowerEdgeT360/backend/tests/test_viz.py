"""The drawing declarations hold against the trace they name."""

from fastapi.testclient import TestClient

from app import viz
from app.main import app as api
from twinkit.testing import assert_engine_is_pure
from twinkit.viz import assert_viz


def _response(query=""):
    return TestClient(api).get("/api/office" + query).json()


def test_viz_declarations_hold_on_every_step():
    assert_viz(_response())


def test_the_declaration_is_the_same_at_every_reading_level():
    assert _response("?level=1")["viz"] == _response("?level=5")["viz"]


def test_viz_module_is_pure():
    assert_engine_is_pure(viz)
