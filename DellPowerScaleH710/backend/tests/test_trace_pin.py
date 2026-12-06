"""The default file trace, pinned by digest.

The tour, the smoke routes and the README quote this trace's numbers
(12,000 and 8,000 MB/s, day 215, three moves). If the digest moves, one of
those numbers or sentences changed: update them together, then re-pin.
"""

from __future__ import annotations

import hashlib
import json

from app.engine import simulate

ENGINE_PIN = "f995a4d2907a0f84ed34a2bf11442a5ce570871e69e3a8d944638fce056a4b0d"


def test_default_trace_is_pinned():
    payload = [s.model_dump() for s in simulate()]
    blob = json.dumps(payload, sort_keys=True, separators=(",", ":"), default=str)
    assert hashlib.sha256(blob.encode()).hexdigest() == ENGINE_PIN
