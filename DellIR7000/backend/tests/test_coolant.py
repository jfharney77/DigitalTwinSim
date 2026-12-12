"""The page copy's coolant figure comes from the shared table (DCI-125)."""

from __future__ import annotations

from twinkit import fluids

from app import pagecopy


def test_the_figure_is_computed_from_the_table_and_still_reads_66():
    per_litre = fluids.rho_cp(fluids.DOWFROST_30V, pagecopy.COOLANT_DESIGN_TEMP_C) / 60.0
    assert pagecopy.COOLANT_W_PER_LPM_K == round(per_litre) == 66
    assert abs(per_litre - 66.0) / 66.0 < 0.03


def test_the_source_types_no_66():
    source = open(pagecopy.__file__, encoding="utf-8").read()
    assert "66 W" not in source
    assert source.count("{COOLANT_W_PER_LPM_K} W per") == 2
