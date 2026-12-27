"""The pixel's settle time, frame by frame (DCI-313).

``app/blur.py`` counts only how long a frame stays lit. Here every frame of
a trace is also one grey step on the liquid-crystal cell of
``app/lcresponse.py``, worked out from its director equation with estimated
constants: the frame's own hold comes from ``engine.present_variable`` (via
``overdrive.scan_gaps``, so this module has no presentation rule of its
own), the drive is the one each overdrive policy would pick, and after the
hold the drive is the target's own voltage. ``pixel_settle_ms`` is the time
from the frame's scan until the pixel is within 10 % of the step for good.

The model runs take about half a minute, so the answers are kept as data in
``lc_settle_tables.py`` (``scripts/gen_lc_settle.py``) and only looked up
here.

The smear with settle added is the spec's plain sum, speed x (persistence +
settle). It counts a pixel as smeared for the whole time it is still on its
way, which over-counts: read it as an upper estimate. The cell is VA; the
monitors this twin draws are IPS.

Same purity rule as the engine: no FastAPI, no IO, no timers, no randomness.
"""

from __future__ import annotations

from .blur import BLUR_SPEED_PX_S, blur_px, persistence_ms
from .engine import MAX_REFRESH_HZ, SCAN_TICKS, TICKS_PER_MS, simulate
from .lc_settle_tables import SETTLE
from .lcresponse import SOURCES
from .leveling import L
from .models import FrameRecord, LcSettleFrame, LcSettleModel, LcSettlePolicyRun
from .overdrive import scan_gaps

POLICIES = ("off", "fixed", "variable")
TRANSITIONS = tuple(SETTLE)
DEFAULT_TRANSITION = "0-63"

POLICY_LABELS = {
    "off": "No overdrive",
    "fixed": f"Fixed, tuned for one {MAX_REFRESH_HZ} Hz scan",
    "variable": "Variable, from the previous hold",
}


def _row(transition: str, expected: int | None, hold: int) -> dict:
    return SETTLE[transition]["rows"][(expected, hold)]


def policy_run(policy: str, frames: list[int], records: list[FrameRecord],
               transition: str = DEFAULT_TRANSITION) -> LcSettlePolicyRun:
    rows: list[LcSettleFrame] = []
    for index, (before, after) in enumerate(scan_gaps(frames)):
        if after is None:
            continue
        expected = {"off": None, "fixed": SCAN_TICKS, "variable": before}[policy]
        got = _row(transition, expected, after)
        rec = records[index]
        lit = persistence_ms(rec.variable_interval_ticks, rec.strobed)
        rows.append(LcSettleFrame(
            index=index,
            hold_ms=round(after / TICKS_PER_MS, 3),
            expected_hold_ms=None if expected is None else round(expected / TICKS_PER_MS, 3),
            volts=got["volts"],
            clipped=not got["reachable"] and policy != "off",
            persistence_ms=round(lit, 3),
            pixel_settle_ms=got["settle_ms"],
            settled_in_hold=got["in_hold"],
            overshoot_of_white=got["overshoot"],
            at_next_scan_of_white=got["at_next_scan"],
            blur_px=round(blur_px(rec.variable_interval_ticks, rec.strobed), 2),
            blur_with_settle_px=round(BLUR_SPEED_PX_S * (lit + got["settle_ms"]) / 1000, 2),
        ))
    slow = max(rows, key=lambda r: r.pixel_settle_ms, default=None)
    over = max(rows, key=lambda r: r.overshoot_of_white, default=None)
    return LcSettlePolicyRun(
        policy=policy,
        label=POLICY_LABELS[policy],
        frames_settled_in_hold=sum(r.settled_in_hold for r in rows),
        worst_settle_ms=slow.pixel_settle_ms if slow else 0.0,
        worst_settle_frame=slow.index if slow else None,
        worst_overshoot_of_white=over.overshoot_of_white if over else 0.0,
        worst_overshoot_frame=over.index if over else None,
        frames=rows,
    )


def _records(trace) -> list[FrameRecord]:
    return [f for state in trace for f in state.frames]


def _figures() -> dict:
    """The worked figures in the prose, from the default trace, so the copy
    cannot drift from the tables."""
    from .engine import ALL_FRAMES

    recs = _records(simulate())
    runs = {(t, p): policy_run(p, ALL_FRAMES, recs, t)
            for t in ("0-63", "63-127") for p in POLICIES}
    n = len(runs[("0-63", "off")].frames)
    dark_off = runs[("0-63", "off")]
    return dict(
        n=n,
        dark_settle=dark_off.frames[0].pixel_settle_ms,
        dark_smear=max(f.blur_with_settle_px for f in dark_off.frames),
        dark_fixed_over=runs[("0-63", "fixed")].worst_overshoot_of_white,
        dark_var_in=runs[("0-63", "variable")].frames_settled_in_hold,
        dark_var_over=runs[("0-63", "variable")].worst_overshoot_of_white,
        mid_off_in=runs[("63-127", "off")].frames_settled_in_hold,
        mid_fixed_in=runs[("63-127", "fixed")].frames_settled_in_hold,
        mid_var_in=runs[("63-127", "variable")].frames_settled_in_hold,
        mid_fixed_over=runs[("63-127", "fixed")].worst_overshoot_of_white,
        mid_var_over=runs[("63-127", "variable")].worst_overshoot_of_white,
        dark_target=SETTLE["0-63"]["target_of_white"],
        fall_settle=policy_run("off", ALL_FRAMES, recs, "255-0").frames[0].pixel_settle_ms,
    )


FIGURES = _figures()


def _note() -> str:
    f = FIGURES
    return L(
        novice=(
            "The smear strip counts only how long each picture stays lit. "
            "A liquid-crystal pixel also needs time to reach its new shade, "
            "and it looks wrong until it gets there. Here every picture in "
            "the run is one change of shade, worked out on a typical cell "
            "with guessed values, not on any real screen. From black to a "
            f"dark grey the pixel takes {f['dark_settle']:.0f} ms with no "
            "help, far longer than any picture stays up, so the smear grows "
            f"to about {f['dark_smear']:.0f} pixels. A hard push gets there "
            "sooner, but when the next picture comes late the dark grey "
            f"flashes up to {f['dark_fixed_over']:.0f}% of full white. "
            "Going to black cannot be pushed at all: it takes "
            f"{f['fall_settle']:.1f} ms whatever the screen does."
        ),
        plain=(
            "The smear strip counts how long a frame stays lit. This adds "
            "how long the pixel takes to settle on its new grey, on a "
            "vertically aligned (VA) cell worked out from its physics with "
            "estimated values, not this twin's panel. Each frame of the run "
            "is treated as one grey step. Black to a dark grey takes "
            f"{f['dark_settle']:.0f} ms unaided, longer than any frame, so "
            f"the smear reaches about {f['dark_smear']:.0f} px. Overdrive "
            "shortens that, but a frame that stays longer than the drive "
            f"was chosen for overshoots by up to {f['dark_fixed_over']:.0f}% "
            "of white. Driving for the previous hold settles a mid-grey "
            f"step inside the frame on {f['mid_var_in']} of {f['n']} frames, "
            f"against {f['mid_fixed_in']} for a table tuned to the "
            f"{MAX_REFRESH_HZ} Hz scan and {f['mid_off_in']} with no "
            f"overdrive. White to black takes {f['fall_settle']:.1f} ms "
            "under every policy, since the drive cannot go below 0 V."
        ),
        standard=(
            "The smear strip counts persistence only. Each frame of the "
            "trace is taken here as one grey step from rest on the VA cell "
            "below (director equation, estimated constants, not this twin's "
            "panel), driven for its own hold and then at the target's "
            "voltage. The settle time runs from the scan until the pixel is "
            "within 10% of its step for good. Grey 0 to 63 settles in "
            f"{f['dark_settle']:.0f} ms with no overdrive, so persistence "
            f"plus settle reaches {f['dark_smear']:.0f} px. Overdrive "
            "settles it sooner, but a frame held longer than the drive was "
            f"chosen for overshoots by up to {f['dark_fixed_over']:.0f}% of "
            f"white against a {f['dark_target']:.1f}% target, with the "
            f"{MAX_REFRESH_HZ} Hz table and, after a short frame, with the "
            "previous-hold rule too. Grey 63 to 127 settles inside its hold "
            f"on {f['mid_var_in']} of {f['n']} frames driven for the "
            f"previous hold, {f['mid_fixed_in']} with the fixed table and "
            f"{f['mid_off_in']} with none. 255 to 0 takes "
            f"{f['fall_settle']:.1f} ms under all three."
        ),
        technical=(
            "Per-frame settle (entry into the 10% band for good, from the "
            "scan) on the estimated VA cell, each frame one step from rest, "
            "hold from present_variable. 0-63 unaided: "
            f"{f['dark_settle']:.0f} ms; speed x (persistence + settle) up "
            f"to {f['dark_smear']:.0f} px. Worst overshoot "
            f"{f['dark_fixed_over']:.0f}% of white, fixed ({MAX_REFRESH_HZ} "
            f"Hz scan) and variable (previous hold) alike. 63-127 settled "
            f"in hold: off {f['mid_off_in']}, fixed {f['mid_fixed_in']}, "
            f"variable {f['mid_var_in']} of {f['n']}. 255-0: "
            f"{f['fall_settle']:.1f} ms, policy-independent."
        ),
        expert=(
            f"Settle per frame, est. VA cell. 0-63 off {f['dark_settle']:.0f} "
            f"ms, {f['dark_smear']:.0f} px. Worst overshoot "
            f"{f['dark_fixed_over']:.0f}% of white. 63-127 in hold "
            f"{f['mid_off_in']}/{f['mid_fixed_in']}/{f['mid_var_in']} of "
            f"{f['n']}. 255-0 {f['fall_settle']:.1f} ms."
        ),
    )


NOTE = _note()

LIMITS = L(
    novice=(
        "Every frame is pretended to be one change of shade, starting from "
        "still, which a real game is not. The values going in are guesses, "
        "and adding the settle time to the smear counts the pixel as "
        "smeared for the whole time it is moving, which makes the smear "
        "look worse than it is."
    ),
    plain=(
        "Each frame is one grey step from rest; real content carries the "
        "last frame's error into the next. The cell's constants are "
        "estimates and the model is not fitted to a monitor. Adding the "
        "settle time to persistence counts a moving pixel as fully wrong, "
        "so the smear figure is an upper estimate."
    ),
    standard=(
        "Assumptions: each frame is one grey step from rest with no error "
        "carried over; the variable policy knows the previous hold exactly; "
        "the cell's constants are estimates, unfitted to any monitor (the "
        "check against a measured matrix is on another cell). Speed x (persistence + settle) "
        "is the plain sum the spec asks for and over-counts, since a pixel "
        "part of the way there is not fully smeared. VA, not the Pulsar "
        "monitors' IPS."
    ),
    technical=(
        "Step from rest, no carry-over; previous hold as exact predictor; "
        "estimated unfitted constants; additive smear is an upper bound. "
        "VA, not IPS."
    ),
    expert="Rest-to-step, no carry-over, unfitted, additive smear (upper). VA.",
)


def lc_settle_model(frames: list[int], trace, scenario: str,
                    transition: str = DEFAULT_TRANSITION,
                    policy: str | None = None) -> LcSettleModel:
    """What the settle strip draws: one run per policy (or the one asked
    for) over a trace's own frames."""
    records = _records(trace)
    t = SETTLE[transition]
    return LcSettleModel(
        scenario=scenario,
        transition=transition,
        start=t["start"], end=t["end"],
        start_of_white=t["start_of_white"], target_of_white=t["target_of_white"],
        speed_px_per_s=BLUR_SPEED_PX_S,
        transitions=list(TRANSITIONS),
        policies=[policy_run(p, frames, records, transition)
                  for p in POLICIES if policy in (None, p)],
        title="How long each frame's pixels take to settle",
        note=NOTE,
        limits=LIMITS,
        sources=SOURCES,
    )
