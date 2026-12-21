"""Presets and the teaching layer — backend data.

Config presets, guided scenarios (scripted walkthroughs that set the
scenario and narrate what to watch), and Explain-mode entries (the
equation behind each key readout, with placeholders the frontend
substitutes with live values). Explain and scenario prose carries
reading levels — the natural authoring surface in a twin whose trace
states are numbers rather than sentences.
"""

from __future__ import annotations

from .leveling import L
from .models import (
    FeedBreaker,
    ConfigPreset,
    Environment,
    Explain,
    GeneratorConfig,
    GuidedScenario,
    PowerOnProfile,
    RackConfig,
    RackLoad,
    Scenario,
    SimEvent,
)


def _loads(*specs: tuple[str, float, str]) -> list[RackLoad]:
    """Eight slots; unspecified slots are 0 W empties on phase C."""
    out = [RackLoad(label=lbl, power_w=w, phase=p) for lbl, w, p in specs]  # type: ignore[arg-type]
    while len(out) < 8:
        out.append(RackLoad(label=f"Empty {len(out) + 1}", power_w=0, phase="C"))
    return out


# --- Config presets ---------------------------------------------------------

BALANCED = RackConfig(
    loads=_loads(
        ("Web 1", 300, "A"), ("Web 2", 300, "B"), ("DB 1", 400, "C"),
        ("DB 2", 400, "A"), ("App 1", 300, "B"), ("App 2", 300, "C"),
    ),
    breaker_amps=16, ups_chemistry="vrla", ups_nameplate_wh=2000,
    ups_age_years=1,
)

LOPSIDED = RackConfig(
    loads=_loads(
        ("Web 1", 300, "A"), ("Web 2", 300, "A"), ("DB 1", 400, "A"),
        ("DB 2", 400, "A"), ("App 1", 300, "A"), ("App 2", 300, "A"),
    ),
    breaker_amps=16, ups_chemistry="vrla", ups_nameplate_wh=2000,
    ups_age_years=1,
)

OLD_BATTERIES = RackConfig(
    loads=_loads(
        ("Web 1", 300, "A"), ("Web 2", 300, "B"), ("DB 1", 400, "C"),
        ("DB 2", 400, "A"), ("App 1", 300, "B"), ("App 2", 300, "C"),
    ),
    breaker_amps=16, ups_chemistry="vrla", ups_nameplate_wh=500,
    ups_age_years=4,
)

HEAVY_PHASE = RackConfig(
    loads=_loads(
        ("GPU 1", 800, "A"), ("GPU 2", 800, "A"), ("GPU 3", 800, "A"),
        ("GPU 4", 800, "A"),
    ),
    breaker_amps=16, ups_chemistry="lithium", ups_nameplate_wh=2000,
    ups_age_years=1,
)

LITHIUM_AGED = RackConfig(
    loads=_loads(
        ("Web 1", 300, "A"), ("Web 2", 300, "B"), ("DB 1", 400, "C"),
        ("DB 2", 400, "A"), ("App 1", 300, "B"), ("App 2", 300, "C"),
    ),
    breaker_amps=16, ups_chemistry="lithium", ups_nameplate_wh=500,
    ups_age_years=4,
)

# --- Opt-in physics (DCI-088, DCI-093, DCI-113) ------------------------------

BALANCED_HARMONICS = BALANCED.model_copy(update={"harmonics": "pf-consistent"})

OLD_BATTERIES_KIBAM = OLD_BATTERIES.model_copy(update={
    "battery_model": "kibam",
    # Two failed starts: crank, rest, crank, rest, and the third crank catches
    # at its end, 75 s after the utility failed.
    "generator": GeneratorConfig(fails_first_attempts=2),
})

PULSE_HI_W, PULSE_LO_W, PULSE_HALF_S = 1100, 500, 30

PULSING_GPUS = HEAVY_PHASE.model_copy(update={
    "loads": _loads(
        ("GPU 1", PULSE_HI_W, "A"), ("GPU 2", PULSE_HI_W, "A"),
        ("GPU 3", PULSE_HI_W, "A"), ("GPU 4", PULSE_HI_W, "A"),
    ),
    "breaker_model": "thermal",
    # The job has run for hours: the breaker starts settled at the train's
    # RMS current, 94.8% of rating (15.16 A of 16 A).
    "breaker_preload_pct": 94.8,
})


def _pulse_events(duration_s: int) -> list[SimEvent]:
    """Compute and communication phases: every box steps between 1,100 W and
    500 W every 30 s."""
    out = []
    for k in range(1, duration_s // PULSE_HALF_S):
        w = PULSE_LO_W if k % 2 else PULSE_HI_W
        out += [SimEvent(at_s=PULSE_HALF_S * k, action="set-load", index=i, value=w)
                for i in range(4)]
    return out


CONFIG_PRESETS = [
    ConfigPreset(
        id="balanced", name="Balanced rack", config=BALANCED,
        blurb="Six servers spread 2/2/2 across the phases — the tidy baseline.",
    ),
    ConfigPreset(
        id="lopsided", name="Lopsided rack", config=LOPSIDED,
        blurb="The same six servers, all on phase A — the convenient-outlet rack.",
    ),
    ConfigPreset(
        id="old-batteries", name="4-year-old batteries", config=OLD_BATTERIES,
        blurb="A balanced rack on a small VRLA pack that has quietly aged.",
    ),
    ConfigPreset(
        id="heavy-phase", name="One heavy phase", config=HEAVY_PHASE,
        blurb="Four 800 W GPU boxes on one 16 A feed — 89% of the breaker.",
    ),
]

# --- Guided scenarios ---------------------------------------------------------

GUIDED_SCENARIOS = [
    GuidedScenario(
        id="balance-the-phases",
        title="Balance the phases",
        narration=[
            L(
                novice=(
                    "Every server in this rack was plugged into the same "
                    "electrical feed — phase A — because that outlet strip "
                    "was closest. Nothing is broken: the total power is "
                    "well within what the rack can supply. But watch the "
                    "three bar meters. Phase A is working hard while B and "
                    "C sit empty, which means one breaker carries "
                    "everything and the other two protect nothing. Over "
                    "the next few minutes the servers are moved, one at a "
                    "time, onto the empty feeds. The imbalance number "
                    "falls, the meters even out, and the total never "
                    "changes — moving a load never creates or destroys a "
                    "watt."
                ),
                standard=(
                    "Six servers, all on phase A. At t=120, 150, and 180 s "
                    "loads move to phases B and C. Watch the imbalance "
                    "readout collapse and the per-phase meters converge "
                    "while total PDU input stays flat — conservation "
                    "across the moves is asserted in the tests. Balance "
                    "buys headroom: the same rack now sits three breakers "
                    "wide instead of leaning on one."
                ),
                expert=(
                    "All-on-A → staged moves to B/C at t=120/150/180. "
                    "Imbalance → ~0, ΣP constant. Headroom per breaker "
                    "triples; nothing else changes."
                ),
            ),
        ],
        question=(
            "After the last move, how many watts of headroom does phase A "
            "have that it lacked at t=0?"
        ),
        scenario=Scenario(
            config=LOPSIDED, environment=Environment(), duration_s=600,
            events=[
                SimEvent(at_s=120, action="move-load", index=1, phase="B"),
                SimEvent(at_s=120, action="move-load", index=2, phase="C"),
                SimEvent(at_s=150, action="move-load", index=4, phase="B"),
                SimEvent(at_s=180, action="move-load", index=5, phase="C"),
            ],
        ),
    ),
    GuidedScenario(
        id="old-batteries",
        title="The 4-year-old batteries",
        narration=[
            L(
                novice=(
                    "The building power fails one minute in. The UPS "
                    "display has been promising about fifteen minutes of "
                    "battery — plenty of time for a graceful shutdown. "
                    "But the batteries are four years old, and lead-acid "
                    "batteries quietly lose capacity every year they sit "
                    "on the shelf. The display never noticed, because a "
                    "prediction based on the battery's original size "
                    "cannot see fade. Watch the two runtime numbers: the "
                    "promised one and the real one. The rack goes dark "
                    "when the real one runs out — a quarter earlier than "
                    "promised. This is the classic outage post-mortem, "
                    "simulated."
                ),
                standard=(
                    "Utility fails at t=60. The front panel predicts "
                    "runtime from nameplate watt-hours; the engine "
                    "discharges the faded pack (VRLA, 4 years at 25 °C "
                    "→ 76% of nameplate under the fade model). The rack "
                    "goes dark at roughly three-quarters of the promised "
                    "runtime — the ratio between the two numbers is "
                    "exactly the capacity fraction, and the acceptance "
                    "test asserts it."
                ),
                expert=(
                    "Fail at t=60. Panel predicts from nameplate; engine "
                    "discharges 0.76 × nameplate (VRLA, 4 y, 25 °C). "
                    "Actual/predicted = capacity fraction. Dark at ~76% "
                    "of promise."
                ),
            ),
        ],
        question=(
            "The prediction missed by what fraction — and what single "
            "measurement, which the next scenario runs, would have "
            "corrected it?"
        ),
        scenario=Scenario(
            config=OLD_BATTERIES, environment=Environment(), duration_s=900,
            events=[SimEvent(at_s=60, action="utility-fail")],
        ),
    ),
    GuidedScenario(
        id="self-test-truth",
        title="The self-test that told the truth",
        narration=[
            L(
                novice=(
                    "Same rack, same tired four-year-old batteries — but "
                    "this time the UPS runs its periodic self-test before "
                    "anything goes wrong. A self-test briefly runs the "
                    "rack from the battery and measures what the battery "
                    "actually delivers. The moment it finishes, the "
                    "runtime prediction drops to the honest number. When "
                    "the building power fails a minute later, the display "
                    "and reality agree: less time than you would like, "
                    "but no surprise. The battery is just as faded as in "
                    "the previous scenario — the only thing that changed "
                    "is that somebody measured."
                ),
                standard=(
                    "Identical to the previous scenario, plus a self-test "
                    "at t=30. The test transfers to battery for ten "
                    "seconds, measures capacity at 76% of nameplate, and "
                    "corrects the prediction — so when the utility fails "
                    "at t=60 the predicted and actual runtimes agree. "
                    "The fade did not change; the knowledge did."
                ),
                expert=(
                    "Prior scenario + self-test at t=30. Prediction "
                    "switches to faded Wh; predicted ≈ actual through "
                    "the outage. Measurement, not maintenance."
                ),
            ),
        ],
        question=(
            "The battery is equally faded in both scenarios — what, "
            "precisely, did the self-test change?"
        ),
        scenario=Scenario(
            config=OLD_BATTERIES, environment=Environment(), duration_s=900,
            events=[
                SimEvent(at_s=30, action="self-test"),
                SimEvent(at_s=60, action="utility-fail"),
            ],
        ),
    ),
    GuidedScenario(
        id="breaker-math",
        title="Breaker math",
        narration=[
            L(
                novice=(
                    "Four GPU servers share one 16-amp feed, drawing "
                    "about 89% of what the breaker allows. The validation "
                    "panel is already unhappy: the electrical code says a "
                    "circuit loaded continuously should stay under 80%. "
                    "Two minutes in, the servers start a training job and "
                    "their draw rises past the breaker's rating. Nothing "
                    "happens immediately — breakers tolerate brief "
                    "overloads — but heat accumulates inside the breaker "
                    "on a curve, and about a minute later it trips. Every "
                    "server on the phase goes dark at once. The breaker "
                    "did its job; the planning failed weeks earlier."
                ),
                standard=(
                    "Four 800 W boxes on one 16 A phase: 89% of rating — "
                    "past the NEC 80% continuous line, so the panel warns "
                    "at t=0. At t=120 the loads step to 1,200 W each "
                    "(133% of rating). The simplified I²t curve "
                    "accumulates (overload²−1) per second and trips "
                    "roughly 80 seconds later, dropping the whole phase. "
                    "Warn, don't block — then simulate the consequence."
                ),
                expert=(
                    "4×800 W on A (89% of 16 A) → warn. t=120: 4×1,200 W "
                    "(133%). I²t: (1.33²−1)·t ≥ 60 → trip ≈ t+78 s. "
                    "Phase dark; B/C untouched."
                ),
            ),
        ],
        question=(
            "Reading the trip curve backwards: at 110% of rating, roughly "
            "how long would the breaker have held?"
        ),
        scenario=Scenario(
            config=HEAVY_PHASE, environment=Environment(), duration_s=600,
            events=[
                SimEvent(at_s=120, action="set-load", index=0, value=1200),
                SimEvent(at_s=120, action="set-load", index=1, value=1200),
                SimEvent(at_s=120, action="set-load", index=2, value=1200),
                SimEvent(at_s=120, action="set-load", index=3, value=1200),
            ],
        ),
    ),
    GuidedScenario(
        id="chemistry-choice",
        title="Lithium ages differently",
        narration=[
            L(
                novice=(
                    "This is the four-year-old-battery outage again, with "
                    "one change: the battery is lithium instead of "
                    "lead-acid. Four years of aging cost this pack only a "
                    "small slice of its capacity, so the optimistic "
                    "display and the honest battery nearly agree, and the "
                    "rack rides out most of the promised time. Lead-acid "
                    "is cheaper on the day you buy it; lithium is often "
                    "cheaper over the years you own it — and this "
                    "difference in how they age is most of the reason."
                ),
                standard=(
                    "The old-batteries scenario re-run on lithium: 4 "
                    "years at 25 °C costs ~8% under the fade model "
                    "(versus 24% for VRLA), so predicted and actual "
                    "runtime nearly coincide without any self-test. Flip "
                    "the room to 35 °C and re-run both chemistries: VRLA "
                    "aging doubles; lithium barely notices."
                ),
                expert=(
                    "Same outage, Li pack: 4 y → ~0.92 capacity vs "
                    "VRLA's 0.76. Temp doubling 20 °C vs 10 °C. "
                    "Prediction error shrinks to noise."
                ),
            ),
        ],
        question=(
            "At a 35 °C room, what capacity fraction does the fade model "
            "give each chemistry after the same four years?"
        ),
        scenario=Scenario(
            config=LITHIUM_AGED, environment=Environment(), duration_s=900,
            events=[SimEvent(at_s=60, action="utility-fail")],
        ),
    ),
    GuidedScenario(
        id="plan-the-moves",
        title="Plan the moves",
        narration=[
            L(
                novice=(
                    "Six servers are plugged into one feed, phase A, and the "
                    "other two feeds are empty. Nothing is overloaded, so no "
                    "alarm will ever tell you to fix it. The cost is hidden "
                    "in the shared return wire, the neutral, which carries "
                    "8.87 amps because nothing on B or C cancels what A "
                    "sends back. Open the panel called Plan the moves. It "
                    "has tried every way of plugging these servers into the "
                    "three feeds and lists the best result for one move, "
                    "two moves, and so on. Press Apply on the two-move row "
                    "and watch the neutral fall to 3.55 amps. The panel then "
                    "plans again from where the rack now stands; apply its "
                    "last row and the neutral falls to 0.44 amps, four "
                    "moves in all. Each move is a server unplugged and "
                    "plugged in again, so the question is always how many "
                    "moves the improvement is worth."
                ),
                standard=(
                    "Six servers, all on phase A, and no scripted moves this "
                    "time. Open Plan the moves: the planner has searched "
                    "every assignment of the eight slots and lists the "
                    "smallest neutral current reachable in one, two, three "
                    "and four moves. Apply the two-move rung and the "
                    "neutral drops from 8.87 A to 3.55 A. The panel replans "
                    "from the new layout; apply its last rung and the "
                    "neutral reaches 0.44 A, four moves in total. A fifth "
                    "move buys nothing."
                ),
                expert=(
                    "All-on-A, no scripted moves. Exhaustive search over "
                    "3^8 assignments; frontier 8.87 / 6.40 / 3.55 / 1.93 / "
                    "0.44 A at 0 to 4 moves. Apply rung 2, replan, apply "
                    "the last rung."
                ),
            ),
        ],
        question=(
            "The four-move plan leaves 700, 700 and 600 W on the three "
            "phases. Why can no fifth move bring the neutral below 0.44 A?"
        ),
        scenario=Scenario(
            config=LOPSIDED, environment=Environment(), duration_s=600,
            events=[],
        ),
    ),
]

GUIDED_SCENARIOS += [
    GuidedScenario(
        id="the-neutral-that-should-be-zero",
        title="The neutral that should be zero",
        narration=[
            L(
                novice=(
                    "This is the tidy rack: 700, 600 and 700 watts on the three "
                    "feeds. The shared return wire, the neutral, should carry "
                    "almost nothing, and the usual calculation agrees: 0.44 amps. "
                    "But server power supplies do not draw a smooth current. "
                    "They take it in short gulps, and a gulping current carries "
                    "small extra currents at three, five, seven times the mains "
                    "frequency. Most of these cancel in the neutral the way the "
                    "main current does. The ones at three, nine, fifteen times "
                    "the frequency do not: on all three feeds they rise and fall "
                    "together, so they pile up. With harmonics turned on, the "
                    "neutral reads 1.545 amps, three and a half times the usual "
                    "number. The twin invented nothing to get there: its own "
                    "power factor of 0.98 already says the current is about 20% "
                    "distorted."
                ),
                standard=(
                    "The Balanced rack (700 / 600 / 700 W) with harmonics on, "
                    "using the profile the twin's own power factor implies: PF "
                    "0.98 with a displacement factor of 1 means 20.3% current "
                    "THD, spread over the orders in IEC 61000-3-2 Class D's "
                    "proportions. Phase amps are unchanged (3.11 A on A). Compare "
                    "the two neutral readouts: the fundamental phasor sum is "
                    "0.44 A, and the true RMS is 1.545 A, of which 1.48 A is "
                    "triplen (3rd, 9th, 15th...). Triplens are in phase on all "
                    "three phases and add; every other order cancels when the "
                    "phases are balanced. A spectrum at the Class D limit would "
                    "put about 1.7 x a phase current on the neutral."
                ),
                expert=(
                    "Balanced rack, harmonics pf-consistent (THD 20.3%, K 2.07). "
                    "I_N fundamental 0.44 A, RMS 1.545 A, triplen 1.48 A; "
                    "I_N/I_ph 0.50. Triplens add (3·I_h balanced), the rest "
                    "cancel; narrow pulses give √3."
                ),
            ),
        ],
        question=(
            "If every phase carried exactly 600 W, what would the fundamental "
            "neutral read, and why would the RMS neutral not be zero?"
        ),
        scenario=Scenario(
            config=BALANCED_HARMONICS, environment=Environment(), duration_s=300,
            events=[],
        ),
    ),
    GuidedScenario(
        id="will-it-last-until-the-generator",
        title="Will it last until the generator?",
        narration=[
            L(
                novice=(
                    "The four-year-old batteries again, with two changes. The "
                    "battery now behaves like a real lead-acid battery: drawing "
                    "it hard leaves charge stranded inside it, and its voltage "
                    "sags under load, so it needs more current as it empties. "
                    "And there is a standby generator, which fails to start "
                    "twice and catches on its third try, 75 seconds after the "
                    "power goes out. The front panel promises 13.9 minutes. The "
                    "simple model says 10.6. The battery model says 4.4. Is "
                    "4.4 minutes enough to cover the generator's 75 seconds and "
                    "the few seconds it takes to hand over? Watch the battery "
                    "panel's voltage fall and its current climb until the "
                    "generator takes the load."
                ),
                standard=(
                    "Old batteries (500 Wh VRLA, 4 years, 2,000 W) on the "
                    "kinetic battery model, with a generator that fails twice "
                    "and is ready on the third crank at 75 s. The front panel "
                    "predicts 13.9 min; the linear model on the faded pack, "
                    "10.6 min; the two-well model with resistance, 4.43 min, "
                    "because at this rate only the available well's charge is "
                    "reachable and the cell starts at 1.96 V under load. The "
                    "generator needs 79.5 s (75 s, a 2 s transfer and half of "
                    "a 5 s walk-in), so the margin is 186.5 s: it holds, with "
                    "less than half the time the linear model promised."
                ),
                expert=(
                    "Old batteries, kibam, generator fails ×2 (ready at 75 s). "
                    "Panel 13.9 min, linear 10.6, kibam 4.43. Demand 79.5 s; "
                    "margin +186.5 s. Collapse limit E²/4R·n·η ≈ 6.2 kW."
                ),
            ),
        ],
        question=(
            "The generator locks out if its third crank also fails. How long "
            "does this rack then stay up, and what would buy more time: a "
            "bigger pack or a lighter load?"
        ),
        scenario=Scenario(
            config=OLD_BATTERIES_KIBAM, environment=Environment(), duration_s=600,
            events=[SimEvent(at_s=60, action="utility-fail")],
        ),
    ),
    GuidedScenario(
        id="pulsing-gpus",
        title="Pulsing GPUs",
        narration=[
            L(
                novice=(
                    "Four GPU servers share one 16-amp feed, and their training "
                    "job pulses: half a minute of heavy computing at 1,100 watts "
                    "each, half a minute of waiting on the network at 500. A "
                    "power meter that averages over a minute reads 89% of the "
                    "breaker's rating. But a breaker trips on heat, and heat "
                    "grows with the square of the current, so the high half-"
                    "minutes count for more than the low ones take away. The "
                    "number that measures heat is called the RMS current, and "
                    "here it is 95%. Watch the breaker's thermometer swing with "
                    "the pulses and never settle. The planning rule says stay "
                    "under 80%: the meter says this feed is 9 points over, the "
                    "RMS says 15."
                ),
                standard=(
                    "HEAVY_PHASE's four boxes on 16 A, pulsing 1,100 / 500 W, "
                    "30 s / 30 s, on the two-body breaker (settled at the start, "
                    "as if the job had run for hours). The 60-second mean is "
                    "14.20 A (89% of rating); the 60-second RMS is 15.16 A "
                    "(95%). The breaker heats on I², so the RMS is what it sees: "
                    "its combined rise peaks near 0.99 against a steady 89% "
                    "load's 0.79, with a trip line at 1.69 (k = 1.3). It holds, "
                    "but by the planning rule the feed is 15 points over 80%, "
                    "not the 9 the meter shows."
                ),
                expert=(
                    "1,100/500 W × 4 on 16 A, 30/30 s, thermal breaker. Mean "
                    "14.20 A (89%), RMS 15.16 A (95%). θ peak ≈ 0.99 vs k² 1.69; "
                    "steady 89% gives 0.79. Apply 80% to RMS."
                ),
            ),
        ],
        question=(
            "Which number should the 80% rule use, the meter's mean or the RMS "
            "current, and how far over the line is this feed by each?"
        ),
        scenario=Scenario(
            config=PULSING_GPUS, environment=Environment(), duration_s=1200,
            events=_pulse_events(1200),
        ),
    ),
]

# --- Two PDUs (TI-046) --------------------------------------------------------

#: 1,127 W a server: 2,254 W a PDU is 10.0 A, 62.5% of 16 A, and the survivor
#: carries exactly 20.0 A, 125%.
SECOND_FEED_W = 1127

SECOND_FEED = RackConfig(
    loads=_loads(*((f"GPU {i}", SECOND_FEED_W, "A") for i in range(1, 5))),
    breaker_amps=16, ups_chemistry="lithium", ups_nameplate_wh=2000,
    ups_age_years=1, second_feed=True,
)

GUIDED_SCENARIOS += [
    GuidedScenario(
        id="the-second-feed-is-not-spare",
        title="The second feed is not spare",
        narration=[
            L(
                novice=(
                    "This rack has two power strips, called PDU A and PDU B, "
                    "and each of the four GPU servers has a power cord in "
                    "both. While both work, each strip carries half: its "
                    "breaker (the safety switch) sits at 62%, well under the "
                    "80% planning rule, and everything looks healthy. One "
                    "minute in, PDU B loses its power. Nothing goes off: the "
                    "servers take everything from PDU A instead. But PDU A "
                    "now carries both halves, 125% of what its breaker is "
                    "rated for. A breaker tolerates that for a while. About "
                    "107 seconds later it opens, and all four servers are "
                    "dark although they had two cords each. The number to "
                    "watch before anything fails is the pale part of each "
                    "bar: what that feed would carry if the other one died "
                    "now. To survive losing either strip, each may be loaded "
                    "to only 40%."
                ),
                standard=(
                    "Four dual-corded 1,127 W servers on phase A, split "
                    "across PDU A and PDU B: 2,254 W each, 62.5% of a 16 A "
                    "breaker. failoverPct already reads 125% on both. At "
                    "t=60 PDU B loses its supply, PDU A takes 4,508 W, and "
                    "the I²t curve accumulates 1.25² − 1 = 0.5625 a second: "
                    "it reaches 60 on the 107th second (t=166) and the rack's "
                    "second path is gone too. The 80% rule with two feeds is "
                    "40% per feed. The UPS backs PDU A only, so a utility "
                    "failure here would do the same to PDU B and hand the "
                    "battery the whole load."
                ),
                expert=(
                    "4×1,127 W 2-cord on phase A, two 16 A PDUs: 62.5% each, "
                    "failover 125%. fail-feed B at t=60; I²t 0.5625/s → trip "
                    "at t=166, both paths dead. Plan ≤40%/feed."
                ),
            ),
        ],
        question=(
            "Open Plan the moves. Keeping every server on its phase, how many "
            "must leave the rack? Why can re-plugging two of them to other "
            "phases save all four?"
        ),
        scenario=Scenario(
            config=SECOND_FEED, environment=Environment(), duration_s=300,
            events=[SimEvent(at_s=60, action="fail-feed", feed="B")],
        ),
    ),
]

# --- Explain-mode entries -------------------------------------------------------

# --- DCI-389: which breaker opens on a short ---------------------------------
SHORT_C32 = BALANCED.model_copy(update={"feed_breaker": FeedBreaker(curve="C", amps=32)})
SHORT_D63 = BALANCED.model_copy(update={"feed_breaker": FeedBreaker(curve="D", amps=63)})

GUIDED_SCENARIOS += [
    GuidedScenario(
        id="short-in-a-cord",
        title="A short in one cord",
        narration=[
            L(
                novice=(
                    "This rack has two layers of breakers. Each of the "
                    "three phases in the power strip has its own 16-amp "
                    "breaker, and one bigger 32-amp breaker upstream feeds "
                    "the whole strip. One minute in, the power cord of the "
                    "server called Web 1 is damaged and its two wires "
                    "touch. That is a short circuit: about 590 amps tries "
                    "to flow, dozens of times what the cord normally "
                    "carries. You would hope only the small breaker for "
                    "that phase opens, so the other servers stay on. But a "
                    "breaker's fast trip works by current alone, and 590 "
                    "amps is far above the level at which the big breaker "
                    "is certain to trip too. Both open, and every server "
                    "on the strip goes dark because of one cord."
                ),
                standard=(
                    "Each phase has a C16 breaker in the PDU, and a C32 "
                    "breaker feeds the PDU. At t=60 Web 1's cord shorts. "
                    "The fault current is 230 V over the loop: 0.35 Ω of "
                    "source plus 3 m of 2.5 mm² copper out and back, about "
                    "588 A (the source and cable figures are estimates). A "
                    "C-curve breaker may trip instantly from 5 times its "
                    "rating and is sure to from 10 times: 80 to 160 A for "
                    "the C16, 160 to 320 A for the C32. 588 A is above "
                    "both bands, so both open. The C32's poles are linked, "
                    "so the whole PDU goes dark, not one phase. The pair is "
                    "selective only below 160 A."
                ),
                expert=(
                    "C16 under C32, short at t=60. I_f = 230/(0.35 + "
                    "0.041) ≈ 588 A (estimated loop). Bands 80 to 160 A "
                    "and 160 to 320 A: both sure. Current selectivity "
                    "limit 160 A; the PDU drops."
                ),
            ),
        ],
        question=(
            "Raise the source impedance and watch the needle: how weak "
            "does the source have to be before the 32-amp breaker stays "
            "closed?"
        ),
        scenario=Scenario(
            config=SHORT_C32, environment=Environment(), duration_s=180,
            events=[SimEvent(at_s=60, action="short", index=0)],
        ),
    ),
    GuidedScenario(
        id="selective-feed",
        title="A feed that waits",
        narration=[
            L(
                novice=(
                    "The same rack and the same damaged cord, with one "
                    "change: the breaker feeding the power strip is now a "
                    "63-amp one of a slower-reacting type, called a D "
                    "curve. Its fast trip does not act below 630 amps. The "
                    "short draws about 590 amps, just under that. So the "
                    "small 16-amp breaker opens on its own and the big one "
                    "waits. The two servers on that phase go dark and the "
                    "other four keep running. The margin is small, about "
                    "40 amps, and it rests on estimates of the wiring. A "
                    "slightly stronger supply would push the short past "
                    "630 amps, and then the big breaker might open after "
                    "all."
                ),
                standard=(
                    "Same short, with a D63 feeding the PDU. A D curve may "
                    "trip instantly from 10 times its rating, so the feed's "
                    "band starts at 630 A. The fault is about 588 A, below "
                    "it by 42 A, so only the C16 opens: phase A is dark and "
                    "B and C carry on. This is current selectivity, read "
                    "from the bands alone. The margin depends on the "
                    "estimated loop: a source of 0.32 Ω in place of 0.35 "
                    "puts the fault inside the D63's band, where it may "
                    "open, and the twin then plays the worse case. A "
                    "maker's selectivity table could give a better limit; "
                    "none was read."
                ),
                expert=(
                    "C16 under D63: limit 10 × 63 = 630 A, fault ≈ 588 A, "
                    "selective by 42 A on an estimated loop. Bands only; "
                    "no energy selectivity claimed."
                ),
            ),
        ],
        question=(
            "Lower the source impedance until the needle enters the feed's "
            "band. What does the twin do with a breaker that only may trip?"
        ),
        scenario=Scenario(
            config=SHORT_D63, environment=Environment(), duration_s=180,
            events=[SimEvent(at_s=60, action="short", index=0)],
        ),
    ),
]

# --- DCI-300: the restore, not the outage ------------------------------------

# Every supply at the defaults: Dell's 25 A for 10 ms or less, and the twin's
# estimated boot draw (1.3 times steady for 90 s).
_BOOT = PowerOnProfile()

RESTORE_ALL_AT_ONCE = RackConfig(
    loads=[
        RackLoad(label=lbl, power_w=w, phase=ph, power_on=_BOOT)  # type: ignore[arg-type]
        for lbl, w, ph in (
            ("Switch 1", 150, "A"), ("Storage 1", 400, "A"), ("Web 1", 300, "A"),
            ("Web 2", 300, "A"), ("App 1", 300, "A"), ("DB 1", 400, "B"),
            ("DB 2", 400, "B"), ("App 2", 300, "B"),
        )
    ],
    breaker_amps=16, ups_chemistry="vrla", ups_nameplate_wh=500,
    ups_age_years=4, start_charge_pct=30,
)

RESTORE_STAGGERED = RESTORE_ALL_AT_ONCE.model_copy(update={"restart_plan": "staggered"})

_RESTORE_EVENTS = [
    SimEvent(at_s=30, action="utility-fail"),
    SimEvent(at_s=240, action="utility-restore"),
]

GUIDED_SCENARIOS += [
    GuidedScenario(
        id="the-restore-not-the-outage",
        title="The restore, not the outage",
        narration=[
            L(
                novice=(
                    "This rack loses mains power half a minute in. Its "
                    "small, old battery carries it for about two and a half "
                    "minutes and then runs out, so every server switches "
                    "off. Nothing trips: the breakers have had an easy "
                    "time. The trouble comes at four minutes, when the "
                    "power returns. A server's power supply takes a large "
                    "gulp of current for a hundredth of a second when it is "
                    "first connected, up to 25 amps by Dell's figure. Five "
                    "supplies share phase A, and all five gulp in the same "
                    "instant: as much as 125 amps. The breaker on that "
                    "phase opens instantly at 80 amps. So phase A trips at "
                    "the moment power comes back, and its five machines "
                    "stay dark until someone walks over and resets it. "
                    "Phase B has three supplies, 75 amps, and just holds."
                ),
                plain=(
                    "Mains power fails at 30 seconds and the old battery "
                    "is empty at about 3 minutes, so the rack goes dark "
                    "with every breaker still closed. Power returns at 4 "
                    "minutes and every outlet comes on together. Each "
                    "power supply can draw up to 25 amps for 10 "
                    "milliseconds while it charges (Dell's figure for one "
                    "supply). Phase A has five supplies, so up to 125 "
                    "amps in one instant, and its 16-amp breaker trips "
                    "instantly at 80. Phase B has three, 75 amps, and "
                    "stays on. The outage tripped nothing. The restore "
                    "tripped a phase."
                ),
                standard=(
                    "Utility fails at t=30, the faded pack is flat at "
                    "t=181 and the rack goes dark with no breaker open. "
                    "Utility returns at t=240 and all eight outlets switch "
                    "on together. Each supply's input capacitors charge in "
                    "the same half-cycle: Dell prints up to 25 A per power "
                    "supply for 10 ms or less. Phase A carries five "
                    "supplies, 125 A coincident, against the C16's instant "
                    "trip at 5 × 16 = 80 A (the low end of the C band, the "
                    "twin's estimate). It trips at the restore instant. "
                    "Phase B's three supplies reach 75 A and hold. The "
                    "thermal release never sees a 10 ms event; the "
                    "magnetic one decides. The survivors then boot at 1.3 "
                    "times their steady draw for 90 s (estimates)."
                ),
                technical=(
                    "Fail t=30, flat t=181, restore t=240 with zero outlet "
                    "delay. Coincident inrush is the sum of the supplies' "
                    "ceilings: 5 × 25 A = 125 A on phase A, 3 × 25 A = 75 A "
                    "on B, against I_mag = 80 A. A opens magnetically; B "
                    "holds by 5 A. Boot plateau 1.3 × for 90 s on B: "
                    "1,430 W, 40% of rating, nowhere near the I²t line. "
                    "The 25 A ceiling is Dell's; the 5 × threshold and the "
                    "boot figures are estimates."
                ),
                expert=(
                    "Cold restore, no sequencing: ΣI_pk 125 A on A against "
                    "80 A instant trip, 75 A on B. A opens at t=240; B "
                    "boots at 1.3 × for 90 s. Inrush 25 A/10 ms per supply "
                    "(Dell); the rest estimated."
                ),
            ),
        ],
        question=(
            "Phase B held with three supplies. How many may start together "
            "if the planner wants a quarter of margin under the 80 A trip?"
        ),
        scenario=Scenario(
            config=RESTORE_ALL_AT_ONCE, environment=Environment(),
            duration_s=420, events=_RESTORE_EVENTS,
        ),
    ),
    GuidedScenario(
        id="staggered-restore",
        title="Two seconds of patience",
        narration=[
            L(
                novice=(
                    "The same rack and the same outage, with one change: "
                    "the power strip is told not to switch every outlet on "
                    "at once. APC's switched strips let each outlet wait a "
                    "set time after power returns. The twin works out the "
                    "waits. It allows two supplies to start together on a "
                    "phase, which keeps the gulp of current at 50 amps, "
                    "well under the 80 that trips the breaker. The network "
                    "switch and the storage box go first, since the "
                    "servers need them. One second later two more servers "
                    "start, and one second after that the last. The whole "
                    "rack is switched on two seconds after power returns "
                    "and no breaker trips. Two seconds is the entire cost."
                ),
                plain=(
                    "Same rack, same outage, but the outlets come back in "
                    "groups. The twin allows two supplies per group on a "
                    "phase, one second apart: 50 amps at a time against "
                    "an 80-amp instant trip. The switch and storage start "
                    "first, then the servers. Phase A's five supplies "
                    "take three groups, so the last outlet is on 2 "
                    "seconds after power returns. Nothing trips."
                ),
                standard=(
                    "The restart plan is staggered. The planner takes the "
                    "instant trip, 80 A, a margin of 1.25 and the supply's "
                    "25 A ceiling: k = floor(80 ÷ (1.25 × 25)) = 2 supplies "
                    "per switching instant on a phase. Outlets go in "
                    "groups of two, one second apart, network first, then "
                    "storage, then compute. Phase A's five supplies need "
                    "three groups and finish at +2 s; phase B's three need "
                    "two and finish at +1 s. The largest group draws 50 A. "
                    "No breaker opens, and the boot surge that follows is "
                    "52% of rating on phase A. The per-outlet delay is "
                    "APC's feature; the one-second step and the margin are "
                    "estimates."
                ),
                technical=(
                    "k = floor(I_mag ÷ (m · I_pk)) = floor(80 ÷ 31.25) = 2. "
                    "Groups of two at 1 s: A restores in (ceil(5 ÷ 2) − 1) "
                    "× 1 = 2 s, B in 1 s. Worst group 50 A. Boot plateaux "
                    "overlap almost fully (2 s offset in 90 s), so the "
                    "stagger buys nothing thermally and needs to buy "
                    "nothing: 1,885 W on A is 52% of rating."
                ),
                expert=(
                    "Staggered: k = 2 at m = 1.25, 1 s gap, role order. "
                    "A on at +2 s, B at +1 s, worst group 50 A of 80 A. "
                    "No trip."
                ),
            ),
        ],
        question=(
            "Older supplies are said to draw 55 A each. Set that and read "
            "k: how long does phase A take to come back then?"
        ),
        scenario=Scenario(
            config=RESTORE_STAGGERED, environment=Environment(),
            duration_s=420, events=_RESTORE_EVENTS,
        ),
    ),
]

EXPLAINS = [
    Explain(
        id="phase-current",
        title="Phase current",
        equation="I = P ÷ (V × PF)",
        inputs=["phase watts", "phase voltage", "power factor"],
        explanation=L(
            novice=(
                "Breakers care about current (amps), not power (watts). "
                "To get amps, divide the watts flowing on the phase by "
                "the voltage, times a correction called power factor "
                "that is nearly 1 for modern servers. This is the number "
                "the bar meters compare against the breaker rating."
            ),
            standard=(
                "The breaker trips on current, so every phase meter "
                "converts watts to amps: I = P ÷ (V × PF). Modern server "
                "PSUs with active power-factor correction hold PF near "
                "0.98, so at 230 V each amp carries about 225 W."
            ),
            expert="I = P/(V·PF); PF≈0.98 (active PFC), 230 V L-N.",
        ),
    ),
    Explain(
        id="imbalance",
        title="Phase imbalance",
        equation="imbalance = max|P_phase − avg| ÷ avg × 100",
        inputs=["phase A watts", "phase B watts", "phase C watts"],
        explanation=L(
            novice=(
                "Add the three phases, divide by three to get the "
                "average, and see how far the worst phase strays from "
                "it. Zero means perfectly even; big numbers mean one "
                "feed does the work while the others watch."
            ),
            standard=(
                "Max deviation of any phase from the three-phase "
                "average, as a percentage of that average. High "
                "imbalance wastes breaker headroom — the heaviest phase "
                "hits its limit while capacity idles on the others."
            ),
            expert="max|P_φ − P̄|/P̄. Headroom is per-phase; imbalance strands it.",
        ),
    ),
    Explain(
        id="neutral-current",
        title="Neutral current",
        equation="I_N = √(I_A² + I_B² + I_C² − I_A·I_B − I_B·I_C − I_C·I_A)",
        inputs=["phase A amps", "phase B amps", "phase C amps"],
        explanation=L(
            novice=(
                "The three feeds share one return wire, called the neutral. "
                "The three currents do not flow in step: each one peaks a "
                "third of a cycle after the one before. Draw each current "
                "as an arrow, turn each arrow 120 degrees from the last, "
                "and lay them tip to tail. Three equal arrows close into a "
                "triangle and nothing is left for the neutral to carry. "
                "Unequal arrows leave a gap, and the arrow that closes the "
                "gap is the neutral current. With only one feed loaded, the "
                "neutral carries that feed's whole current. Three limits "
                "apply. This is the mains-frequency current only. Real "
                "power supplies also draw small currents at three times "
                "that frequency, which add up in the neutral and do not "
                "cancel, and this model leaves them out. And no breaker "
                "watches the neutral here: the wire is sized to carry this "
                "current, so the number is never a trip limit."
            ),
            standard=(
                "On a wye feed the neutral carries the phasor sum of the "
                "three phase currents, which sit 120° apart. Equal currents "
                "sum to zero; unequal ones leave the closing side of the "
                "triangle, and with two phases empty the neutral carries "
                "the whole of the third. Every load here has the same power "
                "factor, so the common lag rotates all three arrows "
                "together and does not change the sum. Limits: this is the "
                "fundamental only. Triplen harmonics from switch-mode "
                "supplies add in the neutral and are left out of this "
                "number; turn harmonics on to see them. The "
                "neutral has no breaker in this twin: the conductor is "
                "sized for the current, not tripped by it."
            ),
            expert=(
                "I_N = |I_A + I_B∠−120° + I_C∠+120°|, one PF for all "
                "loads. Fundamental only; triplen harmonics not modelled. "
                "No neutral breaker: sized for, not tripped by."
            ),
        ),
    ),
    Explain(
        id="breaker-trip",
        title="Breaker trip curve",
        equation="heat += (I/I_rated)² − 1 per second → trips at threshold",
        inputs=["phase amps", "breaker rating", "seconds of overload"],
        explanation=L(
            novice=(
                "A breaker does not trip the instant you exceed its "
                "rating — it heats up on a curve. A small overload takes "
                "minutes to trip; double the rating takes seconds; a "
                "short circuit trips instantly. The simulator uses a "
                "simplified version of this curve, so how long an "
                "overload survives depends on how big it is."
            ),
            standard=(
                "Simplified thermal-magnetic model: while I > rating, "
                "thermal 'heat' accumulates as (overload² − 1) per "
                "second and the breaker trips when it crosses the "
                "threshold; ≥5× rating trips magnetically, instantly. "
                "At 110% that is minutes, at 133% about 80 seconds."
            ),
            expert=(
                "I²t: ∫(I/I_r)²−1 dt ≥ K → trip; magnetic at 5×. "
                "K=60 here (estimate)."
            ),
        ),
    ),
    Explain(
        id="harmonics",
        title="Harmonics and the neutral",
        equation="I_N,rms = √(Σ_h I_N,h²); triplen: I_N,h = I_A,h + I_B,h + I_C,h",
        inputs=["phase amps", "harmonic profile", "power factor"],
        explanation=L(
            novice=(
                "A server's power supply does not draw a smooth wave of "
                "current. It sips in short bursts near the top of each voltage "
                "swing, and a bursty current is the main wave plus smaller "
                "waves at three, five, seven times the frequency. On the three "
                "feeds the main waves are a third of a cycle apart and cancel "
                "in the neutral when the feeds are equal. The waves at three "
                "times the frequency (and nine, fifteen...) line up instead, "
                "because a third of a cycle of the main wave is a whole cycle "
                "of theirs, so they add. If the bursts are short enough never "
                "to overlap, the neutral carries 1.73 times a phase current, "
                "more than any phase. The twin's power factor of 0.98 already "
                "implies about 20% of this distortion, and the pf-consistent "
                "profile spreads exactly that much over the orders. The other "
                "profile is the most a small supply may draw under the IEC "
                "61000-3-2 Class D limits, not what any Dell supply draws."
            ),
            standard=(
                "Each phase draws odd harmonics h = 1 to 39 in a fixed "
                "profile. Per order the neutral is the phasor sum with angles "
                "h × 0, 120, 240 degrees. Fact 1: for h = 3m the angles are "
                "whole turns, so triplens add, three times a phase when "
                "balanced. Fact 2: for other h the three unit phasors are the "
                "cube roots of unity and sum to zero when balanced. Fact 3: "
                "pulses under 60 degrees wide never overlap across phases, so "
                "I_N = √3 × I_phase. Orders are orthogonal, so RMS values add "
                "in squares. Phase RMS amps stay W ÷ (V × PF): the displacement "
                "factor is PF × √(1 + THD²). Profiles: pf-consistent (THD "
                "20.3% from PF 0.98) and the Class D limit (a compliant small "
                "supply's worst case)."
            ),
            expert=(
                "I_N,h = |Σ I_x,h e^(−jhθ_x)|; triplens add, others cancel "
                "balanced; non-overlapping pulses → √3. PF = cos φ₁/√(1+THD²); "
                "K = Σ(I_h/I)²h²."
            ),
        ),
    ),
    Explain(
        id="battery-kibam",
        title="Where runtime comes from",
        equation="i = (E − √(E² − 4·R·P_cell)) ÷ (2R); P_max = E² ÷ 4R",
        inputs=["cell open-circuit volts", "cell resistance", "load watts per cell"],
        explanation=L(
            novice=(
                "A lead-acid battery keeps its charge in two places: some is "
                "ready to flow at once, and the rest has to seep through the "
                "plates first. Draw hard and the ready part runs dry while "
                "plenty is still waiting, so a battery gives fewer minutes at "
                "a high load than its size suggests, and comes back for a few "
                "minutes after a rest. Its voltage also drops under load, and "
                "since the UPS must keep delivering the same watts it pulls "
                "more current as the voltage falls. Past a certain load no "
                "current is enough, and the pack gives up the moment it is "
                "asked. This model is behind the battery-model switch; the "
                "front panel still predicts with the simple division."
            ),
            standard=(
                "Kinetic battery model: an available well (width c = 0.43) "
                "feeds the load and a bound well refills it at rate k = 0.62 "
                "per hour, both fitted to a CSB HR1234W constant-current "
                "table. Cell voltage V = E − R·i, with E linear in the "
                "available well. At constant power the current is the smaller "
                "root of R·i² − E·i + P = 0; with no real root the pack "
                "collapses, above E²/4R per cell. The run ends when the "
                "available well empties, V falls below 1.70 V, or it "
                "collapses. Ageing raises R as capacity fades (an estimate)."
            ),
            expert=(
                "KiBaM (c, k) + series R, constant power: smaller root of "
                "R·i² − E·i + P = 0; collapse when E² < 4RP; stop at y₁ = 0 "
                "or V < V_cut."
            ),
        ),
    ),
    Explain(
        id="breaker-thermal",
        title="A breaker that remembers",
        equation="τ₁θ₁′ = a·x² − θ₁; τ₂θ₂′ = (1 − a)·x² − θ₂; trip at θ₁ + θ₂ ≥ k²",
        inputs=["phase amps", "breaker rating", "the breaker's history"],
        explanation=L(
            novice=(
                "Inside a breaker a strip of two metals bends as it warms and "
                "springs the contacts open. It sits in a plastic case that "
                "warms more slowly. The thermal breaker model follows both: "
                "the strip reacts within a minute, the case over twenty, and "
                "the breaker opens when their warmth together crosses a line. "
                "Because the case remembers, a breaker that has carried a "
                "heavy load all day trips sooner on the same overload than a "
                "cold one. Because warmth grows with the square of the "
                "current, a pulsing load heats it like its RMS current, which "
                "is higher than the average a meter shows. The standard for "
                "these breakers says 113% must hold for an hour and 145% must "
                "trip within one; this model is one curve inside those bands, "
                "not any maker's curve."
            ),
            standard=(
                "Two first-order bodies heated by x² = (I/In)²: the bimetal "
                "(share a = 0.4, τ₁ = 40 s) and the housing (τ₂ = 1,200 s). "
                "Trip when θ₁ + θ₂ ≥ k² (k = 1.3), at once above 5 In. Steady "
                "θ = x², so nothing at or below 1.3 In ever trips. Inside IEC "
                "60898-1's bands: 1.13 In holds; 1.45 In trips in 1,341 s from "
                "cold and 309 s after an hour at 1.13 In. The time to trip "
                "comes from the closed form each tick. The constants are the "
                "twin's estimates."
            ),
            expert=(
                "Two-body release: θ(t) = x² − (ax²−θ₁₀)e^(−t/τ₁) − "
                "((1−a)x²−θ₂₀)e^(−t/τ₂); a 0.4, τ 40/1,200 s, k 1.3. Trips "
                "on RMS², remembers preload."
            ),
        ),
    ),
    Explain(
        id="failover",
        title="Failover load",
        equation="failover % = (dual-corded W + own single-corded W) ÷ (V × PF × I_rated) × 100",
        inputs=["both PDUs' phase watts", "phase voltage", "power factor",
                "breaker rating"],
        explanation=L(
            novice=(
                "With two power strips and two cords per server, each strip "
                "carries half while both work. If one strip dies, the other "
                "takes everything at that same instant. So the number that "
                "matters is not what a strip carries today but what it would "
                "carry alone: the pale part of the bar. If that passes 80% "
                "of the breaker, the second cord is not protecting you. A "
                "server with only one cord gets no help at all; it goes dark "
                "with its strip. The twin assumes two cords share the load "
                "half and half; a server set to hot spare, with one supply "
                "resting, would not."
            ),
            standard=(
                "For each PDU and phase: every dual-corded load in full plus "
                "that PDU's single-corded loads, against one breaker. It is "
                "what the phase carries the instant the other PDU dies. "
                "Healthy operation shows half the dual-corded load, so the "
                "80% continuous-load rule becomes 40% per PDU. Even sharing "
                "assumes hot spare is off on the servers' supplies; the UPS "
                "backs PDU A only."
            ),
            expert=(
                "I_surv = (ΣP₂ + ΣP₁,own)/(V·PF); want ≤0.8·I_r, i.e. ≤40% "
                "per PDU when all 2-cord. 1+1 sharing assumed (hot spare "
                "off)."
            ),
        ),
    ),
    Explain(
        id="runtime",
        title="UPS runtime",
        equation="runtime = Wh_usable × η_inverter ÷ P_load × 60",
        inputs=["battery watt-hours", "inverter efficiency", "rack load watts"],
        explanation=L(
            novice=(
                "Battery runtime is division: the energy in the battery, "
                "times the ~93% the inverter delivers, divided by the "
                "watts the rack is drawing. The catch is which "
                "watt-hours you divide — the number on the label, or the "
                "number four years of aging left behind. The display "
                "uses the label until a self-test measures the truth."
            ),
            standard=(
                "Runtime = usable Wh × η_inv ÷ load W. The front panel "
                "substitutes nameplate Wh until a self-test has measured "
                "the faded pack; the engine always discharges the faded "
                "Wh. The predicted/actual gap is therefore exactly the "
                "capacity fraction — arithmetic, not mystery."
            ),
            expert=(
                "t = Wh·η/P. Panel: nameplate (or measured post-test); "
                "engine: faded. Gap ratio = capacity fraction."
            ),
        ),
    ),
    Explain(
        id="fade",
        title="Battery fade",
        equation="capacity = 1 − rate × age × 2^((T−25) ÷ T_double)",
        inputs=["chemistry fade rate", "age in years", "room temperature"],
        explanation=L(
            novice=(
                "Batteries lose capacity every year even if never used, "
                "and heat speeds the loss. For lead-acid (VRLA), every "
                "10 °C above a 25 °C room roughly doubles the aging "
                "rate; lithium loses less per year and cares less about "
                "heat. The model multiplies the yearly loss by an aging "
                "clock that runs faster in a hot room."
            ),
            standard=(
                "Linear fade per equivalent year, with the clock "
                "accelerated exponentially by room temperature: VRLA "
                "~6%/year doubling per +10 °C; lithium ~2%/year "
                "doubling per +20 °C. Both rates are estimates anchored "
                "to industry service-life rules of thumb."
            ),
            expert=(
                "cap = max(floor, 1 − r·a·2^((T−25)/ΔT)); VRLA r=0.06 "
                "ΔT=10, Li r=0.02 ΔT=20 (estimates)."
            ),
        ),
    ),
    Explain(
        id="wall-power",
        title="Wall draw",
        equation="AC input = PDU input ÷ η_passthrough + charger",
        inputs=["PDU input watts", "pass-through efficiency", "charger watts"],
        explanation=L(
            novice=(
                "While the building power is up, the UPS mostly passes "
                "it straight through, losing about 2% on the way, and "
                "adds a couple of hundred watts if it is recharging the "
                "battery. When the building power fails, the wall number "
                "drops to zero and the battery pays instead — through "
                "the less-efficient inverter path."
            ),
            standard=(
                "On utility: AC = PDU ÷ 0.98 + charger draw. On "
                "battery: AC = 0 and battery output × 0.93 = PDU input "
                "— the conservation identity the tests assert on every "
                "tick of both regimes."
            ),
            expert=(
                "Utility: AC = P/η_pass + P_chg. Battery: P_batt·η_inv "
                "= P. Asserted per tick."
            ),
        ),
    ),
    Explain(
        id="selectivity",
        title="Which breaker opens on a short",
        equation="I_f = U₀ ÷ (Z_source + 2·L·ρ ÷ A); selective while I_f < lower band × feed rating",
        inputs=["source impedance", "cord length and size", "both breakers' curve and rating"],
        explanation=L(
            novice=(
                "A short circuit lets a very large current flow, limited "
                "only by the wiring between the supply and the fault. That "
                "current passes through two breakers in a row: the small "
                "one for the phase and the bigger one feeding the whole "
                "power strip. Each has a fast trip that acts on current "
                "alone. The letter on a breaker says where it acts: a C "
                "type may trip from 5 times its rating and is certain to "
                "from 10 times, a D type from 10 and 20 times. If the short "
                "is below the big breaker's starting point, only the small "
                "one opens and the rest of the rack stays on. If it is "
                "above, both can open. The supply and cable figures here "
                "are estimates, so read the result as a shape, not a "
                "measurement."
            ),
            standard=(
                "The fault current is the phase voltage over the loop "
                "impedance: the source plus the cord out and back (copper, "
                "0.0172 Ω·mm²/m at 20 °C). Each breaker's magnetic release "
                "has a band from its curve type: B 3 to 5, C 5 to 10, D 10 "
                "to 20 times rating. Below the band it does not trip "
                "instantly, inside it may, above it is sure to. The feed "
                "cannot trip instantly below its lower edge, so that edge "
                "is the selectivity limit: 160 A for a C32, 630 A for a "
                "D63. Inside the feed's band the twin plays the worse case "
                "and says so. This is current selectivity only; makers' "
                "tables, which compare let-through energy, often allow "
                "more, and none was read. The twin is on 230 V with IEC "
                "curves; North American 208 V gear uses UL 489 breakers "
                "with different curves."
            ),
            expert=(
                "I_f = U₀/(Z_s + 2Lρ/A). Bands B 3 to 5, C 5 to 10, D 10 to "
                "20 × In. I_s = lower band × In of the feed; 'may' is "
                "played as open. Current selectivity only."
            ),
        ),
    ),
    Explain(
        id="restore-inrush",
        title="Why the restore trips the breaker",
        equation="k = floor(I_mag ÷ (m × I_pk)); boot trips I²t when L ≥ √(1 + 60 ÷ T_boot)",
        inputs=["breaker rating", "inrush per supply", "supplies per phase", "boot draw and length"],
        explanation=L(
            novice=(
                "A power supply holds a small store of charge inside it. "
                "After an outage that store is empty, and when power "
                "returns the supply refills it in about a hundredth of a "
                "second, drawing far more current than it does when "
                "running. One supply doing this is harmless. A whole phase "
                "of them doing it in the same instant can add up to more "
                "than the breaker's fast trip allows, and the breaker "
                "opens. So servers that came through the outage unharmed "
                "are switched off by the power coming back. The cure is to "
                "bring the outlets back a few at a time, a second apart. "
                "After that each server runs a little above its normal "
                "power while it starts up; that only matters on a phase "
                "that was already almost full."
            ),
            plain=(
                "When power returns every supply charges at once. Each "
                "can draw up to 25 amps for 10 milliseconds (Dell's "
                "figure). The breaker's fast trip acts at 5 times its "
                "rating: 80 amps for a 16-amp breaker. With a quarter of "
                "margin, two supplies may start together. Switching "
                "outlets on in pairs a second apart keeps every group "
                "under the trip. The slower trip, which works by heat, "
                "does not notice 10 milliseconds; it only matters during "
                "the boot, and only on a phase already near its rating."
            ),
            standard=(
                "Inrush: each supply's input capacitors charge in the "
                "first half-cycle, up to 25 A per supply for 10 ms or "
                "less in Dell's manual. Supplies switched on in the same "
                "instant add. The thermal release cannot respond in 10 "
                "ms, so the magnetic one decides: the twin checks the "
                "sum against 5 × rating, the low end of the C band. The "
                "planner keeps a margin m = 1.25 under that, so k = "
                "floor(80 ÷ (1.25 × I_pk)) supplies per instant: 3, 2 or "
                "1 for 20, 30 or 50 A, and 2 for Dell's 25 A. Boot: the "
                "I²t model trips when (L² − 1) × T reaches 60, so a 90 s "
                "boot needs L ≥ 1.29 times rating; at a boot draw of 1.3 "
                "times steady, only a phase at 99% of its rating in "
                "steady state trips. Estimates: the 5 × threshold, the "
                "margin, the one-second gap and both boot figures. Not "
                "modelled: a restart within seconds, when a supply's "
                "inrush limiter has not reset and the surge is larger."
            ),
            technical=(
                "Magnetic check at each switching instant: ΣI_pk of the "
                "group against I_mag = 5 × In (C band low end). Plan: k = "
                "floor(I_mag ÷ (m · I_pk)), m = 1.25; groups of k every "
                "1 s in role order; restore time (ceil(n ÷ k) − 1) × gap "
                "on the busiest phase. Thermal: L_trip = √(1 + 60 ÷ "
                "T_boot) = 1.291 at 90 s, so steady ≥ 0.993 × In at a 1.3 "
                "× boot. I_pk 25 A / 10 ms is Dell's; hot-restart inrush "
                "is not modelled."
            ),
            expert=(
                "ΣI_pk vs 5 × In at switch-on; k = floor(I_mag ÷ 1.25·I_pk); "
                "restore (ceil(n ÷ k) − 1)·gap. I²t boot trip needs L ≥ "
                "1.291 for 90 s. Hot restart not modelled."
            ),
        ),
    ),
]
