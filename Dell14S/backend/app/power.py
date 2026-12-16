"""The twin's power model: ``P = P_platform(workload, processor) +
P_panel(panel, nits, picture level)``, and what Dell's six claims say about it.

A claim is a wattage: 70 Wh over the hours. That division is Dell's arithmetic
and nothing else. Splitting a wattage into panel and platform needs a panel
figure, and none of the pages read gives one, so **every coefficient below is
the twin's estimate**. The platform term of a tested configuration is what is
left of its claim after the estimated panel, so the day reproduces those
claims by construction. That is not evidence for the estimate. The test of the
model is whether one platform figure per workload and processor, shared by the
two machines, reproduces both machines' claims; for streaming and local video
it does not, and ``compare()`` shows by how much. Pure, like the engine.
"""

from __future__ import annotations

from .profiles import BATTERY_WH, CLAIMS, PROFILES

#: ESTIMATE: backlit LCD draw per square metre per nit (about 1 W for a
#: 14-inch panel at 150 nits). Independent of the picture.
LCD_W_PER_M2_NIT = 0.117
#: ESTIMATE: OLED draw per square metre per nit at a fully white picture;
#: twice the LCD figure, so the two cross at a picture level of one half.
OLED_W_PER_M2_NIT = 0.234

#: ESTIMATE: average picture level (share of full white) by workload.
PICTURE_LEVEL = {
    "boot": 0.30, "productivity": 0.85, "call": 0.45,
    "streaming": 0.30, "video": 0.30, "sleep": 0.0,
}

#: The brightness every Dell claim was tested at.
CLAIM_NITS = 150

#: ESTIMATE: platform draw for the stretches Dell publishes no claim for.
BOOT_PLATFORM_W = {"355": 18.0, "322": 16.0, "386h": 25.0}
CALL_PLATFORM_W = {"355": 5.0, "322": 5.0, "386h": 6.0}
SLEEP_W = 0.10


def claim_watts(hours: int) -> float:
    """Average draw a claim of ``hours`` implies on the 70 Wh pack."""
    return BATTERY_WH / hours


def panel_area_m2(inches: float) -> float:
    """Area of a 16:10 panel from its diagonal."""
    diagonal = inches * 0.0254
    return diagonal * diagonal * (16 * 10) / (16 * 16 + 10 * 10)


def panel_watts(machine: str, panel: str, nits: int, workload: str) -> float:
    """ESTIMATE. LCD: area and brightness. OLED: also the picture level."""
    if workload == "sleep":
        return 0.0
    area = panel_area_m2(PROFILES[machine]["inches"])
    if panel == "lcd":
        return LCD_W_PER_M2_NIT * area * nits
    return OLED_W_PER_M2_NIT * area * nits * PICTURE_LEVEL[workload]


def claim_for(machine: str, workload: str, processor: str | None = None) -> dict | None:
    for c in CLAIMS:
        if c["machine"] == machine and c["workload"] == workload and (
            processor is None or c["processor"] == processor
        ):
            return c
    return None


def remainder_watts(claim: dict) -> float:
    """What is left of a claim after the estimated LCD panel at 150 nits."""
    return claim_watts(claim["hours"]) - panel_watts(
        claim["machine"], "lcd", CLAIM_NITS, claim["workload"])


def shared_platform_watts(workload: str, processor: str) -> float | None:
    """One platform figure for a workload and processor across both
    machines: the mean of their remainders. None unless both were tested."""
    both = [c for c in CLAIMS
            if c["workload"] == workload and c["processor"] == processor]
    if len(both) < 2:
        return None
    return sum(remainder_watts(c) for c in both) / len(both)


def area_alone_needed_w() -> float:
    """What the 14-inch panel would have to draw for panel area alone to
    explain the gap between the two local-video claims."""
    a = claim_for("ds14260", "video")
    b = claim_for("ds16260", "video")
    ratio = panel_area_m2(PROFILES["ds16260"]["inches"]) / panel_area_m2(
        PROFILES["ds14260"]["inches"])
    return (claim_watts(b["hours"]) - claim_watts(a["hours"])) / (ratio - 1)


# --- a mix of work ---------------------------------------------------------------

#: The three workloads Dell quotes a battery time for, in Dell's order.
MIX_WORKLOADS = ("productivity", "streaming", "video")


def workload_hours(machine: str, nits: int = CLAIM_NITS,
                   panel: str | None = None) -> dict[str, float]:
    """Hours on each workload alone. ``panel=None`` is "Dell's figures only":
    the claim hours as published, with no estimate anywhere. With a panel it
    is "my screen": the claim's platform remainder plus the estimated panel."""
    claims = {w: claim_for(machine, w) for w in MIX_WORKLOADS}
    if panel is None:
        if nits != CLAIM_NITS:
            raise ValueError(f"Dell's figures are for {CLAIM_NITS} nits only")
        return {w: c["hours"] for w, c in claims.items()}
    return {
        w: BATTERY_WH / (remainder_watts(c) + panel_watts(machine, panel, nits, w))
        for w, c in claims.items()
    }


def _checked(shares: dict[str, float]) -> dict[str, float]:
    if set(shares) - set(MIX_WORKLOADS):
        raise ValueError(f"unknown workload in {sorted(shares)}")
    if any(s < 0 for s in shares.values()) or abs(sum(shares.values()) - 1) > 1e-9:
        raise ValueError("shares must be non-negative and sum to 1")
    return shares


def mix_hours(machine: str, shares: dict[str, float], nits: int = CLAIM_NITS,
              panel: str | None = None) -> float:
    """``70 / sum(share_i * watts_i)``, for shares of *time*. Written as
    ``1 / sum(share_i / hours_i)``, the same thing, so that one workload at
    100% returns its hours exactly (``70 / (70 / 26)`` is not 26 in floats)."""
    hours = workload_hours(machine, nits, panel)
    return sum(_checked(shares).values()) / sum(
        s / hours[w] for w, s in shares.items() if s > 0)


def max_share_for(machine: str, target_hours: float, streaming_of_rest: float = 0.5,
                  nits: int = CLAIM_NITS, panel: str | None = None) -> tuple[float, float] | None:
    """The productivity shares that still reach ``target_hours``, as
    ``(smallest, largest)``; None if no share does. The rest of the time is
    split between streaming and local video as ``streaming_of_rest`` says.

    Draw is linear in the share, so the answer is one interval. Where
    productivity is the lighter load (the 14S against streaming) more of it
    only helps: the largest share is 1 and the *smallest* is the constraint."""
    hours = workload_hours(machine, nits, panel)
    budget = BATTERY_WH / target_hours + 1e-9
    work = BATTERY_WH / hours["productivity"]
    rest = (streaming_of_rest * BATTERY_WH / hours["streaming"]
            + (1 - streaming_of_rest) * BATTERY_WH / hours["video"])
    none_fits, all_fits = rest <= budget, work <= budget
    if none_fits and all_fits:
        return (0.0, 1.0)
    if not none_fits and not all_fits:
        return None
    edge = min(1.0, max(0.0, (budget - rest) / (work - rest)))
    return (0.0, edge) if none_fits else (edge, 1.0)
