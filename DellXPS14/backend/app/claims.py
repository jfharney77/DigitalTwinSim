"""The claim ledger: two Dell streaming claims turned into two average draws,
and the difference between them split into what can be accounted for and what
cannot.

A battery-life claim is a wattage: the pack's watt-hours divided by the hours.
That division uses only Dell's figures. Splitting the difference does not: the
panel rows need a figure for what a backlit panel draws, which no document
read for this twin gives, so they use one estimate (``PANEL_W_PER_M2_NIT``)
and say so. The last row is what is left, and it is called unexplained.

Pure, like the engine.
"""

from __future__ import annotations

from .engine import XPS13_ABSENT
from .leveling import L
from .machines import CONFLICTS, MACHINES, PROCESSORS, SOURCES
from .models import (
    ClaimLedgerRow, ClaimMachine, ClaimsResponse, MachineFact, MachineInfo,
    MachinePorts, ProcessorFacts, SourceLink,
)

#: ESTIMATE, the twin's own: a backlit LCD's draw per square metre per nit.
#: It makes a 14-inch panel at 150 nits draw about 1 W. No Dell or panel
#: datasheet figure was read; change it and only the three split rows move.
PANEL_W_PER_M2_NIT = 0.117


def draw_w(machine: str) -> float:
    """Average draw implied by the machine's streaming claim: Wh / hours."""
    m = MACHINES[machine]
    return m["battery_wh"][0] / m["claim_hours"][0]


def panel_area_m2(inches: float) -> float:
    """Area of a 16:10 panel from its diagonal."""
    diagonal = inches * 0.0254
    return diagonal * diagonal * (16 * 10) / (16 * 16 + 10 * 10)


def panel_estimate_w(inches: float, nits: float) -> float:
    """The twin's estimate of a backlit panel's draw. Not a Dell figure."""
    return PANEL_W_PER_M2_NIT * panel_area_m2(inches) * nits


def _link(source: str) -> SourceLink:
    label, url = SOURCES[source]
    return SourceLink(label=label, url=url)


def machine_info(machine: str) -> MachineInfo:
    m = MACHINES[machine]
    fields = [
        ("Model", m["model"], "xps13-setup" if machine == "xps13" else "xps14-page"),
        ("Battery", f"{m['battery_wh'][0]:g} Wh", m["battery_wh"][1]),
        ("Display", f"{m['panel_inches'][0]:g}-inch {m['panel'][0]}", m["panel"][1]),
        ("Streaming claim", f"up to {m['claim_hours'][0]:g} h", m["claim_hours"][1]),
        ("Claim tested on", f"{m['claim_processor'][0]}: {m['claim_conditions'][0]}",
         m["claim_conditions"][1]),
        ("Weight and size", *m["weight"]),
        ("Price", *m["price"]),
        ("Adapter", *m["adapter"]),
    ]
    return MachineInfo(
        id=machine,
        name=m["name"],
        model=m["model"],
        battery_wh=m["battery_wh"][0],
        claim_hours=m["claim_hours"][0],
        claim_watts=round(draw_w(machine), 3),
        p_cores=m["p_cores"], e_cores=m["e_cores"], lp_cores=m["lp_cores"],
        facts=[MachineFact(label=l, value=v, source=_link(s)) for l, v, s in fields],
        ports=[MachinePorts(processor=p, ports=v, source=_link(s))
               for p, v, s in m["ports"]],
        absent_regions=list(XPS13_ABSENT) if machine == "xps13" else [],
        region_labels={
            "battery": "Battery · 52 Wh", "panel": "Panel · 2.5K LCD",
            "gpu-tile": "Intel graphics", "npu": "NPU",
        } if machine == "xps13" else {},
    )


def machines() -> list[MachineInfo]:
    return [machine_info(k) for k in MACHINES]


def claims() -> ClaimsResponse:
    a, b = MACHINES["xps13"], MACHINES["xps14"]
    gap = draw_w("xps13") - draw_w("xps14")
    in13, in14 = a["panel_inches"][0], b["panel_inches"][0]
    nits13, nits14 = a["claim_nits"][0], b["claim_nits"][0]
    area = panel_estimate_w(in13, nits13) - panel_estimate_w(in14, nits13)
    bright = panel_estimate_w(in14, nits13) - panel_estimate_w(in14, nits14)

    rows = [
        ClaimLedgerRow(
            id="battery_size", label="Battery size, 52 Wh against 70 Wh",
            watts=0.0, basis="arithmetic",
            note=L(
                standard=(
                    "A smaller pack changes how many hours you get, not how "
                    "many watts the laptop draws. Dividing each claim by its "
                    "own pack has already taken it out."
                ),
                novice=(
                    "The battery is the tank, and the draw is how fast it "
                    "empties. A smaller tank runs out sooner but does not "
                    "empty faster. Because each claimed time was divided into "
                    "that laptop's own battery, the difference in battery size "
                    "adds nothing to the difference in draw."
                ),
                expert="Pack size sets hours, not draw. Zero by construction.",
            ),
        ),
        ClaimLedgerRow(
            id="panel_area", label=f"Panel size, {in13:g} against {in14:g} inches",
            watts=round(area, 3), basis="estimate",
            note=L(
                standard=(
                    "The XPS 13's panel is smaller, so at the same brightness "
                    "it should draw less. The size of the effect uses the "
                    "twin's estimate of panel power, not a measured figure."
                ),
                novice=(
                    "A smaller screen needs less light to fill it, so the "
                    "smaller laptop should save a little here, not lose. How "
                    "much is a guess of this twin's: nothing read for it says "
                    "what either screen draws."
                ),
                expert="Area term at 150 nits, from the estimated panel coefficient.",
            ),
        ),
        ClaimLedgerRow(
            id="brightness", label=f"Brightness in the test, {nits13} against {nits14} nits",
            watts=round(bright, 3), basis="estimate",
            note=L(
                standard=(
                    f"Dell tested the XPS 13 at {nits13} nits and the XPS 14 at "
                    f"{nits14} nits. The dimmer test flatters the XPS 13, so "
                    "the two claims are not like for like and matching them "
                    "would widen the gap. The size uses the estimated panel "
                    "coefficient."
                ),
                novice=(
                    "The two tests were not run the same way. The XPS 14's "
                    f"screen was set brighter, {nits14} nits against {nits13}. A "
                    "brighter screen draws more, so the XPS 14 was given the "
                    "harder test and still drew less. The number of watts is "
                    "this twin's estimate."
                ),
                expert=(
                    f"Unmatched: {nits13} vs {nits14} nits. Matching widens "
                    "the gap; magnitude estimated."
                ),
            ),
        ),
    ]
    remainder = round(gap, 3) - round(sum(r.watts for r in rows), 3)
    rows.append(ClaimLedgerRow(
        id="processor_and_rest", label="Processor and everything else",
        watts=round(remainder, 3), basis="unexplained",
        note=L(
            standard=(
                "What is left after the rows above. It is not attributed to "
                "the processor or to anything else: resolution, refresh floor, "
                "memory width, storage, tuning and the processor all sit in it, "
                "and no document read here gives a streaming power figure for "
                "either chip. Intel lists four LP E-cores for both, so their "
                "number does not separate them."
            ),
            novice=(
                "This is the part nobody here can explain. It is what remains "
                "when the other rows are taken away. The processor may be some "
                "of it, and so may the sharper screen and the way each laptop "
                "is tuned. Both processors have four low-power cores according "
                "to Intel, so the simple story, that the cheaper chip lacks "
                "them, is wrong."
            ),
            expert=(
                "Remainder, unattributed. Both chips carry 4 LP E-cores (ARK); "
                "no streaming package power published for either."
            ),
        ),
    ))

    out = ClaimsResponse(
        machines=[
            ClaimMachine(
                id=k, name=m["name"], battery_wh=m["battery_wh"][0],
                claim_hours=m["claim_hours"][0], claim_nits=m["claim_nits"][0],
                draw_watts=round(draw_w(k), 3),
                conditions=m["claim_conditions"][0],
                source=_link(m["claim_hours"][1]),
            )
            for k, m in (("xps13", a), ("xps14", b))
        ],
        gap_watts=round(gap, 3),
        draw_ratio=round(draw_w("xps13") / draw_w("xps14"), 3),
        xps13_hours_at_xps14_draw=round(a["battery_wh"][0] / draw_w("xps14"), 1),
        xps14_hours_at_xps13_draw=round(b["battery_wh"][0] / draw_w("xps13"), 1),
        rows=rows,
        panel_coefficient_note=(
            f"Estimate: {PANEL_W_PER_M2_NIT} W per square metre per nit, about "
            "1 W for a 14-inch panel at 150 nits. Without it, the sourced rows "
            f"account for none of the {gap:.2f} W."
        ),
        conflicts=list(CONFLICTS),
        processors=[
            ProcessorFacts(name=p["name"], cores=p["cores"], power=p["power"],
                           other=p["other"], source=_link(p["source"]))
            for p in PROCESSORS
        ],
    )
    return out
