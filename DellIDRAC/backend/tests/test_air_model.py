"""Air density from the inlet (DCI-320): ``run_server(ideal_gas=True)``
takes the prognostics' air density from its 22 C inlet. The served scenario
leaves it off."""

from __future__ import annotations

import pytest

from app import prognostics as P
from twinkit import air


def test_the_constant_is_the_default():
    assert P.air_density() == P.C("air_density") == 1.2
    assert P.run_server() == P.run_server(ideal_gas=False)


def test_ideal_gas_is_within_half_a_percent_here_and_only_the_exhaust_moves():
    assert P.air_density(True) == air.density(0.0, P.C("inlet_c"))
    assert abs(P.air_density(True) / 1.2 - 1) < 0.005
    a, b = P.run_server(), P.run_server(ideal_gas=True)
    assert (a.fan, a.psu, a.outage_day) == (b.fan, b.psu, b.outage_day)
    for x, y in zip(a.days, b.days):
        assert x._replace(exhaust_c=0.0) == y._replace(exhaust_c=0.0)
        rise_x, rise_y = x.exhaust_c - P.C("inlet_c"), y.exhaust_c - P.C("inlet_c")
        assert rise_y == pytest.approx(rise_x * 1.2 / air.density(0.0, 22.0))
