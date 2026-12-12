"""An open question, kept visible (DCI-220), not a change.

The R7725 has two sockets, yet its trace sends every DIMM access to local
memory at 100 ns. Split the DIMM tier by socket with the R960's interleave
rule (half of an interleaved pool on the other socket) and its illustrative
ratio of 1.7, and the DIMM tier averages 135 ns, the ``spill`` step reads
162.5 ns and the ``tier`` step 139.1 ns. Whether to model that is the
owner's decision: the lesson here is the CXL tier, and the first-touch
placement the twin describes may keep most DIMM accesses local.

The test below is a strict xfail, so modelling it turns this file red until
the question is closed here.
"""

from __future__ import annotations

import pytest

from app.engine import simulate


@pytest.mark.xfail(
    strict=True,
    reason="waiting on the owner: the DIMM tier is treated as all local on two sockets "
    "(it would read 162.5 ns at spill and 139.1 ns at tier, not 133 and 105)",
)
def test_dimm_accesses_are_split_by_socket():
    by_phase = {s.phase: s for s in simulate()}
    assert abs(by_phase["spill"].mean_access_ns - 162.5) <= 0.5
    assert abs(by_phase["tier"].mean_access_ns - 139.1) <= 0.5
