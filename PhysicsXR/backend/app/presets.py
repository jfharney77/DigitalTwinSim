"""Presets and the teaching layer — backend data.

Config presets, workload presets, guided scenarios (scripted walkthroughs
that set the scenario and narrate what to watch), and Explain-mode entries
(the equation behind each key readout, with placeholders the frontend
substitutes with live values). Explain and scenario prose carries reading
levels — the trace states are numbers, so the teaching prose is where the
leveling lives.
"""

from __future__ import annotations

from .leveling import L
from .models import (
    ConfigPreset,
    Environment,
    Explain,
    GuidedScenario,
    Scenario,
    ServerConfig,
    SimEvent,
    Workload,
    WorkloadPreset,
)

# --- Config presets --------------------------------------------------------

# The two opt-in models' Explain equations (DCI-298, DCI-288); the labs cite
# them verbatim.
EQ_FAN_NETWORK = (
    "q_fan = q_free × √(s² − Δp / P₀) · q_back = √(Δp / k_d) · "
    "Q_duct = Σ q_fan − Σ q_back"
)
EQ_SITE_AIR = (
    "RH_board = RH_in × p_sat(T_in) / p_sat(T_board) · "
    "r_board = r_coupon × (1 − η) × (u × g_on / g_site + 1 − u)"
)

CELL_SITE = ServerConfig(
    platform="xr8000", cpu_tdp_w=205, thermal_config="standard",
    dimms=8, drive_type="ssd", drives=2, accels_single_wide=2,
    io_card_w=100, psu_count=1, psu_capacity_w=800, redundancy="1+0",
)

FACTORY_FLOOR = ServerConfig(
    platform="xr8000", cpu_tdp_w=205, thermal_config="standard",
    dimms=8, drive_type="ssd", drives=4, accels_single_wide=2,
    io_card_w=25, psu_count=2, psu_capacity_w=1400, redundancy="1+1",
)

VEHICLE = ServerConfig(
    platform="xr4000", cpu_tdp_w=100, thermal_config="standard",
    dimms=4, drive_type="ssd", drives=2, accels_single_wide=1,
    io_card_w=15, psu_count=2, psu_capacity_w=800, redundancy="1+1",
)

HDD_MISTAKE = ServerConfig(
    platform="xr8000", cpu_tdp_w=185, thermal_config="standard",
    dimms=8, drive_type="hdd", drives=4, accels_single_wide=0,
    io_card_w=25, psu_count=2, psu_capacity_w=1100, redundancy="1+1",
)

EXTENDED = ServerConfig(
    platform="xr8000", cpu_tdp_w=185, thermal_config="extended",
    dimms=8, drive_type="ssd", drives=2, accels_single_wide=0,
    io_card_w=25, psu_count=2, psu_capacity_w=1100, redundancy="1+1",
)

# PowerEdge XR7620 (DCI-107): two sockets, two supplies combined on the
# model's 120 V feed (each 1400 W unit delivers 1050 W there).
XR7620_VIDEO = ServerConfig(
    platform="xr7620", cpu_tdp_w=165, thermal_config="standard",
    dimms=8, drive_type="ssd", drives=4, accels_single_wide=0,
    io_card_w=50, psu_count=2, psu_capacity_w=1400, redundancy="1+0",
    access="front", accels_double_wide=2, gpu_model="a30",
    optics="qsfp85", storage_media="e3s",
)
XR7620_L40S = XR7620_VIDEO.model_copy(update={"gpu_model": "l40s"})
XR7620_NO_GPU = XR7620_VIDEO.model_copy(update={"accels_double_wide": 0})

CONFIG_PRESETS = [
    ConfigPreset(id="cell-site", name="Cell site", config=CELL_SITE,
                 blurb="205 W single socket (the XR8000's largest CPU), RAN acceleration cards, "
                       "fronthaul NICs, one 800 W PSU on one feed — the "
                       "classic telco cabinet build."),
    ConfigPreset(id="factory-floor", name="Factory floor", config=FACTORY_FLOOR,
                 blurb="205 W + two inference accelerators — vision "
                       "analytics beside the line, in the line's dust."),
    ConfigPreset(id="vehicle", name="Vehicle", config=VEHICLE,
                 blurb="XR4000, Xeon D, four DIMMs, SSDs only — the rack "
                       "is moving."),
    ConfigPreset(id="hdd-mistake", name="The HDD mistake", config=HDD_MISTAKE,
                 blurb="Spinning drives specced for a vibrating site — a "
                       "thought experiment (Dell's XR8000 and XR4000 take "
                       "M.2 flash only), warned and instructive."),
    ConfigPreset(id="extended", name="Extended envelope", config=EXTENDED,
                 blurb="A select config rated −20…65 °C — CPU at 195 W or "
                       "below, dual PSUs, flash only; on the real product, "
                       "the 2U XR8620t sled with Heater Manager. That is "
                       "what 'select' means."),
    ConfigPreset(id="xr7620-video", name="XR7620 video", config=XR7620_VIDEO,
                 blurb="PowerEdge XR7620, two 165 W processors and two "
                       "full-length A30 cards. Dell's table rates the "
                       "build to 45 °C, and the cards set that."),
    ConfigPreset(id="xr7620-l40s", name="XR7620 L40S", config=XR7620_L40S,
                 blurb="The same server with two 350 W L40S cards. The "
                       "table's ceiling falls to 40 °C."),
    ConfigPreset(id="xr7620-no-gpu", name="XR7620 no GPU", config=XR7620_NO_GPU,
                 blurb="The same server with no card. The E3.S drives now "
                       "set the ceiling, at 45 °C; swap them and the optics "
                       "and it reaches 55 °C."),
]

# --- Workload presets ------------------------------------------------------

IDLE = Workload()
RAN = Workload(cpu_pct=85, mem_pct=50, storage_pct=10, accel_pct=60)
VIDEO = Workload(cpu_pct=50, mem_pct=60, storage_pct=40, accel_pct=100)
EDGE_DB = Workload(cpu_pct=60, mem_pct=75, storage_pct=70, accel_pct=0)
FULL = Workload(cpu_pct=100, mem_pct=80, storage_pct=50, accel_pct=100)

WORKLOAD_PRESETS = [
    WorkloadPreset(id="idle", name="Idle", workload=IDLE),
    WorkloadPreset(id="ran", name="RAN / vRAN", workload=RAN),
    WorkloadPreset(id="video", name="Video analytics", workload=VIDEO),
    WorkloadPreset(id="edge-db", name="Edge database", workload=EDGE_DB),
    WorkloadPreset(id="full", name="Everything at 100%", workload=FULL),
]

# --- Guided scenarios ------------------------------------------------------

GUIDED_SCENARIOS = [
    GuidedScenario(
        id="phoenix-rooftop",
        title="Rooftop in Phoenix",
        narration=[
            L(
                novice=(
                    "The same computer you could run in a cool machine "
                    "room is bolted to a rooftop in Phoenix. The morning "
                    "starts at 38 degrees — already hotter than any data "
                    "center — and by afternoon the rooftop air reaches 52. "
                    "Watch the fans climb toward their maximum as the day "
                    "heats up. They get there about twenty seconds after the "
                    "afternoon arrives, and from then on they have "
                    "nothing left to give. The processor stays below the "
                    "temperature where it would start slowing itself "
                    "down, but only just. The machine is rated for 55 "
                    "degrees, and this run shows you what living near "
                    "that edge actually looks like: loud, hungry fans and "
                    "very little room to spare."
                ),
                standard=(
                    "The cell-site build under RAN load, starting at "
                    "38 °C; at t=240 s the afternoon arrives and ambient "
                    "steps to 52 °C — inside the −5…55 °C rating, far "
                    "outside anything a data hall permits. Watch the "
                    "controller spend its entire authority: fans pinned at "
                    "100% about 20 s after the step, the CPU holding about "
                    "11 °C under its throttle point with no rpm left to "
                    "buy more. The rating is real, but the top of the "
                    "envelope is paid for in fan watts and lost headroom — "
                    "the next thing that goes wrong (a fouled filter, a "
                    "dead fan) lands straight on the clocks."
                ),
                expert=(
                    "RAN load, 38→52 °C at t=240. Fans pin; CPU ~11 °C "
                    "under clamp, zero rpm reserve. In-envelope ≠ free: "
                    "the top decade costs rpm³ and all the margin."
                ),
            ),
        ],
        question="How many watts of fan power did the afternoon cost, and how much CPU headroom is left once the fans are pinned?",
        scenario=Scenario(
            config=CELL_SITE, workload=RAN,
            environment=Environment(inlet_c=38, dust="moderate"),
            duration_s=900,
            events=[SimEvent(at_s=240, action="set-inlet", value=52)],
            warm_start=True,
        ),
    ),
    GuidedScenario(
        id="fargo-february",
        title="February in Fargo",
        narration=[
            L(
                novice=(
                    "Now take the identical computer to a rooftop in "
                    "Fargo, North Dakota, in February: fifteen below "
                    "zero. The same work runs, and almost nothing "
                    "happens — the fans idle at their minimum speed, the "
                    "processor sits far below any temperature that "
                    "worries it, and the power bill is lower because the "
                    "fans barely turn. Cold, for electronics, is nearly "
                    "free, once the machine is running. The reason the "
                    "spec sheet still has a lower limit is starting up: "
                    "Dell's guide says the processor and the memory must "
                    "be at least zero degrees before they are switched "
                    "on, so the builds rated for minus twenty carry small "
                    "heaters that warm the board for about four minutes "
                    "first. One machine, two climates, and the running "
                    "cost lives on the hot side."
                ),
                standard=(
                    "The identical build and workload at −15 °C — below "
                    "the standard −5 °C rating (the validation panel "
                    "says so; an extended config would cover it). "
                    "Thermally it is a non-event: fans at the floor, "
                    "silicon cozy, wall power lower than Phoenix by the "
                    "whole fan budget. That asymmetry is the lesson — "
                    "heat is the expensive direction. The cold limit is "
                    "about starting, which this model does not simulate: "
                    "Dell's technical guide lists 0 °C minimums for the "
                    "CPU, chipset, and DIMMs, forbids a cold start below "
                    "+5 °C without the Heater Manager option, and gives "
                    "that heater about four minutes to bring a −20 °C "
                    "XR8620t sled up to +5 °C before power is applied."
                ),
                expert=(
                    "Same build, −15 °C: fans at floor, no throttle, "
                    "wall = Phoenix minus the fan budget. Cold limit is "
                    "a cold-boot limit (0 °C silicon minimums; Heater "
                    "Manager, XR8620t only), not steady-state thermals — "
                    "unmodeled, footnoted."
                ),
            ),
        ],
        question="Compare wall power here to the Phoenix run at the same workload — where did the difference go?",
        scenario=Scenario(
            config=CELL_SITE, workload=RAN,
            environment=Environment(inlet_c=-15, dust="clean"),
            duration_s=600,
            warm_start=True,
        ),
    ),
    GuidedScenario(
        id="filter-nobody-changed",
        title="The filter nobody changed",
        narration=[
            L(
                novice=(
                    "Six months ago somebody was supposed to change this "
                    "machine's dust filter, and nobody did. The site is "
                    "dusty, so the filter is now nearly half clogged. The "
                    "run opens on an ordinary 30-degree day with the "
                    "machine already warmed up and busy. Look at the fans "
                    "line in the instruments: they are at 100% already, "
                    "spending everything they have to pull air through "
                    "the dust, and nothing is slowing down yet. At 300 "
                    "seconds a heat wave takes the air to 45 degrees. The "
                    "fans have no more speed to give, so a few seconds "
                    "later the event log reads 'Accelerator throttling "
                    "engaged': the accelerator cards (the add-in chips "
                    "doing the heavy arithmetic) cut their own speed to "
                    "stay under their temperature limit, and the "
                    "'accelerator work lost' line settles near 30%. The "
                    "main processor gets hotter and keeps its full speed. "
                    "Now set 'Months since filter service' to 0 and press "
                    "'Restart run'. With a clean filter the fans start "
                    "the day near 73%, reach 100% in the same heat wave, "
                    "and nothing slows down. The dust did not get hot. It "
                    "used up the fans' spare speed months before the day "
                    "it was needed."
                ),
                standard=(
                    "The cell-site build at full load, heavy dust, six "
                    "months since filter service: a ~42% airflow penalty. "
                    "The run opens warmed up at 30 °C ambient with the "
                    "fans already pinned at 100%, buying back the fouling "
                    "deficit, and no throttling. At t=300 s a heat wave "
                    "takes ambient to 45 °C. The fans have nothing left, "
                    "and within about ten seconds the accelerators cross "
                    "92 °C and throttle; they settle near 30% of their "
                    "work lost, and wall power falls with them. The CPU "
                    "warms to about 95 °C, under its 98 °C limit, and "
                    "keeps full clocks. Set Months since filter service "
                    "to 0 and press Restart run: the clean build opens "
                    "near 73% fan speed, pins in the same heat wave, and "
                    "never clips a cycle. Fouling is a debt with a "
                    "variable due date."
                ),
                expert=(
                    "Heavy dust ×6 mo ≈ 42% resistance; warm start, "
                    "30 °C, fans 100%, no clamp. 30→45 °C at t=300: "
                    "accelerators clamp ~30% within ~10 s, CPU holds "
                    "under 98 °C. Filter months 0, restart: ~73% rpm "
                    "before, pinned after, zero throttle seconds."
                ),
            ),
        ],
        question=(
            "Read the fans line just before t+300 s on the fouled run and "
            "again on the clean run. Which build still had fan speed in "
            "hand when the heat wave arrived, and which part throttled on "
            "the one that did not?"
        ),
        scenario=Scenario(
            config=CELL_SITE, workload=FULL,
            environment=Environment(inlet_c=30, dust="heavy", filter_months=6),
            duration_s=900,
            events=[SimEvent(at_s=300, action="set-inlet", value=45)],
            warm_start=True,
        ),
    ),
    GuidedScenario(
        id="brownout",
        title="Brownout at the cell site",
        narration=[
            L(
                novice=(
                    "A cell site hangs off a single power line, and on a "
                    "bad afternoon that line's voltage sags — the lights "
                    "dim but nothing switches off. For this server the "
                    "danger is arithmetic: it still needs the same "
                    "amount of power, and power is voltage times "
                    "current, so when voltage drops the current rises. "
                    "At light load the extra current is small and the "
                    "sag passes unnoticed. At full load the current "
                    "climbs past what the power supply can safely draw, "
                    "and it shuts off to protect itself. The same sag, "
                    "on the same machine, is harmless or fatal depending "
                    "on how busy the machine happened to be."
                ),
                standard=(
                    "The single-PSU cell-site build at full RAN load; at "
                    "t=300 s the feed sags to 65% of nominal for ten "
                    "seconds. Constant power at falling voltage means "
                    "rising current (I = P/V); past the PSU's input "
                    "limit for a few sustained seconds, it trips. Slide "
                    "the workload down and re-run: the identical sag "
                    "rides through, because the current never reached "
                    "the limit. Brownout ride-through is a function of "
                    "load — the classic post-mortem finding."
                ),
                expert=(
                    "1+0 build, full load, V→65% ×10 s at t=300: I = "
                    "P/V crosses the input limit, trip. Same sag at "
                    "idle: no event. Ride-through is load-dependent."
                ),
            ),
        ],
        question="What is the highest CPU load at which this sag still rides through?",
        scenario=Scenario(
            config=CELL_SITE, workload=FULL,
            environment=Environment(inlet_c=30),
            duration_s=600,
            events=[SimEvent(at_s=300, action="voltage-sag", value=65, seconds=10)],
            warm_start=True,
        ),
    ),
    GuidedScenario(
        id="hdd-mistake",
        title="The HDD mistake",
        narration=[
            L(
                novice=(
                    "Suppose somebody specced spinning hard drives for a "
                    "server that lives beside a busy road, because they "
                    "were cheaper per terabyte. (Dell does not offer them "
                    "on these sleds, which take flash only; this run "
                    "shows why.) Spinning drives read by "
                    "flying a head a few nanometres over the platter, "
                    "and vibration makes the head miss and retry — so "
                    "beside the road, these drives quietly lose part of "
                    "their speed. Watch the storage-performance readout: "
                    "the machine is healthy, nothing is broken, and forty "
                    "percent of the storage throughput is simply gone. "
                    "Solid-state drives have no moving parts and lose "
                    "nothing. Rugged sites buy SSDs; this run is why."
                ),
                standard=(
                    "A thought experiment: Dell's XR8000 and XR4000 take "
                    "M.2 flash only, and this build shows what that "
                    "choice avoids. The HDD build under vehicle-class "
                    "vibration, database workload. Nothing fails: the instrument "
                    "to watch is storage performance lost — the head-"
                    "repositioning tax, ~40% at this vibration class "
                    "(an estimate, honestly labeled). Flip the build to "
                    "SSDs and the number goes to zero. The validation "
                    "panel warned at configuration time; this is the "
                    "warning, lived."
                ),
                expert=(
                    "Counterfactual (real sleds are M.2-only). HDD + "
                    "vehicle vibe: ~40% throughput tax (estimate), no "
                    "failure event. SSD: 0."
                ),
            ),
        ],
        question="Switch the build to SSDs mid-comparison — what changed, and what stayed exactly the same?",
        scenario=Scenario(
            config=HDD_MISTAKE, workload=EDGE_DB,
            environment=Environment(inlet_c=30, vibration="vehicle"),
            duration_s=600,
            warm_start=True,
        ),
    ),
    GuidedScenario(
        id="mountain-site",
        title="The mountain site",
        narration=[
            L(
                novice=(
                    "This cell site sits at 2,500 metres. Thin mountain "
                    "air carries less heat per litre, so the fans must "
                    "move more of it for the same cooling — they run "
                    "faster, use more power, and have less left in "
                    "reserve for a hot day. Dell's guide also lowers the "
                    "rated maximum temperature as a site climbs — by "
                    "about twenty degrees at this height, to roughly 35. "
                    "Add the mountain sun and a "
                    "dusty summer, and a machine that was comfortable at "
                    "sea level spends the afternoon near its limits. "
                    "Altitude is one more slider the outside world gets "
                    "to move."
                ),
                standard=(
                    "The cell-site build at 2,500 m: air density is "
                    "down ~22%, mass flow per CFM with it, so the fans "
                    "run measurably faster for the same silicon "
                    "temperatures. Dell's derating is steep in the "
                    "rugged classes: 1 °C of rated maximum per 80 m "
                    "above 900 m in the −5…55 °C class, so 2,500 m takes "
                    "20 °C off and the rated ceiling here is about "
                    "35 °C. At t=300 the afternoon brings 42 °C — a run "
                    "outside the derated rating, which the validation "
                    "panel flags. The sim holds without throttling; the "
                    "rating is what Dell will stand behind."
                ),
                expert=(
                    "2,500 m: ρ −22%, rpm up, margin down. NEBS3 derate "
                    "1 °C/80 m above 900 m → rated max ≈35 °C; the 42 °C "
                    "afternoon at t=300 is out of rating, in-sim "
                    "survivable."
                ),
            ),
        ],
        question="Set altitude to 0 m and re-run — how much harder were the fans working here to hold the same CPU temperature?",
        scenario=Scenario(
            config=CELL_SITE, workload=RAN,
            environment=Environment(inlet_c=35, altitude_m=2500, dust="moderate"),
            duration_s=900,
            events=[SimEvent(at_s=300, action="set-inlet", value=42)],
            warm_start=True,
        ),
    ),
    GuidedScenario(
        id="who-sets-the-ceiling",
        title="Who sets the ceiling?",
        narration=[
            L(
                novice=(
                    "This is a different server, the PowerEdge XR7620, "
                    "with two large graphics cards at the back. Dell "
                    "publishes a table that says how warm the air around "
                    "each build may be. The run starts at 35 degrees and "
                    "the air gets five degrees warmer every two minutes, "
                    "up to 55. Each time, the event log says what the "
                    "table allows for this build and which part sets that "
                    "limit. Here it is the graphics cards, at 45 degrees, "
                    "so the last two steps are outside what Dell supports "
                    "even if the machine keeps running. One more line, at "
                    "45 degrees, compares the air the model blows onto the "
                    "cards with the air temperature NVIDIA rates the card "
                    "for."
                ),
                standard=(
                    "An XR7620 with two full-length A30 cards, inlet "
                    "stepped 35, 40, 45, 50 and 55 °C. At each step the "
                    "log quotes the ceiling Dell's restriction tables give "
                    "this build and names the binding part: the cards, at "
                    "45 °C (Table 6). The model's own temperatures are "
                    "drawn beside it and were not used to derive it. At "
                    "45 °C a further line sets the air the model delivers "
                    "to the cards against NVIDIA's 55 °C ambient rating for "
                    "the A30. The cells are read from Dell's service manual "
                    "as flattened web text, and the cards' 45 °C cell "
                    "could also be read as 40 °C."
                ),
                expert=(
                    "XR7620, 2 × A30, inlet 35→55 °C in 5 °C steps. Log "
                    "names the binding part per step: GPU, 45 °C, Table 6 "
                    "(manual web text, column inferred); margin vs A30 "
                    "55 °C ambient at the 45 °C step."
                ),
            ),
            L(
                novice=(
                    "Now try the other two XR7620 builds from the Build "
                    "panel. With the bigger L40S cards the limit falls to "
                    "40 degrees. With no card at all the drives become the "
                    "limiting part. Then move the altitude slider to 1,500 "
                    "metres: thin air cools less, so every limit drops, "
                    "and by a different amount for each."
                ),
                standard=(
                    "Switch the build to XR7620 L40S (40 °C, the cards) "
                    "and XR7620 no GPU (45 °C, the E3.S drives), then set "
                    "the altitude to 1,500 m. Each class has its own "
                    "slope above 900 m, so the three ceilings fall to "
                    "40.2, 36.6 and 40.2 °C. Applying a class's slope to "
                    "a part's ceiling is the twin's assumption."
                ),
                expert=(
                    "L40S: 40 °C. No GPU: E3.S, 45 °C. At 1,500 m: 40.2, "
                    "36.6, 40.2 °C (class slopes on part ceilings: "
                    "assumed)."
                ),
            ),
        ],
        question="Which part sets the ceiling when you swap the E3.S drives for the Micron 7400 480 GB on the no-GPU build?",
        scenario=Scenario(
            config=XR7620_VIDEO, workload=VIDEO,
            environment=Environment(inlet_c=35, altitude_m=0, dust="clean"),
            duration_s=600,
            events=[
                SimEvent(at_s=120, action="set-inlet", value=40),
                SimEvent(at_s=240, action="set-inlet", value=45),
                SimEvent(at_s=360, action="set-inlet", value=50),
                SimEvent(at_s=480, action="set-inlet", value=55),
            ],
            warm_start=True,
        ),
    ),
    GuidedScenario(
        id="long-cable",
        title="The long cable",
        narration=[
            L(
                novice=(
                    "This cell site is running on its backup battery, a "
                    "48-volt one, and the battery is nearly used up. A long "
                    "thin cable joins the battery to the server, and a cable "
                    "eats some of the voltage on the way. The server still "
                    "wants the same power, so as the battery weakens it "
                    "pulls more current, which makes the cable eat even "
                    "more. After about sixteen minutes the voltage reaching "
                    "the server falls to 40 volts and its power supply "
                    "gives up. The battery itself still reads 44 volts, so "
                    "the switch meant to protect it, set at 42 volts, has "
                    "not moved. The energy between those two numbers is "
                    "still in the battery and the server cannot use it."
                ),
                standard=(
                    "The cell-site build at full load on a -48 V battery "
                    "with 12% of its charge left, behind a 0.3 ohm cable "
                    "loop. The supply draws constant power, so its current "
                    "rises as the voltage falls, and the cable's drop rises "
                    "with it. Near t+970 s the supply's input reaches 40 V "
                    "and it drops out while the battery still reads 44.4 V. "
                    "The site's disconnect, set at 42 V, never acts, and "
                    "about 6% of the battery is stranded. The thresholds "
                    "are measured at two different places, and the cable "
                    "is the difference. The 40 V dropout, the 42 V setting, "
                    "the cable and the discharge curve are estimates."
                ),
                expert=(
                    "dc48, 0.3 ohm, 12% charge, full load: V_psu = (V + "
                    "sqrt(V² − 4PR))/2 hits 40 V with V_batt 44.4 V; the "
                    "42 V LVD never opens. All limits estimated."
                ),
            ),
        ],
        question=(
            "Set the cable to 0.15 ohm and run it again, then to 0. How much "
            "longer does the sled stay up each time, and which of the two "
            "thresholds ends the run?"
        ),
        scenario=Scenario(
            config=CELL_SITE.model_copy(update={
                "feed": "dc48", "cable_ohm": 0.3, "battery_ah": 100,
                "battery_start_pct": 12,
            }),
            workload=FULL,
            environment=Environment(inlet_c=30),
            duration_s=2700,
            warm_start=True,
        ),
    ),
    # --- DCI-298: the fan wall as a network -------------------------------
    GuidedScenario(
        id="leave-the-dead-fan-in",
        title="Leave the dead fan in",
        narration=[
            L(
                novice=(
                    "A fan in front of the processor stops on a 46 °C day. A "
                    "stopped fan is not just a missing fan. It is a hole, and "
                    "air that the other fans have just pushed through the wall "
                    "slips backwards through that hole and goes round again "
                    "without cooling anything. Watch the two airflow numbers: "
                    "the total for the box hardly drops, but the processor's "
                    "side falls to about two fifths of what full speed would "
                    "have given it, and the processor climbs to 93 °C with "
                    "every fan flat out. All of these figures are this model's "
                    "estimates, not measurements of a Dell fan."
                ),
                plain=(
                    "One of the two fans feeding the processor's side stops at "
                    "t+120 s, with the outside air at 46 °C. This run uses the "
                    "network airflow model, where a dead fan lets air leak "
                    "backwards through its opening. The box's total airflow "
                    "barely changes (44 CFM before, 42 after, with the fans now "
                    "at full speed), but the processor's side gets 17 CFM, 41% "
                    "of what full speed gave it when healthy. The processor "
                    "settles at 93 °C. The older model in this twin would have "
                    "shown it holding 85 °C. Every constant is an estimate."
                ),
                standard=(
                    "The cell-site build at 46 °C on the network airflow model. "
                    "Fan 1, one of the two in front of the processor lane, "
                    "stops at t+120 s. Its opening becomes a reverse path: "
                    "about 8 CFM runs back through it to the front of the fan "
                    "wall. Total airflow goes from 44 to 42 CFM with the fans "
                    "at 100%, while the processor lane falls to 17 CFM, 41% of "
                    "its healthy full-speed air, and the card lane rises. The "
                    "CPU settles at 93 °C with nothing left to give. The linear "
                    "rule (airflow times fans turning) puts the same failure at "
                    "93% fan speed and 85 °C. Fan curve, chassis resistances "
                    "and reverse-flow losses are estimates."
                ),
                technical=(
                    "Network airflow model, 46 °C, cell-site build, fan 1 "
                    "stopped at t+120 s. Quadratic fan curve (free delivery 1.7 "
                    "times design flow) against inlet and duct resistances; the "
                    "stopped rotor is a reverse-flow loss of one design "
                    "pressure per design flow squared. Fans saturate at 100%: "
                    "total 41.9 CFM, lane A 16.9 CFM (shortfall 58.9% against "
                    "healthy at the same speed), back-flow 7.8 CFM, CPU 93 °C. "
                    "Linear rule: 93% rpm, 85 °C. All network constants "
                    "estimated."
                ),
                expert=(
                    "Network model, 46 °C, fan 1 stopped at t+120 s: total "
                    "44.2 to 41.9 CFM at 100% rpm, lane A 16.9 CFM (41% of "
                    "healthy), back-flow 7.8 CFM, CPU 93 °C. Linear rule: 93% "
                    "rpm, 85 °C. Constants estimated."
                ),
            ),
            L(
                novice=(
                    "At t+600 s somebody pulls the dead fan out and leaves the "
                    "slot empty. That makes the hole bigger. More air runs "
                    "backwards, the processor's side loses still more, and "
                    "within half a minute the processor has to slow itself "
                    "down to stay safe. At t+900 s a plain cover goes over the "
                    "slot. The leak stops, the processor's air comes back, and "
                    "it runs at full speed again. So a dead fan should stay "
                    "where it is until a new one or a cover is in your hand."
                ),
                plain=(
                    "At t+600 s the dead fan is pulled and the slot left open. "
                    "The leak grows from 8 to 13 CFM, the processor's side "
                    "drops to 12.5 CFM, and the processor starts throttling "
                    "about 20 seconds later. At t+900 s a blanking plate is "
                    "fitted: no air can go backwards, the processor's side "
                    "gets 24 CFM and the throttle lets go. The rule is to "
                    "leave a dead fan in place, or to fit a blank."
                ),
                standard=(
                    "At t+600 s the dead fan is pulled and its slot left open. "
                    "An empty slot resists reverse flow less than a stopped "
                    "rotor: back-flow rises to 12.7 CFM, the processor lane "
                    "falls to 12.5 CFM and the CPU begins to throttle at "
                    "t+622 s. At t+900 s a blank closes the opening. With no "
                    "reverse path the lane has 23.8 CFM from its one fan, the "
                    "throttle releases and the CPU settles near 87 °C. Leave a "
                    "dead fan in, or fit a blank; these fans cannot be "
                    "hot-swapped, so the choice lasts until the next visit."
                ),
                technical=(
                    "t+600 s, pull-fan: reverse-flow loss falls from 1.0 to "
                    "0.3, back-flow 12.7 CFM, lane A 12.5 CFM (shortfall "
                    "69.6%), CPU clamp engages at t+622 s. t+900 s, fit-blank: "
                    "no reverse path, lane A 23.8 CFM (shortfall 42.2%, one "
                    "fan doing two fans' work), clamp released at t+902 s, CPU "
                    "87.4 °C at 100% rpm."
                ),
                expert=(
                    "Pulled at t+600 s: back-flow 12.7 CFM, lane A 12.5 CFM, "
                    "CPU throttles from t+622 s. Blanked at t+900 s: lane A "
                    "23.8 CFM, throttle off, 87.4 °C."
                ),
            ),
        ],
        question=(
            "Switch the airflow model back to linear and run it again. What "
            "does the linear rule say the fans and the processor do, and "
            "which of the three steps does it not see at all?"
        ),
        scenario=Scenario(
            config=CELL_SITE.model_copy(update={"airflow_model": "network"}),
            workload=RAN,
            environment=Environment(inlet_c=46),
            duration_s=1200,
            events=[
                SimEvent(at_s=120, action="kill-fan", index=0),
                SimEvent(at_s=600, action="pull-fan", index=0),
                SimEvent(at_s=900, action="fit-blank", index=0),
            ],
            warm_start=True,
        ),
    ),
    # --- DCI-288: site air -------------------------------------------------
    GuidedScenario(
        id="coastal-cell-site",
        title="The spare that rots on the shelf",
        narration=[
            L(
                novice=(
                    "This cabinet stands near the sea. The air is warm and "
                    "damp, 30 °C and 80% humidity, and it carries a little "
                    "sulfur and salt that slowly eat copper and silver. A "
                    "strip of each metal hung here for a month came back "
                    "tarnished more than the limit for clean air. The server "
                    "that is running keeps itself dry: its own heat warms the "
                    "air inside, and warm air holds its water more loosely, so "
                    "at the circuit boards the humidity is about 35%. A spare "
                    "server lying switched off in the same cabinet has no heat "
                    "and sits in the full 80%. The years shown are a rough "
                    "illustration built on this twin's guesses."
                ),
                plain=(
                    "A coastal cell site at 30 °C and 80% relative humidity. "
                    "Test strips (coupons) of copper and silver left here for "
                    "30 days grew 800 and 600 ångströms of tarnish, which is "
                    "class G2: worse than the G1 limit ASHRAE's guideline asks "
                    "for. The running server warms its own air by about 31 °C "
                    "from front to back, so the air half-way along the board "
                    "is at 35% humidity, well under the 60% line where dust "
                    "on a board turns wet. Switched off, the board is at 80%. "
                    "The lifetimes are illustrative."
                ),
                standard=(
                    "The cell-site build at 30 °C and 80% RH, with coupons "
                    "reading 800 Å/month on copper and 600 on silver: ISA-71.04 "
                    "class G2. Water vapour is conserved through the box, so "
                    "the air that enters at 80% is at about 35% once the "
                    "server has warmed it by half its 31 K rise, below the 60% "
                    "line at which settled dust goes wet. On this twin's "
                    "estimates the running board corrodes about 78 times "
                    "slower than the copper coupon and 15 times slower than "
                    "the silver one. A board switched off sits at the coupon's "
                    "own conditions. The rate laws and the calibration that "
                    "turns a rate into years are estimates; the ratios are the "
                    "result."
                ),
                technical=(
                    "30 °C, 80% RH, coupons 800 (Cu) and 600 (Ag) Å per 30 "
                    "days: G2. Board RH = RH_in p_sat(T_in) / p_sat(T_board) "
                    "with T_board the inlet plus half the 31 K air rise: 34.5%. "
                    "Rate over coupon, g(board)/g(site), with a humidity power "
                    "law (n = 3 copper, 1 silver), a wet-dust step at 60% and "
                    "0.3 eV: 0.013 copper, 0.069 silver. Powered fraction 1, so "
                    "the five-year loss rounds to zero. Every constant of g "
                    "and the lognormal calibration is estimated."
                ),
                expert=(
                    "30 °C / 80% RH, G2 coupons (Cu 800, Ag 600 Å/month). "
                    "Mid-box air 34.5% RH; board rate 0.013 (Cu) and 0.069 "
                    "(Ag) of the coupon's. Off: ratio 1. Rate law and "
                    "calibration estimated."
                ),
            ),
        ],
        question=(
            "Set the powered share of time to 0: the same server kept as a "
            "cold spare in this cabinet. What happens to the five-year loss, "
            "and which metal now sets the life? And at 50%?"
        ),
        scenario=Scenario(
            config=CELL_SITE,
            workload=RAN,
            environment=Environment(
                inlet_c=30, rh_pct=80, silver_rate_a_month=600,
                copper_rate_a_month=800,
            ),
            duration_s=600,
            warm_start=True,
        ),
    ),
    GuidedScenario(
        id="factory-chem-filter",
        title="The factory and the chemical filter",
        narration=[
            L(
                novice=(
                    "This server watches a production line in a plant whose "
                    "air carries fumes. The metal test strips come back badly "
                    "tarnished, the third of four grades. The line stops at "
                    "night and at weekends, and the server is switched off "
                    "with it, about three hours in every ten. Those idle "
                    "hours are when the boards are damp, so they do most of "
                    "the damage. A filter that soaks up four fifths of the "
                    "fumes is fitted to the cabinet in this run. Take it away "
                    "and see how many boards the model expects to lose. The "
                    "figures are an illustration on this twin's guesses."
                ),
                plain=(
                    "A factory floor at 32 °C and 70% humidity, with coupons "
                    "at 1,800 (copper) and 1,500 (silver) ångströms a month: "
                    "class G3, harsh. The server is powered 70% of the time. "
                    "A gas-phase (chemical) filter removing 80% of the "
                    "corrosive gas is fitted. With it, the model's five-year "
                    "loss is close to zero. Without it, about 4% of boards "
                    "are lost in five years, nearly all of it from the hours "
                    "the server is off and its boards sit in 70% air."
                ),
                standard=(
                    "The factory-floor build at 32 °C and 70% RH on G3 "
                    "coupons (copper 1,800, silver 1,500 Å/month), powered "
                    "70% of the time, behind a gas-phase filter of 80% "
                    "efficiency. The model takes the corrosion rate as "
                    "proportional to gas concentration, so the filter divides "
                    "every rate by five. Running, the board is at about 43% "
                    "RH and corrodes at 3% (copper) and 8% (silver) of the "
                    "coupon's rate; off, at all of it. Five-year loss is "
                    "0.01% with the filter and about 4.3% without. Class "
                    "limits for copper are ISA-71.04's as ASHRAE tabulates "
                    "them; the silver bounds above G1 were not read, and "
                    "every lifetime is illustrative."
                ),
                technical=(
                    "32 °C, 70% RH, G3 coupons (Cu 1,800, Ag 1,500 Å per 30 "
                    "days), powered fraction 0.7, filter efficiency 0.8. "
                    "Board rate = coupon x (1 - eta) x (u x on-ratio + (1 - "
                    "u)), on-ratio 0.030 copper and 0.082 silver at 42.5% "
                    "mid-box RH. Lognormal life, sigma 0.8, calibrated at "
                    "0.1% in five years at each metal's G1 limit: combined "
                    "five-year loss 0.01% filtered, 4.27% unfiltered."
                ),
                expert=(
                    "G3 coupons, 32 °C / 70% RH, u = 0.7, eta = 0.8: board "
                    "rates 116 (Cu) and 107 (Ag) Å/month, five-year loss "
                    "0.01%; unfiltered 578 and 536, 4.27%. Estimates "
                    "throughout."
                ),
            ),
        ],
        question=(
            "Set the filter to 0%, then put it back and set the powered "
            "share to 100% instead. Which change buys more life here: "
            "cleaning the air, or never switching the server off?"
        ),
        scenario=Scenario(
            config=FACTORY_FLOOR,
            workload=VIDEO,
            environment=Environment(
                inlet_c=32, dust="heavy", rh_pct=70, silver_rate_a_month=1500,
                copper_rate_a_month=1800, chem_filter_eff=0.8,
                powered_fraction=0.7,
            ),
            duration_s=600,
            warm_start=True,
        ),
    ),
    GuidedScenario(
        id="cold-box-humid-day",
        title="A cold box on a humid day",
        narration=[
            L(
                novice=(
                    "The cabinet has stood at −5 °C all night with the "
                    "server idling. At one minute in, the door is opened to "
                    "a mild, damp day: 25 °C and 80% humidity. Think of a "
                    "cold drink can taken out of the fridge. Any part still "
                    "colder than 21 °C collects water from that air. The "
                    "processor warms in seconds, but the drives are heavy "
                    "and slow, and for nearly five minutes they "
                    "are wet. The model marks those seconds as condensing."
                ),
                plain=(
                    "An idle sled settled at −5 °C meets 25 °C air at 80% "
                    "humidity at t+60 s. That air's dew point is 21.3 °C: "
                    "any surface colder than that gets condensation. The "
                    "processor passes 21 °C within seconds. The drive group "
                    "warms with a five-minute time constant and stays below "
                    "the dew point for 290 seconds. This is how a site gets "
                    "water on its parts without the cabinet ever being very "
                    "humid inside."
                ),
                standard=(
                    "The cell-site build idling at −5 °C; at t+60 s the "
                    "inlet steps to 25 °C at 80% RH, a dew point of 21.3 °C. "
                    "The engine's thermal masses lag the air: the CPU is "
                    "above the dew point almost at once, the drive group "
                    "(a 300 s time constant, an estimate) not until about "
                    "t+350 s. The run reports 290 s of condensing. A "
                    "powered server in steady air can never condense, "
                    "because every part is warmer than the air around it; "
                    "the risk is a cold box meeting warm humid air."
                ),
                technical=(
                    "Idle, settled at −5 °C; set-inlet 25 °C at t+60 s with "
                    "80% RH held, so the dew point jumps from −7.9 to "
                    "21.3 °C (Magnus). Condensing is flagged while the "
                    "coldest tracked mass (CPU, card zone, drives) is below "
                    "the dew point: 290 s, set by the drives' 300 s lag."
                ),
                expert=(
                    "Idle at −5 °C, inlet to 25 °C / 80% RH at t+60 s: dew "
                    "point 21.3 °C, drives below it for 290 s (tau 300 s, "
                    "estimated)."
                ),
            ),
        ],
        question=(
            "Lower the humidity until no second is flagged as condensing. "
            "What dew point does that take, and how does it compare with "
            "the coldest part at t+60 s?"
        ),
        scenario=Scenario(
            config=CELL_SITE,
            workload=IDLE,
            environment=Environment(inlet_c=-5, rh_pct=80),
            duration_s=900,
            events=[SimEvent(at_s=60, action="set-inlet", value=25)],
            warm_start=True,
        ),
    ),
]

# --- Explain-mode entries ---------------------------------------------------

EXPLAINS = [
    Explain(
        id="cpu-power",
        title="CPU power",
        equation="P_cpu = (P_idle + (TDP − P_idle) × util^1.4) × clamp",
        inputs=["CPU util", "CPU power", "CPU heat", "fan rpm", "fan power", "total power"],
        explanation=L(
            novice=(
                "A processor never drops to zero watts — even idle it "
                "spends around fifteen percent of its maximum just being "
                "on. From there, power rises with load, and faster than "
                "you might expect: the curve bends upward, so the last "
                "stretch to 100% costs more than the first. If the chip "
                "gets too hot, the 'clamp' cuts this number down to "
                "protect it — that is throttling, and on a hot rooftop "
                "it is a daily fact of life rather than a rare event."
            ),
            standard=(
                "CPU package power interpolates from an idle floor "
                "(~15% of TDP) to full TDP along util^1.4 — superlinear "
                "because higher utilization brings higher clocks and "
                "voltages. At sustained 100% the package briefly boosts "
                "~15% over TDP before settling. The clamp term is the "
                "throttle multiplier: 1.0 normally, stepped down 10% "
                "per tick above 98 °C — and the ambient decides how "
                "often that clause fires."
            ),
            expert=(
                "Idle-floor + (TDP−idle)·util^1.4, ×1.15 boost ≤60 s, "
                "×throttle clamp. Single socket; ambient sets clamp duty."
            ),
        ),
    ),
    Explain(
        id="zone-outlet",
        title="Zone outlet temperature",
        equation="T_out = T_in + Q / (ṁ × cp)",
        inputs=["zone heat", "airflow", "inlet temp", "outlet temp"],
        explanation=L(
            novice=(
                "Air warms as it crosses each part of the server, by a "
                "knowable amount: the heat added, divided by how much "
                "air is passing and how much heat air can hold. Out "
                "here both inputs are under attack — dust cuts the "
                "airflow, altitude thins the air — so the same watts "
                "make hotter exhaust than they would in a data hall. "
                "For the first seconds after a cold start or a change "
                "of load, the chips are still soaking up some of their "
                "own heat, so the exhaust lags a little behind this "
                "sum until they settle."
            ),
            standard=(
                "Each zone's outlet is its inlet plus Q/(ṁ·cp): heat "
                "in watts over mass flow times air's specific heat "
                "(1005 J/kg·K). Zones chain front to back, and summing "
                "them gives the whole-box identity exhaust = inlet + "
                "DC/(ṁ·cp). The rugged twist is that ṁ is contested: "
                "fouling shrinks CFM at a given rpm, and altitude "
                "shrinks the mass each CFM carries. The identity is "
                "exact once temperatures settle; while the CPU and "
                "accelerator masses are still warming, the watts they "
                "store are subtracted from the exhaust."
            ),
            expert=(
                "T_out = T_in + Q/(ṁcp); zones chain; Σ gives the "
                "exhaust identity at steady state (transient: minus "
                "heat stored in the CPU/accel masses). ṁ eroded by "
                "fouling (CFM) and altitude (ρ)."
            ),
        ),
    ),
    Explain(
        id="fan-power",
        title="Fan power & the fouled filter",
        equation="P_fan = N_alive × P_max × (rpm%)³ · CFM = f(rpm) × (1 − fouling)",
        inputs=["filter fouling", "airflow", "CPU temp", "fan rpm", "fan power", "total power"],
        explanation=L(
            novice=(
                "Fan power grows with the cube of speed: twice the "
                "speed costs eight times the electricity. A dusty "
                "filter makes every fan speed deliver less air, so the "
                "machine must run its fans faster all the time to stay "
                "cool — which is why months of dust quietly turn into "
                "a bigger power bill and, on the wrong hot day, into a "
                "machine with no fan speed left to give."
            ),
            standard=(
                "Cubic fan law, with the filter ahead of it: fouling "
                "raises the system's flow resistance, so delivered CFM "
                "at a given rpm falls by the fouling fraction, and the "
                "controller buys the deficit back with rpm — priced at "
                "rpm³. Six months of heavy dust (~42%) takes the fan "
                "wall from part speed to its full 72 W at load, and — "
                "the sharper cost — leaves the controller no headroom "
                "when the heat wave lands."
            ),
            expert=(
                "P ∝ rpm³; CFM × (1 − fouling). Fouling converts to "
                "rpm demand at cube pricing, and to lost ceiling when "
                "rpm pins."
            ),
        ),
    ),
    Explain(
        id="dust-cost",
        title="What the dust costs",
        equation="rpm₀ = rpm × (1 − p₀ − f) / (1 − p₀) · dust W = P_fan − N_alive × P_max × (rpm₀%)³",
        inputs=["filter fouling", "fan rpm", "fan power", "clean-filter fan power"],
        explanation=L(
            novice=(
                "The bar on each fan is its electricity. The warm part "
                "of the bar is what the dust adds: the fans spin faster "
                "to pull the same air through a clogged filter, and "
                "faster fans cost far more power. The filter's label "
                "shows how many watts a new filter would save. When the "
                "fans are already flat out there is no speed left to "
                "buy, so the dust stops costing watts and starts "
                "costing temperature, and the label says that instead. "
                "These watts come from this model's simple airflow "
                "rule, not from a measurement on a real server."
            ),
            standard=(
                "The controller holds the airflow the heat needs. "
                "Airflow goes as rpm × (1 − drive penalty − fouling), "
                "so through a clean filter the same air needs rpm₀, and "
                "the difference in rpm³ is what the dust adds: four "
                "SSDs, 30% fouling and 60% rpm give 15.6 W against "
                "5.2 W clean, two thirds of the fan bill. At the rpm "
                "cap the airflow is short, not held, so the split "
                "understates the cost and the map says heat instead. "
                "The model is linear in rpm with a resistance penalty, "
                "not a fan curve meeting a system curve: the watts are "
                "the twin's, not measured."
            ),
            expert=(
                "rpm₀ = rpm(1 − p₀ − f)/(1 − p₀), floored; dust W = "
                "ΔP at rpm³. At the cap the cost is temperature. "
                "Linear-in-rpm model, not a fan/system curve."
            ),
        ),
    ),
    Explain(
        id="spares",
        title="Spares kit",
        equation="μ = n × c × AFR × T · AFR_fan = AFR_ref × (rpm / rpm_ref) × 2^((T_air − T_ref) / 15 K) · P(run out) = P(Poisson(μ) > S)",
        inputs=["site dust", "filter fouling", "fan rpm", "fan wear", "failures per visit", "chance of running out"],
        explanation=L(
            novice=(
                "Somebody visits this site every few months. If a fan "
                "dies in between and there is no spare in the cabinet, "
                "it means a special trip, or a server limping until the "
                "next visit. So how many spares should stay behind? "
                "Count the parts, guess how often one fails in a year, "
                "and the table gives the chance that more fail than "
                "you left. A dusty filter makes the fans spin faster "
                "and hot air ages them sooner, so a dusty, hot site "
                "needs a bigger kit than a clean, cool one. The "
                "failure rates for fans and power supplies are our "
                "guesses, the prices are made up for the example, and "
                "real fans at one dusty site tend to wear out together, "
                "which makes running out more likely than shown."
            ),
            standard=(
                "Failures between two visits are treated as Poisson with "
                "mean μ = servers × parts per server × annual failure "
                "rate × interval. A kit of S runs out only when more "
                "than S fail. The twin supplies the wear: fan rate "
                "scales with mean rpm over the interval (the filter "
                "keeps fouling until the visit) and doubles per 15 K of "
                "intake air; supplies and drives take the temperature "
                "term only. Six servers, 90 days, 1.5% a year per fan: "
                "μ is 0.089 at 40% rpm and 25 °C, and one spare runs "
                "out 0.37% of the time; pinned at 100% in 40 °C air μ "
                "is 0.444 and the same spare runs out 7.37% of the "
                "time, one visit in fourteen. The kit size shown is the "
                "cheapest of 0 to 5 at the prices given. Fan and supply "
                "rates are estimates, the prices illustrative, and "
                "failures are assumed independent, which understates "
                "the tail at a site that wears all its fans together."
            ),
            expert=(
                "D ~ Poisson(n·c·AFR·T); stock-out = P(D > S); S by "
                "enumeration 0–5 on hold + roll or degraded-day cost. "
                "Fan AFR ∝ rpm × 2^(ΔT/15 K); others temperature only. "
                "Fan and PSU AFR estimated; independence understates "
                "the tail."
            ),
        ),
    ),
    Explain(
        id="wall-power",
        title="Wall (AC) power",
        equation="P_wall = P_dc / η(load fraction)",
        inputs=["total DC power", "PSU load point", "efficiency", "wall power"],
        explanation=L(
            novice=(
                "The power supplies convert the site's electricity to "
                "the voltages the parts use, losing a few percent doing "
                "it — least efficient when barely loaded, best around "
                "half load. So the wall meter always reads higher than "
                "the sum of the parts."
            ),
            standard=(
                "Wall power is DC load divided by efficiency at the "
                "current load fraction, read off a Titanium-class curve "
                "(≈90% at 10% load, 96% near 50%, 94% at 100% — an "
                "approximation; Dell's XR supplies are Platinum or "
                "Titanium depending on the unit). In 1+1 the pair "
                "shares load so each sits lower on the curve; "
                "single-feed edge sites sometimes run 1+0 and take the "
                "availability risk instead, though Dell's XR8000 guide "
                "requires dual PSUs for its NEBS ratings."
            ),
            expert=(
                "AC = DC/η(load). Piecewise Titanium-class curve "
                "(estimate). 1+0 is a site decision; Dell's NEBS "
                "ratings on the XR8000 assume dual PSUs."
            ),
        ),
    ),
    Explain(
        id="brownout",
        title="Brownout ride-through",
        equation="I_input = P_wall / V_feed",
        inputs=["wall power", "feed voltage", "input current", "PSU input limit"],
        explanation=L(
            novice=(
                "When the site's voltage sags, the server still needs "
                "the same power — and power is voltage times current, "
                "so the current rises to make up the difference. The "
                "power supply can only draw so much current before it "
                "shuts off to protect itself. That is why the same "
                "brownout is harmless when the machine is idle and "
                "fatal when it is busy: the busy machine was already "
                "drawing most of the current budget before the voltage "
                "fell."
            ),
            standard=(
                "At constant power, input current is P/V: a sag to 65% "
                "of nominal multiplies the current by ~1.5. Whether "
                "that crosses the PSU's input limit depends entirely "
                "on the load at the moment the sag arrives — the "
                "ride-through a site *has* is a function of the "
                "workload, not just the hardware. Deep sags (below "
                "~60% here) drop the supplies outright regardless."
            ),
            expert=(
                "I = P/V vs per-PSU input limit; trip after sustained "
                "seconds. Ride-through is load-dependent; deep sag "
                "< 60% is an immediate dropout. Limits estimated."
            ),
        ),
    ),
    Explain(
        id="battery-feed",
        title="The battery and the cable",
        equation="V_psu = (V_batt + √(V_batt² − 4PR)) / 2 · I = P / V_psu · cable loss = I²R",
        inputs=["battery charge", "battery voltage", "cable resistance", "supply power", "supply input voltage", "current"],
        explanation=L(
            novice=(
                "A cable is not free. Whatever current flows through it, "
                "some voltage is lost on the way, and more current loses "
                "more. The server wants a fixed amount of power, so when "
                "the battery's voltage falls it takes more current, and "
                "the loss in the cable grows. The power supply stops when "
                "the voltage at its own end is too low. The switch that "
                "protects the battery watches the battery's end. With a "
                "long cable the supply stops first, and the last of the "
                "charge is left behind. The limits used here are our "
                "guesses, not Dell's figures."
            ),
            standard=(
                "A constant-power load behind resistance R solves V² − "
                "V_batt·V + P·R = 0; the supply sits on the larger root, "
                "and past P = V_batt²/4R there is no root and nothing is "
                "delivered. Battery watts equal supply watts plus I²R on "
                "every tick. The supply drops out at 40 V at its own "
                "terminals, which is V_batt = 40 + P·R/40 at the battery; "
                "the disconnect opens at 42 V at the battery. Whenever the "
                "first figure is above the second, the charge between "
                "them is stranded. Both limits, the cable and the curve "
                "are estimates, and the supply is taken as latched off: a "
                "real one may restart and drop again."
            ),
            expert=(
                "Larger root of V² − V_b·V + PR; dropout at V_b = 40 + "
                "PR/40 against a 42 V LVD. No hysteresis, temperature or "
                "restart modelled; limits estimated."
            ),
        ),
    ),
    Explain(
        id="vibration",
        title="Vibration & spinning drives",
        equation="throughput_lost ≈ derate(vibration class), HDD only",
        inputs=["vibration class", "drive type", "storage performance"],
        explanation=L(
            novice=(
                "A spinning hard drive reads by flying a tiny head a "
                "hair's width above a spinning platter. Shake it and "
                "the head misses, waits for the platter to come around, "
                "and tries again — so vibration silently steals speed "
                "without breaking anything. Chips with no moving parts "
                "(SSDs) do not care. That is the whole reason rugged "
                "sites pay extra for SSDs."
            ),
            standard=(
                "Rotational media loses throughput to head-"
                "repositioning retries under vibration — modeled as a "
                "flat derate per class (~15% roadside, ~40% vehicle; "
                "estimates, honestly labeled) applied only to HDD "
                "builds. It is a performance tax, not a failure event, "
                "which is exactly what makes it easy to miss in "
                "deployment."
            ),
            expert=(
                "HDD-only flat derate per vibe class (est. 15/40%). "
                "Tax, not fault — invisible to health checks, visible "
                "to throughput."
            ),
        ),
    ),
    # DCI-298 and DCI-288: the two opt-in models, for the labs that grade them.
    Explain(
        id="fan-network",
        title="The fan wall as a network",
        equation=EQ_FAN_NETWORK,
        inputs=["fan speed per duct", "duct pressure", "dead-fan opening", "back-flow", "duct airflow", "CPU temp"],
        explanation=L(
            novice=(
                "Behind the fans the air is pushed into a duct, so it is "
                "at a slightly higher pressure than the air in front of "
                "them. When a fan stops, its opening becomes a hole "
                "between the two sides, and some of the air the other "
                "fans push leaks back out through it instead of going on "
                "to the chip. The chip right behind the dead fan loses "
                "far more air than the total suggests. Speeding up every "
                "fan pushes more air backwards through the hole as well. "
                "Speeding up only the dead fan's neighbours (zone-first "
                "control) gives that chip more of the air and costs fewer "
                "watts. Every number in this model is an estimate: no "
                "Dell fan curve was read."
            ),
            standard=(
                "Each live fan follows a quadratic curve: flow falls as "
                "the pressure across it rises, and both scale with speed "
                "s. Each duct is a quadratic resistance, and a dead fan "
                "is a reverse path from its duct back to the plenum whose "
                "loss k_d depends on what fills the opening (a back-flow "
                "flap 25, a stopped rotor 1.0, an empty slot 0.3). The "
                "solver balances flow in every duct. With one common "
                "speed, raising the speed also raises the pressure that "
                "drives air back through the dead fan; with zone-first "
                "control each duct's fans answer the part that duct "
                "cools, so the starved duct gets more air for fewer fan "
                "watts. q_free (1.7 times the design flow), the pressure "
                "split and every k_d are estimates."
            ),
            expert=(
                "Quadratic fan curve with fan laws, quadratic duct and "
                "inlet resistances, dead fan as k_d·q|q| reverse branch; "
                "per-duct mass balance, Newton with bisection fallback. "
                "Zone-first: one integral loop per duct. All constants "
                "estimated."
            ),
        ),
    ),
    Explain(
        id="site-air",
        title="Site air and board life",
        equation=EQ_SITE_AIR,
        inputs=["inlet humidity", "air rise", "board humidity", "coupon rate", "powered share of time", "five-year loss"],
        explanation=L(
            novice=(
                "Air keeps the same amount of water in it as it passes "
                "through the server, but warm air can hold more, so the "
                "same air feels drier once the server has heated it. A "
                "running server dries its own boards. A server left "
                "switched off sits in the cabinet's damp air all day. "
                "Corrosion speeds up sharply in damp air, so the hours a "
                "server spends switched off can decide how long its "
                "boards last. The coupon rates are what metal test strips "
                "measured at the site; the model only moves them. The "
                "years it shows are illustrative: quote the ratios."
            ),
            standard=(
                "Water vapour is conserved through the box, so the "
                "board's relative humidity is the inlet's scaled by the "
                "ratio of saturation pressures (Magnus). Each metal's "
                "corrosion rate scales from the site's coupon reading by "
                "a humidity law (copper steeper than silver), a wet-dust "
                "step at 60 % RH and an Arrhenius term. A server powered "
                "a share u of the time ages at u × g_on / g_site + 1 − u "
                "of the coupon's rate, less what a chemical filter of "
                "efficiency η removes, and the off hours dominate in humid "
                "air. A lognormal turns the rate into a share of boards "
                "lost; its calibration point is a modelling choice, so "
                "the years are illustrative."
            ),
            expert=(
                "Magnus RH transfer, Peck-type power law per metal plus "
                "logistic deliquescence step, Ea 0.3 eV; duty-weighted "
                "rate; lognormal σ 0.8 calibrated at G1. Estimates."
            ),
        ),
    ),
]
