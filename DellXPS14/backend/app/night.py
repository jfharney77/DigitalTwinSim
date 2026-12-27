"""The night in a bag: the ``hot-bag`` scenario (TI-027).

The default day holds the lid-closed laptop in its deepest idle state for the
whole night. This module splits the same eight hours into stretches of deep
idle and stretches awake, and answers what that does to the pack, with two
counterfactuals run by the same function. Pure data and arithmetic: no IO, no
clock, no randomness.

What is read and what is not. Microsoft documents the wake sources, the
expectation that a connected standby session spends more than 90 percent of
its time in the low-power state, and a hibernate-on-battery-drain guard
(``SOURCES``). The awake watts and the awake share are estimates of this
twin's: no Dell figure for standby drain has been read. There is no
temperature model, so nothing here says how hot a sleeved laptop gets.
"""

from __future__ import annotations

from .leveling import L

SCENARIO_ID = "hot-bag"

NIGHT_SECONDS = 28_800
#: One cycle of the night: deep idle first, then the awake part of the hour.
CYCLE_SECONDS = 3_600

#: Deep idle is the default day's standby step, split the same way.
DRIPS_PACKAGE_W = 0.05
DRIPS_PLATFORM_W = 0.10
#: Awake in a bag, the island running a task. 8 W system: an estimate.
AWAKE_PACKAGE_W = 3.0
AWAKE_PLATFORM_W = 5.0
DRIPS_W = DRIPS_PACKAGE_W + DRIPS_PLATFORM_W
AWAKE_W = AWAKE_PACKAGE_W + AWAKE_PLATFORM_W

#: The scenario's stated share of the night spent in deep idle (estimate).
DEFAULT_DEEP_IDLE_SHARE_PCT = 50
#: Lines the chart always draws.
CHART_SHARES = (100, 90, 50)

#: Windows adaptive hibernate, documented defaults (Microsoft Learn): hibernate
#: once this much battery has drained in standby, on DC only, never inside the
#: grace period. The percentage is read here as a share of the full pack.
GUARD_BUDGET_PERCENT = 5
GUARD_GRACE_SECONDS = 900

SOURCES: list[tuple[str, str]] = [
    (
        "Microsoft Learn, Adaptive Hibernate Overview (5% standby budget, "
        "15-minute grace period, battery only)",
        "https://learn.microsoft.com/en-us/windows-hardware/customize/power-settings/adaptive-hibernate",
    ),
    (
        "Microsoft Windows OS Platform blog, A dynamic approach to sleep, "
        "November 2026 (the fixed budget setting replaced by an adaptive policy)",
        "https://techcommunity.microsoft.com/blog/windowsosplatform/a-dynamic-approach-to-sleep/4572688",
    ),
    (
        "Microsoft Learn, Modern Standby Wake Sources",
        "https://learn.microsoft.com/en-us/windows-hardware/design/device-experiences/modern-standby-wake-sources",
    ),
    (
        "Microsoft Learn, Optimizing modern standby (more than 90% of a "
        "connected session in the low-power state)",
        "https://learn.microsoft.com/en-us/windows-hardware/design/device-experiences/optimizing-modern-standby",
    ),
]


def watts(kind: str) -> tuple[float, float]:
    """(package, platform) watts of a stretch. Flat and hibernating draw
    nothing: a near-zero draw the twin rounds to zero."""
    return {
        "drips": (DRIPS_PACKAGE_W, DRIPS_PLATFORM_W),
        "awake": (AWAKE_PACKAGE_W, AWAKE_PLATFORM_W),
    }.get(kind, (0.0, 0.0))


def _plan(deep_idle_share_pct: float) -> list[tuple[int, str, int]]:
    """The night as (hour, kind, seconds), before any battery is spent."""
    deep = round(CYCLE_SECONDS * deep_idle_share_pct / 100)
    plan = []
    for hour in range(1, NIGHT_SECONDS // CYCLE_SECONDS + 1):
        for kind, seconds in (("drips", deep), ("awake", CYCLE_SECONDS - deep)):
            if seconds > 0:
                plan.append((hour, kind, seconds))
    return plan


def run_night(
    wh_at_lid_close: float,
    deep_idle_share_pct: float,
    *,
    hibernate_budget_wh: float | None = None,
    on_mains: bool = False,
) -> list[dict]:
    """The night as stretches with the battery ledger run over them.

    Each stretch is ``{hour, kind, start, seconds, battery_w, wh_after}``.
    ``hibernate_budget_wh`` arms the drain guard; ``on_mains`` runs the same
    night from the wall, so the battery supplies nothing. A pack that empties
    ends the night in one ``flat`` stretch.
    """
    out: list[dict] = []
    remaining = wh_at_lid_close
    elapsed = 0

    def add(hour: int, kind: str, seconds: int, battery_w: float) -> None:
        nonlocal remaining, elapsed
        remaining -= battery_w * seconds / 3600.0
        out.append(dict(hour=hour, kind=kind, start=elapsed, seconds=seconds,
                        battery_w=battery_w, wh_after=remaining))
        elapsed += seconds

    for hour, kind, seconds in _plan(deep_idle_share_pct):
        draw = 0.0 if on_mains else sum(watts(kind))
        stop_in, stop_kind = None, ""
        if draw > 0:
            empty_in = remaining * 3600.0 / draw
            if empty_in < seconds - 1e-6:
                stop_in, stop_kind = int(empty_in), "flat"
            if hibernate_budget_wh is not None:
                spent = wh_at_lid_close - remaining
                budget_in = (hibernate_budget_wh - spent) * 3600.0 / draw
                fire_in = max(budget_in, GUARD_GRACE_SECONDS - elapsed, 0.0)
                if fire_in < seconds and (stop_in is None or fire_in < stop_in):
                    stop_in, stop_kind = round(fire_in), "hibernate"
        if stop_in is None:
            add(hour, kind, seconds, draw)
            continue
        if stop_in > 0:
            add(hour, kind, stop_in, draw)
        if NIGHT_SECONDS > elapsed:
            add(hour, stop_kind, NIGHT_SECONDS - elapsed, 0.0)
        break
    return out


def breakeven_awake_share_pct(wh_at_lid_close: float) -> float:
    """The awake share that empties the pack exactly at morning.

    ``T x (a x P_awake + (1 - a) x P_drips) = R``, so
    ``a = (R / T - P_drips) / (P_awake - P_drips)``. Over 100 means this pack
    outlasts the night even awake throughout.
    """
    hours = NIGHT_SECONDS / 3600.0
    return 100.0 * (wh_at_lid_close / hours - DRIPS_W) / (AWAKE_W - DRIPS_W)


def _points(wh_at_lid_close: float, stretches: list[dict]) -> list[dict]:
    points = [dict(t_hours=0.0, wh=round(wh_at_lid_close, 3))]
    for s in stretches:
        points.append(dict(
            t_hours=round((s["start"] + s["seconds"]) / 3600.0, 4),
            wh=round(max(s["wh_after"], 0.0), 3),
        ))
    return points


def _line(line_id: str, label: str, wh0: float, stretches: list[dict],
          note: str = "") -> dict:
    stopped = next((s for s in stretches if s["kind"] in ("flat", "hibernate")), None)
    left = max(stretches[-1]["wh_after"], 0.0)
    return dict(
        id=line_id, label=label, note=note, points=_points(wh0, stretches),
        wh_left=round(left, 3), wh_spent=round(wh0 - left, 3),
        stopped_after_seconds=stopped["start"] if stopped else None,
        stopped_because=stopped["kind"] if stopped else None,
    )


def summary(wh_at_lid_close: float, wh_full: float, share: int) -> dict:
    """Everything the night panel shows, from ``run_night``."""
    budget = wh_full * GUARD_BUDGET_PERCENT / 100.0
    shares = list(CHART_SHARES)
    if share not in shares:
        shares.append(share)
    lines = [
        _line(f"deep-{p}", f"{p}% deep idle", wh_at_lid_close,
              run_night(wh_at_lid_close, p))
        for p in sorted(shares, reverse=True)
    ]
    breakeven = breakeven_awake_share_pct(wh_at_lid_close)
    return dict(
        scenario=SCENARIO_ID,
        deep_idle_share_pct=share,
        night_seconds=NIGHT_SECONDS,
        awake_watts=AWAKE_W,
        drips_watts=round(DRIPS_W, 3),
        wh_at_lid_close=round(wh_at_lid_close, 3),
        breakeven_awake_share_pct=round(breakeven, 2) if breakeven <= 100 else None,
        guard_budget_wh=round(budget, 3),
        guard_budget_percent=GUARD_BUDGET_PERCENT,
        lines=lines,
        this_night=next(l for l in lines if l["id"] == f"deep-{share}"),
        counterfactuals=[
            _line("hibernate", "The drain guard fires and Windows hibernates",
                  wh_at_lid_close,
                  run_night(wh_at_lid_close, share, hibernate_budget_wh=budget),
                  L(
                      standard=(
                          "The same night with the guard armed. Windows' "
                          "documented adaptive hibernate moves a Modern "
                          "Standby machine on battery into hibernate once it "
                          "has drained 5% of the battery, not before a "
                          "15-minute grace period. Hibernate is drawn as zero "
                          "watts."
                      ),
                      novice=(
                          "This is the same night with Windows' safety net "
                          "working. If the sleeping laptop uses up 5 percent "
                          "of its battery, Windows saves everything to the "
                          "drive and switches off properly, which is called "
                          "hibernating. It waits at least 15 minutes first. "
                          "The twin counts the hibernating laptop as using no "
                          "power at all."
                      ),
                      expert=(
                          "StandbyBudgetPercent 5 (of full pack), 15 min grace, "
                          "DC only; S4 drawn as 0 W."
                      ),
                  )),
            _line("mains", "Lid closed on mains power",
                  wh_at_lid_close,
                  run_night(wh_at_lid_close, share, on_mains=True),
                  L(
                      standard=(
                          "The same night plugged in: the wall supplies the "
                          "draw and the battery supplies none. The drain "
                          "guard does not apply on mains. Charging is not "
                          "modelled, so the pack stays where the lid left it."
                      ),
                      novice=(
                          "If the laptop is plugged in, the electricity comes "
                          "from the wall, so the battery is not used and you "
                          "find it in the morning as you left it. The twin "
                          "does not add any charging."
                      ),
                      expert=(
                          "AC: battery contribution 0; adaptive hibernate is "
                          "DC only; charge not modelled."
                      ),
                  )),
        ],
        title="A night in a bag",
        summary=L(
            standard=(
                "A closed lid is not off. This night is what happens when the "
                "laptop keeps waking and the guard is off or does not fire; "
                "it is not the normal night. What the pack loses depends on "
                "how long the machine stays in its deepest idle state, far "
                "more than on how little it draws while there."
            ),
            novice=(
                "Closing the lid does not switch the laptop off. It naps, and "
                "it is allowed to wake itself for small jobs. Usually it "
                "naps deeply and loses very little. This is the unusual "
                "night where it keeps waking up inside a bag and Windows' "
                "safety net does not step in. What matters is how much of the "
                "night it spends in deep sleep."
            ),
            expert=(
                "Guard absent: Modern Standby with low DRIPS residency. "
                "Residency, not the floor wattage, sets the night's Wh."
            ),
        ),
        assumptions=[
            L(
                standard=(
                    "8 W while awake and the share of the night spent awake "
                    "are this twin's estimates. No Dell figure for standby "
                    "drain has been read."
                ),
                novice=(
                    "The 8 watts used while awake, and how much of the night "
                    "the laptop is awake, are guesses made for this exercise. "
                    "Dell has not published them, as far as this twin has read."
                ),
                expert="Awake 8 W and residency: estimates; no Dell drain figure read.",
            ),
            L(
                standard=(
                    "Microsoft expects a healthy standby session with Wi-Fi "
                    "connected to stay in the low-power state more than 90% "
                    "of the time."
                ),
                novice=(
                    "Microsoft says a well-behaved laptop asleep on Wi-Fi "
                    "should be in deep sleep for more than 90 percent of the "
                    "time."
                ),
                expert="Microsoft validation bar: >90% low-power residency, connected.",
            ),
            L(
                standard=(
                    "The 5% budget is the last documented default. In November "
                    "2026 Microsoft wrote that Windows 11 24H2 and later "
                    "replace the fixed setting with an adaptive policy; this "
                    "twin has read no figure for it. Windows 11 24H2 also "
                    "disables most wake sources when it detects excessive "
                    "drain."
                ),
                novice=(
                    "The 5 percent safety net is the older published setting. "
                    "Microsoft says newer versions of Windows decide for "
                    "themselves instead, and have not published a number this "
                    "twin has read. Newer Windows also stops most things from "
                    "waking the laptop if it sees the battery draining fast."
                ),
                expert=(
                    "5% is the legacy default; 24H2+ adaptive policy figures "
                    "unread; 24H2 also masks wake sources on excessive drain."
                ),
            ),
            L(
                standard=(
                    "The fans stay dark and the P-cores stay gated because "
                    "the night task runs on the low-power island, and this "
                    "twin lights the fans only with the big cores. It has no "
                    "temperature model, so dark fans say nothing about how "
                    "warm a sleeved laptop gets."
                ),
                novice=(
                    "The big cores stay off and the fans are shown off "
                    "because the small cores are doing the waking work. The "
                    "twin does not calculate temperature at all, so it cannot "
                    "tell you how warm the laptop gets inside a bag."
                ),
                expert="Island-only task; fans tied to big cores; no thermal model.",
            ),
        ],
        sources=[dict(label=a, url=b) for a, b in SOURCES],
    )


#: Prose of the night's trace steps, registered when the trace is built.
def step_text(kind: str) -> str:
    if kind == "drips":
        return L(
            standard=(
                "Deep idle, which Microsoft calls DRIPS: the SoC is in its "
                "lowest state, memory keeps itself refreshed and the radio "
                "only listens. About 0.15 W, as in the ordinary night."
            ),
            novice=(
                "The deepest nap. Almost everything is switched off, the "
                "memory just holds on to what was open, and the Wi-Fi "
                "listens. It uses about 0.15 watts, the same as on a normal "
                "night."
            ),
            expert="DRIPS, ~0.15 W (illustr.), memory in self-refresh.",
        )
    if kind == "awake":
        return L(
            standard=(
                "Something has woken the machine in the bag and a task runs "
                "on the low-power island with the screen off: about 8 W, an "
                "estimate. The P-cores stay gated and the fans are dark. "
                "Nothing outside shows that the pack is draining."
            ),
            novice=(
                "Something has woken the laptop inside the bag, and the small "
                "cores are working on it with the screen off. It uses about 8 "
                "watts, a guess, which is some fifty times the deep nap. The "
                "lid is shut, so nobody can see that the battery is going "
                "down."
            ),
            expert="Screen-off activity on the island, ~8 W (estimate).",
        )
    return L(
        standard=(
            "The pack is empty. The laptop has stopped, and in the morning it "
            "will not wake until it is plugged in."
        ),
        novice=(
            "The battery has run out. The laptop has switched itself off, and "
            "in the morning it will not start until you plug it in."
        ),
        expert="Pack exhausted; no draw. Critical-level reserve not modelled.",
    )
