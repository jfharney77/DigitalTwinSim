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

# Dell 16 Plus 2-in-1 (DB06250), DCI-317. 17 / 37 W are Intel's figures for
# the Core Ultra 5 226V and 64 Wh and the aluminium base cover are dell.com's;
# the desk budget (Intel's base power), the 6 W rest of system and the 65 W
# adapter are estimates. The palm rest is "plastic" on Dell's page, which
# names no polymer, so that surface stays not-stated. Figures and sources in
# app/d16p.py. Product "promax" because the Pro Max map is the only
# thin-laptop interior the simulator has.
D16P_2IN1 = DeviceConfig(
    product="promax", form_factor="laptop", cpu_pl1_w=17, cpu_pl2_w=37, gpu_tgp_w=0,
    npu=False, ram_gb=16, nvme_count=1, battery_wh=64, charger_w=65,
    rest_w=6, chassis_budget_w=17, convertible=True,
    shell=Shell(underside="aluminium"),
)

# Dell Pro Max 14 Premium (MA14250), DCI-292: the Pro Max 14 preset's silicon
# figures (the same estimates) in the smaller shell dell.com lists, with the
# core count of each GPU option. Figures and sources in app/pmp14.py.
PMP14_1000_130W = PM14_130W.model_copy(update={
    "shell_area_mm2": 65_990.0, "gpu_cores": 2560,
})
PMP14_2000_130W = PMP14_1000_130W.model_copy(update={"gpu_cores": 3328})
PMP14_2000_100W = PMP14_2000_130W.model_copy(update={"charger_w": 100})

# Dell Pro 14 Essential (PV14250), DCI-287: sold without a charger and
# charging between 27 and 53 W (dell.com UK). 15 / 55 W are Intel's figures
# for the Core 7 150U and 54 Wh is dell.com's; the 5 W rest of system is an
# estimate. One build on four chargers a buyer may already own. Figures and
# sources in app/pv14.py.
PV14_30W = DeviceConfig(
    product="promax", form_factor="laptop", cpu_pl1_w=15, cpu_pl2_w=55, gpu_tgp_w=0,
    npu=False, ram_gb=16, nvme_count=1, battery_wh=54, charger_w=30,
    rest_w=5, sink_min_w=27, sink_max_w=53,
)
PV14_45W = PV14_30W.model_copy(update={"charger_w": 45})
PV14_65W = PV14_30W.model_copy(update={"charger_w": 65})
PV14_100W = PV14_30W.model_copy(update={"charger_w": 100})

# Charging in pack-relative rates (DCI-305): the Alienware 16 build with the
# 68 Wh tier pack, once on the simulator's fixed 90 W rule and once on the
# shared curve in twinkit/charge.py. No product: the pair exists to show the
# rule. Figures and sources in app/chargecurve.py.
CHARGE_FIXED_68 = AW_LAPTOP.model_copy(update={"battery_wh": 68})
CHARGE_EXPRESS_68 = CHARGE_FIXED_68.model_copy(update={"charge_curve": "express"})

# Dell 100W USB-C GaN Ultra Slim Adapter (492-BDNJ), DCI-282: the Pro Max 14
# preset on its 100 W adapter, with the adapter named so its own loss curve
# and surface temperature are modeled. Dell's page could not be read; every
# figure's label is in app/adapter.py and app/gan100.py.
PM14_GAN_DESK = PM14_100W.model_copy(update={
    "adapter_id": "dell-gan-100w", "adapter_placement": "desk",
})
PM14_GAN_CUSHION = PM14_GAN_DESK.model_copy(update={"adapter_placement": "cushion"})

# Dell Pro Precision 7 T1 (PW7T1260), DCI-297, on the simulator's tower. 65 W
# is dell.com's; the supplies and Intel's 182 W turbo are quoted from the
# catalog item, not re-read; 145 W and 50 W are NVIDIA's. The 245 and 265 run
# on the generic 1.6 x burst because their turbo figures were not read.
# Product "alienware" because that tower map is the only one the simulator
# has. Figures and sources in app/pw7t1.py.
T1_OFFICE = DeviceConfig(
    product="alienware", form_factor="desktop", cpu_pl1_w=65, gpu_tgp_w=0,
    ram_gb=16, nvme_count=1, psu_capacity_w=260, psu_class="bronze",
)
T1_CAD = DeviceConfig(
    product="alienware", form_factor="desktop", cpu_pl1_w=65, gpu_tgp_w=50,
    ram_gb=32, nvme_count=1, psu_capacity_w=360, psu_class="platinum",
)
T1_AI_MAX = DeviceConfig(
    product="alienware", form_factor="desktop", cpu_pl1_w=65, cpu_pl2_w=182, gpu_tgp_w=145,
    ram_gb=32, nvme_count=1, psu_capacity_w=360, psu_class="platinum",
)

# Product presets whose shell material Dell states, with where (DCI-317).
STATED_SHELLS = {
    "dell-16-plus-2in1": "dell.com: 'LCD cover / base cover: Aluminium' (app/d16p.py)",
}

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

# Device-class rows added after the first set: one block per product.
CONFIG_PRESETS += [
    ConfigPreset(id="dell-16-plus-2in1", name="Dell 16 Plus 2-in-1", config=D16P_2IN1,
                 blurb="Dell 16 Plus 2-in-1 (DB06250): a 17 W Core Ultra 5 226V, 64 Wh and an aluminium base cover on a hinge that folds flat. The desk budget and every posture factor are estimates."),
    ConfigPreset(id="pmp14-1000-130w", compare_preset_id="pmp14-2000-130w", name="Pro Max 14 Premium · RTX PRO 1000", config=PMP14_1000_130W,
                 blurb="Dell Pro Max 14 Premium (MA14250) with the 2,560-core RTX PRO 1000 on the 130 W adapter. The shell's footprint is dell.com's; CPU and GPU limits are estimates."),
    ConfigPreset(id="pmp14-2000-130w", compare_preset_id="pmp14-1000-130w", name="Pro Max 14 Premium · RTX PRO 2000", config=PMP14_2000_130W,
                 blurb="The same machine with the 3,328-core RTX PRO 2000, $300 more on dell.com, at the same estimated GPU watts."),
    ConfigPreset(id="pmp14-2000-100w", compare_preset_id="pmp14-2000-130w", name="Pro Max 14 Premium · 100 W adapter", config=PMP14_2000_100W,
                 blurb="The RTX PRO 2000 build on the 100 W adapter dell.com selects by default."),
    ConfigPreset(id="pv14-30w", compare_preset_id="pv14-65w", name="Pro 14 Essential · 30 W charger", config=PV14_30W,
                 blurb="Dell Pro 14 Essential (PV14250), sold without a charger, on a 30 W phone charger: just inside the 27 to 53 W it charges at."),
    ConfigPreset(id="pv14-45w", compare_preset_id="pv14-65w", name="Pro 14 Essential · 45 W charger", config=PV14_45W,
                 blurb="The same laptop on a 45 W charger, all of which it uses."),
    ConfigPreset(id="pv14-65w", compare_preset_id="pv14-100w", name="Pro 14 Essential · 65 W charger", config=PV14_65W,
                 blurb="The same laptop on a 65 W charger. It takes 53 W of it."),
    ConfigPreset(id="pv14-100w", compare_preset_id="pv14-65w", name="Pro 14 Essential · 100 W charger", config=PV14_100W,
                 blurb="The same laptop on a 100 W charger. It still takes 53 W."),
    # DCI-305, DCI-282, DCI-297.
    ConfigPreset(id="charge-fixed-68wh", compare_preset_id="charge-express-68wh", name="68 Wh pack · fixed 90 W charge", config=CHARGE_FIXED_68,
                 blurb="The simulator's older rule: 90 W into any pack, 1.32 C on this one."),
    ConfigPreset(id="charge-express-68wh", compare_preset_id="charge-fixed-68wh", name="68 Wh pack · express curve", config=CHARGE_EXPRESS_68,
                 blurb="The shared curve: 0.8 C to 80 %, which is 54.4 W on this pack, then a taper that ends."),
    ConfigPreset(id="pm14-gan-desk", compare_preset_id="pm14-gan-cushion", name="Pro Max 14 · GaN 100 W adapter on a desk", config=PM14_GAN_DESK,
                 blurb="The adapter's own loss curve and surface temperature, lying on its base. Estimates."),
    ConfigPreset(id="pm14-gan-cushion", compare_preset_id="pm14-gan-desk", name="Pro Max 14 · GaN 100 W adapter on a cushion", config=PM14_GAN_CUSHION,
                 blurb="The same adapter sunk into a cushion: less surface, slower air. Estimates."),
    ConfigPreset(id="t1-office", compare_preset_id="t1-cad", name="Pro Precision 7 T1 · office, 260 W Bronze", config=T1_OFFICE,
                 blurb="Core Ultra 5 245 on integrated graphics and the small supply."),
    ConfigPreset(id="t1-cad", compare_preset_id="t1-ai-max", name="Pro Precision 7 T1 · CAD, 360 W Platinum", config=T1_CAD,
                 blurb="Core Ultra 7 265 with a 50 W RTX A1000."),
    ConfigPreset(id="t1-ai-max", compare_preset_id="t1-cad", name="Pro Precision 7 T1 · RTX PRO 4000, 360 W Platinum", config=T1_AI_MAX,
                 blurb="Core Ultra 9 285 and a 145 W card on a 360 W supply."),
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

# Device-class scenarios: one per product row (DCI-317, DCI-292, DCI-287).
STEADY_CPU = Workload(cpu_pct=58)     # asks for a little more than 17 W, with no burst
OFFICE = Workload(cpu_pct=12)         # about 4 W of processor
TURBO = Workload(cpu_pct=100)

GUIDED_SCENARIOS += [
    GuidedScenario(
        id="fold-it-back",
        title="Fold it back: the hinge sets the watts",
        narration=[
            L(
                novice=(
                    "This laptop's screen folds all the way round, so it can "
                    "stand like a tent or be held like a tablet. Its "
                    "processor is doing a steady job the whole time. Watch "
                    "the processor's watts. On the desk it gets 17 watts. "
                    "Two minutes in, the laptop is stood up as a tent, and "
                    "nothing changes, because air still reaches it. At four "
                    "minutes it is folded flat and picked up. Now the "
                    "bottom is pressed against the back of the screen, the "
                    "air has nowhere to go, and two hands are on a metal "
                    "cover, so the processor is cut to about 9 watts. At "
                    "seven minutes it goes on a lap and gets about 12. "
                    "The laptop never got hot enough to hurt. The cut comes "
                    "first. All of these shares are our own estimates: Dell "
                    "does not say what this machine does in each position."
                ),
                plain=(
                    "A laptop with a hinge that folds flat runs one steady "
                    "job in four positions. On a desk the processor holds "
                    "17 watts, the figure Intel gives as its base power. As "
                    "a tent it still holds 17, because nothing blocks the "
                    "air. Folded into a tablet and held, the air intake is "
                    "covered and both hands are on the aluminium base, and "
                    "the processor drops to about 9 watts. On a lap it gets "
                    "about 12. The instrument panel names which limit is "
                    "holding the processor at each moment. The share each "
                    "position keeps is an estimate of ours, not a Dell "
                    "figure."
                ),
                standard=(
                    "The Dell 16 Plus 2-in-1 holds a steady load through four "
                    "postures. On the desk and as a tent (from t+120 s) the "
                    "Core Ultra 5 226V sits at Intel's 17 W base power and "
                    "the governing limit reads base power. Held as a tablet "
                    "(t+240 s) the posture budget is 0.55 x 17 = 9.4 W, "
                    "1.4 W above Intel's 8 W minimum assured power, with "
                    "the aluminium base cover under the hands. On a lap "
                    "(t+420 s) it is 0.70 x 17 = 11.9 W. The skin stays "
                    "near 25 °C throughout: the budget acts long before the "
                    "46 °C cap. Every factor is this model's estimate, the "
                    "vent positions are assumed, and the budget is applied "
                    "from the first second, so Intel's 37 W turbo never shows."
                ),
                technical=(
                    "Steady 58 % CPU load, PL1 17 W, desk budget 17 W "
                    "(estimate). Desk and tent: governing limit base power, "
                    "17.0 W. Tablet, held: budget 0.55 x 17 = 9.35 W, "
                    "governing limit posture budget, touched surface the "
                    "aluminium base cover. Lap: 0.70 x 17 = 11.9 W. Skin "
                    "about 25 °C, cap 46 °C not reached. Factors and vent "
                    "positions are estimates; no burst above the budget is "
                    "modeled."
                ),
                expert=(
                    "17 W desk and tent; 9.35 W held (0.55); 11.9 W lap "
                    "(0.70). Floor 8 W at factor 0.47. Factors estimated."
                ),
            ),
        ],
        question="Which limit holds the processor in each posture, and how far above Intel's 8 W minimum is the held tablet?",
        scenario=Scenario(
            config=D16P_2IN1, workload=STEADY_CPU,
            environment=Environment(posture="desk"), duration_s=600,
            events=[
                SimEvent(at_s=120, action="set-posture", posture="tent"),
                SimEvent(at_s=240, action="set-posture", posture="tablet-held"),
                SimEvent(at_s=420, action="set-posture", posture="lap"),
            ],
        ),
    ),
    GuidedScenario(
        id="same-watts-wider-chip",
        title="Same watts, wider chip",
        compare_preset_id="pmp14-2000-130w",
        narration=[
            L(
                novice=(
                    "Two copies of a small, thin workstation laptop run the "
                    "same heavy job in a hot room, 35 degrees. The only "
                    "difference is the graphics chip: one has 2,560 "
                    "processing cores, the other has 3,328 and costs $300 "
                    "more. That is 30 % more cores. After about four and a "
                    "half minutes the case of each laptop reaches 46 "
                    "degrees where a hand rests, and both machines cut "
                    "their power to stop it getting hotter. Both graphics "
                    "chips end up on the same watts, 38. With the same "
                    "watts to share among more cores, each core of the "
                    "bigger chip has to run slower. So the bigger chip "
                    "finishes about 17 % more work, not 30 %. How many "
                    "watts Dell really gives each chip is not published; "
                    "ours is a guess, and the 17 % does not depend on it."
                ),
                plain=(
                    "The Pro Max 14 Premium renders in a 35-degree room "
                    "with the RTX PRO 1000, and beside it with the RTX PRO "
                    "2000, which has 30 % more cores for $300 more. Both "
                    "machines are set to the same graphics watts. At about "
                    "four and a half minutes the palm rest reaches its "
                    "46-degree limit and both drop to 38 watts of graphics "
                    "power. A chip with more cores on the same watts runs "
                    "each core at a lower clock speed, so the larger chip "
                    "is about 17 % faster, not 30 %. The watt setting is "
                    "our estimate. In a 22-degree room neither machine "
                    "reaches the limit in this model."
                ),
                standard=(
                    "Stress in a 35 °C room on the Pro Max 14 Premium with "
                    "the RTX PRO 1000; the compare run is the RTX PRO 2000 "
                    "at the same 50 W GPU setting (an estimate, Dell "
                    "publishes none). The burst draws 148 W from a 130 W "
                    "adapter, then the system holds 113 W until the skin "
                    "reaches 46 °C at about t+267 s. The governor then "
                    "holds the GPU at 38 W on both. At equal watts below "
                    "the clock ceiling, clock goes as (P/N)^(1/2.5), so "
                    "render rate goes as N^0.6: 3,328 against 2,560 cores "
                    "is 1.17, not 1.30. The Pro Max 14's larger shell, on "
                    "the same parts, reaches the cap at about t+418 s. In "
                    "a 22 °C room neither shell reaches it: the adapter is "
                    "the nearer limit. Only footprint is modeled, not the "
                    "4.9 mm of height."
                ),
                technical=(
                    "35 °C ambient, stress, 130 W adapter, GPU set to 50 W "
                    "on both cards (estimate). Skin resistance 0.10 K/W x "
                    "71,145/65,990 = 0.108 K/W. Skin cap at t+267 s; GPU "
                    "38 W, CPU 34 W, system 90 W after it. Render rate "
                    "71.3 against 83.5 (100 = 2,560 cores at the clock "
                    "ceiling): ratio 1.17 = 1.30^0.6 at a DVFS exponent of "
                    "2.5 (1.14 at 2, 1.19 at 3). Reference shell caps at "
                    "t+418 s. Height not modeled."
                ),
                expert=(
                    "35 °C: skin cap at 267 s, GPU 38 W on both. Rate ratio "
                    "1.30^0.6 = 1.17 (a = 2.5). MC14250 shell: 418 s. "
                    "GPU watts estimated."
                ),
            ),
        ],
        question="Which limit holds the GPU after five minutes, and why is the 3,328-core card not 30 % faster?",
        scenario=Scenario(
            config=PMP14_1000_130W, workload=STRESS,
            environment=Environment(ambient_c=35), duration_s=600,
        ),
    ),
    GuidedScenario(
        id="charger-in-the-drawer",
        title="The charger in the drawer",
        narration=[
            L(
                novice=(
                    "This laptop is sold without a charger. Dell says it "
                    "charges at between 27 and 53 watts, so the question is "
                    "which charger you already own will do. The battery "
                    "starts at 10 %. First it is on a 30-watt phone "
                    "charger doing light office work: about 21 watts go "
                    "into the battery. At two minutes the processor "
                    "sprints for half a minute and asks for more than the "
                    "charger gives, so the battery pays the difference and "
                    "its level dips. At four minutes a 65-watt charger is "
                    "plugged in. The laptop takes 53 of the 65, and the "
                    "battery fills about twice as fast. Another sprint "
                    "still needs a little from the battery. At seven "
                    "minutes a 100-watt charger goes in and nothing "
                    "changes: the laptop still takes 53. Last, a 20-watt "
                    "charger. That is under 27, and in our model the "
                    "laptop takes nothing from it. Dell does not say what "
                    "the real machine does there."
                ),
                plain=(
                    "The Dell Pro 14 Essential comes with no charger and "
                    "charges at 27 to 53 watts. Starting at 10 %, it does "
                    "office work on a 30-watt charger and puts about 21 "
                    "watts into the battery. A half-minute processor burst "
                    "needs about 60 watts, so the battery supplies 30. On "
                    "a 65-watt charger the laptop takes 53 watts and "
                    "charges at 44; the same burst then needs 7 from the "
                    "battery. A 100-watt charger gives exactly what the "
                    "65-watt one did. A 20-watt charger is below the "
                    "window and the model takes nothing from it, which is "
                    "our assumption, not a published fact."
                ),
                standard=(
                    "The Pro 14 Essential from 10 % on four chargers in "
                    "turn. On 30 W at an office load of 9 W, 21 W reaches "
                    "the pack. A turbo burst (t+120 s, 28 s in this model) "
                    "takes the system to 60 W and the pack supplies 30 W. "
                    "On 65 W (t+240 s) the laptop takes its 53 W ceiling, "
                    "the pack gets 44 W, and the same burst costs it 7 W. "
                    "On 100 W (t+420 s) every number is the same as on "
                    "65 W. On 20 W (t+510 s) the charger is under the 27 W "
                    "floor and the model takes nothing; Dell does not "
                    "publish what the machine does there. The window is "
                    "dell.com's UK page; the 5 W rest of system is an "
                    "estimate, and with 10 W the burst would need 12 W "
                    "from the pack."
                ),
                technical=(
                    "Charging window 27 to 53 W (dell.com UK), applied at "
                    "the port. 30 W: 9 W system, 21 W charge; burst 60 W, "
                    "pack 30 W. 65 W: taken 53 W, charge 44 W; burst pack "
                    "7 W. 100 W: as 65 W. 20 W: below the floor, taken "
                    "0 W (model's rule), pack carries 9 W. PL1 15 W, PL2 "
                    "55 W (Intel). Rest of system 5 W, estimated."
                ),
                expert=(
                    "Sink 27-53 W. 30 W: +21 W; burst -30 W. 65 or 100 W: "
                    "53 W taken, +44 W; burst -7 W. 20 W: 0 W taken (model)."
                ),
            ),
        ],
        question="From which charger up does a bigger one stop helping, and what does the pack supply during a burst on the 100 W charger?",
        scenario=Scenario(
            config=PV14_30W, workload=OFFICE,
            environment=Environment(start_charge_pct=10), duration_s=600,
            events=[
                SimEvent(at_s=120, action="set-workload", workload=TURBO),
                SimEvent(at_s=150, action="set-workload", workload=OFFICE),
                SimEvent(at_s=240, action="set-charger", value=65),
                SimEvent(at_s=330, action="set-workload", workload=TURBO),
                SimEvent(at_s=360, action="set-workload", workload=OFFICE),
                SimEvent(at_s=420, action="set-charger", value=100),
                SimEvent(at_s=510, action="set-charger", value=20),
            ],
        ),
    ),
]

# --- DCI-305, DCI-282, DCI-297 ----------------------------------------------

GUIDED_SCENARIOS += [
    GuidedScenario(
        id="an-hour-to-eighty",
        title="An hour to eighty percent",
        narration=[
            L(
                novice=(
                    "A laptop battery starts at 40 % and is left to charge "
                    "with the screen idle. Dell describes its fast charging "
                    "as a time: about 80 % in an hour. A time like that "
                    "means a small battery must be given fewer watts than a "
                    "big one. This battery holds 68 watt-hours, so an hour "
                    "to 80 % works out at about 54 watts, and that is what "
                    "the charge reading shows. Going from 40 % to 80 % is "
                    "half the way, and it takes half the hour. After that "
                    "the watts start to fall, a little less each minute, "
                    "until charging stops. Press compare to see the older "
                    "rule this simulator used: 90 watts into any battery. "
                    "On that rule this one is at 80 % after 18 minutes, far "
                    "faster than Dell says. Dell's figure is quoted from "
                    "another twin here; we could not open Dell's page today."
                ),
                plain=(
                    "A 68 Wh pack charges from 40 % with the machine idle. "
                    "The charge follows a curve set by the pack's size: "
                    "0.8 of its capacity per hour, which is 54.4 watts "
                    "here and reaches 80 % at 30 minutes. Above 80 % the "
                    "watts fall steadily, to 29 at 40 minutes, and "
                    "charging ends. The compared build uses the simulator's "
                    "older rule, a fixed 90 watts, and gets to 80 % in 18 "
                    "minutes. Dell's 'about 80 % in an hour' is the figure "
                    "the curve is fitted to; it is quoted, not re-read "
                    "today."
                ),
                standard=(
                    "A 68 Wh pack from 40 %, idle, on a 240 W adapter. On "
                    "the shared curve (twinkit/charge.py, express mode) the "
                    "constant stretch is 0.8 C, 54.4 W on this pack, and "
                    "80 % arrives at 30 min: half the stated hour for half "
                    "the range. Above the knee the power falls in a "
                    "straight line against charge level, 28.9 W at 90 %, "
                    "to 5 % of the constant rate at 100 %; in time that is "
                    "an exponential with a 15.8 min constant, and it ends "
                    "47 min after the knee. The compared preset is the "
                    "older rule, a fixed 90 W (1.32 C here) with a linear "
                    "taper to zero: 80 % at 18 min. From empty the two "
                    "rules take 60 and 36 min. The 0.8 C is fitted to "
                    "Dell's 'about 80 % in an hour', quoted from the "
                    "DellAlienware twin's citation; Dell's support page "
                    "returned 403 today."
                ),
                technical=(
                    "68 Wh, start 40 %, idle (31 W system), 240 W adapter. "
                    "Express: CC 0.8 C = 54.4 W to the 80 % knee (30 min "
                    "from 40 %), CV as P = P0(1 - 0.95(s - 80)/20), tau "
                    "15.8 min, done 47 min after the knee. Fixed rule: "
                    "90 W = 1.32 C, 80 % at 18 min, taper to zero that "
                    "never terminates. Rate source: Dell KB 000123069 via "
                    "the Alienware twin, not re-read."
                ),
                expert=(
                    "68 Wh from 40 %: express 0.8 C = 54.4 W, 80 % at "
                    "30 min, CV tau 15.8 min. Fixed 90 W = 1.32 C, 80 % at "
                    "18 min. Rate quoted, not re-read."
                ),
            ),
        ],
        question="How many watts go into the 68 Wh pack on the curve, and how many minutes sooner does the fixed 90 W rule reach 80 %?",
        scenario=Scenario(
            config=CHARGE_EXPRESS_68, workload=IDLE,
            environment=Environment(start_charge_pct=40), duration_s=2400,
        ),
        compare_preset_id="charge-fixed-68wh",
    ),
    GuidedScenario(
        id="the-bricks-own-heat",
        title="The brick's own heat",
        narration=[
            L(
                novice=(
                    "The laptop works flat out for half an hour on a small "
                    "100-watt charger that is lying on a desk. A charger "
                    "is not perfect: for every 100 watts it passes on, "
                    "about 9 more turn into heat inside it. That heat can "
                    "only leave through the charger's skin, and the "
                    "charger is small, so it gets warm. Watch its surface "
                    "reading climb slowly: about 37 °C after ten minutes "
                    "and 55 °C after thirty. It is slow because the "
                    "charger is a solid block that takes half an hour to "
                    "warm through. Then the work stops. The charger keeps "
                    "refilling the battery for a while, so it cools only "
                    "a little in the next ten minutes. Press compare to "
                    "put the same charger on a sofa cushion, where less "
                    "of its skin touches air: it reaches about 64 °C and "
                    "is still there at the end. These are our estimates, "
                    "not Dell's measurements, and not a safety rating."
                ),
                plain=(
                    "A Pro Max 14 runs a heavy load for 30 minutes on a "
                    "100 W GaN adapter lying on a desk. At 100 W out the "
                    "adapter loses about 8.7 W as heat and draws 108.7 W "
                    "from the wall. That heat leaves through about 125 "
                    "cm² of surface, so the body warms: 37 °C at ten "
                    "minutes, 48 °C at twenty, 55 °C at thirty, on its "
                    "way to about 75 °C. When the load stops the adapter "
                    "is still charging the pack, so its loss falls "
                    "gradually and it reads 53 °C ten minutes later. On a "
                    "cushion the same adapter reaches 64 °C. Every figure "
                    "about the adapter is an estimate or quoted without "
                    "being re-read."
                ),
                standard=(
                    "The Pro Max 14 under full load, with its 100 W "
                    "adapter pinned at 100 W out for 30 min. On this "
                    "model's loss curve (0.4 + 0.0402·P + 0.000428·P² W) "
                    "that is 8.7 W of heat and 108.7 W at the wall, "
                    "against 111.1 W on the flat 90 % every other preset "
                    "uses. The loss leaves through the faces in air: on "
                    "a desk 125 cm² at 13 W/(m²·K) gives a steady rise of "
                    "53.5 K, approached with a 30 min time constant, so "
                    "the surface reads 37 °C at 10 min, 47.8 °C at 20 and "
                    "55.5 °C at 30, with the steady 75.5 °C still far off. "
                    "From 30 min the laptop idles but the pack recharges, "
                    "so the adapter's output falls slowly and the surface "
                    "is still 52.6 °C at 40 min. The compared preset sinks "
                    "the brick into a cushion: 63.5 °C at 30 min and "
                    "still rising after the load stops, toward a steady "
                    "figure no real adapter would be allowed to reach. "
                    "Curve, film coefficient and heat capacity are "
                    "estimates; size and weight are quoted, not re-read."
                ),
                technical=(
                    "100 W out: loss 8.70 W, 92.0 %, wall 108.7 W (flat "
                    "0.90 gives 111.1 W). Desk: A 125.2 cm², h 13, hA "
                    "0.163 W/K, rise 53.5 K, tau 30.4 min (0.33 kg x 900 "
                    "J/(kg·K)); 37.0 / 47.8 / 55.5 °C at 10 / 20 / 30 min "
                    "in a 22 °C room. Cushion: A 102.7 cm², h 8, rise "
                    "105.8 K, tau 60 min; 63.5 °C at 30 min. No "
                    "over-temperature protection is modeled. All "
                    "estimates."
                ),
                expert=(
                    "100 W out: 8.7 W lost, 108.7 W wall. Desk: +53.5 K "
                    "steady, tau 30 min, 55.5 °C at 30 min. Cushion: "
                    "63.5 °C at 30 min. Estimates; no OTP modeled."
                ),
            ),
        ],
        question="How many watts does the adapter itself turn to heat at full load, and why is it still warm ten minutes after the work stops?",
        scenario=Scenario(
            config=PM14_GAN_DESK, workload=STRESS, environment=Environment(),
            duration_s=2400,
            events=[SimEvent(at_s=1800, action="set-workload", workload=IDLE)],
        ),
        compare_preset_id="pm14-gan-cushion",
    ),
    GuidedScenario(
        id="small-supply-holds-the-turbo",
        title="The small supply and the turbo",
        narration=[
            L(
                novice=(
                    "This is a small tower workstation with a 360-watt "
                    "power supply. Inside are a processor that sprints at "
                    "up to 182 watts for about half a minute and a "
                    "graphics card that takes 145. Start the heavy job "
                    "and add them up: for the first 28 seconds the parts "
                    "ask for about 380 watts, more than the 360 on the "
                    "supply's label. Then the processor settles to 65 "
                    "watts and the total falls to about 241. The panel "
                    "under the picture does the same sum Dell's engineers "
                    "must: 360, less the card, less the rest of the "
                    "machine, leaves the processor between 125 and 165 "
                    "watts, not 182. On the smaller 260-watt supply the "
                    "card cannot be carried at all. How the real machine "
                    "holds its processor back is not published."
                ),
                plain=(
                    "A Dell Pro Precision 7 T1 with a Core Ultra 9 285, an "
                    "RTX PRO 4000 and the 360 W supply runs a full load. "
                    "In the 28-second burst the processor takes 182 W and "
                    "the card about 167 W, and with the rest of the "
                    "machine the supply is asked for about 380 W. After "
                    "the burst it is 241 W. The ledger in the panel shows "
                    "what the rating leaves the processor: 125 W if the "
                    "rest of the machine takes 90 W, 165 W if it takes "
                    "50. On the 260 W supply the same card leaves 25 W, "
                    "under the processor's 65 W base. The rest-of-machine "
                    "figures are estimates."
                ),
                standard=(
                    "The T1's largest build on its largest supply: Core "
                    "Ultra 9 285 (65 W base, 182 W turbo), RTX PRO 4000 "
                    "Blackwell (145 W) and 360 W Platinum. In this model's "
                    "28 s burst the DC load is 380 to 382 W, 20 W over "
                    "the rating and under the model's 110 % trip, and "
                    "265 W at the wall once the processor is back at "
                    "65 W. The simulator enforces no turbo limit from the "
                    "supply; the panel's ledger shows what one would be. "
                    "Rating less card less rest leaves 125 W at a 90 W "
                    "rest (the T2 twin's estimate) and 165 W at 50 W, so "
                    "57 or 17 W of the turbo is held. On the 260 W Bronze "
                    "supply the card leaves 25 W, under base power: not a "
                    "build. The supplies and the 182 W are quoted, not "
                    "re-read today; the simulator's own rest is about "
                    "31 W and its GPU bursts 15 % over its limit."
                ),
                technical=(
                    "285 + RTX PRO 4000 on 360 W Platinum. Burst: CPU 182, "
                    "GPU 166.8 (1.15 x TGP, model), rest 31, fans to 2.4: "
                    "DC 380-382 W, wall 427-429 W at 89 %. Sustained: 65 "
                    "+ 145 + 31 = 241 W, wall 265 W. Ledger allowance = "
                    "rating - GPU - rest: 125 W (rest 90), 165 W (rest "
                    "50); held 57 / 17 W. 260 W Bronze: 25 W, refused. "
                    "PL2 policy not published."
                ),
                expert=(
                    "360 W: burst 380 W DC, sustained 241 W. Allowance "
                    "125-165 W of 182 W turbo (rest 90-50 W). 260 W with "
                    "the card: 25 W, refused."
                ),
            ),
        ],
        question="By how many watts does the burst pass the supply's rating, and what does the ledger leave the processor at each estimate of the rest of the machine?",
        scenario=Scenario(
            config=T1_AI_MAX, workload=STRESS, environment=Environment(),
            duration_s=300,
        ),
        compare_preset_id="t1-cad",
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
