#!/usr/bin/env python3
"""Print every table in DCI-143 / AGING.md from the twin's own aging model.

Run with the backend's venv:
    DellAlienwareOLED39/backend/.venv/bin/python DellAlienwareOLED39/scripts/aging_tables.py
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "DellAlienwareOLED39" / "backend"), str(ROOT)]

from app import aging  # noqa: E402
from app.years import aging_response  # noqa: E402


def main() -> None:
    r = aging_response()
    print("Compensated life, hours to the headroom limit (T_ref 40 °C, calibrated 10,000 h at 300 nits)")
    print(f"{'nits':>6} {'ledger':>8} {'n=1.5':>8} {'n=1.7':>8} {'n=1.9':>8}")
    for row in r.life_table:
        print(f"{row.nits:>6.0f} {row.linear_hours:>8.0f} {row.hours_n15:>8.0f} {row.hours_n17:>8.0f} {row.hours_n19:>8.0f}")
    print()
    print(f"HUD/scene life ratio {r.hud_scene_ratio} (ledger {r.linear_hud_scene_ratio})")
    print(f"HUD limit {r.hud_years_to_limit} y, visible {r.hud_years_to_visible} y "
          f"(with pixel shift {r.hud_years_to_visible_with_shift} y), scene limit {r.scene_years_to_limit} y")
    print(f"post-limit hours at 250 nits {r.post_limit_hours}; compensation cost {r.compensation_cost}")
    print(f"5 °C warmer life x{r.warm_life_factor}; two-stack tandem x{r.tandem_factor}")
    print(f"D* = {aging.d_limit():.5f}, D_v = {aging.d_visible():.5f}, tau_ref = {aging.tau_ref():,.0f} h")
    q = r.power_strip
    print()
    print("Power cut after each session (compensation never runs)")
    print(f"visible {q.months_to_visible} months, with pixel shift {q.months_to_visible_with_shift} months; "
          f"sooner x{q.sooner_ratio} and x{q.sooner_ratio_with_shift}, at least x{q.sooner_ratio_min} across the sweep")
    print()
    print("Sweep (one estimate at a time, others at default)")
    for s in r.sweep:
        print(f"  {s.param:>9} = {s.value:<5} ratio {s.hud_scene_ratio:>6}  limit {s.hud_years_to_limit:>5} y"
              f"  visible {s.hud_years_to_visible:>5} y  warm x{s.warm_life_factor}")


if __name__ == "__main__":
    main()
