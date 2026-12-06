"""The default trace, pinned. A change to any number, label or sentence the
engine emits changes this digest; update it on purpose, with the README and
every smoke text that quoted the old value."""

import hashlib
import json

from app.engine import simulate

PINNED = "e42fdcc4a408f169ea3511d291938db86f5648238898638c42ae47840fb56bfd"


def _digest() -> str:
    trace = [s.model_dump(by_alias=True, mode="json") for s in simulate()]
    return hashlib.sha256(json.dumps(trace, sort_keys=True).encode()).hexdigest()


def test_the_default_trace_is_pinned():
    assert _digest() == PINNED


def test_the_pinned_trace_has_ten_steps_in_eight_phases():
    trace = simulate()
    assert len(trace) == 10
    assert len({s.phase for s in trace}) == 8
