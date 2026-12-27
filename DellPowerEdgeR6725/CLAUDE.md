# DellPowerEdgeR6725

The invariant list and the sourced / illustrative split are in `README.md`; what was re-read from the manual is in `VERIFICATION.md`.

**Thermal rules.** `backend/app/matrix.py` holds the manual's tables as a shared `Matrix` (`twinkit/restrictions.py`, [`docs/THERMAL_RESTRICTIONS.md`](../docs/THERMAL_RESTRICTIONS.md)); `verdict()` is an adapter over it. Add or change a cell there, with its table, never in a local rule.
