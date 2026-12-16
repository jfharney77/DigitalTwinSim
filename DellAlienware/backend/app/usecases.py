"""Worked use cases: things people actually do to an Alienware's power path.

Each ``UseCase`` walks a technically expert reader — one who has never
owned an Alienware — through a real workflow from Dell's support KBs. Every
step lists the anatomy regions it touches (``region_ids`` resolve against
anatomy.py; enforced by tests/test_catalog.py).
"""

from __future__ import annotations

from .catalog import M18_R2
from .engine import analyze, duration_text, simulate, whole
from .leveling import L
from .models import Scenario, SourceLink, UseCase, UseCaseStep


def _burn(workload: str):
    """The m18 on its 280 W adapter, flat out from 80%: what the step quotes."""
    adapter = M18_R2.adapters[0]
    scenario = Scenario(
        profile_id=M18_R2.id, adapter_id=adapter.id, start_battery_pct=80,
        thermal_mode="fullSpeed", workload=workload,
    )
    return analyze(M18_R2, adapter, scenario, simulate(M18_R2, adapter, scenario))


_GAME = _burn("gaming")
_FULL = _burn("fullLoad")
_GAME_W, _FULL_W = f"{_GAME.peak_hybrid_w:.0f}", f"{_FULL.peak_hybrid_w:.0f}"
_GAME_RATE = f"{whole(_GAME.drain_pct_per_hour)}"
_FULL_RATE = f"{whole(_FULL.drain_pct_per_hour)}"
# From exactly 80%, not from wherever the trace's own drawing left the pack.
_FULL_TIME = duration_text(
    (80 - 20) / (_FULL.peak_hybrid_w / M18_R2.battery.wh * 100) * 60
)

SUSTAINED_GPU = UseCase(
    id="sustained-gpu",
    title="Set up an m18 R2 for a sustained GPU workload",
    summary=(
        "An engineer commissions a new m18 R2 for a multi-hour GPU compute "
        "run: verify the adapter handshake, pick a thermal mode, and know "
        "in advance why the battery will drain a little while plugged in."
    ),
    persona=(
        "Experienced engineer, first Alienware. m18 R2 with i9-14900HX, "
        "RTX 4090 Laptop (175 W TGP), 97 Wh battery, 360 W SFF adapter."
    ),
    steps=[
        UseCaseStep(
            title="Plug in and check the adapter's own LED",
            body=(
                L(
                    standard=(
                        "The 360 W brick outputs 19.5 V at 18.46 A into the rear "
                        "barrel jack. Before touching the laptop, glance at the LED "
                        "ring on the plug: lit means the adapter is producing DC; "
                        "dark or flickering means the fault is in the brick or "
                        "cord, not the machine."
                    ),
                    novice=(
                        "The 360 watt adapter sends 19.5 volts at up to 18.46 "
                        "amps into the round power socket on the back of the "
                        "laptop. Before you look at the laptop at all, look at "
                        "the plug. It has a ring of light around it. If the ring "
                        "is lit, the adapter is producing power. If the ring is "
                        "dark or flickering, the problem is in the adapter or its "
                        "cable, and not in the laptop."
                    ),
                    expert=(
                        "360 W brick: 19.5 V, 18.46 A, rear barrel jack. Plug LED "
                        "ring lit means DC present; dark or flickering puts the "
                        "fault in the brick or cord."
                    ),
                )
            ),
            region_ids=["dc-in"],
        ),
        UseCaseStep(
            title="Verify the PSID handshake in BIOS",
            body=(
                L(
                    standard=(
                        "F2 at the Alienware logo, then read the 'AC Adapter' "
                        "field. It should say 360 W — the embedded controller "
                        "learned that by reading the PSID chip in the brick over "
                        "the barrel's center pin. 'Unknown' means that 1-Wire read "
                        "failed (bent pin, damaged cable, third-party brick): "
                        "expect slow or no charging and capped CPU/GPU power until "
                        "it is fixed. On this machine an unverified adapter is not "
                        "cosmetic — a sub-spec supply will run the battery down "
                        "under load until under-voltage protection kills power."
                    ),
                    novice=(
                        "Press F2 when the Alienware logo appears to open the "
                        "setup screen (BIOS), and find the line called \"AC "
                        "Adapter\". It should say 360 W. The laptop's housekeeping "
                        "computer, the embedded controller, learned that number "
                        "by reading an identity chip inside the adapter (the "
                        "PSID) through the thin pin in the centre of the plug. If "
                        "the line says \"Unknown\", that read failed. The pin may "
                        "be bent, the cable damaged, or the adapter made by "
                        "someone else. Until it is fixed, expect the battery to "
                        "charge slowly or not at all, and the processor and "
                        "graphics chip to be held to low power. This matters on a "
                        "machine like this one. An adapter that is too small will "
                        "let the battery run down under load until a safety "
                        "cut-out, called under-voltage protection, switches the "
                        "power off."
                    ),
                    expert=(
                        "F2, 'AC Adapter' field: should read 360 W, learned by "
                        "the EC from the PSID over the centre pin. 'Unknown' "
                        "means the 1-Wire read failed (bent pin, damaged cable, "
                        "third-party brick): slow or no charging and capped "
                        "CPU/GPU power. A sub-spec supply drains the pack under "
                        "load until UVP kills power."
                    ),
                )
            ),
            region_ids=["dc-in", "ec"],
        ),
        UseCaseStep(
            title="First boot — expect the fan blip",
            body=(
                L(
                    standard=(
                        "Both fans audibly spin to full for a moment at power-on. "
                        "Dell documents this as working-as-designed self-test "
                        "behavior. The power LED should settle to solid white: on "
                        "AC with more than 5% battery."
                    ),
                    novice=(
                        "When you switch the laptop on, both fans spin up to full "
                        "speed for a moment, and you will hear it. Dell documents "
                        "this as a self-test that is meant to happen, so there is "
                        "nothing to fix. After that the power light should settle "
                        "to steady white. Steady white means the laptop is on "
                        "mains power and the battery is more than 5% full."
                    ),
                    expert=(
                        "Both fans blip to full at power-on: documented "
                        "self-test. Power LED settles to solid white: on AC, "
                        "battery above 5%."
                    ),
                )
            ),
            region_ids=["fan-left", "fan-right", "ec"],
        ),
        UseCaseStep(
            title="Set the charge policy for a desk-bound machine",
            body=(
                L(
                    standard=(
                        "This laptop will live on the adapter, so set 'Primarily "
                        "AC Use' in Dell Power Manager / MyDell: the pack holds "
                        "below 100% and ages slower. Before travel, switch back — "
                        "Dell rates ExpressCharge at about 80% in an hour with the "
                        "computer off, and ExpressCharge Boost at 0→35% in roughly "
                        "20 minutes."
                    ),
                    novice=(
                        "This laptop will spend its life plugged in, and a "
                        "battery kept completely full all the time wears out "
                        "sooner. So in Dell's battery program (Dell Power "
                        "Manager, or MyDell) choose the setting called \"Primarily "
                        "AC Use\". The battery is then held below 100% and ages "
                        "more slowly. Change the setting back before you travel "
                        "so you leave with a full battery. Dell rates its fast "
                        "charging, ExpressCharge, at about 80% in an hour with "
                        "the computer switched off. A faster mode, ExpressCharge "
                        "Boost, takes an empty battery to 35% in roughly 20 "
                        "minutes."
                    ),
                    expert=(
                        "Desk-bound: set 'Primarily AC Use' in Dell Power Manager "
                        "/ MyDell; the pack holds below 100% and ages slower. "
                        "Revert before travel. Dell's ratings: ExpressCharge "
                        "about 80% in an hour powered off, ExpressCharge Boost "
                        "0→35% in roughly 20 minutes."
                    ),
                )
            ),
            region_ids=["battery", "charger"],
        ),
        UseCaseStep(
            title="Pick a thermal mode in Alienware Command Center",
            body=(
                L(
                    standard=(
                        "On the AWCC performance page choose 'Performance' for a "
                        "sustained run — aggressive fan curve, long turbo "
                        "residency. 'Full Speed' pins the fans at 100% and buys a "
                        "little more sustained clock at maximum noise; 'Balanced' "
                        "and 'Quiet' trade clocks for acoustics. Optionally set a "
                        "TCC offset (0–15 °C) so the CPU throttles at, say, 95 °C "
                        "instead of 100 °C for a quieter equilibrium."
                    ),
                    novice=(
                        "Alienware Command Center (AWCC) is Dell's control "
                        "program, and its performance page lets you choose how "
                        "hard the cooling works. For a long job choose "
                        "\"Performance\". The fans run hard, and the processor is "
                        "allowed to stay at its higher speeds for longer. \"Full "
                        "Speed\" holds the fans at 100% the whole time. That gains "
                        "a little more lasting speed and is as loud as the laptop "
                        "gets. \"Balanced\" and \"Quiet\" go the other way and give "
                        "up some speed for less noise. There is one more optional "
                        "control, called the TCC offset, which you can set from 0 "
                        "to 15 °C. It makes the processor start slowing itself at "
                        "a lower temperature, for example 95 °C in place of 100 "
                        "°C, so the laptop settles at a quieter level."
                    ),
                    expert=(
                        "AWCC performance page: 'Performance' for a sustained run "
                        "(aggressive fan curve, long turbo residency); 'Full "
                        "Speed' pins fans at 100%; 'Balanced' and 'Quiet' trade "
                        "clocks for acoustics. Optional TCC offset 0–15 °C, e.g. "
                        "throttle at 95 °C not 100 °C."
                    ),
                )
            ),
            region_ids=["cpu", "gpu", "fan-left", "fan-right", "heatpipes"],
        ),
        UseCaseStep(
            title="Understand the plugged-in battery drain",
            body=(
                L(
                    standard=(
                        "During an hours-long burn, Windows may show the "
                        "battery discharging on AC. This is hybrid power, by "
                        "design: demand above the adapter's budget is served "
                        "from the battery. How fast depends on how far over "
                        "budget the machine is. In this twin's m18 on the 280 "
                        f"W adapter, gaming in Full Speed takes {_GAME_W} W "
                        f"from the pack, about {_GAME_RATE}% an hour. CPU and "
                        "GPU both at their limits, a synthetic load that games "
                        f"sit below, takes {_FULL_W} W, about {_FULL_RATE}% an "
                        f"hour: {_FULL_TIME} from 80% to the 20% floor, where "
                        "hybrid power disables and clocks drop instead. Dell's "
                        "support article, written for older Alienware models, "
                        "says they \"may show 5% of battery discharge/hr\"; "
                        "that is Dell's figure, and the twin's watts are "
                        "illustrative. For multi-day unattended runs, adapter "
                        "headroom (360 W over 280 W) is the fix."
                    ),
                    novice=(
                        "During a job that keeps the processor and the graphics "
                        "chip busy for hours, Windows may show the battery "
                        "going down even though the laptop is plugged in. "
                        "Nothing is broken. This is what Dell calls hybrid "
                        "power, and it is designed in. When the laptop wants "
                        "more power than the adapter can give, the battery "
                        "supplies the difference. How quickly it empties "
                        "depends on how big that difference is. In this model, "
                        "with the 280 watt adapter, a demanding game takes "
                        f"about {_GAME_RATE}% of the battery an hour. A stress "
                        "test that runs both chips flat out takes about "
                        f"{_FULL_RATE}% an hour, so from 80% full it has "
                        f"{_FULL_TIME} before reaching 20%. At that point the "
                        "laptop stops drawing on the battery and slows the "
                        "chips down. Dell's help article about older Alienware "
                        "laptops speaks of 5% an hour; the figures here are "
                        "estimates worked out from this model's own watts. If "
                        "the laptop is going to run unattended for days, the "
                        "fix is an adapter with more to spare: the 360 watt "
                        "one in place of the 280."
                    ),
                    expert=(
                        "Discharge on AC under load is hybrid power. m18, 280 "
                        f"W, Full Speed: gaming {_GAME_W} W from the pack "
                        f"(~{_GAME_RATE}%/h); synthetic CPU+GPU {_FULL_W} W "
                        f"(~{_FULL_RATE}%/h, {_FULL_TIME} from 80% to the 20% "
                        "floor, then throttle). Dell's KB for older models "
                        "quotes 5%/h. Multi-day runs need the 360 W adapter."
                    ),
                )
            ),
            region_ids=["battery", "charger", "cpu", "gpu"],
        ),
        UseCaseStep(
            title="Monitor, and know what normal looks like",
            body=(
                L(
                    standard=(
                        "AWCC shows per-component temperature and frequency live. "
                        "A CPU touching 99–100 °C with brief few-hundred-MHz dips "
                        "is expected thermal-control behavior on this class of "
                        "machine, not a fault. If something genuinely looks wrong, "
                        "F12 at boot runs the ePSA pre-boot diagnostics, which "
                        "test the adapter, battery, and thermals below the OS."
                    ),
                    novice=(
                        "Alienware Command Center shows the temperature and speed "
                        "of each main part as the laptop works. Do not be alarmed "
                        "if the processor reaches 99 to 100 °C and its speed dips "
                        "by a few hundred megahertz for a moment. On this kind of "
                        "laptop that is the processor managing its own heat as "
                        "intended, and it is not a fault. If something really "
                        "does look wrong, press F12 as the laptop starts. That "
                        "runs Dell's built-in tests, called ePSA, which check the "
                        "adapter, the battery and the cooling without Windows "
                        "being involved."
                    ),
                    expert=(
                        "AWCC shows live per-component temperature and frequency. "
                        "99–100 °C with brief few-hundred-MHz dips is expected "
                        "thermal control. For a real fault, F12 runs ePSA "
                        "pre-boot diagnostics on adapter, battery and thermals."
                    ),
                )
            ),
            region_ids=["cpu", "gpu", "heatpipes"],
        ),
    ],
    outcome=(
        "The machine sustains its full 175 W GPU budget on wall power with "
        "a verified adapter, the battery ages slowly under the AC-use "
        "charge policy, and the plugged-in drain during peaks is "
        "understood as designed behavior rather than a defect."
    ),
    sources=[
        SourceLink(
            label="Dell — m18 R2 power adapter specs",
            url="https://www.dell.com/support/manuals/en-us/alienware-m18-r2-laptop/alienware-m18-r2-owners-manual/power-adapter",
        ),
        SourceLink(
            label="Dell KB — hybrid power / battery drain on AC",
            url="https://www.dell.com/support/kbdoc/en-us/000143915/alienware-15-r3-15-r4-17-r4-17-r5-m15-m17-performance-issue-or-battery-drain-while-ac-adapter-is-connected",
        ),
        SourceLink(
            label="Dell KB — thermal modes and TCC offset",
            url="https://www.dell.com/support/kbdoc/en-us/000198980/alienware-x15-r2-and-x17-r2-guide-to-thermal-controls-in-operating-modes-in-alienware-command-center",
        ),
        SourceLink(
            label="Dell KB — battery charge modes (ExpressCharge, Primarily AC Use)",
            url="https://www.dell.com/support/kbdoc/en-us/000123069/how-to-troubleshoot-dell-laptop-battery-issues",
        ),
    ],
)

NOT_CHARGING = UseCase(
    id="not-charging",
    title="Diagnose 'plugged in, not charging'",
    summary=(
        "Windows says the m18 is on AC but the battery percentage will not "
        "move. Working outward from the wall — adapter LED, port LED, BIOS "
        "adapter field, charge settings, then pre-boot diagnostics — finds "
        "the culprit without guesswork."
    ),
    persona=(
        "Support-minded owner or IT tech with an m18 that runs fine on AC "
        "but refuses to charge."
    ),
    steps=[
        UseCaseStep(
            title="Start at the brick: the plug LED",
            body=(
                L(
                    standard=(
                        "The LED ring on the barrel plug is the adapter's own "
                        "health indicator, independent of the laptop. Off or "
                        "flickering means the adapter or cord is the problem — "
                        "check for frayed cable or bent pins and stop here. Lit "
                        "means 19.5 V is reaching the plug and the fault is "
                        "further in."
                    ),
                    novice=(
                        "Begin with the adapter, because it can tell you about "
                        "itself. The ring of light on its round plug shows the "
                        "adapter's own health and has nothing to do with the "
                        "laptop. If the ring is off or flickering, the adapter or "
                        "its cable is the problem. Look for a frayed cable or "
                        "bent pins, and go no further. If the ring is lit, 19.5 "
                        "volts are arriving at the plug, and the fault lies "
                        "somewhere further inside."
                    ),
                    expert=(
                        "The plug's LED ring is the adapter's own indicator. Off "
                        "or flickering: adapter or cord; check for frayed cable "
                        "or bent pins and stop. Lit: 19.5 V reaches the plug and "
                        "the fault is further in."
                    ),
                )
            ),
            region_ids=["dc-in"],
        ),
        UseCaseStep(
            title="Read the charging-port LED",
            body=(
                L(
                    standard=(
                        "The status LED tells you what the charger thinks it is "
                        "doing: solid white means charging normally; amber means "
                        "charging but the pack's health is degraded; blinking "
                        "amber signals a battery or charging error; off on AC "
                        "means either a full battery — or no power reaching the "
                        "charge circuit at all."
                    ),
                    novice=(
                        "Next look at the status light on the laptop. It shows "
                        "what the charging circuit believes it is doing. Steady "
                        "white means the battery is charging normally. Amber "
                        "means it is charging but the battery is worn. Blinking "
                        "amber means the laptop has found a fault with the "
                        "battery or with charging. No light at all while on mains "
                        "power means one of two things. The battery may simply be "
                        "full. Or no power is reaching the charging circuit."
                    ),
                    expert=(
                        "Status LED: solid white charging; amber charging with "
                        "degraded pack health; blinking amber battery or charging "
                        "error; off on AC means full, or no power at the charge "
                        "circuit."
                    ),
                )
            ),
            region_ids=["charger", "battery"],
        ),
        UseCaseStep(
            title="Check the BIOS 'AC Adapter' field",
            body=(
                L(
                    standard=(
                        "F2 into Setup. If the field reads 'Unknown', the EC could "
                        "not read the PSID chip over the center pin — the single "
                        "most common cause of charging being disabled while the "
                        "machine still runs. The adapter delivers volts, but the "
                        "platform will not charge a lithium pack from a supply "
                        "whose rating it cannot verify. Try reseating the plug, "
                        "then a known-good Dell adapter."
                    ),
                    novice=(
                        "Press F2 as the laptop starts to open the setup screen. "
                        "Find the line called \"AC Adapter\". If it says \"Unknown\", "
                        "the laptop's housekeeping computer (the embedded "
                        "controller, or EC) could not read the identity chip in "
                        "the adapter (the PSID) through the pin in the centre of "
                        "the plug. This is the single most common reason a laptop "
                        "runs normally and still refuses to charge. The adapter "
                        "is delivering its voltage. But the laptop will not "
                        "charge a lithium battery from a supply whose rating it "
                        "has not been able to check. Push the plug in again "
                        "firmly. If that does not help, try a Dell adapter that "
                        "you know works."
                    ),
                    expert=(
                        "F2 into Setup. 'Unknown' means the EC could not read the "
                        "PSID over the centre pin, the most common cause of "
                        "charging disabled on a machine that still runs: the "
                        "platform will not charge a lithium pack from an "
                        "unverified supply. Reseat, then try a known-good Dell "
                        "adapter."
                    ),
                )
            ),
            region_ids=["dc-in", "ec"],
        ),
        UseCaseStep(
            title="Rule out settings that mimic the fault",
            body=(
                L(
                    standard=(
                        "Two look-alikes before suspecting hardware: the "
                        "'Primarily AC Use' charge mode intentionally holds the "
                        "battery below 100%, which reads as 'not charging' at the "
                        "top of the range; and some models have an Fn+F2 hotkey "
                        "that disables charging outright. Also confirm the battery "
                        "is within its 0–50 °C charging window and the Intel MEI "
                        "driver is current — both are documented causes."
                    ),
                    novice=(
                        "Before you blame a part, rule out two settings that look "
                        "just like this fault. The first is the \"Primarily AC "
                        "Use\" charging mode. It holds the battery below 100% on "
                        "purpose, and near the top of the range that reads as "
                        "\"not charging\". The second is a keyboard shortcut. On "
                        "some models, pressing Fn and F2 together turns charging "
                        "off completely. Two more things are worth checking, "
                        "because Dell documents both as causes. The battery only "
                        "charges when its temperature is between 0 and 50 °C. And "
                        "a piece of Intel system software, the MEI driver, needs "
                        "to be up to date."
                    ),
                    expert=(
                        "Two look-alikes: 'Primarily AC Use' holds below 100% by "
                        "design, and on some models Fn+F2 disables charging. Also "
                        "confirm the 0–50 °C charging window and a current Intel "
                        "MEI driver, both documented causes."
                    ),
                )
            ),
            region_ids=["battery", "ec"],
        ),
        UseCaseStep(
            title="Run the pre-boot diagnostics",
            body=(
                L(
                    standard=(
                        "F12 at the Alienware logo → Diagnostics runs ePSA, which "
                        "exercises the adapter, the battery, and the board below "
                        "the OS — so a "
                        "clean pass points the finger at software, and a failure "
                        "gives Dell support the exact error to dispatch parts "
                        "against. If the machine took a deep discharge on a weak "
                        "adapter and now will not power on at all, that is "
                        "under-voltage protection: 30+ minutes on a correct "
                        "adapter, then hold power 30–35 seconds for an RTC reset "
                        "(the LED flashes three times) before the next boot."
                    ),
                    novice=(
                        "Press F12 when the Alienware logo appears and choose "
                        "Diagnostics. This runs Dell's built-in tests, called "
                        "ePSA. They check the adapter, the battery and the main "
                        "board without starting Windows. So if everything passes, "
                        "the cause is probably software. If something fails, you "
                        "get an exact error code that Dell support can use to "
                        "send the right part. There is one special case. If the "
                        "laptop was run right down on an adapter that was too "
                        "weak and now will not switch on at all, a safety cut-out "
                        "called under-voltage protection has tripped. Leave it on "
                        "a correct adapter for at least 30 minutes. Then hold the "
                        "power button for 30 to 35 seconds, until the light "
                        "flashes three times. That resets the laptop's internal "
                        "clock circuit (an RTC reset). After that, try to start "
                        "it."
                    ),
                    expert=(
                        "F12, Diagnostics: ePSA tests adapter, battery and board "
                        "below the OS; a clean pass points at software, a failure "
                        "gives support an exact error. No power after a deep "
                        "discharge on a weak adapter is UVP: 30+ minutes on a "
                        "correct adapter, hold power 30–35 s for an RTC reset "
                        "(three LED flashes), then boot."
                    ),
                )
            ),
            region_ids=["ec", "battery", "dc-in"],
        ),
    ],
    outcome=(
        "The fault is localized to one of: the adapter/cord (plug LED), "
        "the PSID handshake (BIOS 'Unknown'), a deliberate charge-policy "
        "setting, or a battery the diagnostics can name — each with its "
        "documented fix, none requiring trial-and-error part swaps."
    ),
    sources=[
        SourceLink(
            label="Dell KB — AC adapter troubleshooting and LED states",
            url="https://www.dell.com/support/kbdoc/en-us/000125125/how-to-troubleshoot-ac-adapter-issues",
        ),
        SourceLink(
            label="Dell KB — laptop battery issues and charge modes",
            url="https://www.dell.com/support/kbdoc/en-us/000123069/how-to-troubleshoot-dell-laptop-battery-issues",
        ),
        SourceLink(
            label="Dell KB — UVP shutdown after the wrong adapter, RTC reset",
            url="https://www.dell.com/support/kbdoc/en-us/000218837/no-power-after-shut-down-using-the-incorrect-ac-adapter-on-alienware-gaming-laptops",
        ),
        SourceLink(
            label="Dell KB — Alienware does not power on (diagnostics flow)",
            url="https://www.dell.com/support/kbdoc/en-us/000179529/alienware-computer-does-not-turn-on-or-go-into-windows",
        ),
    ],
)

USE_CASES: list[UseCase] = [SUSTAINED_GPU, NOT_CHARGING]
