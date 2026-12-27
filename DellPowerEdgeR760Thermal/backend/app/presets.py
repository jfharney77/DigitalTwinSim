"""Presets and the teaching layer (spec §4, §7, §8) — backend data.

Config presets, workload presets, guided scenarios (scripted walkthroughs
that set the scenario and narrate what to watch), and Explain-mode entries
(the equation behind each key readout, with placeholders the frontend
substitutes with live values). Explain and scenario prose carries reading
levels — the natural authoring surface in a twin whose trace states are
numbers rather than sentences.
"""

from __future__ import annotations

from .leveling import L
from .models import (
    ConfigPreset,
    Environment,
    Explain,
    GuidedScenario,
    RoomSettings,
    Scenario,
    ServerConfig,
    SimEvent,
    Workload,
    WorkloadPreset,
)

# --- Config presets (spec §7 build panel) ---------------------------------

ENTRY = ServerConfig(
    sockets=1, cpu_tdp_w=150, heatsink="standard", fan_kit="standard",
    dimms=8, chassis="24x2.5", drives=2, gpus_double_wide=0,
    accels_single_wide=0, io_card_w=20, psu_count=2, psu_capacity_w=800,
    redundancy="1+1",
)

BALANCED = ServerConfig(
    sockets=2, cpu_tdp_w=250, heatsink="high-performance", fan_kit="standard",
    dimms=16, chassis="24x2.5", drives=8, io_card_w=25,
    psu_count=2, psu_capacity_w=1400, redundancy="1+1",
)

MAX_CPU = ServerConfig(
    sockets=2, cpu_tdp_w=350, heatsink="high-performance", fan_kit="gold",
    dimms=32, chassis="16xE3.S", drives=16, gpus_double_wide=0,
    accels_single_wide=0, io_card_w=100, psu_count=2, psu_capacity_w=2400,
    redundancy="1+1",
)

GPU_NODE = ServerConfig(
    sockets=2, cpu_tdp_w=300, heatsink="high-performance", fan_kit="gold",
    dimms=32, chassis="16xE3.S", drives=8, gpus_double_wide=2,
    accels_single_wide=0, io_card_w=100, psu_count=2, psu_capacity_w=2400,
    redundancy="1+1",
)

CONFIG_PRESETS = [
    ConfigPreset(id="entry", name="Entry", config=ENTRY,
                 blurb="1× 150 W CPU, 8 DIMMs, 2 SSDs — the modest baseline."),
    ConfigPreset(id="balanced", name="Balanced", config=BALANCED,
                 blurb="2× 250 W CPUs, 16 DIMMs — the mainstream build."),
    ConfigPreset(id="max-cpu", name="Max CPU", config=MAX_CPU,
                 blurb="2× 350 W CPUs, 32 DIMMs, Gold fans — the 350 W problem."),
    ConfigPreset(id="gpu-node", name="GPU node", config=GPU_NODE,
                 blurb="2× double-wide 300 W GPUs — lane B earns its fan floor."),
]

# --- Workload presets (spec §4) -------------------------------------------

IDLE = Workload()
WEB = Workload(cpu_pct=35, mem_pct=30, storage_pct=20, gpu_pct=0)
DATABASE = Workload(cpu_pct=60, mem_pct=75, storage_pct=70, gpu_pct=0)
HPC = Workload(cpu_pct=100, mem_pct=80, storage_pct=10, gpu_pct=0)
AI_TRAINING = Workload(cpu_pct=50, mem_pct=70, storage_pct=40, gpu_pct=100)

WORKLOAD_PRESETS = [
    WorkloadPreset(id="idle", name="Idle", workload=IDLE),
    WorkloadPreset(id="web", name="Web serving", workload=WEB),
    WorkloadPreset(id="database", name="Database", workload=DATABASE),
    WorkloadPreset(id="hpc", name="HPC", workload=HPC),
    WorkloadPreset(id="ai", name="AI training", workload=AI_TRAINING),
]

# --- Guided scenarios (spec §8 — the differentiator) ----------------------

GUIDED_SCENARIOS = [
    GuidedScenario(
        id="idle-to-full",
        title="Idle to full load",
        narration=[
            L(
                novice=(
                    "The server starts idle and, two minutes in, is given "
                    "everything at once: full processor load. Watch the "
                    "order things happen in. Power jumps immediately — "
                    "electricity has no inertia. Temperature climbs over "
                    "tens of seconds, because metal takes time to heat. "
                    "And the fans respond after the temperature, because "
                    "they react to what the sensors read. Nothing here is "
                    "instant except the watts."
                ),
                standard=(
                    "From idle, the HPC workload lands at t=120 s. Watch "
                    "the strip charts' order of events: power steps up "
                    "instantly, CPU temperature follows with its ~20 s "
                    "time constant, and fan rpm trails the temperature — "
                    "the controller reacts to what the thermal mass has "
                    "only begun to show. The lag between cause and effect "
                    "is the whole lesson of §5.2."
                ),
                expert=(
                    "HPC at t=120. Order: P step, T first-order (τ≈20 s), "
                    "rpm trails via P-control. Lag is the lesson."
                ),
            ),
        ],
        question="How many seconds pass between the power step and the fans reaching their new steady speed?",
        scenario=Scenario(
            config=BALANCED, workload=IDLE, environment=Environment(),
            duration_s=600,
            events=[SimEvent(at_s=120, action="set-workload", workload=HPC)],
        ),
    ),
    GuidedScenario(
        id="fan-feedback",
        title="The fan-power feedback loop",
        narration=[
            L(
                novice=(
                    "Ignore the first minute: the processors sprint "
                    "briefly and the fans overshoot before settling, and "
                    "the event log says when the sprint ends. After that "
                    "the workload never changes in this run — only the "
                    "room gets hotter, from 22 to 40 degrees, at three "
                    "minutes. Yet the "
                    "server's electricity bill rises. Why? The fans. "
                    "Hotter intake air means the fans must spin faster to "
                    "hold the processors at temperature, fan power rises "
                    "with the cube of speed, and those extra watts come "
                    "through the same power supplies as everything else. "
                    "Cooling is not free, and this run makes you watch "
                    "yourself pay for it. Forty degrees is hotter than a "
                    "server room is allowed to get; think of it as the "
                    "day the air conditioning fails. The before-and-after "
                    "table under this text fills in once the room has "
                    "warmed, so you do not have to remember the numbers. "
                    "One thing to know before you read it: in this model "
                    "the processors use exactly the same watts hot as "
                    "cold, so every extra watt you see is the fans. Real "
                    "chips leak a little more power when they are hot, so "
                    "a real machine would rise slightly more than this "
                    "one does."
                ),
                standard=(
                    "Constant HPC workload (CPUs at 100%); at t=180 s the "
                    "inlet rises from 22 to 40 °C. The first minute is "
                    "warm-up: the turbo boost window runs out at t=60 s "
                    "(logged) and the fan controller overshoots before "
                    "it settles, so take the baseline from the last "
                    "seconds before the step. From there compute work is "
                    "unchanged, but wall power climbs anyway: the fans "
                    "ramp from just over half speed to about 90% to hold "
                    "the CPUs at target against hotter air, fan power "
                    "goes with rpm³, and that overhead routes through the "
                    "PSUs like any other load. Watch the fan power "
                    "(overhead) row in the instruments: CPU power does "
                    "not move and fan power roughly quadruples. 40 °C is "
                    "past the ASHRAE A2 allowable limit of 35 °C, a "
                    "cooling-failure condition and not a design point, "
                    "and the rules panel flags it. The before-and-after "
                    "table below fills in once the step has happened. "
                    "That CPU power holds exactly constant is a modelling "
                    "choice, not a measurement: the engine has no "
                    "temperature-dependent leakage term, so the fan "
                    "contribution can be read on its own. Real silicon "
                    "leaks more when hot, so a hall would show a wall "
                    "delta slightly above the fan term alone."
                ),
                expert=(
                    "Fixed HPC load, inlet 22→40 at t=180 (past A2 "
                    "allowable). Boost ends t=60; baseline at t=179. Wall "
                    "rises on fan rpm³ overhead alone, ~56→90% rpm. The "
                    "loop, priced in the before/after table. No "
                    "T-dependent leakage term: constant P_cpu is a "
                    "modelling choice, so the wall delta is the fan term "
                    "alone and reads low against a real hall."
                ),
            ),
        ],
        question="How many watts of wall power did 18 °C of room temperature cost, at constant work?",
        scenario=Scenario(
            config=BALANCED, workload=HPC, environment=Environment(),
            duration_s=720,
            events=[SimEvent(at_s=180, action="set-inlet", value=40)],
        ),
    ),
    GuidedScenario(
        id="kill-a-fan",
        title="Kill a fan",
        narration=[
            L(
                novice=(
                    "Ignore the first minute: the processors sprint "
                    "briefly, then drop back to their normal power, and "
                    "the fans overshoot before settling. That drop is "
                    "the sprint ending, not the processors slowing down "
                    "to protect themselves, and the event log says so. "
                    "Six fans share the work of moving air; at three "
                    "minutes, one of them dies. The machine does not "
                    "overheat — the surviving five simply spin faster to "
                    "move the same air. But look at the cost: five fans "
                    "at higher speed use more electricity than six at "
                    "lower speed, because fan power grows so steeply with "
                    "speed. Redundancy works, and it is never free. The "
                    "before-and-after table under this text compares the "
                    "moment before the failure with now. Be careful "
                    "taking the size of that cost to real hardware: this "
                    "model simply adds up the airflow of whichever fans "
                    "are running, so five faster fans move exactly what "
                    "six slower ones did. A real machine recovers less "
                    "than that, partly because some air leaks back "
                    "through the stopped fan."
                ),
                standard=(
                    "Under HPC load, fan 3 fails at t=180 s. Before that, "
                    "at t=60 s, CPU power steps down about 75 W: the "
                    "turbo boost window ending (logged), not a throttle. "
                    "A throttle shows as a red THROTTLING banner in the "
                    "instruments, and this run never raises one. The "
                    "survivors ramp to restore airflow and the CPUs "
                    "barely notice — that is the redundancy working. The "
                    "bill shows up in fan power: five fans running "
                    "faster draw more than six running slower (rpm³ "
                    "again), so total power rises even as cooling "
                    "capacity merely recovers. The before-and-after table "
                    "below holds the t=179 s baseline for you. The size "
                    "of the penalty is the model's: airflow superposes "
                    "linearly across live fans, with no fan curve against "
                    "the chassis impedance and no backflow through the "
                    "dead rotor, so the survivors here recover the lost "
                    "flow exactly and real hardware would not."
                ),
                expert=(
                    "Fan 3 dies at t=180 under HPC. Boost ends t=60 (not "
                    "a throttle). Survivors ramp; ΔT holds; fan watts "
                    "rise (rpm³ across 5 > 6). Linear airflow "
                    "superposition, no dead-rotor bypass — the ratio is "
                    "the model's, optimistic for N+1 sizing."
                ),
            ),
        ],
        question="Is total fan power higher before or after the failure, once temperatures re-settle?",
        scenario=Scenario(
            config=BALANCED, workload=HPC, environment=Environment(),
            duration_s=600,
            events=[SimEvent(at_s=180, action="kill-fan", index=2)],
        ),
    ),
    GuidedScenario(
        id="fans-hunt",
        title="Why the fans hunt",
        narration=[
            L(
                novice=(
                    "The same fan failure as \"Kill a fan\", watched for "
                    "how the fans behave rather than what they cost. When "
                    "fan 3 dies at three minutes, the other five speed up, "
                    "go too far, slow down too far, and swing back and "
                    "forth about every 20 seconds for more than a minute. "
                    "The reason is the rule behind the fan speed: every "
                    "second it adds the temperature error to the speed. It "
                    "keeps adding while the processor is already cooling, "
                    "so it always overshoots. The swings shrink by the "
                    "same small fraction each second however hard that rule "
                    "pushes, so turning it up or down cannot make them die "
                    "out sooner. The comparison below runs the same failure "
                    "with two other rules that also watch how fast the "
                    "error is changing. They move the fans once and stop: "
                    "two changes of direction in the whole run instead of "
                    "44, and about 7% less fan energy. Switch the fan "
                    "controller in the build panel to try either one on "
                    "any scenario. None of these rules is Dell's own fan "
                    "firmware, which is not published."
                ),
                standard=(
                    "Balanced build under HPC, fan 3 dies at t=180 s, as "
                    "in \"Kill a fan\". The default fan law adds kp × error "
                    "to the speed every second (kp = 3), which makes it an "
                    "integral controller. Around the CPU's 20 s thermal "
                    "mass that is a second-order loop whose poles have "
                    "modulus √(1 − 1/20) = 0.975 per second for every kp: "
                    "the gain sets the period, never the decay. With the "
                    "engine's own plant gain at 67.1% and five fans (0.67 K "
                    "per point of rpm) the model predicts a 19.5 s period "
                    "and an envelope that takes 152 s to fall to 2%; the "
                    "trace rings at 19.5 s. The comparison below runs the "
                    "same scenario under a PI controller with its gain "
                    "scheduled on the plant (2 reversals against 44, fan "
                    "energy 12.86 kJ against 13.77) and under a fixed-gain "
                    "PI. Its margins table adds an illustrative 2 s sensor "
                    "lag and 3 s fan lag: the integral loop goes unstable "
                    "and both PIs keep more than 60° of phase margin. The "
                    "controllers are for this model's plant, not a "
                    "description of iDRAC's firmware."
                ),
                expert=(
                    "u += kp·e is integral control. A = [[1−a, −ag], "
                    "[K(1−a), 1−aKg]], det A = 1 − a: |λ| = 0.975/s for any "
                    "kp. ĝ = 0.67 K/% at 67.1% (5 fans) → T = 19.5 s, "
                    "2% envelope 152 s; measured 19.5 s. Scheduled PI "
                    "(Kc = λ/ĝ(u*), Ti = τ): 2 reversals vs 44, 12.86 vs "
                    "13.77 kJ. With 2 s + 3 s lags: integral PM −55°, PI "
                    "+63°. Not iDRAC's algorithm."
                ),
            ),
        ],
        question=(
            "The pole modulus and the margins table below say it before you "
            "try: if you doubled the default controller's gain, would the "
            "fans settle sooner after the failure?"
        ),
        scenario=Scenario(
            config=BALANCED, workload=HPC, environment=Environment(),
            duration_s=600,
            events=[SimEvent(at_s=180, action="kill-fan", index=2)],
        ),
    ),
    GuidedScenario(
        id="350w-problem",
        title="The 350 W problem",
        narration=[
            L(
                novice=(
                    "The biggest processors this server takes run hot "
                    "enough that the room itself becomes part of the "
                    "specification. This run puts the maximum "
                    "configuration in a warm room — 35 degrees, still "
                    "within what data-center standards allow — and full "
                    "load. Watch the throttle margin shrink: the fans max "
                    "out, the processors slow themselves down to survive "
                    "the first minute, and even once they settle the fans "
                    "stay flat out with almost nothing left in reserve. "
                    "The same machine in a 22-degree "
                    "room never breaks a sweat. That is why the spec "
                    "sheets restrict ambient ranges for top-TDP builds."
                ),
                standard=(
                    "The Max CPU preset (2× 350 W, Gold fans) at 100% "
                    "load in a 35 °C room — inside ASHRAE A2's allowable "
                    "band, and yet: fans saturate at 100%, CPU temperature "
                    "walks up to the 98 °C throttle line, and performance "
                    "is clipped through the boost window. It then settles "
                    "a few degrees under the line with the fans pinned — "
                    "no airflow left to spend. At 22 °C the identical "
                    "build holds full speed with the fans well short of "
                    "maximum. Maximum-TDP "
                    "configurations constrain the supported ambient "
                    "range — the validation panel's warning, demonstrated."
                ),
                expert=(
                    "2×350 W @ 100%, 35 °C inlet: fans pin, T→98, clamp "
                    "engages through boost, settles ~94 °C at 100% rpm. "
                    "Same build at 22 °C: margin. QED ambient restriction."
                ),
            ),
        ],
        question="At what inlet temperature does this build first start throttling under full load?",
        scenario=Scenario(
            config=MAX_CPU, workload=HPC,
            environment=Environment(inlet_c=35),
            duration_s=900,
        ),
    ),
    GuidedScenario(
        id="recirculation",
        title="Recirculation death spiral",
        narration=[
            L(
                novice=(
                    "A badly arranged server room can feed a machine its "
                    "own hot exhaust. This run raises that recirculation "
                    "step by step: warmer intake means hotter exhaust, "
                    "which means an even warmer intake. Past a point the "
                    "loop feeds itself and temperature runs away until "
                    "the server shuts itself off to survive. This is why "
                    "data centers obsess over hot-aisle containment."
                ),
                standard=(
                    "Recirculation mixes a fraction of the server's own "
                    "exhaust back into its inlet, and it ratchets up "
                    "mid-run: 30% at t=120, 60% at t=300, 85% at t=420. "
                    "Each step raises the effective inlet, which raises "
                    "the exhaust, which raises the inlet — positive "
                    "feedback. At high fractions the loop diverges, the "
                    "effective inlet crosses the emergency threshold, and "
                    "the server powers off. Containment is what keeps "
                    "this knob near zero in a real hall."
                ),
                expert=(
                    "Recirc 30/60/85% steps. Inlet_eff = inlet + "
                    "r·(exhaust−inlet) diverges; emergency power-off. "
                    "Containment, argued by simulation."
                ),
            ),
        ],
        question="At which recirculation fraction does the loop stop converging?",
        scenario=Scenario(
            config=BALANCED, workload=DATABASE, environment=Environment(),
            duration_s=720,
            events=[
                SimEvent(at_s=120, action="set-recirculation", value=30),
                SimEvent(at_s=300, action="set-recirculation", value=60),
                SimEvent(at_s=420, action="set-recirculation", value=85),
            ],
        ),
    ),
    GuidedScenario(
        id="starved-aisle",
        title="Starved aisle",
        narration=[
            L(
                novice=(
                    "Here the server is one of twenty in a row, all "
                    "breathing from one closed-in cold aisle that cooling "
                    "units fill with cold air. The aisle starts with a "
                    "little more air than the servers want, so the spare "
                    "air leaks out through the gaps in the walls: cold air "
                    "paid for and never used. At t=300 the cooling units "
                    "send less air than the servers pull. The missing air "
                    "has to come from somewhere, and it comes in through "
                    "the same gaps, from the hot side: the servers start "
                    "breathing their own exhaust. Their processors warm, "
                    "so the fans speed up, which pulls even more air the "
                    "cooling units are not sending, so even more of it is "
                    "exhaust. At t=600 the gaps are sealed almost shut: the "
                    "hot air can no longer get in, but now the fans fight "
                    "a vacuum and run flat out. At t=900 the supply goes "
                    "back up and the fans fall to their slowest speed. This "
                    "is a simple sketch of a whole aisle with one pressure, "
                    "not a detailed airflow simulation."
                ),
                standard=(
                    "This server stands for a row of 20 identical ones fed "
                    "by one contained cold aisle (aisle mode). The cooling "
                    "units start at 60% of what the row's fans move flat "
                    "out in free air, with a leaky containment (0.1 m² of "
                    "gaps): the aisle sits about 1 Pa above the hot side "
                    "and the surplus leaves as bypass. At t=300 the supply "
                    "drops to 42%. The aisle goes negative and exhaust "
                    "comes back in through the gaps: about 20% of what the "
                    "servers breathe at the old fan speed. The CPUs warm, "
                    "the controller raises the fans from about 55% to 73%, "
                    "and recirculation rises to about 35%, the inlet to "
                    "29.5 °C and fan power from 15 W to 34 W per server. "
                    "At t=600 the gaps close to 0.01 m²: recirculation "
                    "falls to about 14%, but the aisle drops to −111 Pa "
                    "and the fans pin at 100% (90 W). At t=900 the supply "
                    "returns to 60% and the fans fall to the floor. One "
                    "lumped aisle pressure, not CFD."
                ),
                expert=(
                    "Row of 20, A = 0.1 m². Q_c/Q_free,max 0.60 → 0.42 at "
                    "t=300: p < 0, r ≈ 20% at the old ω, 35% after the fan "
                    "loop (ω 0.55 → 0.73, P_fan ×2.3). t=600: A → 0.01 "
                    "m², r ≈ 14%, p ≈ −111 Pa, ω = 1. t=900: Q_c back to "
                    "0.60, ω → floor. Lumped single-pressure aisle."
                ),
            ),
        ],
        question=(
            "After t=300 the fans speed up to cool the processors. Why does "
            "that make the air they breathe hotter, and what does sealing "
            "the gaps at t=600 cost instead?"
        ),
        scenario=Scenario(
            config=BALANCED, workload=HPC,
            environment=Environment(
                recirculation_mode="aisle", supply_ratio=0.6, leak_area_m2=0.1,
            ),
            duration_s=1200,
            events=[
                SimEvent(at_s=300, action="set-supply-ratio", value=0.42),
                SimEvent(at_s=600, action="set-leak-area", value=0.01),
                SimEvent(at_s=900, action="set-supply-ratio", value=0.6),
            ],
        ),
    ),
    GuidedScenario(
        id="cooling-stops",
        title="When the cooling stops",
        narration=[
            L(
                novice=(
                    "Twenty of these servers share one small room, and "
                    "together they give off about 14 kilowatts of heat, as "
                    "much as seven kitchen ovens. Two minutes into this "
                    "run the room's cooling plant stops, and it takes ten "
                    "minutes to restart. The servers keep working the "
                    "whole time. The panel below shows the room's air in "
                    "three cases. With nothing on the battery backup, the "
                    "air passes 27 °C in under a minute and 35 °C after "
                    "about six and a half minutes, and it reaches about "
                    "38 °C before the cooling returns. That is slower than "
                    "the air alone would manage, because the metal of the "
                    "servers and the walls soak up heat too. With the "
                    "cooling units' fans kept running on the backup, the "
                    "cold water still sitting in them takes heat as well, "
                    "and the air peaks near 32 °C. With the water pumps "
                    "kept running too, all the cold water in the pipes "
                    "joins in, and the air stays under 24 °C. Every size "
                    "and weight of this room is a guess, so the panel also "
                    "shows how far the answer moves when a guess is "
                    "halved or doubled."
                ),
                standard=(
                    "Balanced build under HPC as one of a row of twenty: "
                    "14.3 kW into a 72 m³ room supplied at 22 °C. The "
                    "cooling plant stops at t=120 s and restarts 600 s "
                    "later. The room's air holds 87 kJ/K, so alone it "
                    "would warm at 0.16 K/s. The panel below runs a lumped "
                    "room (air, server and rack metal, coil water, loop "
                    "water, a concrete envelope) three ways. Nothing on "
                    "the UPS: 27 °C after 48 s, 35 °C after 6.4 min, a "
                    "peak of 38.5 °C. Cooling-unit fans on the UPS, so "
                    "the 50 L in the coils still takes heat: 27 °C after "
                    "4.6 min, a peak of 32.1 °C. Fans and pumps on the "
                    "UPS, so the 0.5 m³ loop takes it: a peak of 23.8 °C. "
                    "The row's own fans speed up as the room warms, which "
                    "adds up to 0.9 kW to the heat. All room constants "
                    "are estimates; the range in the panel moves each one "
                    "at a time. The chassis view above still holds the "
                    "inlet at 22 °C unless you play the room's air into "
                    "it from the panel."
                ),
                expert=(
                    "20 × 713 W = 14.3 kW, 72 m³, supply 22 °C; plant off "
                    "at 120 s for 600 s. Ca 87 kJ/K, Cs 396 kJ/K, coil "
                    "50 L, loop 0.5 m³, concrete behind a 4 W/(m²·K) film. "
                    "No UPS: 27 °C at 48 s, 35 °C at 6.4 min, peak "
                    "38.5 °C. CRAH fans: 27 °C at 4.6 min, peak 32.1 °C. "
                    "Fans and pumps: peak 23.8 °C. Server fan power adds "
                    "up to 0.9 kW. All room constants estimates."
                ),
            ),
        ],
        question=(
            "The panel says how small the chilled-water loop can be: with "
            "fans and pumps on the UPS, would a 0.1 m³ loop keep the air "
            "under 27 °C through this ten-minute restart?"
        ),
        scenario=Scenario(
            config=BALANCED, workload=HPC,
            environment=Environment(room=RoomSettings()),
            duration_s=1500,
        ),
    ),
    GuidedScenario(
        id="psu-sweet-spot",
        title="PSU efficiency sweet spot",
        narration=[
            L(
                novice=(
                    "Power supplies waste a little of everything that "
                    "passes through them, and how much depends on how "
                    "hard they are working — they are least efficient "
                    "when barely loaded and most efficient near half "
                    "load. This run kills one of the two supplies "
                    "mid-run at constant work: the survivor carries "
                    "everything, its operating point shifts, and the "
                    "wall wattage changes even though the computer's "
                    "work did not."
                ),
                standard=(
                    "Same database workload throughout; at t=300 s one "
                    "PSU of the 1+1 pair fails. The survivor takes the "
                    "full load and its efficiency point moves along the "
                    "Titanium curve (90% at light load, 96% near half, "
                    "91% flat out). Watch DC stay put while AC shifts — "
                    "the gap between the two readouts is the conversion "
                    "loss this scenario exists to make visible."
                ),
                expert=(
                    "1+1 → 1 at t=300, load const. η point shifts on the "
                    "curve; DC flat, AC moves. Loss made visible."
                ),
            ),
        ],
        question="Did wall power rise or fall when the survivor took the whole load — and why?",
        scenario=Scenario(
            config=BALANCED, workload=DATABASE, environment=Environment(),
            duration_s=600,
            events=[SimEvent(at_s=300, action="kill-psu")],
        ),
    ),
    GuidedScenario(
        id="hot-spare",
        title="PSU hot spare",
        narration=[
            L(
                novice=(
                    "This server has two power supplies so that one can "
                    "fail safely. Normally they split the work in half. "
                    "But a power supply wastes more when it is barely "
                    "loaded, so at light work it is cheaper to let one "
                    "supply do everything and put the other to sleep. "
                    "Dell calls this hot spare. In this run the second "
                    "supply sleeps while the server is quiet. The work "
                    "then rises in two steps and falls in two steps. "
                    "Watch the map: the sleeping supply is drawn dim, and "
                    "it wakes only when the load passes half of what one "
                    "supply can give. On the way down it stays awake "
                    "longer than you might expect and goes back to sleep "
                    "only when the load is well below where it woke. At "
                    "the same middle load the second supply is asleep on "
                    "the way up and awake on the way down."
                ),
                standard=(
                    "The Balanced build with hot spare on: PSU 1 carries "
                    "the whole load and PSU 2 sleeps. The load steps 20% "
                    "→ 90% → 100% → 90% → 20%. With 1400 W supplies the "
                    "spare wakes above 700 W DC (50% of one rating) and "
                    "sleeps again below 560 W (each supply under 20%). "
                    "The 90% step draws about 618 W, inside that band: "
                    "on the way up the spare stays asleep, on the way "
                    "down it stays awake. Same load, different state — "
                    "and a different wall reading, because one supply at "
                    "44% is a better point on the curve than two at 22%."
                ),
                expert=(
                    "Hot spare, 2×1400 W. Wake > 0.5 P_psu (700 W), sleep "
                    "< 0.4 P_psu (560 W). 618 W sits in the band: asleep "
                    "rising, awake falling; ΔP_wall ≈ 10 W at equal DC."
                ),
            ),
        ],
        question=(
            "At the 90% step the server draws the same DC power twice. "
            "Why is the wall power about 10 W higher the second time?"
        ),
        scenario=Scenario(
            config=BALANCED.model_copy(update={"psu_mode": "hot-spare"}),
            workload=Workload(cpu_pct=20, mem_pct=75, storage_pct=70),
            environment=Environment(),
            duration_s=780,
            events=[
                SimEvent(at_s=120, action="set-workload",
                         workload=Workload(cpu_pct=90, mem_pct=75, storage_pct=70)),
                SimEvent(at_s=300, action="set-workload",
                         workload=Workload(cpu_pct=100, mem_pct=75, storage_pct=70)),
                SimEvent(at_s=540, action="set-workload",
                         workload=Workload(cpu_pct=90, mem_pct=75, storage_pct=70)),
                SimEvent(at_s=660, action="set-workload",
                         workload=Workload(cpu_pct=20, mem_pct=75, storage_pct=70)),
            ],
        ),
    ),
    GuidedScenario(
        id="capped-in-july",
        title="Capped in July",
        narration=[
            L(
                novice=(
                    "A rack only has so much electricity, so operators give "
                    "each server a limit on the watts it may draw from the "
                    "wall. Here the limit is 1,200 watts and the server is "
                    "flat out in a 22-degree room. It fits, just: about "
                    "1,166 watts, with the processors held back only a "
                    "little. At t=300 the room warms to 35 degrees. The fans "
                    "go to full speed and use about 90 watts more. The limit "
                    "has not moved, so those watts have to come from "
                    "somewhere, and they come from the processors: about 595 "
                    "watts where they had 679. The work asked for is the "
                    "same. The server does less of it. In this model the cap "
                    "only ever slows processors and graphics cards, never "
                    "the fans. That is an assumption: Dell says a capped "
                    "server adjusts its performance, and does not say which "
                    "parts."
                ),
                standard=(
                    "The Max CPU preset under HPC load with a 1,200 W cap on "
                    "wall power. At 22 °C inlet the server settles at about "
                    "1,166 W: fans 56 W, processors 679 of their 700 W. At "
                    "t=300 the inlet steps to 35 °C. The fans go to 100% and "
                    "take 150 W, and the cap takes the difference out of the "
                    "processors: 595 W, with wall power back at about "
                    "1,176 W. Run without the cap, the same step keeps the "
                    "processors at 700 W and the wall at about 1,286 W. The "
                    "cap clamps processor and GPU power only, never fans, "
                    "drives or memory. That split, and the clamp's step and "
                    "timing, are this model's assumptions: Dell documents "
                    "that performance is adjusted to stay near the cap, not "
                    "how."
                ),
                expert=(
                    "2×350 W, cap 1,200 W AC, inlet 22 → 35 °C at t=300. "
                    "Fans 56 → 150 W; P_cpu 679 → 595 W; wall 1,166 → 1,176 W "
                    "(uncapped 1,286 W). Clamp on CPU/GPU only; scope, "
                    "step and response are assumptions, not iDRAC figures."
                ),
            ),
        ],
        question=(
            "Nothing about the workload changed at t=300. Where did the "
            "processors' missing watts go, and what cap would give them "
            "back at 35 °C?"
        ),
        scenario=Scenario(
            config=MAX_CPU, workload=HPC, environment=Environment(),
            duration_s=900, power_cap_w=1200,
            events=[SimEvent(at_s=300, action="set-inlet", value=35)],
        ),
    ),
    GuidedScenario(
        id="altitude",
        title="Altitude",
        narration=[
            L(
                novice=(
                    "The same server, the same work, but at 2,500 metres "
                    "— a little higher than Mexico City. Thin air carries less heat per litre, so "
                    "the fans must move more of it to do the same job: "
                    "higher speeds, more fan power, less margin. Nothing "
                    "else changed. Mountains show up on server spec "
                    "sheets for exactly this reason."
                ),
                standard=(
                    "The HPC workload at 2,500 m: air density is about "
                    "22% lower, so mass flow per CFM drops and the fans "
                    "run measurably faster for the same silicon "
                    "temperatures — with the rpm³ power cost that "
                    "implies. Dell's derating note (supported ambient "
                    "falls 1 °C per 300 m above 900 m) is this physics, "
                    "written as a warranty condition; the validation "
                    "panel carries it as a warning."
                ),
                expert=(
                    "2,500 m: ρ −22%, ṁ per CFM down, rpm up, fan W up. "
                    "The derating note is this, contractualized."
                ),
            ),
        ],
        question="Compare fan rpm at sea level and at 2,500 m for this load — what is the difference costing in watts?",
        scenario=Scenario(
            config=BALANCED, workload=HPC,
            environment=Environment(altitude_m=2500),
            duration_s=600,
        ),
    ),
]

# --- Explain-mode entries (spec §8) ---------------------------------------

EXPLAINS = [
    Explain(
        id="cpu-power",
        title="CPU power",
        equation=L(
            novice=(
                "processor watts = how many processors × "
                "(their idle watts + the rest of their rated watts "
                "scaled by how busy they are, and scaled steeply) × "
                "any cut-back applied to keep them cool"
            ),
            plain=(
                "CPU watts = sockets × (idle watts + (rated watts − idle "
                "watts) × busyness, steeply scaled) × heat cut-back"
            ),
            standard="P_cpu = sockets × (P_idle + (TDP − P_idle) × util^1.4) × clamp",
        ),
        inputs=["CPU util", "CPU power", "CPU heat", "fan rpm", "fan power", "total power"],
        explanation=L(
            novice=(
                "A processor never drops to zero watts — even idle it "
                "spends around fifteen percent of its maximum just being "
                "on. From there, power rises with load, and faster than "
                "you might expect: the curve bends upward, so the last "
                "stretch to 100% costs more than the first. If the chip "
                "gets too hot, the 'clamp' cuts this number down to "
                "protect it — that is throttling."
            ),
            standard=(
                "CPU package power interpolates from an idle floor "
                "(~15% of TDP) to full TDP along util^1.4 — superlinear "
                "because higher utilization brings higher clocks and "
                "voltages, not just busier cores. At sustained 100% the "
                "package briefly boosts ~15% over TDP before settling. "
                "The clamp term is the throttle multiplier: 1.0 "
                "normally, stepped down 10% per tick above 98 °C."
            ),
            expert=(
                "Idle-floor + (TDP−idle)·util^1.4, ×1.15 boost ≤60 s, "
                "×throttle clamp. Superlinearity ≈ DVFS proxy."
            ),
        ),
    ),
    Explain(
        id="zone-outlet",
        title="Zone outlet temperature",
        equation=L(
            novice=(
                "air temperature out = air temperature in + the heat "
                "picked up, divided by how much air is moving and how "
                "much heat a kilogram of air can hold"
            ),
            plain=(
                "outlet air = inlet air + heat in watts ÷ (air mass flow "
                "× how much heat air holds per degree)"
            ),
            standard="T_out = T_in + Q / (ṁ × cp)",
        ),
        inputs=["zone heat", "airflow", "inlet temp", "outlet temp"],
        explanation=L(
            novice=(
                "Air warms as it crosses each part of the server, and by "
                "a knowable amount: the heat added, divided by how much "
                "air is passing and how much heat air can hold. Less "
                "airflow or more heat means hotter air out the back. "
                "Cold metal soaks up heat before passing it on, so just "
                "after a change the air carries less than the full "
                "wattage and catches up over a minute or so. "
                "This one line is most of what a thermal engineer does "
                "all day."
            ),
            standard=(
                "Each zone's outlet is its inlet plus Q/(ṁ·cp): heat in "
                "watts over mass flow times air's specific heat "
                "(1005 J/kg·K). Zones chain front to back — one zone's "
                "outlet is the next zone's inlet — and summing every "
                "zone gives the whole-box identity exhaust = inlet + "
                "DC/(ṁ·cp) once temperatures settle (the same heat "
                "balance the IR7000 liquid-cooled rack twin enforces for "
                "a whole rack). While a part is still warming it keeps "
                "some of its watts, so the live line uses the heat the "
                "air is actually carrying, which trails DC power by the "
                "thermal mass."
            ),
            expert=(
                "T_out = T_in + Q/(ṁcp); zones chain; Σ gives exhaust "
                "identity at steady state. Transient Q_air = ΣP − "
                "Σ(T_ss−T)/R. ṁ derated by altitude density."
            ),
        ),
    ),
    Explain(
        id="fan-power",
        title="Fan power",
        equation=L(
            novice=(
                "fan watts = how many fans are running × the watts one "
                "fan uses flat out × (its speed as a fraction of flat "
                "out, multiplied by itself three times)"
            ),
            plain=(
                "fan watts = running fans × one fan's full-speed watts × "
                "speed fraction cubed"
            ),
            standard="P_fan = N_alive × P_max × (rpm%)³",
        ),
        inputs=["CPU temp", "fan rpm", "fan power", "total power", "heat"],
        explanation=L(
            novice=(
                "Fan power grows with the cube of speed: twice the speed "
                "costs eight times the electricity. That is why a "
                "slightly warmer room can noticeably raise a server's "
                "power bill — and why the fans' own watts, which also "
                "become heat, are labeled 'overhead' in the "
                "instruments."
            ),
            standard=(
                "Cubic fan law: power scales with rpm³ (airflow with "
                "rpm, pressure with rpm²). The feedback teaching point: "
                "fan watts pass through the PSUs like any load and then "
                "become heat in the very airflow path the fans maintain "
                "— cooling appears on both sides of its own ledger."
            ),
            expert=(
                "P ∝ rpm³ (affinity laws). Fan W is PSU load and duct "
                "heat simultaneously — the loop."
            ),
        ),
    ),
    Explain(
        id="power-cap",
        title="Power cap",
        equation=L(
            novice=(
                "watts left under the limit = the limit − the watts drawn "
                "from the wall (the wall watts include the fans, which the "
                "limit never slows)"
            ),
            standard="headroom = cap − P_wall;  P_cpu, P_gpu × cap clamp",
        ),
        inputs=["inlet temp", "fan power", "wall power", "cap", "CPU power"],
        explanation=L(
            novice=(
                "A power limit is met by slowing the processors and graphics "
                "cards. The fans are left alone, because they follow the "
                "temperature. So when the room gets warmer and the fans work "
                "harder, the processors get less of the same limit. If they "
                "are already as slow as this model lets them go and the "
                "server still draws too much, the limit cannot be met and "
                "the log says by how much. Which parts a real server slows, "
                "and how quickly, Dell does not say: this is the model's "
                "rule."
            ),
            standard=(
                "While wall power is over the cap, a clamp on processor and "
                "GPU power steps down, never below their idle draw; it gives "
                "power back only after half a minute of clear room under the "
                "cap. Fans, drives, memory and cards are not clamped, so "
                "fan watts are paid first. Dell documents an AC cap that "
                "adjusts performance, may be exceeded for a time, and may "
                "not be held if set below the recommended minimum. What is "
                "throttled, the step and the timing are estimates."
            ),
            expert=(
                "AC cap; multiplicative clamp on CPU/GPU after thermal "
                "clamps, floor = idle; down 2%/s, up 0.2%/s after 30 s of "
                "room, 15 W guard. All control constants are estimates."
            ),
        ),
    ),
    Explain(
        id="wall-power",
        title="Wall (AC) power",
        equation=L(
            novice=(
                "watts drawn from the wall = the watts the parts use, "
                "divided by how efficient the power supplies are at the "
                "amount of load they happen to be carrying"
            ),
            plain=(
                "wall watts = DC watts used by the parts ÷ power-supply "
                "efficiency at the current load"
            ),
            standard="P_wall = P_dc / η(load fraction)",
        ),
        inputs=["total DC power", "PSU load point", "efficiency", "wall power"],
        explanation=L(
            novice=(
                "The power supplies convert wall electricity to the "
                "voltages the parts use, and lose a few percent doing "
                "it — least efficient when barely loaded, best around "
                "half load. So the wall meter always reads higher than "
                "the sum of the parts, and by how much depends on how "
                "hard the supplies happen to be working."
            ),
            standard=(
                "Wall power is DC load divided by efficiency at the "
                "current load fraction, read off the Titanium-class "
                "curve (≈90% at 10% load, 96% near 50%, 91% at 100%). "
                "In 1+1 the pair shares load so each sits lower on the "
                "curve; lose one and the survivor's point — and the "
                "wall wattage — moves."
            ),
            expert=(
                "AC = DC/η(load). Piecewise Titanium curve; 1+1 halves "
                "the per-PSU point. Loss = AC − DC, vented rear."
            ),
        ),
    ),
    Explain(
        id="fan-loop",
        title="Fan controller",
        equation=L(
            novice=(
                "default: new fan speed = last speed + a fixed amount × "
                "how far the processor is above its target. PI: also add "
                "how much that gap changed since the last second"
            ),
            standard=(
                "integral: u ← u + kp·e   ·   PI: u ← u + Kc·(e − e_prev) "
                "+ Kc·(DT/τ)·e,  Kc = λ / ĝ"
            ),
            expert=(
                "u_k = u_{k−1} + kp·e_k (det A = 1 − DT/τ ∀kp); PI velocity "
                "form, Ti = τ, Kc = clamp(λ/ĝ(u*)), λ = 2"
            ),
        ),
        inputs=["CPU temp", "target", "error", "fan rpm", "CPU temp"],
        explanation=L(
            novice=(
                "The fans react to the processor's temperature, and the "
                "processor reacts to the fans about 20 seconds later. The "
                "default rule keeps adding to the fan speed for as long as "
                "the processor is too hot, even when it is already "
                "cooling, so it overshoots and the speed swings back and "
                "forth. A PI rule also looks at how quickly the gap is "
                "closing, so it eases off in time. The guided scenario "
                "\"Why the fans hunt\" shows both."
            ),
            standard=(
                "The default law adds to the last speed every tick, so it "
                "integrates the error. With the die's first-order lag "
                "(τ = 20 s) the loop's poles have modulus √(1 − DT/τ) "
                "whatever kp is, so the ringing always takes about 150 s "
                "to die out; only kp·ĝ below 0.0128 would stop it ringing, "
                "and that loop would barely move. The PI's change-in-error "
                "term cancels the thermal lag: with Kc·ĝ = 2 the loop "
                "settles like a 10 s first-order system. ĝ, the kelvin a "
                "point of fan speed buys, falls about fifty-fold from the "
                "floor to full speed, so the scheduled PI reads it from "
                "the engine's own model where the loop will settle. "
                "Choose the controller in the build panel."
            ),
            expert=(
                "τ x'' + x' + Kg x = 0 → ζω_n = 1/2τ, independent of K. "
                "PI with Ti = τ: L = Kc g/(τ s), first order, τ_cl = "
                "τ/(Kc g). Scheduling at u* (T_ss(u*) = T*) keeps Kc g = λ "
                "at every equilibrium; ≥ 59° PM with 2 s + 3 s lags on "
                "every preset."
            ),
        ),
    ),
    Explain(
        id="recirculation",
        title="Effective inlet with recirculation",
        equation=L(
            novice=(
                "the air the server really breathes = room air + the "
                "share of its own hot exhaust that finds its way back to "
                "the front × how much hotter that exhaust is than the "
                "room"
            ),
            plain=(
                "effective inlet = room air + recirculated share × "
                "(exhaust air − room air)"
            ),
            standard="T_inlet_eff = T_room + r × (T_exhaust − T_room)",
        ),
        inputs=["exhaust temp", "recirculation", "effective inlet", "CPU temp"],
        explanation=L(
            novice=(
                "If some of the server's hot exhaust finds its way back "
                "to the front, the machine breathes air warmer than the "
                "room — and warmer intake makes warmer exhaust, which "
                "makes warmer intake. Small amounts are absorbed; large "
                "amounts feed on themselves until the server must shut "
                "off. Good server rooms are built to keep the two air "
                "streams apart."
            ),
            standard=(
                "One knob stands in for every containment failure: the "
                "effective inlet mixes fraction r of the box's own "
                "exhaust into the room air. Because exhaust depends on "
                "inlet, this is positive feedback — convergent at small "
                "r, divergent past the point where the loop gain "
                "reaches one, at which point the emergency inlet limit "
                "ends the run."
            ),
            expert=(
                "Inlet_eff = T + r(exh−T); loop gain r·dExh/dInlet ≥ 1 "
                "→ divergence → thermal trip. Containment in one knob."
            ),
        ),
    ),
    Explain(
        id="aisle-balance",
        title="Where recirculation comes from (aisle mode)",
        equation=L(
            novice=(
                "cold air the cooling units send = air the servers pull + "
                "air leaking through the gaps; when the servers pull more "
                "than is sent, the difference comes in from the hot side "
                "and the servers breathe it"
            ),
            plain=(
                "supply = server air + leak; when the leak runs inward, "
                "inlet = supply temperature + heat ÷ (air's heat capacity) "
                "× (1 ÷ supply − 1 ÷ server air)"
            ),
            standard="Q_c = Q_s + Q_l;  p < 0: T_in = T_s + P/(ρc_p) · (1/Q_c − 1/Q_s)",
        ),
        inputs=["supply air", "fan speed", "aisle pressure", "leak", "inlet temp", "CPU temp", "fan speed"],
        explanation=L(
            novice=(
                "In a closed-in cold aisle, every bit of air the servers "
                "breathe has to come from somewhere. If the cooling units "
                "send more than the servers pull, the aisle is slightly "
                "pressurised and the extra leaks out unused. If they send "
                "less, the aisle is slightly sucked in, and hot exhaust "
                "comes back through the gaps. The servers' own fans then "
                "make it worse: when they speed up to cool hotter parts, "
                "everything extra they pull is hot exhaust, because the "
                "cooling units are not sending any more. This is one "
                "simple balance for the whole aisle, not a detailed "
                "airflow simulation."
            ),
            standard=(
                "Supply air must equal server air plus leakage. The aisle "
                "pressure is whatever makes that true: the servers' fan "
                "curve (shut-off a·ω², free flow ω·Q_nom) gives Q_s(p), and "
                "the containment's gaps are one orifice, Q_l = C_d·A·√(2|p|/ρ) "
                "with the sign of p. When p < 0 the leak runs inward and the "
                "servers breathe Q_c of supply plus −Q_l of exhaust, so "
                "T_in rises with Q_s while the exhaust stays at "
                "T_s + P/(ρc_pQ_c): faster fans buy nothing at the cooling "
                "unit. A lumped single-pressure aisle, not CFD."
            ),
            expert=(
                "Unique p from Q_s(p,ω) + Q_l(p) = Q_c (both increasing). "
                "p < 0: ΔT_in = P/(ρc_p)(1/Q_c − 1/Q_s), ∂ΔT_in/∂Q_s > 0; "
                "T_out = T_s + P/(ρc_pQ_c) independent of ω. Lumped, not CFD."
            ),
        ),
    ),
    Explain(
        id="room-ride-through",
        title="Where the heat goes when the cooling stops (room model)",
        equation=L(
            novice=(
                "heat the servers give off = what warms the room's air + "
                "what the metal soaks up + what the walls soak up + what the "
                "cold water takes, and the water takes heat only while the "
                "cooling units' fans run, and the water in the pipes only "
                "while the pumps run too"
            ),
            plain=(
                "air warms by: row heat − into the metal − into the coil "
                "water (fans running) − into the walls; coil water warms by: "
                "what it takes from the air − what the pumps carry to the "
                "rest of the loop (pumps running)"
            ),
            standard=(
                "C_a dT_a/dt = P − G_s(T_a − T_s) − [fans] G_w(T_a − T_c) − q_env;  "
                "C_c dT_c/dt = [fans] G_w(T_a − T_c) − [pumps] G_p(T_c − T_l)"
            ),
        ),
        inputs=["row heat", "room air", "metal", "coil water", "loop water", "inlet temp"],
        explanation=L(
            novice=(
                "Air holds very little heat: the air in a small room full "
                "of servers would warm by about a sixth of a degree every "
                "second if nothing else took the heat. Everything else in "
                "the room that is as cool as the air takes some: the metal "
                "of the servers and racks, the concrete of the floor and "
                "walls, and above all the cold water in the cooling system. "
                "But the water can only take heat from the air if the fans "
                "in the cooling units are still blowing air across it, and "
                "the water out in the pipes only counts if the pumps are "
                "still moving it. That is why what stays on the battery "
                "backup decides how long the room lasts. Every size here is "
                "a guess about a room nobody measured."
            ),
            standard=(
                "A lumped room: air (C_a = ρc_pV), server and rack metal "
                "(C_s, coupled by G_s), the coil water (C_c, coupled to the "
                "air by the coil's G_w only while the cooling units' fans "
                "run), the loop water (C_l, coupled to the coil by the "
                "pumps' G_p only while they run) and a conducting envelope "
                "behind a convective film. Before the stop the chiller "
                "removes exactly P, so the water sits colder than the air "
                "by the approaches. After it the air rises at P/C_a until "
                "the buffers it can reach take their share. In aisle mode "
                "with the cooling units' fans stopped, the aisle has no "
                "supply and the row pulls all its air through the "
                "containment's gaps. Every room constant is an estimate; one well-mixed air node, not CFD."
            ),
            expert=(
                "Five-node RC network, explicit Euler at 1 s; G_w gated by "
                "CRAH fans, G_p by pumps; envelope a 1-D slab behind h. "
                "Pre-event steady T_c = T_a − P/G_w, T_l = T_c − P/G_p. "
                "Aisle mode, fans off: Q_c = 0, Q_s = −Q_l. "
                "All constants estimates; single mixed air node."
            ),
        ),
    ),
]
