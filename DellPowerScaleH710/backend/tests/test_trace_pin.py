"""The default file trace, pinned by digest.

The tour, the smoke routes and the README quote this trace's numbers
(12,000 and 8,000 MB/s, day 215, three moves). If the digest moves, one of
those numbers or sentences changed: update them together, then re-pin.
"""

from __future__ import annotations

import hashlib
import json

from app.engine import simulate

ENGINE_PIN = "a4fb69e10712cd7c99312d076bf7bae6c40f3361149034f677c905eabb257d6c"


def test_default_trace_is_pinned():
    payload = [s.model_dump() for s in simulate()]
    blob = json.dumps(payload, sort_keys=True, separators=(",", ":"), default=str)
    assert hashlib.sha256(blob.encode()).hexdigest() == ENGINE_PIN
