"""Presets and the teaching layer — backend data.

Config presets, workload presets, guided scenarios (scripted
walkthroughs that set the scenario and narrate what to watch), and
Explain-mode entries (the equation behind each key readout, substituted
with live values in the UI). Teaching prose carries reading levels.
"""

from __future__ import annotations

from .leveling import L
from .models import (
    CduConfig,
    Manifold,
    ConfigPreset,
    Environment,
    Explain,
    GuidedScenario,
    LoopPressure,
    Scenario,
    SimEvent,
    Strainer,
    Workload,
    WorkloadPreset,
)

# --- Config presets ---------------------------------------------------------

HALF_RACK = CduConfig(tray_groups=3, pumps=3)
STANDARD = CduConfig(tray_groups=5, pumps=3)
FULL_RACK = CduConfig(tray_groups=6, pumps=3)
NO_SPARE = CduConfig(tray_groups=5, pumps=2)
PANIC = CduConfig(tray_groups=6, pumps=3, policy="uncoordinated")

CONFIG_PRESETS = [
    ConfigPreset(id="half-rack", name="Half rack", config=HALF_RACK,
                 blurb="3 tray banks (~120 kW) — the CDU loafs."),
    ConfigPreset(id="standard", name="Standard", config=STANDARD,
                 blurb="5 banks (~200 kW), N+1 pumps — the balanced build."),
    ConfigPreset(id="full-rack", name="Full rack", config=FULL_RACK,
                 blurb="6 banks (~240 kW) — past the 220 kW class; the facility valve has room for it on any water up to 45 °C."),
    ConfigPreset(id="no-spare", name="No spare pump", config=NO_SPARE,
                 blurb="5 banks on N pumps — one failure costs about 6 K of silicon margin."),
    ConfigPreset(id="uncoordinated", name="Uncoordinated", config=PANIC,
                 blurb="Full rack with the IRC's policy switched off — every tray for itself."),
]

# --- Workload presets ---------------------------------------------------------

FULL_TILT = Workload(util_pct=100)
STEADY = Workload(util_pct=60)
IDLE = Workload(util_pct=10)

WORKLOAD_PRESETS = [
    WorkloadPreset(id="full", name="Training (100%)", workload=FULL_TILT),
    WorkloadPreset(id="steady", name="Inference (60%)", workload=STEADY),
    WorkloadPreset(id="idle", name="Idle (10%)", workload=IDLE),
]

# --- Guided scenarios ---------------------------------------------------------

# The warm day both policies run: 40 °C water (the warmest Dell states the
# C7000 accepts) is absorbed; a facility branch starved to 17% of its design
# flow on top of it is not. (17%, not the 18% it was until December 2026:
# at 18% the uncoordinated run's third trip hung on the silicon being 0.06 K
# over the line, and the coolant's move to Dow's table took it away. At 17%
# the cascade's third trip has 0.2 K to spare on either coolant.)
_WARM_DAY = [
    SimEvent(at_s=420, action="set-facility-supply", value=40),
    SimEvent(at_s=780, action="set-facility-flow-cap", value=17),
]

GUIDED_SCENARIOS = [
    GuidedScenario(
        id="size-the-cdu",
        title="Size the CDU",
        narration=[
            L(
                novice=(
                    "The rack starts half full and gains a bank of "
                    "computers every three minutes. Each bank adds about "
                    "40 kW of heat. Watch two things. The chips barely "
                    "move: they warm by less than one degree per bank and "
                    "settle near 57 °C, a long way under the 85 °C the "
                    "controller aims for. What does move is the valve on "
                    "the building's water. The cooling box holds the "
                    "liquid going to the rack at a steady 32 °C, and it "
                    "does that by letting through only as much building "
                    "water as it needs. With three banks the valve is "
                    "about a sixth open. With all six it is under a third "
                    "open, even though the rack now makes more heat than "
                    "the 220 kW printed on the box. The lesson is that "
                    "the room left in a cooling box shows up in how far "
                    "its valve is open, long before any temperature "
                    "changes."
                ),
                standard=(
                    "Banks land at t=180, 360, and 540, taking the rack "
                    "from 3 to 6 (~240 kW worst case against a 220 kW-"
                    "class CDU). The coolant supply does not move: the "
                    "facility valve throttles to hold it at the 32 °C "
                    "setpoint, so each bank shows up as valve travel, "
                    "17% → 21% → 25% → 29% of design flow, and as a "
                    "warmer facility return (about 39.5 °C at six banks, "
                    "a 22.6 K rise on a trickle of water). Silicon gains "
                    "only the extra half loop rise, about 0.9 K per bank, "
                    "and settles near 57.3 °C, 27.7 K under the IRC's "
                    "85 °C target, with the exchanger at 109% of its "
                    "class. The valve is the capacity gauge. Wide open on "
                    "this heat the exchanger's approach is 3.3 K, so the "
                    "32 °C setpoint holds on facility water up to about "
                    "28.7 °C; warmer than that the supply floats 3.3 K "
                    "above the water, and even 45 °C water leaves silicon "
                    "at 73.6 °C. Until December 2026 this model's "
                    "exchanger was ten times too weak and the sixth bank "
                    "looked like the limit."
                ),
                expert=(
                    "+40 kW at 180/360/540. Supply pinned at 32 °C by the "
                    "primary valve: 17/21/25/29% of design flow, ΔT_fac "
                    "22.6 K at 6 banks. Chip +0.9 K per bank (ΔT/2 only), "
                    "57.3 °C, 27.7 K under target at 109% of class. Valve "
                    "saturates at T_fac ≈ 28.7 °C (a_open 3.3 K); 73.6 °C "
                    "on W45."
                ),
            ),
        ],
        question="With all six banks running, how far open is the facility valve, and how many kelvin of silicon margin are left under the IRC's 85 °C target?",
        answer=(
            "About 29% of design flow, and about 27.7 K. Silicon settles "
            "near 57.3 °C with all six banks moving 240 kW, the caps at "
            "100% and the coolant supply held at 32 °C. The valve would "
            "be wide open on facility water of about 28.7 °C; from there "
            "the supply rides 3.3 K above the water. The figures are "
            "this model's."
        ),
        scenario=Scenario(
            config=HALF_RACK, workload=FULL_TILT, environment=Environment(),
            duration_s=1200,
            events=[
                SimEvent(at_s=180, action="add-tray-group"),
                SimEvent(at_s=360, action="add-tray-group"),
                SimEvent(at_s=540, action="add-tray-group"),
            ],
        ),
    ),
    GuidedScenario(
        id="warm-water-day",
        title="Warm water day (coordinated)",
        narration=[
            L(
                novice=(
                    "For the first few minutes nothing is wrong: the rack "
                    "has just been switched on, and the chips warm to "
                    "their normal running level near 57 °C. Seven minutes "
                    "in, the building's water arrives much warmer, 40 °C "
                    "instead of 17 °C. That is the warmest water this "
                    "cooling box is sold for. The valve on the building "
                    "water opens all the way, the liquid going to the "
                    "rack warms to about 43 °C, and the chips reach about "
                    "69 °C. That is all. Warm water on its own is not a "
                    "problem. Then, thirteen minutes in, something else "
                    "goes wrong: the building can only deliver about a "
                    "sixth of the water this box was promised. Now the "
                    "little water that does arrive leaves very hot, the "
                    "rack's liquid climbs past 60 °C, and the chips head "
                    "for their limit. Watch the controller respond: it "
                    "trims every bank's power a little, together, and the "
                    "whole rack settles at what the trickle of water can "
                    "carry. Every computer stays up. None shuts itself "
                    "off. The cost is about a sixth of the rack's "
                    "speed, paid evenly."
                ),
                standard=(
                    "A full six-bank rack (~240 kW) on a 220 kW-class "
                    "CDU, started cold; silicon settles near 57.3 °C with "
                    "the supply held at 32 °C. At t=420 the facility "
                    "supply steps 17 → 40 °C, the warmest water Dell "
                    "states the C7000 accepts. The valve goes wide open, "
                    "the supply floats up to 43.3 °C (a 3.3 K approach) "
                    "and silicon stops at 68.6 °C, 16.4 K under the IRC "
                    "(Integrated Rack Controller) target of 85 °C. "
                    "Twenty-three degrees of warmer water are absorbed; "
                    "nothing is shed. At t=780 the facility branch is "
                    "starved to 17% of its design flow. The water that "
                    "does arrive now leaves 32 K warmer, the approach "
                    "climbs toward 24 K, and the loop's 200 litres take "
                    "minutes to follow. Silicon meets the target near "
                    "t=933 and the IRC shaves the caps until the heat "
                    "matches the water: they settle near 83%, about "
                    "198 kW, spread across every bank. Zero trips; the "
                    "banks-online chart never moves. Compare this run "
                    "against 'Warm water day (panic)': same physics, "
                    "opposite policy."
                ),
                expert=(
                    "6 banks, 57.3 °C at cap = 1, supply on setpoint. "
                    "T_fac → 40 °C at t=420: valve saturates, a = 3.3 K, "
                    "chip 68.6 °C, absorbed. Branch → 17% of design flow "
                    "at t=780: C_p = 6.2 kW/K becomes C_min, ε 0.962, "
                    "a → 24.3 K, τ = M/(ε·C_min) ≈ 2 min. Chip meets "
                    "target ≈t=933, caps settle ≈83% (≈198 kW) "
                    "uniformly. Trips = 0."
                ),
            ),
        ],
        question=(
            "Read 'heat moved' just before t+780 s and again at the end: "
            "how many kilowatts did the starved branch cost this rack, "
            "and how many did the 40 °C water cost?"
        ),
        answer=(
            "About 42 kW, and nothing. Heat moved holds at 240 kW "
            "through the step to 40 °C water, where silicon reaches "
            "68.6 °C and stops well short of the 85 °C target. After the "
            "branch is starved to 17% of its design flow it settles near "
            "198 kW with all six banks online. That is about one 40 kW "
            "bank's worth, spread over six. The figures are this model's, not measurements."
        ),
        scenario=Scenario(
            config=FULL_RACK, workload=FULL_TILT, environment=Environment(),
            duration_s=2100, events=_WARM_DAY,
        ),
    ),
    GuidedScenario(
        id="warm-water-panic",
        title="Warm water day (panic)",
        narration=[
            L(
                novice=(
                    "The same afternoon: the rack warms up, the "
                    "building's water turns to 40 °C at the seven-minute "
                    "mark, and at thirteen minutes the building can only "
                    "deliver about a sixth of the water it promised. "
                    "This time the rack controller is switched off (its "
                    "speed-limit readout says 'off'), and each bank of "
                    "computers protects only itself. The warm water "
                    "passes exactly as before: the chips reach about "
                    "69 °C and nothing happens, because nothing needed a "
                    "controller yet. The shortage of water is different. "
                    "The chips warm past their 87 °C safety line, and one "
                    "bank shuts itself off. The loop holds a lot of hot "
                    "liquid and cools slowly, so the others stay hot for "
                    "a while, and a second bank shuts off five seconds "
                    "later, then a third. When it is over, half the rack "
                    "is dark, where slowing everything by a sixth "
                    "would have been enough. One caution: in this model a "
                    "bank has only two states, full speed or off. Real "
                    "computers also slow themselves down before they "
                    "shut off, so read this run as the worst case."
                ),
                standard=(
                    "Identical to the coordinated run: six banks, 17 → "
                    "40 °C water at t=420, the facility branch starved "
                    "to 17% of design flow at t=780. The IRC's policy is "
                    "off, so the cap readout shows 'off' and every bank "
                    "rides its own firmware trip at 87 °C. The warm "
                    "water is the same non-event: silicon stops at "
                    "68.6 °C and the two runs are identical to that "
                    "point. After the branch starves, the silicon "
                    "crosses the trip line and the first bank latches "
                    "off near t=970. Dropping a bank takes its heat off "
                    "the loop at once, but the 200 litres of coolant are "
                    "still hot and the starved exchanger drains them "
                    "slowly, so the survivors stay above the trip line "
                    "and their timers keep running: the second bank "
                    "follows at t=975 and the third at t=980. All banks "
                    "share one silicon reading here, so the 5 s spacing "
                    "between trips is a modeled stand-in for position "
                    "and part-to-part spread, not something the map can "
                    "show. At the end compare 'energy delivered' and "
                    "'banks online' with the coordinated run: about "
                    "103 kWh against 127 kWh. Read it as the worst case. "
                    "Tray protection here is trip-only; real trays "
                    "throttle their own clocks before a hard trip, so an "
                    "uncoordinated rack in practice slows unevenly and "
                    "late rather than always cascading. What the run "
                    "does show is the mechanism: stored heat makes "
                    "independent protection over-correct."
                ),
                expert=(
                    "Same disturbance, no coordination. 40 °C water "
                    "absorbed identically (68.6 °C < 87 °C trip). After "
                    "the branch starves: first trip at the sustain "
                    "threshold (t≈970); a trip removes ΔT/2 at once but "
                    "the inventory relaxes with τ ≈ 2 min, so the "
                    "imposed 5 s stagger takes a second and a third "
                    "bank, 120 kW shed against the ≈42 kW the starved "
                    "branch required; at steady state two whole banks "
                    "would have done. Delivered ≈103 vs ≈127 kWh. "
                    "Caveat: trip-only tray protection, no local "
                    "throttling modeled. A worst case, not a proof."
                ),
            ),
        ],
        question="How many banks tripped, and how much heat did the starved branch actually require the rack to shed?",
        answer=(
            "Three banks tripped, taking 120 kW offline, and none of "
            "them on the 40 °C water alone. In the coordinated run the "
            "same starved branch cost about 42 kW, about one 40 kW "
            "bank's worth, so the cascade shed nearly three times "
            "what the heat required. Energy delivered by the end: about "
            "103 kWh here against about 127 kWh coordinated. The "
            "figures are this model's, and the trip-only trays make "
            "this the worst case."
        ),
        scenario=Scenario(
            config=PANIC, workload=FULL_TILT, environment=Environment(),
            duration_s=2100, events=_WARM_DAY,
        ),
    ),
    GuidedScenario(
        id="one-pump-down",
        title="One pump down (N+1)",
        narration=[
            L(
                novice=(
                    "Three pumps share the loop, and only two are "
                    "really needed — the third is the spare you hope "
                    "never matters. Five minutes in, one dies. The "
                    "survivors speed up, the flow barely dips, and the "
                    "computers never notice. That non-event is what "
                    "redundancy is for: you paid for a pump whose job "
                    "is to make a failure boring."
                ),
                standard=(
                    "N+1 pumps at ~200 kW; pump 1 fails at t=300. The "
                    "survivors ramp to 100% and deliver ~97% of the "
                    "flow setpoint: parallel pumps on a shared system "
                    "curve overlap, so two pumps were always most of "
                    "the flow. The loop rise widens by 0.3 K, the "
                    "silicon moves 0.35 K, and the caps never engage. "
                    "The price is on the pump-power row: two pumps flat "
                    "out draw 6.0 kW where three at part speed drew "
                    "4.5. Now run 'No spare pump' and watch the same "
                    "failure with N instead of N+1."
                ),
                expert=(
                    "3→2 pumps at t=300: Q(2)/setpoint ≈ 0.97 "
                    "(k^0.65 overlap), chip Δ ≈ 0.35 K, cap = 1 "
                    "throughout, pump power 4.5 → 6.0 kW. Redundancy = "
                    "a boring failure."
                ),
            ),
        ],
        question="How much flow did the failure actually cost, in percent?",
        answer=(
            "About 3%. Coolant flow goes from 340 L/min to about "
            "330 L/min, silicon moves about 0.35 K, and the caps stay at "
            "100%."
        ),
        scenario=Scenario(
            config=STANDARD, workload=FULL_TILT, environment=Environment(),
            duration_s=700,
            events=[SimEvent(at_s=300, action="fail-pump", index=0)],
        ),
    ),
    GuidedScenario(
        id="no-spare",
        title="No spare pump",
        narration=[
            L(
                novice=(
                    "The same failure as before, one pump dying at five "
                    "minutes, but this loop only had two to begin with. "
                    "Now the single survivor can push barely sixty "
                    "percent of the flow. Less liquid has to carry the "
                    "same heat, so it comes back from the rack much "
                    "hotter, and the slower flow also cools the chips "
                    "less well where it touches them. The chips climb "
                    "about six degrees, to about 63 °C. The controller "
                    "aims for 85 °C, so the rack keeps its full speed "
                    "with plenty to spare. One thing is worth noticing: "
                    "the heat exchanger is not what got worse. It "
                    "actually copes more easily with a small hot stream, "
                    "and its valve closes a little. The harm is all on "
                    "the rack's side of the box. Nothing was lost today. "
                    "What the missing pump cost is six degrees of "
                    "allowance for the day something else goes wrong "
                    "too."
                ),
                standard=(
                    "Two pumps (N), ~200 kW; pump 1 fails at t=300. One "
                    "pump alone pushes 210 L/min, about 62% of the "
                    "setpoint. The silicon settles about 6.2 K hotter, "
                    "near 63.0 °C, 22 K under the IRC's 85 °C target, "
                    "so the caps do not engage. The N+1 run moved 0.35 K "
                    "on the same failure. Read where the 6.2 K comes "
                    "from: the loop rise widens from 9.2 K to 14.4 K "
                    "(half of that lands on the mean bank) and the cold "
                    "plate's resistance climbs from 0.505 to 0.594 K/kW "
                    "as its channels slow down. The exchanger is not "
                    "the culprit: with less coolant crossing it the "
                    "effectiveness rises, the wide-open approach falls "
                    "from 2.7 K to 1.9 K, and the facility valve closes "
                    "from 25% to 21%. On 40 °C water the same failure "
                    "leaves silicon at 72.8 °C. Capacity planning for "
                    "pumps, in one A/B: a spare buys margin, and margin "
                    "is what a second fault spends."
                ),
                expert=(
                    "2→1 pump: flow ≈ 0.62·setpoint. ΔT/2 +2.6 K, "
                    "R_th 0.505 → 0.594 K/kW (+3.6 K at 40 kW) → chip "
                    "63.0 °C, 22 K under target, cap = 1. ε rises and "
                    "a_open falls 2.7 → 1.9 K: the loss is rack-side, "
                    "not in the exchanger. 72.8 °C on 40 °C water."
                ),
            ),
        ],
        question="The lone pump makes the silicon about 6 K hotter. Which parts of the chain supply those kelvin, and which part gets better?",
        answer=(
            "The loop rise and the cold plate. Silicon settles near "
            "63.0 °C, up from about 56.8 °C before the failure, and the "
            "caps stay at 100%. The one surviving pump delivers "
            "210 L/min, about 62% of the setpoint, so the loop rise "
            "widens from 9.2 K to 14.4 K and the cold plate's resistance "
            "rises from 0.505 to 0.594 K/kW. The heat exchanger gets "
            "better: its facility valve closes from about 25% to 21% "
            "for the same heat."
        ),
        scenario=Scenario(
            config=NO_SPARE, workload=FULL_TILT, environment=Environment(),
            duration_s=700,
            events=[SimEvent(at_s=300, action="fail-pump", index=0)],
        ),
    ),
    GuidedScenario(
        id="fouled-exchanger",
        title="A fouling exchanger",
        narration=[
            L(
                novice=(
                    "Over months, scale and slime build up on the metal "
                    "plates inside the heat exchanger, and heat crosses "
                    "them less easily. This run squeezes those months "
                    "into minutes: every five minutes the plates get "
                    "dirtier. Watch the temperature of the liquid going "
                    "to the rack. For the first two steps it does not "
                    "move at all, and neither do the chips. The cooling "
                    "box hides the problem by opening its valve wider "
                    "and using more of the building's water: from under "
                    "a third open, to about four tenths, to about seven "
                    "tenths. On the third step the valve reaches fully "
                    "open, there is nothing left to give, and only then "
                    "does the rack's liquid start to warm. The lesson: "
                    "if you only watch temperatures you find out last. "
                    "The valve told you months earlier."
                ),
                standard=(
                    "Six banks on 17 °C water, with fouling added to "
                    "the exchanger in steps: +100% of its clean "
                    "resistance at t=300, +200% at t=600, +300% at "
                    "t=900. The first two steps change nothing a "
                    "thermometer on the rack side can see. Supply stays "
                    "at 32 °C and silicon at 57.3 °C, because the "
                    "facility valve opens to compensate, 29% → 40% → "
                    "71% of design flow, and the facility return cools "
                    "from 39.6 °C to 26.2 °C as more water does the same "
                    "job. Effectiveness falls from 0.88 to 0.42 while "
                    "the setpoint holds. At +300% the valve is wide "
                    "open and the supply drifts up to about 35.3 °C. "
                    "A fouled exchanger spends the valve's travel before "
                    "it spends a single kelvin, so valve position and "
                    "facility return temperature are the early "
                    "readings. The fouling percentages are illustrative "
                    "steps, not a measured fouling rate."
                ),
                expert=(
                    "R_f = 1×, 2×, 3× the clean 1/UA₀ at 300/600/900 s. "
                    "UA 31.6 → 20.3 → 15.3 kW/K at the throttled flows; "
                    "valve 29 → 40 → 71%, supply pinned at 32 °C, "
                    "ε 0.88 → 0.42. Saturates at 3×: UA 11.8, "
                    "a = 18.3 K, supply 35.3 °C. Fouling consumes "
                    "control authority first."
                ),
            ),
        ],
        question="How far does the facility valve travel before the coolant supply moves at all?",
        answer=(
            "From about 29% to fully open. Through the first two "
            "fouling steps the supply holds at 32 °C while the valve "
            "opens to about 40% and then 71% of design flow. Only at "
            "the third step, with the valve at 100%, does the supply "
            "rise, to about 35.3 °C. The fouling steps are illustrative."
        ),
        scenario=Scenario(
            config=FULL_RACK, workload=FULL_TILT, environment=Environment(),
            duration_s=1500,
            events=[
                SimEvent(at_s=300, action="set-fouling", value=100),
                SimEvent(at_s=600, action="set-fouling", value=200),
                SimEvent(at_s=900, action="set-fouling", value=300),
            ],
        ),
    ),
    GuidedScenario(
        id="humid-morning",
        title="The dew-point floor",
        narration=[
            L(
                novice=(
                    "A nearly idle rack on a humid morning. You might "
                    "expect the coolant to run as cold as the building "
                    "water — but look: the supply line holds at 32 "
                    "degrees, well above it. The CDU is refusing to go "
                    "colder, because pipes below the room's dew point "
                    "sweat like a cold drink in summer, and water drips "
                    "onto live electronics. Mid-run, an operator lowers "
                    "the setpoint anyway — and then the humidity rises, "
                    "and the floor chases the dew point up regardless "
                    "of what anyone asked for. The room's moisture, not "
                    "the operator, owns the bottom of this loop."
                ),
                standard=(
                    "One bank at 10% utilization on 17 °C water. A real "
                    "exchanger could deliver coolant within a fraction "
                    "of a kelvin of that water, so the CDU has to "
                    "choose not to: the facility valve sits about 1% "
                    "open and holds the supply at the 32 °C setpoint. "
                    "At t=200 the setpoint drops to 24 °C (legal, the "
                    "dew point is 20). The valve swings wide open and "
                    "the loop's 200 litres cool to 24 °C in about 35 s. "
                    "At t=400 the dew point climbs to 23 °C and the "
                    "floor becomes dew + 2 = 25 °C: the guard overrides "
                    "the setpoint at once, the dew-margin strip chart "
                    "pins at 2 K, and the valve closes a little to hold "
                    "it. Condensation is the constraint liquid cooling "
                    "newcomers forget; the floor is always max(setpoint, "
                    "dew + margin)."
                ),
                expert=(
                    "Idle bank: valve ≈1% open, supply = floor, not "
                    "T_fac + a. Setpoint 32→24 at t=200 (dew 20, "
                    "legal): valve saturates ≈35 s to pull the "
                    "inventory down. Dew →23 at t=400 → floor = dew+2 "
                    "= 25 overrides. Floor = max(setpoint, dew+2), "
                    "always."
                ),
            ),
        ],
        question="After the humid air arrives, who sets the supply temperature — the operator or the room?",
        answer=(
            "The room. The operator asked for 24 °C, but the supply "
            "holds 25 °C: the 23 °C dew point plus the 2 K margin."
        ),
        scenario=Scenario(
            config=CduConfig(tray_groups=1, pumps=3),
            workload=IDLE,
            environment=Environment(facility_supply_c=17, dew_point_c=20),
            duration_s=600,
            events=[
                SimEvent(at_s=200, action="set-min-supply", value=24),
                SimEvent(at_s=400, action="set-dew-point", value=23),
            ],
        ),
    ),
    GuidedScenario(
        id="chillers-stop",
        title="The chillers stop",
        narration=[
            L(
                novice=(
                    "Two minutes in, the building's chillers stop. The "
                    "computers keep running on battery power, and so do "
                    "the pumps, but nothing is making cold water any "
                    "more. The heat has to go somewhere, so it goes into "
                    "water: first the building's own water, one cubic "
                    "metre of it here, then the coolant in the rack as "
                    "well. Two clocks start. The first runs out when the "
                    "building's water passes 40 °C, the warmest water "
                    "Dell says this unit accepts: 8.6 minutes. The "
                    "second runs out when the chips reach the 85 °C the "
                    "controller will not let them pass: 16.8 minutes. "
                    "Watch the gauge beside the plant fill toward the "
                    "40 °C line, and the two countdowns in the "
                    "instruments."
                ),
                standard=(
                    "Chillers trip at t=120 with 1 m³ of facility water "
                    "still circulating and every pump on the UPS. The "
                    "valve opens as that water warms and holds the 32 °C "
                    "supply for 257 s, until the water is at 29.3 °C; "
                    "from there both loops warm together. The facility "
                    "water passes the C7000's stated 40 °C inlet 517 s "
                    "after the trip (8.6 min) with the coolant supply at "
                    "40.9 °C. Settled silicon reaches its 85 °C target at "
                    "1,010 s (16.8 min) with the water near 60 °C, and "
                    "the IRC starts capping. The log names which limit "
                    "comes first: the equipment's rating, not the "
                    "silicon. Set the facility volume to 0 and the "
                    "coolant alone lasts 117 s; at 2 m³ the two times "
                    "are 16.7 and 31.1 min."
                ),
                expert=(
                    "Chiller trip at t=120, V_f = 1 m³ mixed, pumps on "
                    "UPS. Valve saturates at T_f = 29.3 °C (257 s); "
                    "T_f = 40 °C at 517 s; settled silicon 85 °C at "
                    "1,010 s. Closed forms in spec_ride_through.md. "
                    "V_f = 0: 117 s. V_f = 2 m³: 1,001 s and 1,866 s."
                ),
            ),
        ],
        question="Which limit ends the ride-through first, and by how "
                 "many minutes?",
        answer=(
            "The CDU's rating. The facility water passes 40 °C at 8.6 "
            "minutes, and silicon reaches its 85 °C target at 16.8 "
            "minutes, 8.2 minutes later. Running between the two is "
            "outside the range Dell states for the unit. These times are "
            "for this twin's estimated loop, not a design figure."
        ),
        scenario=Scenario(
            config=STANDARD, workload=FULL_TILT,
            environment=Environment(facility_volume_l=1000),
            duration_s=1500,
            events=[SimEvent(at_s=120, action="chiller-trip", value=600)],
        ),
    ),
    GuidedScenario(
        id="chillers-stop-pumps-dark",
        title="The chillers stop, pumps off the UPS",
        narration=[
            L(
                novice=(
                    "The same power cut, with one difference: the pumps "
                    "that push coolant through the rack were not "
                    "connected to the battery system. The building has "
                    "two cubic metres of cool water, twice as much as "
                    "before, and none of it matters, because nothing is "
                    "carrying heat to it. Each bank of computers can "
                    "only warm its own metal. The chips pass 85 °C in "
                    "21 seconds and their shut-off temperature in 23. "
                    "Stored water is only useful if the pumps that move "
                    "it keep running."
                ),
                standard=(
                    "Utility loss at t=120 with the CDU pumps left off "
                    "the UPS and 2 m³ of facility water in the building. "
                    "The coolant stops, so each bank has only its cold "
                    "plates and silicon: 30 kJ/K against 40 kW, 1.33 K "
                    "per second. Silicon is at 85 °C after 21 s and past "
                    "the 87 °C trip after 23 s; the banks power off from "
                    "31 s. The coolant supply never moves from 32 °C. "
                    "Tick the CDU pumps back onto the UPS and the same "
                    "run lasts 31 minutes."
                ),
                expert=(
                    "Utility loss, CDU pumps not on UPS: flow 0, "
                    "C_bank = τ_chip/R = 30 kJ/K, 1.33 K/s. 85 °C at "
                    "21 s, 87 °C at 23 s, banks off from 31 s. V_f is "
                    "irrelevant."
                ),
            ),
        ],
        question="How much longer would 5 m³ of facility water have "
                 "bought with the pumps dark?",
        answer=(
            "Nothing. With no coolant moving, no heat reaches the "
            "exchanger, so the facility water stays at 17 °C whatever "
            "its volume. Silicon passes its 87 °C trip 23 seconds after "
            "the loss either way. The first thing to put on the UPS is "
            "the CDU pumps."
        ),
        scenario=Scenario(
            config=STANDARD, workload=FULL_TILT,
            environment=Environment(facility_volume_l=2000,
                                    ups=["facility_pumps"]),
            duration_s=300,
            events=[SimEvent(at_s=120, action="utility-loss", value=600)],
        ),
    ),
    GuidedScenario(
        id="chillers-stop-flat-cap",
        title="The chillers stop, one flat cap",
        narration=[
            L(
                novice=(
                    "No stored building water this time: only the "
                    "coolant in the rack, and the chillers are expected "
                    "back in ten minutes. At full speed that coolant is "
                    "full in under two minutes. So the controller does "
                    "the sum once, at the moment the chillers stop: how "
                    "much heat can the coolant still take, and what "
                    "steady power spends exactly that over ten minutes? "
                    "The answer is about 31% power. The computers slow "
                    "to roughly 63% speed at once and stay there, and "
                    "every bank is still running when the cold water "
                    "returns. Switch the outage policy to 'hold target' "
                    "and run it again: the rack stays at full speed "
                    "until the chips are hot, reacts too late, and four "
                    "of the five banks shut off."
                ),
                standard=(
                    "Chiller trip at t=120, no facility water "
                    "circulating, restart expected in 600 s, outage "
                    "policy flat-cap. The coolant can take 28.6 K more "
                    "at full load, 116 s' worth. The IRC solves once "
                    "for the constant heat that spends the budget in "
                    "600 s: 61.7 kW, a 30.9% cap, a clock near 0.63. "
                    "Settled silicon arrives at 85 °C as the chillers "
                    "return, no bank trips, and the outage delivers 377 "
                    "full-load seconds of work. With the policy on "
                    "hold-target this controller waits for hot silicon, "
                    "cuts too slowly, and trips four banks 149 to 164 s "
                    "in, for 221. A flat cap is not the best possible "
                    "schedule (easing off at the very end does a little "
                    "better), but it is within 4% of the most any "
                    "schedule could do here."
                ),
                expert=(
                    "V_f = 0, T_r = 600 s. Flat cap P = B·C/(T + a·C) = "
                    "61.7 kW (30.9%), clock 0.629, 377 full-load s, no "
                    "trips. Hold-target with this gain: four trips at "
                    "149–164 s, 221. Bound on any policy: 391."
                ),
            ),
        ],
        question="Why does the cap have to be set at the first second "
                 "instead of when the silicon gets hot?",
        answer=(
            "Because the budget is heat, and it is spent fastest at full "
            "speed. Full load fills the coolant in 116 seconds; after "
            "that no cap above the floor can stop the silicon rising. "
            "Spread over the 600 seconds, the same heat allows 61.7 kW "
            "throughout, which does 377 full-load seconds of work "
            "against 221 for the run that waited. The clock figures use "
            "an estimated power law."
        ),
        scenario=Scenario(
            config=CduConfig(tray_groups=5, pumps=3,
                             outage_policy="flat-cap"),
            workload=FULL_TILT, environment=Environment(),
            duration_s=960,
            events=[
                SimEvent(at_s=120, action="chiller-trip", value=600),
                SimEvent(at_s=720, action="chiller-restore"),
            ],
        ),
    ),
    # --- The manifold (DCI-068) ----------------------------------------------
    GuidedScenario(
        id="half-mated-qd",
        title="The bank behind a half-mated quick-disconnect",
        narration=[
            L(
                novice=(
                    "Until now every tray bank got the same share of the "
                    "coolant. Here the pipes are drawn as they are: a "
                    "supply pipe up the rack, a short branch into each "
                    "bank, and a return pipe back down. At t=300 the "
                    "quick-disconnect on bank 3 is pushed only half home, "
                    "so its branch resists nine times as much. The pumps "
                    "still push the same total, but bank 3's share drops "
                    "to about a third and the other five banks get more. "
                    "On 40 °C water bank 3's chips heat up past their "
                    "target while the others cool a little. The "
                    "rack controller cannot slow one bank, so it slows "
                    "all six."
                ),
                standard=(
                    "Six banks on 40 °C water, the manifold solved as a "
                    "network (reverse return, 47 mm headers, 50 kPa "
                    "branches). At t=300 bank 3's quick-disconnect is "
                    "half-mated: its branch resistance rises ×9. Under "
                    "flow control the total holds at 340 L/min; bank 3 "
                    "falls from about 57 to 21 L/min (close to 1/√9 of "
                    "its neighbours' share, because the headers are a "
                    "small part of the loss, ε ≈ 0.13), and the other "
                    "five each gain about 12%. Bank 3's silicon climbs to "
                    "its 85 °C target while its neighbours settle near "
                    "65.6 °C. The "
                    "IRC caps every bank to 94% to hold the one bad "
                    "branch at its target: about 15 kW of compute for "
                    "one coupling."
                ),
                expert=(
                    "N=6, Z-layout, K₃ ×9 at t=300, flow closure 340 "
                    "L/min: Q₃/q ≈ 0.37, others ≈ 1.12q (ε→0 limit "
                    "N/(N−1+1/√m) = 1.13). T_Si,3 → target; uniform IRC "
                    "cap 93.8%, ≈ 15 kW shed. Per-bank telemetry names "
                    "the branch; a uniform cap pays for it rack-wide."
                ),
            ),
        ],
        question="How much compute did one half-mated coupling cost, and "
                 "which bank set the cap?",
        answer=(
            "About 15 kW: the rack settles at 225 kW against 240 kW, a "
            "93.8% cap on every bank. Bank 3 sets it. Its flow falls to "
            "21 L/min while the others rise to 63 to 64 L/min, and its "
            "silicon sits near the 85 °C target while the other five run "
            "near 65.6 °C. The pressure drop and header size are "
            "estimates; the ratio ε beside the readout is what the "
            "lesson rests on."
        ),
        scenario=Scenario(
            config=FULL_RACK, workload=FULL_TILT,
            environment=Environment(facility_supply_c=40),
            duration_s=900,
            events=[SimEvent(at_s=300, action="set-branch-fouling",
                             index=2, value=9)],
            manifold=Manifold(),
        ),
    ),
    GuidedScenario(
        id="why-reverse-return",
        title="Why reverse return",
        narration=[
            L(
                novice=(
                    "This rack has cheap, easy-flowing cold plates and "
                    "thin supply and return pipes, both connected at the "
                    "bottom. Coolant takes the easy way: the banks near "
                    "the bottom get a lot of it and the bank at the top "
                    "gets about a third as much, so its chips run 12 °C "
                    "warmer than the bottom bank's. Switch the manifold to "
                    "reverse return (the return pipe leaves at the top "
                    "instead) and every path through the rack becomes the "
                    "same length."
                ),
                standard=(
                    "Six banks, direct return (supply and return both at "
                    "the bottom), 32 mm headers and low-pressure-drop "
                    "branches (10 kPa at design flow). The headers now "
                    "cost more than the branches: ε ≈ 3.5. The bottom "
                    "bank takes 98 L/min and the top bank 36, and the top "
                    "bank's silicon runs at 64.1 °C against 52.3 °C at the "
                    "bottom. The pump saving from the low-drop plates was "
                    "bought with that spread. Set the layout to reverse "
                    "return and run it again: the starved bank moves to "
                    "the middle and the spread halves."
                ),
                expert=(
                    "U-layout, D = 32 mm, Δp_b = 10 kPa, ε = 3.55: "
                    "Q_min/q = 0.63 at the top tap, spread 110%. Linear "
                    "theory (ε/4 U, ε/8 Z) is far out of range here; the "
                    "solver gives Z: Q_min/q = 0.76 at the middle taps, "
                    "spread 53%."
                ),
            ),
        ],
        question="Switch the layout to reverse return. Which bank's "
                 "silicon now runs highest, and by how much has it fallen?",
        answer=(
            "In the middle: banks 3 and 4, at 61.05 °C against 64.05 °C "
            "for the top bank under direct return, 3.0 K cooler. The "
            "flow spread falls from 110% to 53% for 6 kPa more across "
            "the manifold. Larger headers or stiffer branches shrink "
            "both layouts' spread, because the split depends on the "
            "ratio ε."
        ),
        scenario=Scenario(
            config=FULL_RACK, workload=FULL_TILT, environment=Environment(),
            duration_s=600,
            manifold=Manifold(layout="direct", header_d_mm=32,
                              branch_dp_kpa=10),
        ),
    ),
    GuidedScenario(
        id="which-fault",
        title="Name the fault",
        narration=[
            L(
                novice=(
                    "Something goes wrong slowly in this run, and the page "
                    "will not tell you what until you ask. It is one of "
                    "three things. The strainer (a fine sieve the rack's "
                    "liquid passes through) is filling with dirt, or the "
                    "plates that pass heat to the building water are "
                    "getting coated, or one of the pumps has stopped. All "
                    "three can raise an alarm. Three small gauges under "
                    "the drawing show how hard it is to push liquid "
                    "through the sieve, through the rest of the box, and "
                    "round the whole loop. Watch them, and the pump speed "
                    "and the valve, and see which one moves first."
                ),
                standard=(
                    "One fault is hidden in this run: a clogging strainer, "
                    "a fouled exchanger or a failed pump. The event log is "
                    "held back until you reveal it. The gauges under the "
                    "drawing read the drop across the strainer, the drop "
                    "across the rest of the CDU's coolant path and the "
                    "head the pumps make; the instruments give pump speed, "
                    "pumps alive, the facility valve and the approach. "
                    "Name the fault from which gauge moved first, then "
                    "from what moved later."
                ),
                expert=(
                    "Hidden: strainer, fouling or pump. Read Δp_strainer, "
                    "Δp_hx, head, speed, valve, approach; order of "
                    "departure discriminates."
                ),
            ),
        ],
        question="Which fault is this: a clogging strainer, a fouled "
                 "exchanger or a failed pump, and which gauge moved first?",
        answer=(
            "A clogging strainer. Its drop moved first, from 10 to 20 kPa "
            "at t=120 with the flow unchanged, then 40, 60 and 80 kPa, "
            "while the pumps sped up from 79% to 94% to hold 340 L/min and "
            "the exchanger's drop, the approach and the valve stayed put. "
            "At t=660 it reached 14 times its clean resistance: the pumps "
            "hit 100%, the flow fell to 326 L/min and the strainer read "
            "128 kPa. A fouled exchanger would have opened the valve with "
            "the pumps steady; a failed pump would have shown two pumps "
            "alive with the strainer's drop not rising. The pressures are "
            "this model's estimates: Dell publishes no C7000 gauge."
        ),
        scenario=Scenario(
            config=STANDARD, workload=FULL_TILT, environment=Environment(),
            duration_s=900, strainer=Strainer(),
            events=[
                SimEvent(at_s=120, action="set-strainer", value=2),
                SimEvent(at_s=240, action="set-strainer", value=4),
                SimEvent(at_s=360, action="set-strainer", value=6),
                SimEvent(at_s=480, action="set-strainer", value=8),
                SimEvent(at_s=660, action="set-strainer", value=14),
            ],
        ),
    ),
    GuidedScenario(
        id="lost-charge-at-altitude",
        title="A lost tank charge at 1,600 m",
        narration=[
            L(
                novice=(
                    "A pump can only pull liquid in if the liquid arriving "
                    "at it is under enough pressure. If the pressure there "
                    "gets too low, the warm liquid starts to boil inside "
                    "the pump, even though it is nowhere near 100 °C. The "
                    "bubbles collapse against the metal, which is noisy, "
                    "wears the pump out and makes it push less. This is "
                    "called cavitation. In a sealed loop the only thing "
                    "that sets the pressure is a small tank with a cushion "
                    "of gas in it. This run is at 1,600 m, where the air "
                    "itself presses less than at the coast, and the liquid "
                    "comes back from the rack at about 54 °C. Three things "
                    "then go wrong one after another: the tank loses its "
                    "gas, the strainer (a sieve in front of the pumps) "
                    "fills with dirt, and one of the three pumps stops. "
                    "Watch the panel named Suction pressure. Every figure "
                    "in it about the pumps and the tank is this model's "
                    "estimate, not a published one."
                ),
                plain=(
                    "Pumps need the liquid at their inlet to stay well "
                    "above the pressure at which it would boil. The gap, "
                    "measured in metres of liquid, is the NPSH available, "
                    "and each pump has an NPSH it needs. In a closed loop "
                    "the expansion tank sets the pressure, so the tank's "
                    "gas charge is most of that gap. Here the site is at "
                    "1,600 m and the coolant returns at about 54 °C. At "
                    "t=60 the tank loses its charge, at t=120 the strainer "
                    "loads to four times its clean resistance, and at "
                    "t=300 pump 1 fails. Follow the ratio of available to "
                    "needed in the Suction pressure panel. The pump, tank "
                    "and strainer figures are estimates."
                ),
                standard=(
                    "NPSH available is the tank's pressure plus the "
                    "atmosphere's, less the strainer and suction pipe, "
                    "less the coolant's vapour pressure at the return "
                    "temperature, in metres of coolant. This loop runs a "
                    "45 °C supply at 1,600 m, so the return is about "
                    "54 °C. The charge is lost at t=60, the strainer "
                    "loads to 4× at t=120 and pump 1 fails at t=300. Each "
                    "step alone leaves the pumps working. Watch which one "
                    "takes the ratio under the twin's 1.3 warning line "
                    "and which takes it under 1. Every pump, tank and "
                    "strainer figure is an estimate: Dell publishes no "
                    "C7000 suction data."
                ),
                technical=(
                    "NPSHa = (p_atm + p_tank − Δp_strainer − Δp_pipe − "
                    "p_v(T_return)) / ρg, against NPSH3 per running pump "
                    "from a floor-plus-quadratic curve. 1,600 m, 45 °C "
                    "supply, return about 54 °C. Charge lost at t=60, "
                    "strainer 4× at t=120, pump 1 failed at t=300. Read "
                    "the ratio after each event and the flow the "
                    "cavitating survivors still hold. Estimates "
                    "throughout."
                ),
                expert=(
                    "1,600 m, T_ret ≈ 54 °C. p_tank → 0 at t=60, K_s × 4 "
                    "at t=120, k: 3 → 2 at t=300. Track NPSHa/NPSH3 and "
                    "the break-off flow. Estimates."
                ),
            ),
        ],
        question="Which of the three faults takes the pumps below the "
                 "1.3 margin line, which one makes them cavitate, and what "
                 "does the tank's charge alone turn out to be worth?",
        answer=(
            "With the tank charged the pumps have 23.9 m of NPSH against "
            "the 2.0 m each needs, a ratio of 12. Losing the charge at "
            "t=60 takes 182 kPa off the suction and leaves 5.5 m, a ratio "
            "of 2.8: the charge was worth 18 m, more than every other "
            "term together, and the pumps still run. From that moment the "
            "top of the rack is 25 kPa below the room. The strainer at 4× "
            "takes another 30 kPa at t=120: 2.5 m against 2.2 m, a ratio "
            "of 1.16, under the 1.3 line. When pump 1 fails at t=300 the "
            "two survivors run at 100% and each needs 3.5 m: the ratio "
            "falls to 0.92 and they cavitate, holding 303 L/min where "
            "they would have pushed 311. In this model the cost is 8 "
            "L/min and about 0.3 K of silicon; in a real pump it is also "
            "noise and eroded vanes, which the twin does not model. The "
            "pump need, the strainer and the tank are estimates, and a "
            "pure flow-squared law for the need would have said 3.8 m."
        ),
        scenario=Scenario(
            config=CduConfig(tray_groups=5, pumps=3, min_supply_c=45),
            workload=FULL_TILT, environment=Environment(),
            duration_s=600,
            loop_pressure=LoopPressure(site_altitude_m=1600),
            events=[
                SimEvent(at_s=60, action="lose-tank-charge"),
                SimEvent(at_s=120, action="load-strainer"),
                SimEvent(at_s=300, action="fail-pump", index=0),
            ],
        ),
    ),
]

# --- Explain-mode entries ------------------------------------------------------

EQ_APPROACH = "approach = Q × (1/(ε × C_min) − 1/C_s)"
EQ_LOOP = "ΔT = Q / (ṁ × cp)"
EQ_PUMP = "Q_max(k) = Q₁ × k^0.65 · P_pump = k × P_max × speed³"
EQ_CHIP = "T_chip = T_supply + ΔT/2 + q_bank × R_th(flow)"
EQ_DEW = "T_supply ≥ max(setpoint, dew point + 2 K)"
EQ_STRAINER = "Δp_strainer = m × 10 kPa × (flow / 340)² · head = Δp_strainer + Δp_exchanger + Δp_rack"
EQ_NPSH = "NPSHa = (p_atm + p_tank − Δp_suction − p_v(T_return)) / ρg · ratio = NPSHa / NPSH3"

EXPLAINS = [
    Explain(
        id="approach",
        title="Approach temperature",
        equation=EQ_APPROACH,
        inputs=["facility supply", "facility flow", "heat", "coolant flow", "coolant supply"],
        explanation=L(
            novice=(
                "A heat exchanger is a wall between two liquids flowing "
                "in opposite directions, and pushing heat through a "
                "wall needs a temperature difference. So the rack's "
                "liquid always leaves a little warmer than the building "
                "water arriving. That gap is called the approach. With "
                "the building-water valve fully open it is small, about "
                "3 degrees at full load, which is why a rack can run on "
                "warm water at all. Most of the time the gap you see is "
                "bigger than that on purpose: the cooling box closes "
                "its valve part way so the rack's liquid stays at the "
                "temperature it was asked for instead of getting as "
                "cold as it could. The gap only becomes a problem when "
                "the valve is fully open and still not enough, which "
                "happens when too little building water arrives or the "
                "plates inside are dirty."
            ),
            standard=(
                "The approach is the exchanger's cold-end gap: coolant "
                "leaving minus facility water arriving. The exchanger "
                "is a counterflow effectiveness-NTU model. C_s and C_p "
                "are the two streams' capacity rates (mass flow × "
                "specific heat), C_min the smaller, and ε the "
                "effectiveness, which depends on the conductance UA and "
                "both flows. Calibrated to 3.0 K at the design point "
                "(220 kW, 340 L/min, facility branch wide open), the "
                "middle of the 2–5 K real units are specified at. Two "
                "readings matter. With the valve throttled the approach "
                "is whatever keeps the supply on its setpoint, 15 K on "
                "17 °C water, and it is a choice, not a limit. With the "
                "valve wide open it is the least the exchanger can do, "
                "and supply = facility + approach. It grows with heat, "
                "grows fast when the facility branch is starved (the "
                "water side becomes C_min and its own temperature rise "
                "is the limit) and grows with fouling. It shrinks a "
                "little when coolant flow falls, because a small hot "
                "stream is easier to cool."
            ),
            expert=(
                "Counterflow ε-NTU: a = Q(1/(ε·C_min) − 1/C_s), "
                "1/UA = (1/UA₀)[0.55(ṁs₀/ṁs)^0.65 + 0.40(ṁp₀/ṁp)^0.65 "
                "+ 0.05] + R_f, UA₀ = 47.4 kW/K (3.0 K at 220 kW, "
                "C_s 22.4, C_p 36.7 kW/K; = Q/LMTD). Valve throttles "
                "C_p to hold setpoint; a_open applies only when "
                "saturated. Starved branch: C_p = C_min, a ≥ Q/C_p − "
                "Q/C_s."
            ),
        ),
    ),
    Explain(
        id="loop-dt",
        title="Loop temperature rise",
        equation=EQ_LOOP,
        inputs=["heat", "flow", "supply", "return"],
        explanation=L(
            novice=(
                "Liquid warms as it collects heat, by a knowable "
                "amount: the heat added, divided by how much liquid is "
                "flowing and how much heat that liquid can hold. Less "
                "flow or more heat means a hotter return pipe. The "
                "same one-line rule runs the building side too. Once "
                "things have settled the two sides carry the same "
                "heat. While the rack's liquid is still warming up or "
                "cooling down, the difference between them is exactly "
                "the heat going into, or coming out of, the liquid "
                "itself."
            ),
            standard=(
                "Return = supply + Q/(ṁ·cp), where ṁ·cp is mass flow "
                "times the liquid's specific heat. On the rack loop Q "
                "is the IT heat on every tick. On the facility loop Q "
                "is the heat crossing the exchanger, and the two differ "
                "by what the coolant inventory is storing: IT heat = "
                "exchanger heat + M·dT/dt, with M the heat capacity of "
                "200 litres of coolant and the plate pack (about "
                "815 kJ/K). The coolant's density and specific heat "
                "are read every tick, at its temperature, from Dow's "
                "table for 30% propylene glycol. "
                "At steady state the storage term is zero and a CDU "
                "does what it is for, making three numbers equal: IT "
                "heat, rack-side ṁ·cp·ΔT, facility-side ṁ·cp·ΔT. The "
                "tests assert the closed ledger on every tick. The "
                "facility rise is not fixed: the valve throttles flow, "
                "so cold water leaves with a large rise on a small flow."
            ),
            expert=(
                "Q_IT = ṁ₂cp₂ΔT₂ per tick; ṁ₁cp₁ΔT₁ = Q_hx = Q_IT − "
                "M·dT_s/dt, M(T) ≈ 815 kJ/K at 32 °C; all asserted. "
                "Coolant ρ(T), cp(T) from Dow's 30% PG table (cp 3.88 "
                "at 32 °C), water 4.186 kJ/kg·K. ΔT₁ floats with the valve; the "
                "branch is sized for 6 K at 220 kW wide open."
            ),
        ),
    ),
    Explain(
        id="pump-flow",
        title="Pump flow & power",
        equation=EQ_PUMP,
        inputs=["pumps alive", "flow", "pump speed", "pump power"],
        explanation=L(
            novice=(
                "Two pumps pushing the same loop don't give twice the "
                "flow — the pipes push back harder as flow rises, so "
                "the second pump adds only about sixty percent more. "
                "The upside: losing one pump costs much less than half "
                "the flow. Pump electricity grows with the cube of "
                "speed, the same steep law as the server fans in the "
                "R760 twin."
            ),
            standard=(
                "Parallel pumps share one system curve: delivered flow "
                "scales like k^0.65, so 3 pumps ≈ 2× one pump, and the "
                "controller normally runs N+1 pumps at partial speed. "
                "A failure makes survivors ramp, and because power "
                "goes with speed cubed the ramp is expensive per "
                "L/min. Flow then feeds three places at once: the loop "
                "rise, the cold plate's convective resistance, and the "
                "coolant-side film in the exchanger. Hydraulics and "
                "heat transfer are one chain."
            ),
            expert=(
                "Pump∩system: Q(k) ∝ k^0.65 (lumped), speed = "
                "setpoint/Q_max(k) clamped, P = k·P_max·s³. Affinity "
                "laws; flow enters ΔT, R_th and the secondary film "
                "term of UA."
            ),
        ),
    ),
    Explain(
        id="chip-temp",
        title="Silicon temperature",
        equation=EQ_CHIP,
        inputs=["coolant supply", "loop rise", "bank heat", "coolant flow", "silicon temp"],
        explanation=L(
            novice=(
                "A chip under a cold plate runs warmer than the "
                "coolant by two steps: the coolant itself warms as it "
                "crosses the rack (the average bank sees about half "
                "that rise), and the cold plate and the paste under it "
                "add the biggest step, about 20 degrees at full power. "
                "That last step grows when the coolant slows down, "
                "because slow liquid picks heat off the metal less "
                "well. Add the supply temperature and that's the chip. "
                "Everything upstream, the building water, the heat "
                "exchanger's gap and the pumps' flow, shows up in this "
                "one number."
            ),
            standard=(
                "The chain's last link: supply + half the loop rise "
                "(the mean bank position) + the cold plate's R_th "
                "times the bank's heat. R_th is 0.5 K/kW at the "
                "nominal 340 L/min, so 20 K at a full 40 kW bank, an "
                "estimate inside the 9–31 K that published cold-plate "
                "figures give a 1 kW-class GPU. Six tenths of it is "
                "conduction through die, interface and plate base and "
                "does not care about flow; the rest is convection in "
                "the plate's channels and goes like flow^−0.8, so one "
                "pump at 210 L/min raises R_th to 0.594. The IRC "
                "targets 85 °C and trays trip at 87 °C, also "
                "estimates, chosen inside the 83–95 °C that secondary "
                "sources quote; NVIDIA publishes no limit. With a "
                "realistic exchanger this last link is the largest "
                "term in the chain, which is where the industry puts "
                "it."
            ),
            expert=(
                "T_die ≈ T_sup + Q/(2ṁcp) + R_th(flow)·q_bank, "
                "first-order lag τ=15 s. R_th = 0.5·[0.6 + "
                "0.4·(340/flow)^0.8] K/kW-bank (published 9–31 K per "
                "kW-chip), target 85, trip 87 (published 83–95). At "
                "rating: 3 K approach + 4.9 K half rise + 20 K plate."
            ),
        ),
    ),
    Explain(
        id="dew-floor",
        title="The condensation floor",
        equation=EQ_DEW,
        inputs=["dew point", "setpoint", "coolant supply", "dew margin"],
        explanation=L(
            novice=(
                "Anything colder than the room's dew point sweats — "
                "the cold-drink effect. Inside a rack, that sweat is "
                "water on live electronics. So the CDU has a hard "
                "floor: it lets through less of the building's cold "
                "water so the pipes never get cold enough to condense, "
                "no matter what an operator asks for. A real heat "
                "exchanger is good enough to chill the rack's liquid "
                "almost to the building water's temperature, so this "
                "floor is in use most of the time. On a humid day, the "
                "room sets your coolant temperature."
            ),
            standard=(
                "The CDU holds supply ≥ dew point + margin on every "
                "tick. In ordinary running the facility valve does it, "
                "throttling until the supply sits at max(setpoint, dew "
                "+ 2 K); if the dew point jumps, the guard lifts the "
                "supply at once rather than waiting for the loop to "
                "warm. With a 3 K exchanger the floor matters more "
                "than it used to: on 17 °C water an unthrottled full "
                "rack would be supplied at about 20 °C, inside reach "
                "of a humid room's dew point. The operator's setpoint "
                "only matters while it is above the dew floor; when "
                "humidity rises, the floor rises through it and the "
                "log says so. Colder is not always available, which "
                "surprises people used to air."
            ),
            expert=(
                "T_sup target = max(setpoint, dew+2), held by the "
                "primary valve; dew+2 also enforced as an instant "
                "clamp. With a_open ≈ 3 K the valve is throttled on "
                "any facility water below target − a_open."
            ),
        ),
    ),
    Explain(
        id="strainer",
        title="Strainer and pressure drops",
        equation=EQ_STRAINER,
        inputs=["strainer clog", "flow", "pressure drop", "pump speed"],
        explanation=L(
            novice=(
                "Pushing liquid through anything takes pressure, and the "
                "pressure needed grows with the square of the flow: twice "
                "the flow needs four times the push. A strainer that is "
                "filling with dirt needs more push for the same flow, so "
                "its gauge climbs while the other gauges stay where they "
                "were. The pumps simply run faster to make up for it, so "
                "the temperatures do not change at first. Only when the "
                "pumps are already flat out does the flow drop. These "
                "gauges are assumed for teaching: the maker of this unit "
                "has not said it has them."
            ),
            standard=(
                "Each element's drop goes as flow squared, so drop ÷ flow² "
                "measures the element and not the operating point. The "
                "CDU's 60 kPa at 340 L/min is split into a 10 kPa strainer "
                "and 50 kPa for the exchanger's coolant side and piping; "
                "the rack side adds its branches' drop, 50 kPa at 60 L/min "
                "a bank, 64 kPa with five banks. A clog multiplies the "
                "strainer's share by m. Flow control raises pump speed to "
                "hold the setpoint until the pumps reach 100%, then flow "
                "falls. Service is called at twice the clean drop ÷ flow². "
                "Fouling in this model adds thermal resistance only, so "
                "the exchanger's drop does not move when it fouls; a real "
                "coated plate pack would likely raise it too. All three "
                "pressures are estimates and the gauges are assumed: Dell "
                "publishes none for the C7000."
            ),
            expert=(
                "Δp_i = K_i·Q²; K_s = m·K_s0 (10 of 60 kPa inside the "
                "CDU at 340). Q_max(k) derated by √((1+r/k²)/(1+x+r/k²)), "
                "x = (m−1)·10/(60 + 50·(340/n/60)²), r = 3.8. Alarm at K_s/K_s0 ≥ 2. "
                "Fouling is thermal only; gauges assumed."
            ),
        ),
    ),
    Explain(
        id="npsh",
        title="Suction pressure and NPSH",
        equation=EQ_NPSH,
        inputs=["tank charge", "altitude", "strainer", "return temperature",
                "NPSH ratio"],
        explanation=L(
            novice=(
                "Warm liquid boils if the pressure on it falls low enough, "
                "and the lowest pressure in the whole loop is at the "
                "mouth of the pumps. The loop is sealed, so its pressure "
                "comes from a small tank with a cushion of gas, added to "
                "the weight of the air outside. The strainer in front of "
                "the pumps takes some of that pressure away, and warmer "
                "liquid boils more easily. What is left over, measured as "
                "a height of liquid, is what the pumps have to work with. "
                "Each pump needs a certain amount, and a pump working "
                "harder needs more. Divide what is there by what is "
                "needed: above 1.3 is comfortable, below 1 the liquid "
                "boils inside the pump. The tank and pump figures are "
                "estimates made for this model."
            ),
            standard=(
                "The tank fixes the loop's pressure only where it joins. "
                "Joined at the pump suction, the inlet sits at room "
                "pressure plus the tank's gauge pressure, less the "
                "strainer and the suction pipe (both as flow squared). "
                "Subtract the coolant's vapour pressure at the return "
                "temperature and divide by ρg for NPSH available. Each "
                "pump needs NPSH3, the figure at which its head has "
                "already fallen 3%: 2.0 m at the design point here, with "
                "a floor that follows speed squared and a part that "
                "follows flow squared, the shape of a measured curve. The "
                "twin warns below a ratio of 1.3 and calls the pumps "
                "cavitating below 1, where it holds the flow to the point "
                "at which need meets supply. Joined on the discharge, the "
                "same tank leaves the inlet a whole pump head lower. The "
                "top of the rack sits ρg × its height below the tee, and "
                "below room pressure it draws air in. The Hydraulic "
                "Institute's guideline gives 1.1 for general industrial "
                "pumps; the pump, tank, strainer and vent figures are "
                "estimates, and Dell publishes none for the C7000."
            ),
            expert=(
                "p_s = p_atm(h) + p_tank,g − (m·10 + 5)(Q/340)² kPa "
                "(suction tee); p_s = p_tee − head (discharge tee). p_v = "
                "0.905·p_sat,water (Raoult). NPSH3 = 3.85·(0.410 n² + "
                "0.590 (q/170)²) m. Break-off flow where NPSHa = NPSH3. "
                "p_top = p_tee − ρg·z. Estimates except p_atm, p_sat, ρ."
            ),
        ),
    ),
]
