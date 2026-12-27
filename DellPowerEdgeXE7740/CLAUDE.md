# DellPowerEdgeXE7740

The invariant list and the sourced / illustrative split are in `README.md`.

**Thermal rules.** This twin still carries its own thermal-restriction rules. When a change next touches them, move the tables onto the shared `Matrix` in `twinkit/restrictions.py` (recipe and the R6725 example: [`docs/THERMAL_RESTRICTIONS.md`](../docs/THERMAL_RESTRICTIONS.md)) instead of extending the local rules; every cell must name the table it was read from.
