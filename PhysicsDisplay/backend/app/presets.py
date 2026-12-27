"""Presets and the teaching layer — model presets, guided scenarios, and
Explain entries. The scenario prose carries reading levels (1/3/5
authored), per the suite rule."""

from __future__ import annotations

from .leveling import L
from .models import (
    DisplayConfig,
    Explain,
    GuidedScenario,
    Lifecycle,
    ModelPreset,
    Scenario,
    SimEvent,
)

EDGE = DisplayConfig(model="edge-27", brightness_pct=75, content="mixed",
                     local_dimming=False, hub_laptop_w=0)
MINILED = DisplayConfig(model="miniled-32", brightness_pct=75, content="mixed",
                        local_dimming=True, hub_laptop_w=0)
# DCI-062: the U4025QW class. Edge-lit per Dell's page, so dimming is off.
U40 = DisplayConfig(model="ipsblack-40", brightness_pct=75, content="mixed",
                    local_dimming=False, hub_laptop_w=0)
# DCI-132: the U2725QE class, with its ambient light sensor on at Mid in an
# office. The sensor fields are set, so its traces carry the room.
U27ALS = DisplayConfig(model="ipsblack-27als", brightness_pct=75,
                       content="mixed", local_dimming=False, hub_laptop_w=0,
                       ambient_lux=300, auto_brightness=True, als_range="mid")
# DCI-397: the U2724D class in an office. Its traces always carry the room
# and the contrast the viewer sees. Auto Brightness is left off so the
# default reproduces Dell's operating figure at the fixed 75%.
QHD27 = DisplayConfig(model="ipsblack-27qhd", brightness_pct=75,
                      content="mixed", local_dimming=False, hub_laptop_w=0,
                      ambient_lux=300)
# DCI-312: the S3425DW class in a dark room, seen from 70 cm. The dark room
# keeps the contrast readouts on the panel's own figures; the seat puts the
# edge's viewing angle in the trace.
VA34 = DisplayConfig(model="va-34c", brightness_pct=75, content="mixed",
                     local_dimming=False, hub_laptop_w=0, ambient_lux=0,
                     seat_cm=70)

MODEL_PRESETS = [
    ModelPreset(
        id="edge-27", name="Edge-lit 27\" 4K",
        blurb="U2723QE-class: one LED strip lights the whole field — "
              "content cannot save watts here.",
        config=EDGE,
    ),
    ModelPreset(
        id="miniled-32", name="Mini-LED 32\" 4K",
        blurb="UP3221Q-class: 2,000 local-dimming zones — the picture "
              "decides the power.",
        config=MINILED,
    ),
    ModelPreset(
        id="ipsblack-40", name="Curved 40\" 5K2K",
        blurb="U4025QW-class: edge-lit, 5120 × 2160 at 120 Hz, and a "
              "Thunderbolt 4 hub that hands a laptop up to 140 W.",
        config=U40,
    ),
    ModelPreset(
        id="ipsblack-27als", name="27\" 4K with light sensor",
        blurb="U2725QE-class: edge-lit, 140 W hub, and an ambient light "
              "sensor that sets the backlight from the room.",
        config=U27ALS,
    ),
    ModelPreset(
        id="ipsblack-27qhd", name="27\" QHD IPS Black",
        blurb="U2724D-class: edge-lit, 2560 × 1440 at 120 Hz, no power to a "
              "laptop, and a 2,000:1 contrast the room's light cuts down.",
        config=QHD27,
    ),
    ModelPreset(
        id="va-34c", name="Curved 34\" VA, USB-C 65 W",
        blurb="S3425DW-class: a VA panel, 3,000:1 square on and less from "
              "the side, bent to 1800R so its edges face you; 65 W to a "
              "laptop.",
        config=VA34,
    ),
]

GUIDED_SCENARIOS = [
    GuidedScenario(
        id="dark-mode",
        title="Dark mode actually saves power (on the right panel)",
        narration=[
            L(
                novice=(
                    "People say switching your apps to dark mode saves "
                    "electricity. On this monitor, whether that is true "
                    "depends entirely on how the light behind the screen "
                    "is built. This run starts on the fancy panel, whose "
                    "backlight is 2,000 tiny zones that dim one by one. "
                    "Halfway through, the content switches from a bright "
                    "white document to a dark editor — watch the power "
                    "gauge drop, because most of those 2,000 zones just "
                    "went nearly dark. Now try the same run on the "
                    "27-inch edge-lit preset: the drop almost vanishes, "
                    "because its single light strip cannot dim only part "
                    "of the screen. Same trick, different hardware, "
                    "different bill."
                ),
                standard=(
                    "Bright content to dark content at t=120 s on the "
                    "mini-LED panel: the lit fraction falls from ~0.9 to "
                    "~0.12 and the backlight watts follow. Re-run on the "
                    "edge-lit preset and the same content switch barely "
                    "moves the needle — the strip lights the full field "
                    "regardless. Dark mode is a hardware question wearing "
                    "a software costume."
                ),
                expert=(
                    "bright→dark @120 s. FALD: lit 0.9→0.12, W follows. "
                    "Edge: lit pinned 1.0, ΔW≈0. Dark mode is a backlight "
                    "architecture question."
                ),
            ),
        ],
        question="How many watts does the bright-to-dark switch save on each panel class?",
        scenario=Scenario(
            config=DisplayConfig(model="miniled-32", brightness_pct=75,
                                 content="bright", local_dimming=True),
            duration_s=300,
            events=[SimEvent(at_s=120, action="set-content", content="dark")],
        ),
    ),
    GuidedScenario(
        id="brightness-bill",
        title="Brightness is the whole bill",
        narration=[
            L(
                novice=(
                    "This run leaves everything alone except the "
                    "brightness slider: 25%, then 50%, then 100%. Watch "
                    "the power gauge step up each time. Almost everything "
                    "a monitor spends goes into making light, and the "
                    "brightness setting is the tap. The small remainder — "
                    "the monitor's own electronics — never changes, which "
                    "is why even a very dim screen never reaches zero."
                ),
                standard=(
                    "Brightness steps 25 → 50 → 100% at fixed mixed "
                    "content. Backlight watts scale linearly with the "
                    "slider while the electronics floor stays put — the "
                    "power line is the brightness line plus a constant. "
                    "One slider owns the operating bill; the annual-kWh "
                    "readout on the right prices it."
                ),
                expert=(
                    "25/50/100% steps, mixed content. P = floor + "
                    "max_W·b·lit; linear in b. The slider is the bill."
                ),
            ),
        ],
        question="Roughly what fraction of full-brightness power remains at 25% brightness?",
        scenario=Scenario(
            config=DisplayConfig(model="edge-27", brightness_pct=25,
                                 content="mixed", local_dimming=False),
            duration_s=300,
            events=[
                SimEvent(at_s=100, action="set-brightness", value=50),
                SimEvent(at_s=200, action="set-brightness", value=100),
            ],
        ),
    ),
    GuidedScenario(
        id="hdr-burst",
        title="The HDR burst",
        narration=[
            L(
                novice=(
                    "HDR pictures have highlights far brighter than a "
                    "normal desktop — a sun glint, a lamp in a dark room. "
                    "At two minutes this run switches to HDR grading "
                    "content: small, very bright highlights on dark "
                    "fields. On the zone-dimming panel only the zones "
                    "under the highlights fire, but they fire much harder "
                    "than normal — so peak power rises above anything the "
                    "normal desktop could ask for, even though most of "
                    "the screen is dark."
                ),
                standard=(
                    "SDR mixed to HDR mastering at t=120 s: the lit "
                    "fraction drops (highlights are small) while the lit "
                    "zones overdrive to ~2.5× the SDR maximum (an estimate) — and the "
                    "product of the two still exceeds the SDR bright-field "
                    "peak. HDR power is a burst regime: higher peaks, "
                    "content-dependent averages."
                ),
                expert=(
                    "SDR→HDR @120 s: lit↓, drive×2.5 (est); product > SDR peak. "
                    "Burst regime — peak up, average content-dependent."
                ),
            ),
        ],
        question="Does the HDR peak exceed the SDR bright-content peak on both panel classes?",
        scenario=Scenario(
            config=DisplayConfig(model="miniled-32", brightness_pct=100,
                                 content="bright", local_dimming=True),
            duration_s=300,
            events=[SimEvent(at_s=120, action="set-content", content="hdr")],
        ),
    ),
    GuidedScenario(
        id="hub-meter",
        title="The 220-watt monitor that isn't",
        narration=[
            L(
                novice=(
                    "The spec sheet says this monitor — about 26 watts in "
                    "Dell's own on-mode test — can draw as much as 220 "
                    "watts. Where would those go? At ninety seconds a "
                    "laptop docks over the single USB-C cable and starts "
                    "charging at 90 watts. The wall meter leaps — but "
                    "almost all of those watts pass straight through the "
                    "monitor and out the cable into the laptop. Only a "
                    "small conversion loss stays behind as warmth. The "
                    "monitor became a power adapter with a screen "
                    "attached."
                ),
                standard=(
                    "Laptop docks at t=90 s drawing 90 W over USB-C PD. "
                    "Wall power jumps by the delivery plus ~10% conversion "
                    "loss, while the heat readout barely moves — delivered "
                    "watts leave over the cable. The nameplate 220 W "
                    "maximum is mostly hub, not display: the panel's own "
                    "budget never changed."
                ),
                expert=(
                    "PD 90 W @90 s: AC += 90/η_hub; heat += 90(1/η−1)≈10 W. "
                    "Nameplate 220 W ≈ hub + panel, not panel."
                ),
            ),
        ],
        question="Of the wall-power jump when the laptop docks, how many watts stay in the monitor as heat?",
        scenario=Scenario(
            config=DisplayConfig(model="edge-27", brightness_pct=75,
                                 content="mixed", local_dimming=False),
            duration_s=300,
            events=[
                SimEvent(at_s=90, action="hub-plug", value=90),
                SimEvent(at_s=240, action="hub-unplug"),
            ],
        ),
    ),
    GuidedScenario(
        id="embodied-surprise",
        title="The embodied-carbon surprise",
        narration=[
            L(
                novice=(
                    "Here is the question the carbon bar answers: over "
                    "this monitor's whole life, which cost more — building "
                    "it, or running it? For a laptop the answer is "
                    "lopsided: making it is roughly four-fifths of its "
                    "lifetime footprint, because it sips power on a "
                    "battery. A monitor sits plugged in with a big light "
                    "behind the glass, so running it counts for much more "
                    "— roughly a third at desk duty, and more the longer "
                    "it stays on. This run uses heavy signage-style hours; "
                    "watch the use slice of the bar swell past what any "
                    "laptop's would be."
                ),
                standard=(
                    "Dell's Latitude E7440 carbon whitepaper puts a "
                    "business laptop's use-phase at 12% of lifetime carbon "
                    "— manufacturing, at 78%, dominates. Monitors invert "
                    "toward the middle: ~34% use-phase in Dell's monitor "
                    "PCF datasheets, because the "
                    "backlight burns wall power for a decade. This run "
                    "sets 16 h/day duty; watch the use share overtake the "
                    "monitor's desk-duty split. Same methodology, "
                    "different physics, different lever: for the laptop "
                    "you extend its life, for the monitor you also mind "
                    "the brightness. The Circular Design spec carries the "
                    "portfolio version of this ledger."
                ),
                expert=(
                    "Laptop PCF (E7440): use 12%. Monitor PCFs: ≈34%; "
                    "16 h/day pushes higher. Lever differs: lifetime vs "
                    "brightness. See Circular Design spec."
                ),
            ),
        ],
        question="At these hours, does use-phase carbon overtake the embodied share?",
        scenario=Scenario(
            config=DisplayConfig(model="edge-27", brightness_pct=90,
                                 content="bright", local_dimming=False),
            lifecycle=Lifecycle(hours_per_day=16, days_per_year=360,
                                service_years=8, grid_kgco2_per_kwh=0.4),
            duration_s=120,
            events=[],
        ),
    ),
    GuidedScenario(
        id="hub-140",
        title="140 W through the monitor: where does it end up?",
        narration=[
            L(
                novice=(
                    "This is the 40-inch curved monitor. A phone, a pair of "
                    "earbuds and a second small device already charge from "
                    "its three downstream ports, 15 W each. At one minute a "
                    "laptop docks over the single Thunderbolt cable and asks "
                    "for 140 W, more than three times what the screen itself "
                    "uses. The wall meter leaps by about 177 W. Now look at "
                    "the heat readout: it rises by only about 16 W. Nearly "
                    "every watt the monitor takes from the wall for the "
                    "laptop leaves down the cable and warms the laptop, not "
                    "the room around the monitor. Only the conversion loss "
                    "stays behind."
                ),
                standard=(
                    "The U4025QW class at 75% on mixed content, with 45 W "
                    "already leaving through its three 15 W downstream "
                    "ports. At t=60 s a laptop docks and negotiates 140 W "
                    "over Thunderbolt 4 (USB PD's Extended Power Range). "
                    "Wall power jumps by 140 ÷ η_hub ÷ η_psu ≈ 177 W; the "
                    "heat readout moves by the conversion loss alone, about "
                    "16 W. The hub is now four times the panel in the "
                    "ledger, and almost none of it is the room's heat."
                ),
                expert=(
                    "U40, b=0.75, 3×15 W downstream. PD 140 W @60 s: "
                    "ΔP_ac ≈ 140/(0.9·0.88) ≈ 177 W; ΔQ = 140(1/η_hub−1) ≈ 16 W."
                ),
            ),
        ],
        question="When the 140 W laptop docks, by how much do the wall power and the heat each rise?",
        scenario=Scenario(
            config=U40.model_copy(update={
                "downstream_w": {"tb4": 15.0, "usbc1": 15.0, "usbc2": 15.0}}),
            duration_s=300,
            events=[
                SimEvent(at_s=60, action="hub-plug", value=140),
                SimEvent(at_s=240, action="hub-unplug"),
            ],
        ),
    ),
    GuidedScenario(
        id="day-at-a-desk",
        title="The room sets the backlight",
        narration=[
            L(
                novice=(
                    "This 27-inch monitor has a small light sensor on its "
                    "front, and Auto Brightness is on. Nobody touches the "
                    "brightness setting in this run; the room does. It "
                    "starts in the dark, at night, and the screen dims "
                    "itself to 20%. Then a lamp comes on, then office "
                    "lighting, then the desk sits by a sunny window and the "
                    "screen climbs to full brightness. Near the end a cloud "
                    "crosses the sun for two seconds, and the screen dims "
                    "only part of the way before the sun returns, because "
                    "the sensor is deliberately slow. The "
                    "lesson: a sensor saves electricity in a dim room and "
                    "spends more than the usual setting in a bright one. "
                    "Dell does not publish the curve the sensor follows, so "
                    "the numbers in this run are the simulator's guess."
                ),
                standard=(
                    "Auto Brightness on, Mid range, and the room steps 0 → "
                    "100 → 300 → 1,000 lux. Electronics plus backlight "
                    "settle at 15.0, 19.5, 25.5 and 39.0 W, against 31.5 W "
                    "at the fixed 75% default: the sensor saves power in a "
                    "dim room and spends it by a window. A two-second cloud "
                    "at t=240 s moves the backlight only part way, because "
                    "the sensor responds with a 2 s lag. Dell publishes no "
                    "Auto Brightness curve; the law and the lag are this "
                    "twin's estimates."
                ),
                expert=(
                    "ALS Mid; lux 0/100/300/1000 → b 20/35/55/100% → "
                    "P_elec+P_bl 15.0/19.5/25.5/39.0 W vs 31.5 W fixed at "
                    "75%. τ = 2 s (est). Curve is an estimate."
                ),
            ),
        ],
        question="At which room light does the sensor make the monitor draw more than the fixed 75% setting would?",
        scenario=Scenario(
            config=U27ALS.model_copy(update={"ambient_lux": 0}),
            duration_s=300,
            events=[
                SimEvent(at_s=60, action="set-ambient", value=100),
                SimEvent(at_s=120, action="set-ambient", value=300),
                SimEvent(at_s=180, action="set-ambient", value=1000),
                SimEvent(at_s=240, action="set-ambient", value=300),
                SimEvent(at_s=242, action="set-ambient", value=1000),
            ],
        ),
    ),
    GuidedScenario(
        id="office-vs-dark-room",
        title="Dell's 2,000:1 is a dark-room number",
        narration=[
            L(
                novice=(
                    "Contrast is how much brighter a monitor's white is "
                    "than its black. Dell lists 2,000 to 1 for this "
                    "27-inch monitor, and that figure is measured with the "
                    "room dark. This run shows the same picture at full "
                    "brightness twice: first in a dark room, then, halfway "
                    "through, with office lighting switched on. The screen "
                    "itself does not change and neither do the watts. What "
                    "changes is that the screen's surface scatters a little "
                    "of the room's light back at you, and that light lands "
                    "on the black parts of the picture as well as the "
                    "white. The black stops being black, and the contrast "
                    "you see falls from 2,000 to 1 to about 311 to 1. A "
                    "cheaper panel with half the contrast would show about "
                    "269 to 1 in the same office, so most of the difference "
                    "you paid for is gone once the lights are on. How much "
                    "light the screen scatters is not a Dell figure: the "
                    "simulator assumes 1% and shows the range from 0.5% to "
                    "2% beside every result."
                ),
                standard=(
                    "Full brightness (350 nits) on the U2724D class, dark "
                    "room, then 300 lux at t=150 s. The panel's black stays "
                    "at 0.175 nits; the room adds R × E / π = 0.955 nits to "
                    "black and white alike, so the contrast seen falls from "
                    "2,000:1 to 310.6:1. An ordinary 1,000:1 IPS panel "
                    "would show 268.9:1 in the same room: a 2.00× advantage "
                    "in the dark is 1.16× in an office, and it is half gone "
                    "by 55 lux. The wall power does not move. The 1% "
                    "reflectance is an estimate (Dell lists none); at 0.5% "
                    "and 2% the office figure is 537:1 and 169:1."
                ),
                expert=(
                    "L_w 350, C 2000 → black 0.175 nit. E 0→300 lux @150 s, "
                    "R_d 1% (est): L_r 0.955 nit, C_seen 2000→310.6; 1000:1 "
                    "IPS → 268.9 (1.16×). Half-advantage at L_r = L_w/C: "
                    "55 lux. R_d 0.5–2%: 537–169. Diffuse only."
                ),
            ),
        ],
        question="How much of IPS Black's twofold contrast advantage is left once the office lights are on?",
        scenario=Scenario(
            config=QHD27.model_copy(update={"brightness_pct": 100,
                                            "ambient_lux": 0}),
            duration_s=300,
            events=[SimEvent(at_s=150, action="set-ambient", value=300)],
        ),
    ),
    GuidedScenario(
        id="lean-back",
        title="Lean back: the curve keeps the edges facing you",
        narration=[
            L(
                novice=(
                    "This monitor's panel is a type called VA. Looked at "
                    "straight on, its black is very dark: Dell lists a "
                    "contrast of 3,000 to 1, three times an ordinary office "
                    "monitor. Looked at from the side, a VA panel loses that "
                    "quickly, and the black turns grey. On a screen this "
                    "wide you are always looking at the left and right "
                    "edges from the side. That is why the screen is bent. "
                    "The bend turns each edge towards your eyes, so you see "
                    "it more nearly straight on. This run starts with you "
                    "50 cm from the screen and moves your chair back 10 cm "
                    "at a time to 100 cm. Under the monitor, the top band "
                    "shows the contrast across the curved screen and the "
                    "faint band below shows a flat screen of the same "
                    "width. At 50 cm the curved edge is 28 degrees off "
                    "straight and the flat one would be 39. At 70 cm it is "
                    "18 against 30, and the edge keeps about 1,950 to 1 "
                    "where a flat panel would keep about 1,250. The angles "
                    "are plain geometry. The contrast figures are the "
                    "simulator's estimate, because Dell does not publish "
                    "how its panel's contrast falls with angle."
                ),
                plain=(
                    "A VA panel has high contrast seen square on (Dell "
                    "lists 3,000:1 here) and loses it faster than other "
                    "panel types as you move off to the side. On a 34-inch "
                    "screen the edges are always seen at an angle, so the "
                    "screen is curved to turn them towards you. The run "
                    "moves the seat from 50 cm to 100 cm in 10 cm steps. "
                    "The upper band is this curved screen and the ghosted "
                    "band is a flat one of the same width. At 70 cm the "
                    "edge is seen 18.4 degrees off its normal on the curve "
                    "and 29.7 degrees on the flat panel, which by the "
                    "simulator's estimate is about 1,947:1 against 1,246:1. "
                    "Sit farther back and both improve; sit at 180 cm, the "
                    "curve's own radius, and every point faces you. The "
                    "angles are exact. The contrast at each angle is an "
                    "estimate, since Dell gives no such curve."
                ),
                standard=(
                    "S3425DW class, dark room, seat 50 cm stepping to "
                    "100 cm. The screen is 797 mm wide along an 1800 mm "
                    "arc, so its edge sits 12.7° round the arc and its "
                    "normal points at the centre of curvature. From 70 cm "
                    "the edge is 18.39° off its normal; a flat panel's "
                    "edge would be 29.66°. With contrast modelled as "
                    "3,000 ÷ (1 + (φ ÷ 25°)²), an estimate, that is "
                    "1,947:1 against 1,246:1. At 50 cm it is 28.23° and "
                    "1,318:1 against 38.56° and 888:1; at 100 cm, 9.78° "
                    "and 2,602:1 against 21.73° and 1,709:1. The curved "
                    "panel holds 1,500:1 across its whole width from "
                    "60 cm back; a flat one needs 90 cm. Vertically the "
                    "curve does nothing: the top edge is 13.4° off at "
                    "70 cm either way. Dell lists 178° viewing angles and "
                    "no contrast-against-angle curve, so the 25° is the "
                    "twin's."
                ),
                technical=(
                    "W = 797.22 mm (3440 × 0.23175 mm pitch), R = 1800 mm: "
                    "half-angle 12.69°, sagitta 44 mm. On axis at distance "
                    "d the edge angle is atan(k sin θ ÷ (1 − k cos θ)) with "
                    "k = 1 − d/R, against atan(W/2d) flat. d = 50, 70, "
                    "100 cm: 28.23°, 18.39°, 9.78° curved; 38.56°, 29.66°, "
                    "21.73° flat. CR(φ) = 3000 ÷ (1 + (φ/25°)²), estimate: "
                    "1,318, 1,947, 2,602 curved; 888, 1,246, 1,709 flat. "
                    "Width at 1,500:1 or better from 70 cm: 100% curved, "
                    "82% flat. Zero angle everywhere at d = R. One free "
                    "parameter, isotropic; a real multi-domain VA panel is "
                    "not."
                ),
                expert=(
                    "1800R, W 797 mm, θ_edge 12.69°. φ_edge(d) = atan(k sin "
                    "θ/(1 − k cos θ)), k = 1 − d/R. 50→100 cm: 28.2→9.8° "
                    "(flat 38.6→21.7°). CR = 3000/(1 + (φ/25°)²), est.: "
                    "1,318→2,602 (flat 888→1,709). ≥1,500:1 full width "
                    "from 60 cm; flat from 90 cm. φh unsourced."
                ),
            ),
        ],
        question="How far back does a flat panel of this width have to be "
                 "before its edge matches what the curve gives at 70 cm?",
        scenario=Scenario(
            config=VA34.model_copy(update={"seat_cm": 50}),
            duration_s=300,
            events=[SimEvent(at_s=50 * i, action="set-seat", value=50 + 10 * i)
                    for i in range(1, 6)],
        ),
    ),
]

EXPLAINS = [
    Explain(
        id="backlight-power",
        title="Backlight power",
        equation="P_bl = P_max × brightness × lit",
        inputs=["backlight max W", "brightness setting", "content lit fraction"],
        explanation=L(
            novice=(
                "The backlight's power is its maximum, scaled down by two "
                "dials: how bright you set it, and — only on the zone-"
                "dimming panel — how much of the picture actually needs "
                "light. On the edge-lit panel that second dial is stuck at "
                "'all of it'."
            ),
            standard=(
                "Maximum backlight watts scaled by the brightness setting "
                "and the lit fraction. On the mini-LED class the lit "
                "fraction is the content's (dark ≈ 0.12, bright ≈ 0.9); on "
                "the edge-lit class it is pinned at 1.0 — the strip cannot "
                "light half a field."
            ),
            expert="P_max·b·lit; FALD lit=f(content), edge lit≡1.0.",
        ),
    ),
    Explain(
        id="hdr-window",
        title="HDR peak and window size",
        equation="drive = min(HDR boost, ceiling ÷ (P_max × lit))",
        inputs=["lit share of the screen", "backlight ceiling W", "HDR boost"],
        explanation=L(
            novice=(
                "The backlight can only draw so much power. A small bright "
                "patch can be driven very hard. A screen that is bright all "
                "over cannot, so '1000 nits' is a promise about part of the "
                "screen. The limit used here is this simulator's estimate, "
                "not a figure from Dell."
            ),
            standard=(
                "HDR drive is the class's boost until max watts × drive × lit "
                "share reaches the backlight ceiling, then it falls as the "
                "lit share grows. The ceiling is an estimate. With local "
                "dimming off, HDR is held at the SDR level (the model's "
                "choice)."
            ),
            expert="min(boost, P_ceil/(P_max·lit)); P_ceil est.; FALD off: boost≤1.",
        ),
    ),
    Explain(
        id="wall-power",
        title="Wall power",
        equation="P_ac = (P_elec + P_bl + P_hub/η_hub) / η_psu",
        inputs=["electronics W", "backlight W", "hub delivery W", "PSU efficiency"],
        explanation=L(
            novice=(
                "Add up everything inside — the electronics, the light, "
                "and any laptop charging passing through — then add the "
                "little the power supply wastes converting wall power. "
                "That total is what the wall meter reads."
            ),
            standard=(
                "DC loads (electronics + backlight + hub delivery with its "
                "conversion loss) divided by supply efficiency. The same "
                "identity every server twin asserts per tick, at desk "
                "scale — and the tests assert it here too."
            ),
            expert="AC = ΣDC/η_psu; hub adds out/η_hub. Asserted per tick.",
        ),
    ),
    Explain(
        id="heat",
        title="Heat vs delivery",
        equation="Q = P_dc − P_hub_out",
        inputs=["DC power W", "hub delivered W"],
        explanation=L(
            novice=(
                "Almost every watt a monitor uses becomes warmth in the "
                "room — except the watts it hands to a charging laptop, "
                "which leave through the cable and warm the laptop "
                "instead."
            ),
            standard=(
                "Everything the monitor consumes becomes room heat except "
                "the watts delivered downstream over USB-C, which exit on "
                "the cable. Silently: there is no fan to move this heat — "
                "the chassis convects it, which is the whole acoustics "
                "model."
            ),
            expert="Q = DC − PD_out; passive convection, 0 dBA by construction.",
        ),
    ),
    Explain(
        id="use-carbon",
        title="Use-phase carbon",
        equation="CO2_use = kWh/yr × years × grid",
        inputs=["average on-power W", "duty hours", "service years", "grid intensity"],
        explanation=L(
            novice=(
                "Running cost in carbon: the power it draws, times the "
                "hours it runs over its whole life, times how dirty the "
                "local electricity is. Added to the fixed cost of building "
                "it, that is the monitor's lifetime footprint."
            ),
            standard=(
                "Average on-power integrated over the duty cycle and "
                "service life, priced at grid intensity, then added to the "
                "PCF-sourced embodied figure. The closure — embodied + use "
                "= lifetime, shares summing to 100 — is a test, the "
                "Circular Design rule applied to one product."
            ),
            expert="∫P·duty·years×grid + embodied(PCF); closure asserted.",
        ),
    ),
    Explain(
        id="link-budget",
        title="The link budget",
        equation="R_raw = W × H × Hz × bpc × 3; ratio = R_raw / R_payload",
        inputs=["resolution", "refresh rate", "bits per colour", "link payload Gb/s"],
        explanation=L(
            novice=(
                "A picture is a stream of numbers: every pixel, three "
                "colours, many times a second. On the 40-inch panel that is "
                "about 40 billion bits a second at full colour depth. A "
                "DisplayPort 1.4 cable carries about 26 billion. So that "
                "picture cannot travel on it as it is; it has to be "
                "squeezed (Display Stream Compression) or sent fewer times "
                "a second. Dell's page says its DisplayPort input uses that "
                "compression at this mode. For the other inputs Dell does "
                "not say, and the simulator does not guess."
            ),
            standard=(
                "Active pixels × refresh × bits per colour × 3 is the raw "
                "rate: 5120 × 2160 × 120 Hz is 39.81 Gb/s at 10 bits and "
                "31.85 Gb/s at 8, before blanking. DisplayPort 1.4 carries "
                "25.92 Gb/s after 8b/10b coding, so the mode needs "
                "compression there, and Dell lists DSC on that input. "
                "HDMI 2.1 FRL carries 42.67 Gb/s after 16b/18b, above the "
                "raw rate before blanking; Dell does not say whether it "
                "compresses."
            ),
            expert=(
                "5120·2160·120·30 = 39.81 Gb/s; ·24 = 31.85. DP1.4 HBR3 "
                "25.92 (DSC per Dell); HDMI FRL 42.67 (Dell silent). "
                "Active only, no blanking."
            ),
        ),
    ),
    Explain(
        id="auto-brightness",
        title="Auto Brightness",
        equation="b = f_range(lux); b_t = b_t−1 + (f − b_t−1) · Δt / (τ + Δt)",
        inputs=["room light (lux)", "range level", "sensor time constant"],
        explanation=L(
            novice=(
                "With Auto Brightness on, the light sensor, not you, picks "
                "the brightness: dim in a dark room, full by a sunny "
                "window. It follows the room slowly on purpose, so a "
                "passing cloud does not make the screen flicker. Dell does "
                "not publish the curve, so the one here is the simulator's "
                "own guess."
            ),
            standard=(
                "The sensor maps room lux to a brightness target per range "
                "level (Mid: 0 lux → 20%, 100 → 35%, 300 → 55%, 500 → 70%, "
                "1,000 → 100%; Low and High 15 points down and up) and "
                "follows it with a 2 s first-order lag. Every point and the "
                "lag are estimates: Dell names the feature and its range "
                "levels but publishes no curve. Auto Color Temp changes "
                "the white point, not the watts, and is left out."
            ),
            expert=(
                "Piecewise-linear f(lux), Low/High = Mid ∓ 15 pt, clamp "
                "0–100; backward-Euler lag τ = 2 s. All estimates."
            ),
        ),
    ),
    Explain(
        id="ambient-contrast",
        title="Contrast you see",
        equation="C_seen = (L_w + L_r) / (L_w / C + L_r),  L_r = R × E / π",
        inputs=["white luminance (nits)", "native contrast",
                "room light (lux)", "screen reflectance (estimate)"],
        explanation=L(
            novice=(
                "A monitor's contrast figure compares its white with its "
                "black in a dark room. In a lit room the screen's surface "
                "scatters some of the room's light back at you, and it "
                "does so everywhere, over the black parts too. Add the "
                "same small glow to white and to black and the white "
                "barely changes, but the black can become several times "
                "brighter, so the contrast you see drops. The brighter "
                "the room, the less the monitor's own black matters. How "
                "much light the screen scatters is the simulator's guess "
                "(1%), because Dell does not list it."
            ),
            standard=(
                "The room adds the same reflected luminance, L_r = R × E "
                "/ π, to white and to black. Dell lists 350 nits and "
                "2,000:1 for the U2724D, so the panel's own black is "
                "0.175 nits; at 300 lux and R = 1% the room adds 0.955 "
                "nits and the contrast seen is 310.6:1. The advantage "
                "over a lower-contrast panel is half gone where L_r "
                "equals the panel's own black (55 lux here). R is an "
                "estimate, shown with a 0.5% to 2% band; white is taken "
                "as proportional to the brightness setting, which is also "
                "the model's assumption. The 1/π is the Lambertian "
                "relation for scattered light. A lamp's mirror image on "
                "the screen (specular glare) is not modelled."
            ),
            expert=(
                "Lambertian diffuse term only: L_r = R_d·E/π added to "
                "L_w and L_w/C. R_d = 1% est. (band 0.5–2%); L_w ∝ "
                "brightness (assumed). Half-advantage at L_r = L_w/C. No "
                "specular term."
            ),
        ),
    ),
    Explain(
        id="viewing-angle",
        title="Edge viewing angle and contrast",
        equation="tan φ = k sin θ / (1 − k cos θ),  k = 1 − d/R,  θ = s/R;  "
                 "CR(φ) = CR0 / (1 + (φ/φh)²)",
        inputs=["screen width along the curve (mm)", "curve radius (mm)",
                "seat distance (cm)", "native contrast",
                "half-contrast angle φh (estimate)"],
        explanation=L(
            novice=(
                "Hold a sheet of paper flat in front of you and look at "
                "its edge: you see it at a slant. Bend the sheet towards "
                "you and the edge turns to face you. A curved monitor does "
                "the same. The first formula says how slanted the edge "
                "looks, from the screen's width, how tightly it is bent "
                "and how far away you sit. That part is exact. The second "
                "says how much contrast is left at that slant. That part "
                "is the simulator's guess: it starts at Dell's 3,000 to 1 "
                "straight on and halves by 25 degrees. Dell does not "
                "publish the real curve."
            ),
            plain=(
                "The edge of a wide screen is seen at an angle. Curving "
                "the screen turns the edge towards the viewer and makes "
                "that angle smaller. The first formula gives the angle "
                "from the width, the radius of the curve and the seat "
                "distance; it is exact, and it gives zero when you sit at "
                "the radius. The second turns the angle into a contrast. "
                "It is an estimate with one chosen number, the angle at "
                "which half the contrast is left (25 degrees for this VA "
                "panel, 50 for the IPS comparison)."
            ),
            standard=(
                "A point s along an arc of radius R sits at θ = s/R, and "
                "its normal points at the centre of curvature. From d on "
                "the axis the angle off that normal is atan(k sin θ ÷ "
                "(1 − k cos θ)) with k = 1 − d/R; it is zero at d = R and "
                "tends to the flat panel's atan(s/d) as R grows. For the "
                "S3425DW (797 mm, 1800R) at 70 cm that is 18.39° at the "
                "edge against 29.66° flat. Contrast is then modelled as "
                "CR0 ÷ (1 + (φ/φh)²): 3,000:1 from Dell, φh = 25° an "
                "estimate, giving 1,947:1 against 1,246:1. These are "
                "dark-room figures; room light lowers them further, as "
                "the 'Contrast you see' entry describes."
            ),
            technical=(
                "Exact part: P = (R sin θ, R(1 − cos θ)), n = (−sin θ, "
                "cos θ), eye (0, d); n × PE = (R − d) sin θ, n · PE = R − "
                "(R − d) cos θ. Estimate part: a one-parameter Lorentzian "
                "in φ, isotropic, with φh = 25° (VA) and 50° (IPS) "
                "unsourced. It leaves about 219:1 at 89°, consistent with "
                "a 178° viewing-angle claim under the 10:1 convention. "
                "Not modelled: azimuth dependence, gamma shift, room "
                "light at the edge."
            ),
            expert=(
                "φ = atan(k sin θ/(1 − k cos θ)), k = 1 − d/R; φ ≡ 0 at "
                "d = R. CR = CR0/(1 + (φ/φh)²), φh 25° VA / 50° IPS, both "
                "est. Isotropic, dark room, no gamma shift."
            ),
        ),
    ),
]
