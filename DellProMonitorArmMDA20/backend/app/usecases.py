"""Use-case sheets for the MDA20 monitor-arm twin: backend data. Every
``category_id``/``option_id`` must resolve against catalog.py (enforced in
tests/test_catalog.py). The three desks are representative, not reported
deployments, and every outcome is either Dell's stated figure or a number the
twin's closed forms give on its labelled estimates."""

from __future__ import annotations

from twinkit.mount import RECORDS

from . import arm
from .leveling import L
from .models import Stat, UseCase, UseCaseItem

_U27 = RECORDS["U2724D"]
_P27 = RECORDS["P2726DEB"]
_U32 = RECORDS["U3225QE"]
_AW = RECORDS["AW3926QW"]
_REACH = arm.SPEC.reach_m.value

USE_CASES: list[UseCase] = [
    UseCase(
        id="two-27s",
        title="Two 27-inch monitors side by side",
        summary=(
            "The pairing the arm is drawn with on Dell's page: two matching "
            "27-inch monitors on one clamp."
        ),
        narrative=[
            L(
                novice=(
                    f"Two U2724D monitors, one on each arm. Each weighs "
                    f"{_U27.panel_kg} kg once its stand is off, which is "
                    f"near the middle of what each arm can balance, so the "
                    f"screw has room to turn either way. Both are 27 "
                    f"inches, inside both of the size limits Dell gives, "
                    f"and both have the 100 mm mounting holes the arm "
                    f"uses. Each arm's screw is set once and the screens "
                    f"then stay wherever they are put."
                ),
                standard=(
                    f"Two U2724D monitors, {_U27.panel_kg} kg each without "
                    f"the stand by Dell's page: mid-range for the arm, "
                    f"inside both size limits, VESA 100 x 100 mm. Each "
                    f"arm's tension is set once to {_U27.panel_kg} kg and "
                    f"the monitor then holds across the whole swing."
                ),
                expert=(
                    f"2 x U2724D, {_U27.panel_kg} kg: mid-range, both size "
                    f"limits, VESA 100. One tension setting per arm."
                ),
            ),
            L(
                novice=(
                    f"Pulled all the way forward, the two screens and the "
                    f"arms twist the post by about "
                    f"{arm.pole_moment(_U27.panel_kg, _U27.panel_kg, _REACH, _REACH):.1f} "
                    f"newton-metres, and the clamp passes that into the "
                    f"desk edge. That number uses the twin's estimates of "
                    f"how far the arm reaches and how much the arms weigh. "
                    f"Pushed back toward the post, the twist falls in "
                    f"proportion."
                ),
                standard=(
                    f"At full reach, both forward, the clamp carries "
                    f"{arm.pole_moment(_U27.panel_kg, _U27.panel_kg, _REACH, _REACH):.1f} "
                    f"N·m on the twin's estimates of reach and arm mass. "
                    f"The moment scales with reach, so monitors kept "
                    f"nearer the post load the clamp less."
                ),
                expert=(
                    f"Full reach: "
                    f"{arm.pole_moment(_U27.panel_kg, _U27.panel_kg, _REACH, _REACH):.1f} "
                    f"N·m (estimated reach and arm mass)."
                ),
            ),
        ],
        config=[
            UseCaseItem(category_id="load", option_id="load-range", qty=2,
                        rationale=f"{_U27.panel_kg} kg per arm is inside 2.2 to 10 kg."),
            UseCaseItem(category_id="fit", option_id="size-table", qty=2,
                        rationale="27 inches passes the stricter of Dell's two size limits."),
            UseCaseItem(category_id="fit", option_id="vesa-100", qty=2,
                        rationale="The U2724D lists VESA 100 x 100 mm."),
            UseCaseItem(category_id="desk", option_id="clamp-moment", qty=1,
                        rationale="One clamp carries both monitors."),
        ],
        outcomes=[
            Stat(label="Verdict for each monitor", value="Fits"),
            Stat(label="Tension setting, each arm", value=f"{_U27.panel_kg} kg"),
            Stat(label="Clamp moment at full reach (estimates)",
                 value=f"{arm.pole_moment(_U27.panel_kg, _U27.panel_kg, _REACH, _REACH):.1f} N·m"),
        ],
    ),
    UseCase(
        id="mismatched-pair",
        title="A conferencing monitor beside a larger one",
        summary=(
            "Two different monitors on one mount: each arm is set to its "
            "own load, and one of them meets Dell's two size limits."
        ),
        narrative=[
            L(
                novice=(
                    f"A 27-inch P2726DEB, {_P27.panel_kg} kg without its "
                    f"stand, goes on one arm. A 31.5-inch U3225QE, "
                    f"{_U32.panel_kg} kg, goes on the other. The two arms "
                    f"do not share a spring. Each has its own screw, so "
                    f"each is set to its own screen, and a setting that is "
                    f"right for one would let the other drift: the two "
                    f"weights are {_U32.panel_kg - _P27.panel_kg:.2f} kg "
                    f"apart, and friction in this model only covers about "
                    f"{arm.hold_band_kg(0):.2f} kg."
                ),
                standard=(
                    f"A P2726DEB ({_P27.panel_kg} kg panel only) on one arm "
                    f"and a U3225QE ({_U32.panel_kg} kg) on the other. "
                    f"Tension is per arm: the {_U32.panel_kg - _P27.panel_kg:.2f} kg "
                    f"difference is over three times the "
                    f"±{arm.hold_band_kg(0):.2f} kg the model's friction "
                    f"holds, so one setting cannot serve both."
                ),
                expert=(
                    f"P2726DEB {_P27.panel_kg} kg and U3225QE "
                    f"{_U32.panel_kg} kg: per-arm tension; the difference "
                    f"exceeds the hold band."
                ),
            ),
            L(
                novice=(
                    "The larger screen is where Dell's page disagrees with "
                    "itself. Its table says the arm takes screens up to 27 "
                    "inches. Its text says up to 34. A 31.5-inch screen is "
                    "fine by the second and too big by the first. The twin "
                    "does not choose between them. It reports this screen "
                    "as fitting by one of Dell's two limits, and its weight "
                    "and mounting holes both pass."
                ),
                standard=(
                    "The U3225QE is the case that exposes the page's two "
                    "size limits: 31.5 inches is inside the 34 inches of "
                    "the Compatibility text and outside the 27 inches of "
                    "the Tech Specs table. The twin reports it as fitting "
                    "by one limit, with weight and VESA passing, and leaves "
                    "the choice of limit to Dell."
                ),
                expert=(
                    "U3225QE, 31.5 in.: inside 34 (text), outside 27 "
                    "(table). Reported as fits-by-one-limit."
                ),
            ),
        ],
        config=[
            UseCaseItem(category_id="load", option_id="hold-band", qty=1,
                        rationale="The two weights differ by more than friction holds, so each arm needs its own setting."),
            UseCaseItem(category_id="fit", option_id="size-text", qty=1,
                        rationale="The 31.5-inch monitor passes this limit only."),
            UseCaseItem(category_id="fit", option_id="size-table", qty=1,
                        rationale="The 27-inch monitor passes both limits."),
            UseCaseItem(category_id="fit", option_id="vesa-100", qty=2,
                        rationale="Both monitors list VESA 100 x 100 mm."),
        ],
        outcomes=[
            Stat(label="P2726DEB", value="Fits"),
            Stat(label="U3225QE", value="Fits by one of Dell's two size limits"),
            Stat(label="Tension settings", value=f"{_P27.panel_kg} kg and {_U32.panel_kg} kg"),
            Stat(label="Clamp moment at full reach (estimates)",
                 value=f"{arm.pole_moment(_P27.panel_kg, _U32.panel_kg, _REACH, _REACH):.1f} N·m"),
        ],
    ),
    UseCase(
        id="ultrawide-wanted",
        title="A 39-inch ultrawide on one arm",
        summary=(
            "A monitor the spring could balance and the arm still does not "
            "take: weight is one limit of three."
        ),
        narrative=[
            L(
                novice=(
                    f"Someone wants to put an Alienware 39-inch screen on "
                    f"one arm and leave the other empty. Its weight looks "
                    f"fine: {_AW.panel_kg} kg without the stand, inside "
                    f"the 2.2 to 10 kg the spring can balance. Its "
                    f"mounting holes match too. But weight is not the only "
                    f"limit. The screen is {_AW.diagonal_in:g} inches, "
                    f"larger than both of the sizes Dell gives for this "
                    f"arm, 27 and 34 inches."
                ),
                standard=(
                    f"An AW3926QW on one arm. Weight passes at "
                    f"{_AW.panel_kg} kg panel only, and VESA is 100 x 100 "
                    f"mm. Size fails: {_AW.diagonal_in:g} inches is beyond "
                    f"both of Dell's limits for the arm."
                ),
                expert=(
                    f"AW3926QW: {_AW.panel_kg} kg and VESA pass; "
                    f"{_AW.diagonal_in:g} in. fails both size limits."
                ),
            ),
            L(
                novice=(
                    "So the twin's answer is no, and the reason is size. "
                    "The twin does not know why Dell sets a size limit. A "
                    "wide screen puts its weight further from the plate "
                    "and swings into its neighbour sooner, but Dell's page "
                    "gives the limit without a reason, and the twin does "
                    "not invent one. Dell's page for its 52-inch monitor "
                    "names a different, heavier-duty arm for that screen."
                ),
                standard=(
                    "The verdict is out, on size alone. Dell's page gives "
                    "the size limits without a reason and the twin does "
                    "not supply one. For scale, Dell's UltraSharp 52 page "
                    "names a separate heavy-duty single arm for that "
                    "monitor, which at 12.95 kg is over this arm's load "
                    "range as well."
                ),
                expert=(
                    "Out on size. No reason is published for the size "
                    "limit; none is inferred."
                ),
            ),
        ],
        config=[
            UseCaseItem(category_id="load", option_id="load-range", qty=1,
                        rationale=f"{_AW.panel_kg} kg is inside the range; weight is not what refuses it."),
            UseCaseItem(category_id="fit", option_id="size-text", qty=1,
                        rationale=f"{_AW.diagonal_in:g} inches is over the larger of Dell's two limits."),
            UseCaseItem(category_id="fit", option_id="suite-monitors", qty=1,
                        rationale="The fit table lists this monitor's three checks."),
        ],
        outcomes=[
            Stat(label="Verdict", value="Out, on size"),
            Stat(label="Weight check", value=f"Passes: {_AW.panel_kg} kg"),
            Stat(label="Size check", value=f"Fails: {_AW.diagonal_in:g} in. against 27 and 34 in."),
        ],
    ),
]
