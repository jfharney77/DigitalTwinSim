"""Presets and the teaching layer for the client-device simulator —
config presets, workload presets, guided scenarios (spec 07's scenario
list for both products), and Explain-mode entries. Scenario and explain
prose carries reading levels, R760-thermal style.
"""

from __future__ import annotations

from .leveling import L
from .models import (
    ConfigPreset,
    DeviceConfig,
    Environment,
    Explain,
    GuidedScenario,
    PageIntro,
    Term,
    Scenario,
    Shell,
    SimEvent,
    Workload,
    WorkloadPreset,
)

# --- Config presets --------------------------------------------------------

AW_LAPTOP = DeviceConfig(
    product="alienware", form_factor="laptop", cpu_pl1_w=55, gpu_tgp_w=140,
    ram_gb=32, nvme_count=1, battery_wh=90, charger_w=240,
)

AW_LAPTOP_MAX = DeviceConfig(
    product="alienware", form_factor="laptop", cpu_pl1_w=65, gpu_tgp_w=175,
    ram_gb=64, nvme_count=2, battery_wh=97, charger_w=330,
)

AW_DESKTOP = DeviceConfig(
    product="alienware", form_factor="desktop", cpu_pl1_w=125, gpu_tgp_w=450,
    ram_gb=64, nvme_count=2, psu_capacity_w=1000,
)

PROMAX_NPU = DeviceConfig(
    product="promax", form_factor="laptop", cpu_pl1_w=55, gpu_tgp_w=115,
    npu=True, ram_gb=64, nvme_count=2, battery_wh=96, charger_w=280,
)

PROMAX_GPU = DeviceConfig(
    product="promax", form_factor="laptop", cpu_pl1_w=55, gpu_tgp_w=115,
    npu=False, ram_gb=64, nvme_count=2, battery_wh=96, charger_w=280,
)

# Dell Pro Max 14 (MC14250), DCI-157: the same build on the two USB-C
# adapters Dell lists for it, so the comparison is a buying decision. 72 Wh is
# dell.com's; the sustained CPU (45 W) and configured GPU (50 W, inside
# NVIDIA's 35-75 W) are estimates, and the adapters are DCI-157's reading of a
# spec sheet this build could not re-read. Every figure and its source is in
# app/pm14.py. The product is "promax" because the simulator's Pro Max map is
# the only workstation interior it has; its chassis budget is a 16-inch one.
PM14_100W = DeviceConfig(
    product="promax", form_factor="laptop", cpu_pl1_w=45, gpu_tgp_w=50,
    npu=False, ram_gb=32, nvme_count=1, battery_wh=72, charger_w=100,
)
PM14_130W = PM14_100W.model_copy(update={"charger_w": 130})

# Dell Pro Max 18 Plus (MB18250), DCI-212: the same build on the two adapters
# Dell lists for it. 96 Wh and the adapters are Dell's; 55 W is the processor's
# base power; 175 W is the GPU limit StorageReview reports, not Dell; three
# fans is Dell's spec sheet. Figures and sources in app/pm18.py. Runs on this
# model's 16-inch chassis budget, skin and two-fan map.
PM18_165W = DeviceConfig(
    product="promax", form_factor="laptop", cpu_pl1_w=55, gpu_tgp_w=175,
    npu=False, ram_gb=64, nvme_count=2, battery_wh=96, charger_w=165, fan_count=3,
)
PM18_280W = PM18_165W.model_copy(update={"charger_w": 280})

# Dell Pro 24 All-in-One (QC24250), DCI-162. 160 W Bronze is the supply in
# Dell's owner's manual; 65 / 121 W are Intel's figures for the Core Ultra 5
# 235; the panel's 15 W is an estimate. Figures and sources in app/pro24.py.
PRO24_AIO = DeviceConfig(
    product="pro", form_factor="aio", cpu_pl1_w=65, cpu_pl2_w=121, gpu_tgp_w=0,
    ram_gb=16, nvme_count=1, psu_capacity_w=160, psu_class="bronze", panel_w=15,
)
PRO24_AIO_240 = PRO24_AIO.model_copy(update={"psu_capacity_w": 240, "psu_class": "platinum"})

# Two hypothetical shells on the Alienware 16 build's silicon (DCI-105). They
# say nothing about any Dell product: Dell's Alienware laptop page
# (https://www.dell.com/en-us/gaming/alienware-laptops, read 2026-12-09) names "anodized aluminum and magnesium alloy" for the range
# without saying which part is which, and no page read for this model states
# a palm-rest or underside material, so every product preset above keeps
# shell "not-stated".
SHELL_ALUMINIUM = AW_LAPTOP.model_copy(update={
    "shell": Shell(palm_rest="aluminium", underside="aluminium"),
    "skin_cap_mode": "contact",
})
SHELL_ABS = AW_LAPTOP.model_copy(update={
    "shell": Shell(palm_rest="abs", underside="abs"),
    "skin_cap_mode": "contact",
})

CONFIG_PRESETS = [
    ConfigPreset(id="aw-laptop", compare_preset_id="aw-desktop", name="Alienware 16 laptop", config=AW_LAPTOP,
                 blurb="55 W CPU, 140 W GPU, 90 Wh — the mainstream gaming laptop."),
    ConfigPreset(id="aw-laptop-max", name="Alienware 18 max", config=AW_LAPTOP_MAX,
                 blurb="65 W CPU, 175 W TGP, 330 W brick — the biggest laptop build."),
    ConfigPreset(id="aw-desktop", name="Alienware tower", config=AW_DESKTOP,
                 blurb="125 W CPU, 450 W GPU, 1000 W PSU — the control group."),
    ConfigPreset(id="promax-npu", compare_preset_id="promax-gpu", name="Pro Max Plus + NPU", config=PROMAX_NPU,
                 blurb="Workstation with the discrete NPU card. Dell ships the card in place of the discrete GPU; this model keeps both so one machine can run the comparison."),
    ConfigPreset(id="promax-gpu", name="Pro Max Plus (GPU only)", config=PROMAX_GPU,
                 blurb="Same workstation without the NPU — the honest contrast."),
    ConfigPreset(id="pm14-100w", compare_preset_id="pm14-130w", name="Pro Max 14 · 100 W adapter", config=PM14_100W,
                 blurb="Dell Pro Max 14 (MC14250): 72 Wh, RTX PRO 500, on the smaller of its two USB-C adapters. CPU and GPU limits are estimates."),
    ConfigPreset(id="pm14-130w", compare_preset_id="pm14-100w", name="Pro Max 14 · 130 W adapter", config=PM14_130W,
                 blurb="The same Pro Max 14 on the 130 W adapter: only the adapter differs."),
    ConfigPreset(id="promax18-165", compare_preset_id="promax18-280", name="Pro Max 18 · 165 W adapter", config=PM18_165W,
                 blurb="Dell Pro Max 18 Plus with the top GPU on the 165 W adapter. The 175 W GPU limit is StorageReview's reading; Dell's manual asks for 280 W with discrete graphics."),
    ConfigPreset(id="promax18-280", compare_preset_id="promax18-165", name="Pro Max 18 · 280 W adapter", config=PM18_280W,
                 blurb="The same Pro Max 18 Plus on the 280 W adapter Dell's owner's manual asks for with discrete graphics."),
    ConfigPreset(id="pro24-aio", compare_preset_id="pro24-aio-240", name="Pro 24 All-in-One", config=PRO24_AIO,
                 blurb="Dell Pro 24 All-in-One (QC24250): a 65 W processor that turbos to 121 W, a 23.8-inch panel and a 160 W Bronze supply inside."),
    ConfigPreset(id="pro24-aio-240", compare_preset_id="pro24-aio", name="Pro 24 · 240 W supply", config=PRO24_AIO_240,
                 blurb="The same machine on a 240 W Platinum supply. Supply pairing to confirm: Dell's owner's manual for the QC24250 lists only the 160 W one."),
    ConfigPreset(id="shell-aluminium", compare_preset_id="shell-abs", name="Aluminium shell (illustrative)", config=SHELL_ALUMINIUM,
                 blurb="The Alienware 16 build's silicon in a hypothetical aluminium shell, with the skin cap set on what the hand feels. Not a statement about any Dell product."),
    ConfigPreset(id="shell-abs", compare_preset_id="shell-aluminium", name="ABS plastic shell (illustrative)", config=SHELL_ABS,
                 blurb="The same silicon in a hypothetical ABS plastic shell, with the skin cap set on what the hand feels. Not a statement about any Dell product."),
]

# --- Workload presets (spec 07) --------------------------------------------

IDLE = Workload()
ESPORTS = Workload(cpu_pct=40, gpu_pct=60)
AAA = Workload(cpu_pct=70, gpu_pct=100)
STREAM = Workload(cpu_pct=90, gpu_pct=95)
STRESS = Workload(cpu_pct=100, gpu_pct=100)
RENDER = Workload(cpu_pct=100, gpu_pct=30)
LLM_CPU = Workload(cpu_pct=100, inference=True)
LLM_GPU = Workload(gpu_pct=90, inference=True)
LLM_NPU = Workload(npu_pct=100, cpu_pct=10, inference=True)

WORKLOAD_PRESETS = [
    WorkloadPreset(id="idle", name="Idle", workload=IDLE),
    WorkloadPreset(id="esports", name="Esports title", workload=ESPORTS),
    WorkloadPreset(id="aaa", name="AAA ray-traced", workload=AAA),
    WorkloadPreset(id="stream", name="Stream + game", workload=STREAM),
    WorkloadPreset(id="stress", name="Synthetic stress", workload=STRESS),
    WorkloadPreset(id="render", name="ISV render", workload=RENDER),
    WorkloadPreset(id="llm-cpu", name="Local LLM · CPU", workload=LLM_CPU),
    WorkloadPreset(id="llm-gpu", name="Local LLM · GPU", workload=LLM_GPU),
    WorkloadPreset(id="llm-npu", name="Local LLM · NPU", workload=LLM_NPU),
]

# --- Guided scenarios ------------------------------------------------------

_DCI_162_212: list[GuidedScenario] = [
    GuidedScenario(
        id="label-says-65w",
        title="The label says 65 W",
        narration=[
            L(
                novice=(
                    "This is an all-in-one: the computer and the screen in "
                    "one box, with the power supply inside. The processor "
                    "is sold as a 65-watt part. Start a heavy test and "
                    "watch its watt figure: for about half a minute it "
                    "reads 121, not 65. Add the screen and everything "
                    "else, and the supply, which can give 160 watts, is "
                    "handing out about 150. Then the burst ends and the "
                    "figure drops to 65. The second machine beside it has "
                    "a 240-watt supply that wastes less. It does the same "
                    "work and takes less from the wall."
                ),
                standard=(
                    "Stress from t=0 on the Pro 24. The CPU opens at its "
                    "121 W turbo limit for the boost window (28 s, an "
                    "estimate), then holds 65 W. With about 15 W of panel "
                    "and 14 W of platform the burst is about 151 W of DC "
                    "against a 160 W supply; the plateau is about 95 W. "
                    "Wall draw is DC divided by the efficiency the supply's "
                    "80 PLUS class requires at that load: thresholds, not "
                    "measurements. The 240 W Platinum compare run draws "
                    "about 8% less from the wall for the same work, and "
                    "its pairing with this model is not confirmed."
                ),
                expert=(
                    "121 W for τ≈28 s, then 65 W. Burst ≈151/160 W DC; "
                    "plateau ≈95 W. 80 PLUS thresholds, not measurements; "
                    "Bronze vs Platinum ≈8% at the wall."
                ),
            ),
        ],
        question="How many watts of the supply are left at the peak, and what does the Platinum supply save at the wall on the plateau?",
        scenario=Scenario(config=PRO24_AIO, workload=STRESS, environment=Environment(), duration_s=600),
        compare_preset_id="pro24-aio-240",
    ),
    GuidedScenario(
        id="adapter-in-the-box",
        title="The adapter in the box",
        narration=[
            L(
                novice=(
                    "A big workstation laptop runs a heavy job on the "
                    "smaller of its two chargers, 165 watts. The job asks "
                    "for 200 to 240 watts, so the battery makes up the "
                    "difference although the machine is plugged in. Both "
                    "this machine and its twin on the 280-watt charger "
                    "slow down a little after five minutes because the "
                    "case gets hot. The difference shows much later: "
                    "after nearly 78 minutes the 165-watt machine's "
                    "battery is down to its last 2 percent, and the "
                    "machine has to cut the chips' power to what the "
                    "charger alone can give. Dell's manual asks for the "
                    "280-watt charger on this kind of machine. How the "
                    "real firmware behaves on the smaller one is not "
                    "published, so this rule is our model's."
                ),
                standard=(
                    "Stress for 90 minutes on the 165 W adapter, with the "
                    "280 W machine beside it. The pack covers about 67 W on "
                    "average while plugged in and reaches its 2% reserve at "
                    "about t=4,670 s. There the model scales "
                    "CPU and GPU together so the system draws no more than "
                    "the adapter. That rule is this model's: Dell's "
                    "owner's manual says discrete graphics needs 280 W "
                    "and that a smaller adapter charges slowly and warns, "
                    "and states no power rule. Dell documents a gentler "
                    "hybrid-power scheme on older Precision models (at "
                    "most about 5% an hour, off below 20%), not on this "
                    "one. The 175 W GPU limit is StorageReview's reading. "
                    "Chassis budget and skin are the model's 16-inch "
                    "estimates."
                ),
                expert=(
                    "165 W adapter, ≈200–240 W demand: pack to 2% at "
                    "t≈4,670 s, then CPU and GPU scaled to the adapter. Model rule; "
                    "Dell publishes none for MB18250."
                ),
            ),
        ],
        question="How long does the 165 W machine keep drawing what the 280 W one draws, and what does it run at afterwards?",
        scenario=Scenario(config=PM18_165W, workload=STRESS, environment=Environment(), duration_s=5400),
        compare_preset_id="promax18-280",
    ),
]

GUIDED_SCENARIOS = [
    GuidedScenario(
        id="benchmark-lie",
        title="The 10-minute benchmark lie",
        narration=[
            L(
                novice=(
                    "A stress test starts at the one-minute mark and runs "
                    "for the rest of the trace. Watch the frame counter: "
                    "for about half a minute the machine is faster than "
                    "it can afford to stay, because processors are "
                    "allowed a short burst above their sustainable "
                    "limit. Then the burst window closes, the case "
                    "warms toward its touch limit, and performance "
                    "settles to what the cooling — and your palms — can "
                    "actually live with. A review that benchmarks for "
                    "two minutes measures the burst; you will own the "
                    "settle."
                ),
                standard=(
                    "Synthetic stress lands at t=60 s. The CPU opens at "
                    "PL2 (the ~28 s boost window), the shared budget "
                    "then arbitrates between CPU and GPU, and the skin "
                    "zone — slow, τ ≈ 120 s — creeps toward its cap and "
                    "claws power back. Compare fps at minute 1 against "
                    "minute 15 in the summary: the gap between them is "
                    "the burst-then-fade shape that defines laptop "
                    "benchmarking, and the reason 'up to' clauses exist."
                ),
                expert=(
                    "Stress at t=60: PL2 window → budget arbitration → "
                    "skin governor. fps(1 min) vs fps(15 min) is the "
                    "whole story."
                ),
            ),
        ],
        question="How many FPS separate minute 1 from minute 15, and which limiter took each bite?",
        scenario=Scenario(
            config=AW_LAPTOP, workload=IDLE, environment=Environment(),
            duration_s=1200,
            events=[SimEvent(at_s=60, action="set-workload", workload=STRESS)],
        ),
    ),
    GuidedScenario(
        id="on-lap",
        title="On-lap gaming",
        narration=[
            L(
                novice=(
                    "Five minutes into a demanding game, the laptop "
                    "moves from the desk to a lap. The bottom of the "
                    "machine is where it breathes in, and a lap blocks "
                    "much of that. Watch the chain: less air, hotter "
                    "chips, faster fans, and then the case itself warms "
                    "past what skin should touch — at which point the "
                    "machine cuts its own power no matter what the fans "
                    "say. The frame counter sags, and the surface stays "
                    "just barely comfortable. That is the machine "
                    "choosing your legs over your frame rate."
                ),
                standard=(
                    "AAA load; at t=300 s the machine moves on-lap: the "
                    "bottom intake blocks, the thermal budget derates, "
                    "and interior preheat rises. Fans ramp first, then "
                    "the skin zone crosses the contact cap and the skin "
                    "governor steps power limits down — the one "
                    "controller in this machine that fan speed cannot "
                    "appease. FPS sags accordingly. Note the order: "
                    "airflow, silicon, skin, watts — each on its own "
                    "time constant."
                ),
                expert=(
                    "AAA; on-lap at t=300. Budget derates, preheat +6 K, "
                    "skin crosses cap → governor clamps. Fans can't fix "
                    "a blocked intake."
                ),
            ),
        ],
        question="How long after moving on-lap does the skin governor engage?",
        scenario=Scenario(
            config=AW_LAPTOP, workload=AAA, environment=Environment(),
            duration_s=1200,
            events=[SimEvent(at_s=300, action="set-on-lap", value=1)],
        ),
    ),
    GuidedScenario(
        id="quiet-cost",
        title="Quiet mode cost",
        narration=[
            L(
                novice=(
                    "Mid-game, the machine switches to quiet mode: the "
                    "fans are capped so the room stays peaceful. The "
                    "heat has to go somewhere, so the chips run hotter, "
                    "and to keep them safe the machine lowers how much "
                    "power they may draw. The result is a trade you can "
                    "read on two meters at once: the noise number falls, "
                    "and the frame counter falls with it. Here the fans "
                    "drop from about half speed to about 40%, and the "
                    "meter goes from about 37 to about 32 dB(A). A fan "
                    "gets quiet quickly as it slows: halving fan speed "
                    "cuts about 15 dB, and 10 dB sounds roughly half as "
                    "loud. Silence is a setting, and it has a price in "
                    "frames."
                ),
                standard=(
                    "AAA load; quiet mode engages at t=300 s, capping "
                    "the fan ceiling and shrinking the thermal budget. "
                    "Component temperatures rise toward their throttle "
                    "lines, the allocator clips harder, and delivered "
                    "GPU watts — therefore FPS — fall. Watch dB(A) and "
                    "FPS move together: acoustics is a first-class "
                    "output on a client device, and this scenario "
                    "prices it. Fan noise follows the fan law, "
                    "52 + 50·log10(speed) dB(A), added to a 20 dB(A) "
                    "room as energy, so halving fan speed cuts about "
                    "15 dB. In this run the fans settle near 50% "
                    "(about 37 dB(A)) before the switch and near 40% "
                    "(about 32) after it, about 5 dB. The cap itself, "
                    "55%, reads 39 against 52 at full speed: 13 dB is "
                    "the most quiet mode can buy. The slope is an "
                    "estimate."
                ),
                expert=(
                    "Quiet at t=300: fan cap + budget ×0.62 → hotter "
                    "silicon → clipped watts → FPS. dB(A) and FPS are "
                    "one trade: ~37 → ~32 dB(A) here; fan law, "
                    "−15 dB per halving."
                ),
            ),
        ],
        question="How many dB(A) did quiet mode buy, and how many FPS did it cost?",
        scenario=Scenario(
            config=AW_LAPTOP, workload=AAA, environment=Environment(),
            duration_s=1200,
            events=[SimEvent(at_s=300, action="set-mode", mode="quiet")],
        ),
    ),
    GuidedScenario(
        id="undersized-charger",
        title="The undersized charger",
        narration=[
            L(
                novice=(
                    "This machine ships with a 330-watt power brick; "
                    "someone has plugged in a 180-watt travel charger "
                    "instead, and then started a heavy game. The "
                    "charger gives everything it has, and the "
                    "difference comes out of the battery — even though "
                    "the machine is plugged in. Watch the battery "
                    "percentage fall during the game. Plugged in does "
                    "not mean charging; it means the wall is helping."
                ),
                standard=(
                    "The max laptop build with a 180 W charger swapped "
                    "in at t=120 s, then stream+game load: system draw "
                    "exceeds the adapter, and the hybrid path makes up "
                    "the deficit from the pack — battery discharge "
                    "while plugged in, exactly as the energy identity "
                    "requires (adapter + battery = system + charge, "
                    "every tick). The validation panel warned about "
                    "this; the trace demonstrates it."
                ),
                expert=(
                    "180 W brick vs ~280 W draw: hybrid deficit from "
                    "the pack, plugged in. Identity holds; battery "
                    "falls anyway."
                ),
            ),
            L(
                novice=(
                    "Look at the two bars under the picture of the "
                    "laptop. The top bar is where the watts go: the "
                    "processor, the graphics chip, the fans and "
                    "everything else. The bottom bar is where they "
                    "come from. Once the game starts, the charger's "
                    "part of the bottom bar stops at a white tick, "
                    "which is all a 180-watt charger can give, and a "
                    "second part in a warning colour carries on past "
                    "it. That second part is the battery, and the "
                    "label beside it says it is helping the charger. "
                    "The two bars always end at the same place, "
                    "because every watt used has to come from "
                    "somewhere."
                ),
                standard=(
                    "The supply bar under the map draws the identity. "
                    "Its lower row is the sources and its upper row "
                    "the loads, on one watt scale, and the two rows "
                    "are the same length on every tick. After t=180 s "
                    "the charger's segment ends at the tick marking "
                    "its 180 W rating and the battery's segment, in "
                    "the warning colour, extends past it: about 76 W "
                    "at t=300 s, some 42% of the charger's length. "
                    "The same colour marks the part of the GPU's load "
                    "the pack is paying for."
                ),
                expert=(
                    "Supply bar: sources under loads, one scale, equal "
                    "length every tick. Charger stops at its 180 W "
                    "tick; the pack's segment runs past it (~76 W at "
                    "t=300 s)."
                ),
            ),
        ],
        question="At the observed drain rate, how long until the pack is empty despite the charger?",
        scenario=Scenario(
            config=AW_LAPTOP_MAX, workload=IDLE, environment=Environment(),
            duration_s=1800,
            events=[
                SimEvent(at_s=120, action="set-charger", value=180),
                SimEvent(at_s=180, action="set-workload", workload=STREAM),
            ],
        ),
    ),
    GuidedScenario(
        id="three-engines",
        title="Same model, three engines",
        narration=[
            L(
                novice=(
                    "The same AI language model runs three times, 400 "
                    "seconds each: first on the processor (CPU), then "
                    "on the graphics chip (GPU), then on the dedicated "
                    "AI chip (NPU). The event log names each switch, "
                    "and the results table under the instruments keeps "
                    "one row per run so you can compare them at the "
                    "end. Before it plays, guess which chip writes "
                    "words fastest and which needs the least energy "
                    "for each word. Then read four things on each run: "
                    "tokens per second (a token is about one word), "
                    "system power in watts, fan noise in dB(A), and "
                    "tokens per joule, which says how many words one "
                    "unit of energy buys. The machine is on battery "
                    "the whole time, so look at the runtime left row "
                    "as well. All three runs use the same model — a "
                    "roughly 13-billion-parameter local model, kept in "
                    "the same small 4-bit number format on every chip — "
                    "so the differences you read come from the chips, "
                    "not from one run being handed an easier version of "
                    "the model."
                ),
                standard=(
                    "The local-LLM preset rotates across engines on "
                    "battery: CPU at t=0, GPU at t=400, NPU at t=800. "
                    "The log names each switch and the results table "
                    "keeps one row per leg. Read five instruments per "
                    "leg: tokens/s, system watts, fan noise in dB(A), "
                    "tok/J per engine watt, and tok/J per system watt. "
                    "The two tok/J figures differ because the display, "
                    "memory, storage and fans draw power whichever "
                    "chip is working, and the system figure is the one "
                    "that sets battery runtime. Each load step opens a "
                    "short boost window (PL2 on the CPU, an excursion "
                    "above TGP on the GPU); the log marks where it "
                    "ends, so compare the legs after the fade. One "
                    "assumption makes the table readable: all three "
                    "legs run the same ~13B-class model at the same "
                    "numeric precision (4-bit weights), so what the "
                    "rows compare is silicon rather than quantization. "
                    "On real hardware an NPU's efficiency lead is "
                    "partly an INT8/INT4-versus-FP16 result — see the "
                    "DellProMaxPlus twin, which runs MXINT4 weights "
                    "with FP16 compute."
                ),
                expert=(
                    "CPU→GPU→NPU legs at t=0/400/800, on battery, same "
                    "~13B-class model at 4-bit weights on every leg — "
                    "the rows isolate silicon, not quantization. Per "
                    "leg: tok/s, system W, dB(A), tok/J at the engine "
                    "and at the system. Compare after each boost "
                    "window closes."
                ),
            ),
            L(
                novice=(
                    "At the very start, watch the thin bar along the "
                    "top edge of the processor on the picture. It "
                    "starts full and empties over about 28 seconds. "
                    "While it has anything left, the processor is "
                    "allowed extra power for a quick start, and the "
                    "watt figure inside it reads 88. The moment the "
                    "bar is empty the figure shows the drop, from 88 "
                    "watts to 55, though the processor's colour has "
                    "hardly changed, because heat follows power "
                    "slowly. The 28 seconds is this simulator's "
                    "estimate, not a figure measured on this laptop."
                ),
                standard=(
                    "The bar on the CPU zone's top edge is the PL2 "
                    "window: full on the load step, draining one "
                    "second per tick, empty at about 28 s (an "
                    "estimate, constants.py pl2_tau_s, as is the 1.6× "
                    "multiplier, pl2_multiplier). On the tick it "
                    "empties the CPU's watt label shows the step, 88 "
                    "to 55 W, for three ticks. The zone's colour "
                    "barely moves at that instant, since temperature "
                    "lags power by the zone's time constant."
                ),
                expert=(
                    "CPU top-edge bar = PL2 window, about 28 s "
                    "(pl2_tau_s, an estimate). Empty at t=28: label "
                    "steps 88 to 55 W; colour lags by the thermal τ."
                ),
            ),
        ],
        question=(
            "Which engine gives the most tokens per second, which is "
            "loudest, and how much of the NPU's tokens-per-joule lead is "
            "left when you count system watts instead of engine watts?"
        ),
        scenario=Scenario(
            config=PROMAX_NPU, workload=LLM_CPU,
            environment=Environment(plugged_in=False),
            duration_s=1200,
            events=[
                SimEvent(at_s=400, action="set-workload", workload=LLM_GPU),
                SimEvent(at_s=800, action="set-workload", workload=LLM_NPU),
            ],
        ),
    ),
    GuidedScenario(
        id="render-on-battery",
        title="8-hour render on battery?",
        narration=[
            L(
                novice=(
                    "A long render job starts on a full battery with no "
                    "charger. The machine holds its sustained pace — "
                    "workstations are tuned for exactly this — but "
                    "look at the runtime estimate: a 96 watt-hour "
                    "battery feeding a machine drawing around 90 watts "
                    "lasts about an hour, not eight. No setting changes "
                    "this; it is division. The scenario exists so the "
                    "arithmetic is felt rather than read."
                ),
                standard=(
                    "The ISV render preset, unplugged, full pack: "
                    "sustained PL1 work at ~85–95 W system draw against "
                    "96 Wh × 0.92 usable — the runtime readout does the "
                    "Wh ÷ W division live and lands near an hour. The "
                    "trace ends in the low-battery power-off. The "
                    "lesson is that battery capacity is a numerator, "
                    "not a feature: sustained workloads are wall-power "
                    "workloads."
                ),
                expert=(
                    "96 Wh · 0.92 / ~90 W ≈ 1 h. The render is 8. "
                    "Division, dramatized."
                ),
            ),
        ],
        question="How many minutes did the pack actually last, and what would 8 hours require in Wh?",
        scenario=Scenario(
            config=PROMAX_NPU, workload=RENDER,
            environment=Environment(plugged_in=False),
            duration_s=6000,
        ),
    ),
    GuidedScenario(
        id="meeting-room",
        title="Meeting-room inference",
        narration=[
            L(
                novice=(
                    "An AI assistant runs locally during a meeting — "
                    "first on the graphics chip, then the same job "
                    "moves to the AI chip. Watch the noise meter: the "
                    "graphics chip pushes the fans into the audible "
                    "range, the AI chip barely wakes them. The words "
                    "arrive a little slower and nobody in the room can "
                    "hear the machine thinking. For work that happens "
                    "near people, quiet is a feature you can measure."
                ),
                standard=(
                    "GPU inference to t=400 s, then the same load on "
                    "the NPU. The GPU leg drives ~130 W of system draw "
                    "and holds the fans near 42% and ~33 dB(A) after a "
                    "louder burst at the start; the NPU leg drops draw "
                    "by about 40% and lets the fans fall to the floor "
                    "at ~22 dB(A), barely above the 20 dB(A) room, "
                    "with tokens/s down by about a quarter. dB(A) is the instrument to watch: the "
                    "NPU's efficiency shows up as silence before it "
                    "shows up on any battery gauge."
                ),
                expert=(
                    "GPU leg vs NPU leg, same prompt stream: ~0.6× the "
                    "system watts, fans at the floor, ~0.75× tok/s. "
                    "Efficiency audible."
                ),
            ),
        ],
        question="Where does the noise settle on each engine, and what did the swap cost in tokens/s?",
        scenario=Scenario(
            config=PROMAX_NPU, workload=LLM_GPU, environment=Environment(),
            duration_s=900,
            events=[SimEvent(at_s=400, action="set-workload", workload=LLM_NPU)],
        ),
    ),
    GuidedScenario(
        id="same-heat-different-hand",
        title="Same heat, different hand",
        compare_preset_id="shell-abs",
        narration=[
            L(
                novice=(
                    "Two laptops with the same chips play the same game "
                    "in a warm room, 28 °C. One has an aluminium case "
                    "and the other a plastic one; both are made up for "
                    "this lesson, and neither is a real Dell model. "
                    "Their palm rests warm up together, degree for "
                    "degree. What differs is what your hand feels. "
                    "Metal passes heat into skin quickly, so a 46 °C "
                    "aluminium palm rest feels like about 45 °C. "
                    "Plastic passes it slowly, so the same 46 °C feels "
                    "like about 37 °C at first touch. These two "
                    "machines limit themselves on what the hand feels. "
                    "About four minutes in, the aluminium one cuts its "
                    "own power to stay touchable, and the plastic one "
                    "never does. The plastic one runs on at full speed "
                    "with a palm rest near 50 °C."
                ),
                standard=(
                    "AAA load at 28 °C on two hypothetical shells, "
                    "aluminium and ABS, with the skin cap set on "
                    "contact temperature instead of surface "
                    "temperature. On touch the interface settles at "
                    "the effusivity-weighted mean, T = (e_s·T_s + "
                    "e_skin·T_skin)/(e_s + e_skin) with e = √(kρc): "
                    "aluminium at about 24,000 dominates skin at "
                    "about 1,180, ABS at about 500 does not. The two "
                    "runs are identical until t=238 s, surface about 46.6 °C "
                    "on both; there the aluminium palm rest feels "
                    "like 46 °C and its governor clamps, while the ABS "
                    "one feels like 37 °C and runs on to a 49.5 °C "
                    "surface at full power. The compare panel carries "
                    "the ABS run. Skin is taken at 33 °C; the 46 °C "
                    "cap on contact temperature is this model's "
                    "single number, not a figure from a standard."
                ),
                expert=(
                    "AAA, 28 °C, cap on contact temperature. Al and "
                    "ABS identical to t=238 s (~46.6 °C surface); Al "
                    "feels 46 → clamps, ABS feels 37 → never. "
                    "e = √(kρc): 24,000 / 500 / skin 1,180."
                ),
            ),
            L(
                novice=(
                    "The feels-like number is for a short touch, a "
                    "few seconds up to a minute or two. Leave your "
                    "hand on the plastic for longer and it slowly "
                    "warms toward the real 50 °C, because the heat "
                    "keeps arriving. That is why this simulator uses "
                    "the real surface temperature, not the "
                    "feels-like one, when the laptop is on a lap: a "
                    "lap stays put for an hour. Read the two numbers "
                    "on the palm rest in the picture, surface and "
                    "feels, and watch them move apart on the plastic "
                    "machine and stay together on the metal one."
                ),
                standard=(
                    "The contact formula holds for seconds to a few "
                    "minutes. Over a long contact the shell's finite "
                    "thickness and the skin's blood flow take over "
                    "and the interface drifts to the surface "
                    "temperature, so the lap case is governed on the "
                    "surface value in either mode. The map's skin "
                    "zone shows both numbers, surface and feels. A "
                    "UL brief on IEC 62368-1 gives 48 °C for metal "
                    "and plastic alike when a part is held longer "
                    "than a minute, and 51 °C against 60 °C for 10 s "
                    "to 1 min: the material matters for a short "
                    "touch and stops mattering for a long one. Those "
                    "are surface limits read from the brief, not "
                    "from the standard, and this model does not "
                    "enforce them."
                ),
                expert=(
                    "Brief-touch value only: long contact drifts to "
                    "T_surface, so on-lap is governed on the surface "
                    "in both modes. UL's brief on IEC 62368-1: 48 °C "
                    "any material > 1 min; 51 vs 60 °C at 10 s–1 min "
                    "(surface limits, not enforced here)."
                ),
            ),
        ],
        question="At what surface temperature does each shell's governor engage, and which machine would you rather rest a hand on for an hour?",
        scenario=Scenario(
            config=SHELL_ALUMINIUM, workload=AAA,
            environment=Environment(ambient_c=28),
            duration_s=1200,
        ),
    ),
    GuidedScenario(
        id="pm14-burst",
        title="Pro Max 14: the adapter is the limit",
        compare_preset_id="pm14-130w",
        narration=[
            L(
                novice=(
                    "A small 14-inch workstation, plugged into the smaller of "
                    "its two chargers, starts a heavy job. For the first half "
                    "minute the processor runs flat out, and the machine asks "
                    "for more power than the 100-watt charger can give, so the "
                    "battery makes up the difference even though the laptop is "
                    "plugged in. Then the processor settles to its steady "
                    "limit. On this charger the battery still has to help a "
                    "little, and it slowly runs down. Run the same job on the "
                    "130-watt charger beside it: once the burst is over, the "
                    "battery stops helping and starts to charge."
                ),
                standard=(
                    "The Pro Max 14 on its 100 W adapter under the stress "
                    "load: during the burst the system draws about 148 W and "
                    "the pack supplies about 48 W of it, plugged in; at the "
                    "sustained limits the draw is about 113 W and the pack "
                    "still supplies about 13 W. On the 130 W adapter the pack "
                    "helps only during the burst and charges after it. Intel "
                    "lists the processor at 115 W turbo and NVIDIA the GPU at "
                    "up to 75 W, so the parts could ask for about 205 W; this "
                    "simulator's burst is its generic 1.6 x the sustained "
                    "limit, so its numbers are smaller than that arithmetic."
                ),
                expert=(
                    "100 W adapter, stress: burst ~148 W, pack ~48 W; "
                    "sustained ~113 W, pack ~13 W. 130 W: pack only in the "
                    "burst. Vendor ceiling 115 + 75 + 15 = 205 W."
                ),
            ),
        ],
        question="On the 100 W adapter, how long could the pack keep up the sustained assist before it reaches the shutdown floor?",
        scenario=Scenario(config=PM14_100W, workload=STRESS, duration_s=180),
    ),
]
GUIDED_SCENARIOS += _DCI_162_212

# TI-031: dust on the fins. The id is the spec's; the text makes no claim
# about how long 30 % takes to build up.
GUIDED_SCENARIOS += [
    GuidedScenario(
        id="dusty-after-two-years",
        title="A dusty laptop: louder, and slower",
        narration=[
            L(
                novice=(
                    "This laptop's air vents and cooling fins carry dust, "
                    "enough that each turn of a fan moves 30 % less air. The "
                    "30 % is an example: nothing here says how long dust "
                    "takes to build up. A game is running. The fans can "
                    "report only how fast they turn, so watch the two lines "
                    "in the last chart: the fans turn at about 72 % of full "
                    "speed to move the air a clean machine moves at 50 %, "
                    "which makes about 8 dB more noise. That is not enough, "
                    "because this game asks for nearly all the heat the "
                    "case can get rid of, so the processor is cut from 55 to "
                    "about 23 watts. Ten minutes in, the vents are cleaned. "
                    "The fans slow, the noise drops and the processor gets "
                    "its watts back. Nothing was replaced."
                ),
                standard=(
                    "AAA load with 30 % of the airflow lost to dust, cleaned "
                    "at t+600 s. The controller holds the GPU at its 80 °C "
                    "target by turning the fans at 72 % where a clean machine "
                    "needs 50 %: the same air, about 8 dB louder. The shared "
                    "budget, the ceiling on what the chassis can shed with "
                    "its fans flat out, falls from 217 to about 163 W, below "
                    "what this load asks, so the CPU drops from 55 to 23 W. "
                    "The frame counter does not move, because the allocator "
                    "serves the GPU first. Set the dust dial to 10 % and only "
                    "the noise changes. The 30 % is illustrative, and the "
                    "0.8 exponent behind the budget is an estimate."
                ),
                expert=(
                    "dust 30 %, clean at 600 s: GPU on target at 72 % vs 50 % "
                    "speed (+7.7 dB); budget 217 → 163 W; CPU 55 → 23 W."
                ),
            ),
        ],
        question="The fan reports its speed correctly the whole time. Which readouts show that the air is missing, and what did cleaning give back?",
        scenario=Scenario(
            config=AW_LAPTOP, workload=AAA, environment=Environment(dust_pct=30),
            duration_s=1200,
            events=[SimEvent(at_s=600, action="clean-filter")],
        ),
    ),
]

# --- Page intro and instrument glossary ------------------------------------

PAGE_INTRO = PageIntro(
    heading="Burst, budget, skin, battery — the client-device physics",
    text=L(
        novice=(
            "This page is a working model of the power and heat inside "
            "a laptop or desktop: an Alienware gaming machine, or the "
            "Dell Pro Max Plus workstation with its separate AI chip "
            "(NPU). Pick a guided scenario, press Run, and watch the "
            "instruments. Four ideas explain most of what you will see. "
            "Chips sprint for about half a minute and then settle to a "
            "pace they can hold; the readout calls the sprint PL2 and "
            "the steady pace PL1. In a laptop the processor and the "
            "graphics chip share one cooler, so they cannot both run "
            "flat out. The case has to stay cool enough to touch, below "
            "46 °C, and that rule beats every other. Battery life is "
            "division: energy stored, divided by power drawn. The "
            "numbers are illustrative, and estimates are marked."
        ),
        standard=(
            "The R760 thermal twin's engine, shrunk to the machines "
            "that sit on desks and laps: an Alienware laptop or tower "
            "and the Pro Max Plus workstation with its discrete NPU. "
            "Three mechanics that servers never meet. A load step opens "
            "a burst window: the CPU runs at its short-term power limit "
            "(PL2) and the GPU above its total graphics power (TGP), "
            "then both fade to their sustained limits (PL1 and TGP). "
            "One shared thermal budget is what CPU and GPU fight over. "
            "A skin-temperature cap, the limit on how hot the case may "
            "get where people touch it, has the final say. Add a "
            "battery whose runtime is division, watt-hours over watts. "
            "Every constant is sourced or marked as an estimate."
        ),
        expert=(
            "Client power and thermal proxy model: PL2→PL1 fade "
            "(τ ≈ 28 s) with a GPU excursion above TGP, a shared "
            "heat-pipe budget that favors the GPU, a 46 °C skin "
            "governor, and Wh ÷ W runtime. Constants are sourced or "
            "flagged as estimates."
        ),
    ),
    terms=[
        Term(term="limit state", meaning="What is holding the chips back right now: the boost window, the sustained limits, the shared cooling budget, or the skin cap."),
        Term(term="PL2 and PL1", meaning="The CPU's two power limits. PL2 is the short sprint allowed after a load step; PL1 is the pace it can hold indefinitely."),
        Term(term="TGP", meaning="Total graphics power, the GPU's sustained power limit. It may run a little above it during the boost window."),
        Term(term="skin temp", meaning="The temperature of the case where a person touches it. Above 46 °C the machine cuts power, whatever the fans are doing."),
        Term(term="dB(A)", meaning="Sound level as the ear weighs it, fan and room together. This model's room is 20, a quiet office at night; each extra 10 sounds roughly twice as loud, which is a rule of thumb."),
        Term(term="feels like", meaning="What a hand senses in the first seconds of touching the case. It lies between the skin's own 33 °C and the surface temperature, closer to the surface on metal than on plastic. Shown only when the build names a shell material."),
        Term(term="FPS proxy", meaning="A stand-in for game frame rate, scaled from the power the GPU receives. It is a model output, not a benchmark."),
        Term(term="tok/s", meaning="Tokens per second, the speed of a language model. A token is about one word."),
        Term(term="tok/J (engine) and tok/J (system)", meaning="Tokens per joule of energy. The engine figure divides by the working chip's watts alone; the system figure divides by the whole machine's watts, which is what the battery supplies."),
    ],
)

# --- Explain-mode entries --------------------------------------------------

EXPLAINS = [
    Explain(
        id="power-limits",
        title="PL1 / PL2 power limits",
        equation="P_cpu = min(demand(util), PL2 for τ ≈ 28 s, then PL1) × clamps",
        inputs=["CPU util", "boost window", "power limit", "CPU power", "FPS/tokens"],
        explanation=L(
            novice=(
                "Laptop processors have two speed budgets: a short "
                "sprint budget and a marathon budget. When work "
                "arrives, the chip sprints — for about half a minute — "
                "then drops to the pace it can hold all day. Reviews "
                "that only time the sprint flatter every laptop; the "
                "marathon number is the one you live with."
            ),
            standard=(
                "The CPU runs at PL2 (here 1.6 × PL1) for a boost "
                "window of τ ≈ 28 s after a load step, then settles to "
                "PL1. The skin governor and the shared-budget "
                "allocator can push the effective limit below PL1 — "
                "the pl-state readout names whichever limiter "
                "currently binds. Burst-then-fade is not a defect; it "
                "is the contract."
            ),
            expert=(
                "PL2 = 1.6·PL1, τ ≈ 28 s, re-armed per load step; "
                "effective limit = min(PL, skin clamp, budget). "
                "pl-state names the binder."
            ),
        ),
    ),
    Explain(
        id="thermal-budget",
        title="The shared thermal budget",
        equation="P_cpu + P_gpu + P_npu ≤ budget(chassis, mode, intake)",
        inputs=["CPU demand", "GPU demand", "budget", "allocation", "FPS"],
        explanation=L(
            novice=(
                "In a laptop, the processor and graphics chip share "
                "the same copper heat pipes — one cooling system, two "
                "hungry chips. When both want more than the cooling "
                "can remove, the machine must choose, and under game "
                "load it favors the graphics chip because frames are "
                "what you notice. Max CPU and max GPU at the same "
                "time is not a setting; it is a physical impossibility."
            ),
            standard=(
                "The chassis can dissipate a fixed sustained wattage "
                "(scaled by GPU tier, performance mode, and intake "
                "state). When component demands exceed it, the "
                "allocator grants the NPU first (small), the GPU next "
                "(game-load favoritism), and the CPU takes the "
                "remainder down to a floor. The two-bars-fighting "
                "display is this equation drawn live; the desktop "
                "tower, with separate coolers, never enters it."
            ),
            expert=(
                "budget = (140 + 0.55·TGP)·mode·intake; grant order "
                "NPU→GPU→CPU-to-floor. Desktop: budget ≈ ∞, limiter "
                "is PSU."
            ),
        ),
    ),
    Explain(
        id="skin-cap",
        title="The skin-temperature cap",
        equation="T_skin → ambient + Q_internal × R_skin;  T_skin ≤ 46 °C enforced",
        inputs=["internal heat", "skin temp", "skin governor", "power limits"],
        explanation=L(
            novice=(
                "A server can run as hot as its parts allow; a laptop "
                "rests on skin. The case warms slowly — metal takes "
                "minutes, not seconds — and when it reaches the "
                "comfort limit the machine turns its own power down, "
                "even if the fans have headroom left. This is the "
                "quiet reason two laptops with identical chips can "
                "perform differently: the case, not the silicon, has "
                "the last word."
            ),
            standard=(
                "The skin zone follows total internal heat with "
                "τ ≈ 120 s and a hard cap near 46 °C. Crossing it "
                "engages the skin governor, which steps power limits "
                "down 2%/s until the surface recovers — overriding "
                "the fan controller entirely. Because the zone is "
                "slow, the governor engages minutes after the load "
                "that caused it: sustained performance is a "
                "skin-temperature problem before it is a silicon one."
            ),
            expert=(
                "τ_skin ≈ 120 s ≫ τ_si; cap 46 °C → −2%/s clamp, fan-"
                "independent. The slow pole owns the steady state."
            ),
        ),
    ),
    Explain(
        id="battery-runtime",
        title="Battery runtime",
        equation="runtime = Wh × health × η_discharge ÷ P_system",
        inputs=["capacity", "health", "system power", "runtime"],
        explanation=L(
            novice=(
                "Runtime is division: the battery holds so many "
                "watt-hours, the machine burns so many watts, and one "
                "over the other is your hours — minus a little lost "
                "as heat on the way out, minus whatever age has taken "
                "from the pack. Every runtime claim ever printed is "
                "this fraction with a flattering numerator."
            ),
            standard=(
                "Delivered energy is capacity × health × 0.92 "
                "discharge efficiency; runtime divides it by current "
                "system draw, live. Charging adds ~10% of charge "
                "power as heat inside the chassis, and a worn pack "
                "adds internal-resistance heat under discharge — "
                "battery state feeds the thermal model, not just the "
                "gauge."
            ),
            expert=(
                "Wh·health·0.92/W, recomputed per tick; charge heat "
                "10%, IR heat scales with wear and discharge "
                "fraction."
            ),
        ),
    ),
    Explain(
        id="energy-identity",
        title="The supply identity",
        equation="P_adapter + P_battery_discharge = P_system + P_charge",
        inputs=["adapter", "battery", "system power", "charge"],
        explanation=L(
            novice=(
                "Every watt the machine uses comes from the wall or "
                "from the battery, and every wall watt not used goes "
                "into the battery. That single sentence explains the "
                "undersized-charger surprise: if the wall cannot cover "
                "the load, the battery makes up the difference — "
                "plugged in or not."
            ),
            standard=(
                "The tick-level conservation law, inherited from the "
                "DellAlienware twin and asserted in the tests: adapter "
                "DC plus battery discharge equals system power plus "
                "charge power. Hybrid operation (both sources at "
                "once) is not an anomaly — it is the identity's "
                "third column. Wall draw is adapter DC ÷ charger "
                "efficiency; on desktops the same law wears its PSU "
                "curve form, AC = DC ÷ η(load)."
            ),
            expert=(
                "Adapter + discharge = system + charge, ±rounding, "
                "every tick; wall = DC/η. Same law, both form "
                "factors."
            ),
        ),
    ),
    Explain(
        id="tokens-per-joule",
        title="Tokens per joule",
        equation="tok/J (engine) = tok/s ÷ P_engine   ·   tok/J (system) = tok/s ÷ P_system",
        inputs=["engine", "token rate", "engine power", "system power", "efficiency"],
        explanation=L(
            novice=(
                "Speed says how fast the words come; tokens per joule "
                "says what each word costs in energy. The meter shows "
                "the cost twice. The engine figure counts only the "
                "chip doing the work. The system figure counts the "
                "whole machine, screen and fans included, and that is "
                "the one the battery feels. The dedicated AI chip "
                "loses the speed race and wins the cost race on both "
                "figures, by a wide margin at the chip and a smaller "
                "one at the battery."
            ),
            standard=(
                "Each engine has a characteristic rate at full power "
                "(estimates: CPU ~6 tok/s, GPU ~45 in the boost "
                "window and ~39 sustained, NPU ~30) and a power cost. "
                "Per engine watt the NPU's ~0.75 tok/J is about "
                "double the GPU's ~0.39. Per system watt the lead "
                "shrinks to ~0.38 against ~0.30, about 1.3×, because "
                "roughly 25 W of display, memory, storage and fans, "
                "plus the two idle engines, runs under every leg. Battery runtime follows the "
                "system figure; fan noise follows the engine watts. The "
                "rates assume one model — ~13B-class, 4-bit weights — "
                "run at the same precision on each engine, so the "
                "comparison is between chips rather than between "
                "quantizations."
            ),
            expert=(
                "tok/J at the engine: NPU ≈ 0.75, GPU ≈ 0.39, CPU ≈ "
                "0.11. At the system: ≈ 0.38 / 0.30 / 0.07. The ~25 W "
                "platform floor plus idle engines dilutes the NPU's 1.9× to 1.3× "
                "(estimates). One model, ~13B-class at 4-bit weights, "
                "same precision on every engine — the ratios are "
                "architectural, not a quantization artefact."
            ),
        ),
    ),
]

# Explain entries for two readouts no lab grades (DCI-064, DCI-105). Served
# with the six above; kept apart because every entry in EXPLAINS is the
# equation of some lab criterion (tests/test_labs.py).
READOUT_EXPLAINS = [
    Explain(
        id="dust-airflow",
        title="Dust: fan speed is not airflow",
        equation="a = 1 − dust;  die cooling = 0.35 + 0.65·speed·a;  budget = clean budget × a^0.8;  extra fan noise for the same air = 50·log10(1/a)",
        inputs=["dust", "airflow factor", "fan speed", "noise", "thermal budget"],
        explanation=L(
            novice=(
                "A fan can report how fast it turns, not how much air gets "
                "through. A mat of dust on the fins lets less air past at "
                "every speed. The machine makes up for it by turning the "
                "fan faster, which you hear: to get the same air through "
                "fins that pass 80 % of it takes a quarter more speed and "
                "makes about 5 dB more noise. The dust also lowers the most "
                "heat the case can ever get rid of. A light job never "
                "reaches that limit, so it only gets louder. A heavy job "
                "does, and the chips are given fewer watts. The cure is "
                "cleaning the vents, which Dell's help pages list first for "
                "an overheating computer. No part needs replacing. How fast "
                "dust builds up depends on the room, and this model does "
                "not say."
            ),
            standard=(
                "Dust is one factor, a = 1 − dust, on what each turn of the "
                "fan moves. It multiplies the fan term in the die model, so "
                "the controller restores the clean temperature by spinning "
                "1/a times faster: 1.25 times at 20 % loss, 4.85 dB by the "
                "fan law. It also scales the shared thermal budget by "
                "a^0.8, so a load near that ceiling loses watts even though "
                "the fan has not reached full speed. The exponent is that of "
                "turbulent forced convection and is an estimate; narrow "
                "laptop fins may run laminar, which would cost less. A real "
                "clog also changes the fan's pressure curve, which is left "
                "out. Dell's support article on overheating says to clean "
                "the air vents and names lint and dust on the cooling fins."
            ),
            expert=(
                "a = 1 − d on the fan term; budget × a^0.8 (estimate, "
                "turbulent); ΔL = 50·log10(1/a). One factor, no pressure "
                "curve."
            ),
        ),
    ),
    Explain(
        id="fan-noise",
        title="Fan noise",
        equation="L = 10·log10(10^(L_fan/10) + 10^(L_room/10));  L_fan = 52 + 50·log10(speed)",
        inputs=["fan speed", "fan level", "room level", "meter reading"],
        explanation=L(
            novice=(
                "Decibels are not ordinary numbers: every 10 more "
                "sounds about twice as loud, and two sounds do not "
                "simply add. A fan gets quiet fast as it slows, about "
                "15 dB for each halving of its speed. And a quiet fan "
                "in a room is hidden by the room: at its slowest this "
                "fan makes 17 dB in a 20 dB room, and the meter reads "
                "22, hardly above the room alone. The room is why you "
                "cannot hear an idle laptop in an office."
            ),
            standard=(
                "The fan law for sound power at fixed size gives "
                "50·log10 of the speed ratio, sound power going with "
                "speed to the fifth power, so halving speed takes off "
                "15.05 dB. Fan and room are independent sources and "
                "add as energy, not as decibels: a 17.1 dB(A) fan at "
                "the 20% floor in a 20 dB(A) room reads 21.8, and two "
                "equal sources read 3 dB above either. The loudness "
                "figure beside the meter uses the 10 dB-per-doubling "
                "rule of thumb. The slope (real blowers run roughly "
                "40 to 60 dB per decade), the 52 dB(A) full-speed "
                "level and the room are estimates, and the model "
                "ignores how A-weighting shifts as the blade-pass "
                "tone moves with speed."
            ),
            expert=(
                "L_fan = 52 + 50·log10(s); energy sum with a 20 dB(A) "
                "room. −15.05 dB per halving; floor reads 21.8, 55% "
                "cap 39.1. K, L_max and room are estimates."
            ),
        ),
    ),
    Explain(
        id="contact-temperature",
        title="What the hand feels",
        equation="T_contact = (e_shell·T_surface + e_skin·T_skin) ÷ (e_shell + e_skin);  e = √(k·ρ·c)",
        inputs=["shell material", "surface temp", "skin at 33 °C", "contact temp"],
        explanation=L(
            novice=(
                "A metal bench and a wooden bench in the same sun are "
                "the same temperature, and the metal one feels far "
                "hotter. Metal hands its heat to your skin quickly "
                "and wood does not. A laptop is the same: at 46 °C an "
                "aluminium palm rest feels like about 45 °C and a "
                "plastic one like about 37 °C at first touch. Hold "
                "on for many minutes and the difference fades, "
                "because the plastic keeps warming your skin toward "
                "its real temperature. The figure appears when the "
                "build names a shell material; Dell does not state "
                "one for these machines, so their builds leave it "
                "blank."
            ),
            standard=(
                "Two bodies brought into contact settle at once to "
                "the mean of their temperatures weighted by thermal "
                "effusivity, e = √(kρc). Aluminium's is about "
                "24,000 W·s^½/(m²·K), a magnesium alloy's about "
                "13,100, glass about 1,450, ABS about 500 and skin "
                "about 1,180. With skin at 33 °C a 46 °C surface "
                "feels like 45.4 °C in aluminium and 36.9 °C in ABS. "
                "The result holds for seconds to a few minutes; a "
                "long contact drifts to the surface temperature, "
                "which is why the lap case always uses the surface "
                "value. Skin's effusivity varies from roughly 1,000 "
                "to 1,800 with site and blood flow, which moves the "
                "ABS figure between 37.3 and 35.8 °C and the "
                "aluminium figure by under half a degree. Only "
                "aluminium's properties were read from a source; the "
                "rest are textbook-order estimates."
            ),
            expert=(
                "T_c = (e_s·T_s + e_k·T_k)/(e_s + e_k), e = √(kρc): "
                "Al 24,000, Mg alloy 13,100, glass 1,450, ABS 500, "
                "skin 1,180 (1,000–1,800). 46 °C → 45.4 (Al), 36.9 "
                "(ABS). Brief touch only; long contact → T_surface."
            ),
        ),
    ),
]

# DCI-212: a battery test's hours read back as watts. First, so the readout
# entries the Instruments panel already places keep their order at the end.
READOUT_EXPLAINS.insert(
    0,
    Explain(
        id="battery-test-reading",
        title="Reading a battery test as watts",
        equation="average W = battery Wh ÷ hours lasted",
        inputs=["capacity", "test duration", "average watts"],
        explanation=L(
            novice=(
                "A battery test reports hours. Divide the battery's size by "
                "those hours and you get the average power. StorageReview's "
                "Pro Max 18 Plus lasted 3 hours 39 minutes on a 96 watt-hour "
                "battery, which is 26.3 watts on average. That is light "
                "work, far below the more than 200 watts of a heavy job."
            ),
            standard=(
                "96 Wh over StorageReview's 3 h 39 min PCMark battery run is "
                "26.3 W of stored energy, or about 24 W delivered at this "
                "model's 0.92 discharge efficiency (an estimate). One "
                "reviewer's unit and one mixed workload, not this model's "
                "trace."
            ),
            expert="96 Wh / 3.65 h = 26.3 W gross (≈24 W at η 0.92). One unit, PCMark.",
        ),
    )
)
