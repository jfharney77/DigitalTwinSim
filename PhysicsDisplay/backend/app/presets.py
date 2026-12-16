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
]
