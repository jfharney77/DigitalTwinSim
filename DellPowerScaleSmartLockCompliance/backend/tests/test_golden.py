"""Every route this twin answers, pinned by digest (DCI-025, twinkit/golden.py).

The store is ``golden.json`` beside this file. When an answer changes on
purpose, re-pin it with ``python3 scripts/golden.py --accept DellPowerScaleSmartLockCompliance`` and
commit the store with the reason; otherwise the failure is a regression, and
its message names the route, the first differing step and the fields.
"""

from twinkit.golden import assert_golden


def test_every_route_matches_its_golden_digest(request):
    assert_golden(request.path)
