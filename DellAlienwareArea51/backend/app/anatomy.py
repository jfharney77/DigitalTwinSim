"""Desktop-anatomy data: the Alienware Area-51, drawn as an airflow map.

Like the other twins, the layout is *data*, not code: regions placed in a
normalized coordinate space the frontend renders as SVG. The drawing is a
stylized side elevation, front of the case at x = 0 and rear at x = 100,
arranged by where air goes. It is not a photograph of the chassis, and part
positions inside the case are schematic — favor a correct mental model over
millimetres (project scope guardrail).

Read it from the outside in. On three faces (front, top, bottom) there is a
filter, and directly inside each filter a bank of fans. In the middle are
the parts that make heat. On the fourth face, the rear, there are two vents
and nothing else. Geometry lessons, all pinned by tests: no fan, filter or
radiator is drawn in the rear band; every fan bank has exactly one filter
between it and the outside; the vents are the only regions at the rear and
both touch the rear edge; every heat source lies downstream of the intakes
and upstream of the vents; and the radiator sits directly inside the top
fans, which blow room air through it.
"""

from __future__ import annotations

from twinkit.glossary import term

from .engine import (
    CPU_PPT_W,
    CPU_TDP_W,
    EXHAUST_FANS,
    FULL_SPEED_CFM,
    GPU_PEAK_W,
    INTAKE_FANS,
)
from .leveling import L
from .models import Photo, SourceLink, Stat, TowerAnatomy, TowerRegion

# The only shipped visual is a self-contained schematic drawn for this
# project — not a Dell, AMD or NVIDIA product image — with an honest credit.
TOWER_ILLO = Photo(
    url="/area51-positive-pressure.svg",
    caption=(
        "A positive-pressure case, schematically: fans on three faces all "
        "blow in through filters, and the air leaves through passive vents "
        "on the fourth."
    ),
    credit="Schematic illustration by this project — not a Dell, AMD or NVIDIA product image",
)

ANATOMY = TowerAnatomy(
    id="alienware-area-51",
    name="Alienware Area-51 Desktop · positive-pressure full tower",
    vendor="Dell Technologies (Alienware)",
    form_factor="Full tower, 569.0 × 231.6 × 610.5 mm, 80 L (Dell's figure), up to 34.5 kg",
    generation="2025 chassis (AAT2250); AMD Ryzen 7 9850X3D configuration announced at CES 2026",
    year=2025,
    width=100,
    height=64,
    overview=L(
        novice=(
            "This is Alienware's largest gaming desktop, a tower about as "
            "tall as a kitchen counter is deep and heavy enough that Dell's "
            "own figures put it near 35 kilograms. A powerful gaming "
            "computer turns several hundred watts of electricity into heat, "
            "and all of that heat has to be carried out of the case by air. "
            "Most computers do it with some fans blowing in and at least one "
            "fan at the back blowing out. This one does something different. "
            "All seven of its fans blow in: two at the front, two "
            "underneath, three under the lid. There is no fan at the back at "
            "all, only open grilles. Because the fans keep pushing air in, "
            "the inside of the case is always at a slightly higher pressure "
            "than the room, and that small extra pressure pushes the warm "
            "air out through the grilles. It also keeps dust out, because "
            "air can only get in where there is a filter. The drawing shows "
            "the case from the side, front on the left, and the story "
            "counts two things that stay at zero: fans that blow out, and "
            "air that gets in without being filtered."
        ),
        plain=(
            "The Alienware Area-51 is Dell's flagship gaming desktop: an "
            "80-litre full tower, brought back in 2025, that takes a "
            "standard motherboard and the largest graphics cards (up to a "
            "GeForce RTX 5090). At CES 2026 Dell added a configuration with "
            "AMD's Ryzen 7 9850X3D processor. What sets the case apart is "
            "its cooling. Every fan is an intake: two 180 mm fans at the "
            "front, two 140 mm fans at the bottom, and two or three 120 mm "
            "fans at the top on the liquid cooler's radiator, each group "
            "behind a removable dust filter. There is no exhaust fan. The "
            "case is sealed so that the incoming air raises the pressure "
            "inside, and that pressure pushes heated air out through "
            "passive vents at the rear. The twin keeps the airflow ledger "
            "on every step: what the three fan groups bring in equals what "
            "the rear vents let out, the exhaust-fan count is zero, and no "
            "air enters unfiltered."
        ),
        standard=(
            "The Alienware Area-51 desktop (2025 chassis, model AAT2250) is "
            "Dell's full-tower gaming flagship: 80 litres by Dell's figure, "
            "a standard-layout motherboard on an ATX12VO power supply (850 W "
            "Gold or 1,500 W Platinum), two DDR5 slots, 240 mm or 360 mm "
            "liquid cooling with room for 420 mm, and graphics up to the "
            "GeForce RTX 5090. It launched on Intel's Core Ultra 200S; AMD "
            "configurations followed, and at CES 2026 Dell announced one "
            "with the Ryzen 7 9850X3D, on sale since early 2026. The one "
            "idea here is the airflow. Dell describes a positive-pressure "
            "design in which every fan is an intake (two 180 mm front, two "
            "140 mm bottom, two or three 120 mm top) behind three removable "
            "filters, the chassis is sealed against leakage, and heated air "
            "is expelled through the rear passively, with no exhaust fan. "
            "That is a ledger: intake = front + bottom + top = exhaust = "
            "rear vent + slot vents, with the case pressure settling "
            "wherever the two sides meet. Two counters exist to be zero: "
            "exhaust fans, counted from the fan table, and unfiltered "
            "intake, which is zero because every leak in a positive case "
            "blows outward. Dell claims 25% more airflow, up to 13% lower "
            "temperatures and 45% less noise than its two previous Aurora "
            "desktops with comparable parts; those are Dell's figures. "
            "Every CFM, pascal and per-step watt in the twin is "
            "illustrative, because Dell publishes none. The opposite "
            "extreme in this repo is the PowerEdge XR9700 twin, which lets "
            "no outside air through its enclosure at all."
        ),
        technical=(
            "AAT2250: 80 L full tower (569 x 231.6 x 610.5 mm, to 34.5 kg), "
            "ATX12VO 850 W Gold / 1500 W Platinum, 2 DDR5 DIMMs to 64 GB, "
            "240 / 360 mm AIO (420 mm fits), up to RTX 5090 (575 W). CPU "
            "drawn: Ryzen 7 9850X3D, 8C/16T, 96 MB L3 with 3D V-Cache, "
            "120 W TDP, 162 W PPT. Fans: 2 x 180 front, 2 x 140 bottom, "
            "3 x 120 top on the radiator; 7 in, 0 out; three filters; "
            "sealed chassis; passive rear exhaust. Asserted per step: "
            "intake = sum of banks; exhaust = rear + slot vents; intake == "
            "exhaust; exhaustFans = 0 (counted from FANS); "
            "unfilteredIntakeCfm = 0; dP = (Q/K)^2 > 0 whenever fans turn; "
            "dT = Q / (0.569 x CFM). Geometry pinned: no fan at the rear, a "
            "filter outside every bank, vents alone on the rear face, heat "
            "sources between intakes and vents. All CFM, Pa and per-step "
            "watts illustrative. Dell's 25% / 13% / 45% figures are vendor "
            "claims against prior Aurora desktops."
        ),
        expert=(
            "AAT2250, 80 L, ATX12VO, 9850X3D + RTX 5090. 7 intake fans "
            "(2x180, 2x140, 3x120), 0 exhaust, 3 filters, sealed, passive "
            "rear vents. In = out, dP > 0, unfiltered in = 0. Flows "
            "illustrative."
        ),
    ),
    regions=[
        TowerRegion(
            id="filter-front", kind="filter", label="Front filter",
            x=1, y=10, w=3, h=42,
            description=(
                L(
                    standard=(
                        "A removable, washable dust filter behind the front panel. "
                        "Dell lists three removable filters; the drawing places one "
                        "outside each bank of fans, which is the twin's reading of "
                        "where three filters go on a case with three intake faces. "
                        "In a positive-pressure case the filters are the only way "
                        "in, so they collect all the dust the room offers and need "
                        "cleaning."
                    ),
                    novice=(
                        "A dust filter is a fine mesh that lets air "
                        "through and stops dust. This one sits behind the "
                        "front panel, and it slides out so it can be "
                        "washed. Dell says the case has three of them. "
                        "Dell does not say exactly where, so the drawing "
                        "puts one in front of each group of fans, which "
                        "is the twin's own guess. Because every fan in "
                        "this case blows inward, air can only get in "
                        "through a filter. That means the filters catch "
                        "all the dust the room has to offer, and somebody "
                        "has to clean them."
                    ),
                    expert=(
                        "Removable, washable front filter. Dell lists "
                        "three; one per intake face is the twin's "
                        "placement. Under positive pressure the filters "
                        "are the only inlet, so they take the whole dust "
                        "load."
                    ),
                )
            ),
        ),
        TowerRegion(
            id="fans-front", kind="fan", label="Front fans · 2 × 180 mm · in",
            x=5, y=10, w=7, h=42,
            description=(
                L(
                    standard=(
                        (
                            "Two 180 mm fans behind the front panel, "
                            "both intakes. Per Dell's description they "
                            "blow across the graphics card, the "
                            "processor and the memory. A large fan "
                            "moves a given amount of air at a lower "
                            "speed than a small one, which is where "
                            "most of the noise argument for this case "
                            "comes from. The twin gives the pair an "
                            "illustrative 220 CFM ("
                            + term(
                                "CFM",
                                "cubic feet per minute",
                            )
                            + ") at full speed; Dell publishes no "
                            "airflow figure. The PhysicsClient "
                            "simulator uses a desktop tower as its "
                            "control group, the machine with no shared "
                            "heat pipes and no skin-temperature limit; "
                            "this is what that freedom looks like as a "
                            "case."
                        )
                    ),
                    novice=(
                        "Two large fans, each 180 mm across, sit behind "
                        "the front panel and blow room air into the case. "
                        "Dell says this air passes over the graphics "
                        "card, the processor and the memory. Big fans are "
                        "the quiet choice. A big fan can turn slowly and "
                        "still move as much air as a small fan turning "
                        "fast, and it is speed that makes a fan loud. The "
                        "twin assumes the two fans together move 220 CFM "
                        "at full speed. CFM means cubic feet of air per "
                        "minute. That number is the twin's own example, "
                        "because Dell publishes no airflow figure. One "
                        "more note for readers of the PhysicsClient "
                        "simulator: it uses a desktop tower as its plain "
                        "comparison machine, the one with no shared heat "
                        "pipes and no limit on how warm its surface may "
                        "get. This case is what that freedom looks like "
                        "when it is built."
                    ),
                    expert=(
                        "Two 180 mm front intakes across the graphics "
                        "card, processor and memory (Dell). Large "
                        "diameter, low speed: the noise argument. "
                        "Illustrative 220 CFM at full speed; Dell "
                        "publishes none. This is PhysicsClient's control "
                        "group, a tower with no shared heat pipes and no "
                        "skin limit."
                    ),
                )
            ),
        ),
        TowerRegion(
            id="filter-top", kind="filter", label="Top filter",
            x=20, y=0.5, w=54, h=3.6,
            description=(
                L(
                    standard=(
                        "The dust filter under the top panel, outside the top fans. "
                        "Air entering here goes straight through the liquid "
                        "cooler's radiator."
                    ),
                    novice=(
                        "The dust filter in the roof of the case, sitting "
                        "above the top fans. Air that comes in here has "
                        "only one place to go next: down through the "
                        "radiator, the finned block that cools the liquid "
                        "coming from the processor."
                    ),
                    expert=(
                        "Top filter, outboard of the roof fans; its air "
                        "goes straight into the radiator."
                    ),
                )
            ),
        ),
        TowerRegion(
            id="fans-top", kind="fan", label="Top fans · 3 × 120 mm · in",
            x=20, y=5, w=54, h=4,
            description=(
                L(
                    standard=(
                        "Two or three 120 mm fans in the roof (two with the 240 mm "
                        "liquid cooler, three with the 360 mm one drawn here). In "
                        "most cases a roof radiator's fans are exhausts. Here they "
                        "are intakes: they pull room air down through the radiator "
                        "and into the case. The radiator gets the coolest air "
                        "there is; the price is that the processor's heat is "
                        "released inside the case. Illustrative 120 CFM at full "
                        "speed, less than their size suggests because the radiator "
                        "is in the way."
                    ),
                    novice=(
                        "The fans in the roof, each 120 mm across. There "
                        "are two of them with the smaller 240 mm liquid "
                        "cooler and three with the 360 mm one drawn here. "
                        "The liquid cooler's radiator hangs under them. A "
                        "radiator is a block of thin metal fins that "
                        "hands heat from a liquid to the air. In most "
                        "computer cases the roof fans push air out. Here "
                        "they pull room air in, down through the radiator "
                        "and into the case. The good side is that the "
                        "radiator always gets the coolest air available. "
                        "The cost is that the processor's heat ends up "
                        "inside the case and has to leave with everything "
                        "else. The twin assumes 120 CFM (cubic feet per "
                        "minute) at full speed, as an example. That is "
                        "low for fans this size, because the radiator "
                        "stands in their way and slows the air."
                    ),
                    expert=(
                        "Two or three 120 mm roof fans (240 mm or 360 mm "
                        "cooler; three drawn), set as intakes through the "
                        "radiator where most cases exhaust. Coolest air "
                        "to the radiator, processor heat released inside "
                        "the case. Illustrative 120 CFM at full speed, "
                        "derated for the radiator."
                    ),
                )
            ),
        ),
        TowerRegion(
            id="radiator", kind="radiator", label="360 mm radiator",
            x=20, y=10, w=54, h=4,
            description=(
                L(
                    standard=(
                        "The liquid cooler's radiator. A pump circulates coolant "
                        "between a cold plate on the processor and these fins, and "
                        "the top fans blow room air through them. Dell offers "
                        "240 mm and 360 mm coolers and says the chassis has room "
                        "for a 420 mm one fitted by the owner."
                    ),
                    novice=(
                        "The radiator is the part of the liquid cooler "
                        "that gets rid of the processor's heat. A small "
                        "pump pushes liquid round a loop. The liquid "
                        "picks up heat at a metal plate pressed onto the "
                        "processor, called the cold plate, then flows up "
                        "to these thin metal fins. The roof fans blow "
                        "room air through the fins and the heat passes "
                        "into the air. Dell sells the machine with a 240 "
                        "mm or a 360 mm cooler. Dell also says there is "
                        "room for a 420 mm one, but the owner has to fit "
                        "it."
                    ),
                    expert=(
                        "The liquid cooler's radiator: pumped loop from "
                        "the processor's cold plate, room air from the "
                        "top fans. 240 mm or 360 mm from Dell; a 420 mm "
                        "unit fits as an owner upgrade."
                    ),
                )
            ),
        ),
        TowerRegion(
            id="board", kind="board", label="Board · M.2 drives",
            x=20, y=18, w=22, h=11,
            description=(
                L(
                    standard=(
                        "The motherboard with its voltage regulators and M.2 "
                        "solid-state drives (three slots, one PCIe Gen5). The "
                        "Area-51 takes a standard-layout board, which matters for "
                        "an owner who wants to replace it later; Dell sells a "
                        "conversion kit for fitting a third-party one. With the "
                        "memory, the fans, the pump and the supply's losses, this "
                        "is the third heat term, the rest: an illustrative 75 W at "
                        "full load."
                    ),
                    novice=(
                        "The motherboard is the main circuit board that "
                        "everything else plugs into. It carries the "
                        "voltage regulators, which turn the incoming "
                        "power into the low voltages the chips need, and "
                        "three M.2 slots for solid-state drives, the "
                        "small cards the machine stores its files on. One "
                        "of the three slots is the faster PCIe Gen5 kind. "
                        "This case takes a motherboard with the standard "
                        "hole and connector layout. That matters to an "
                        "owner who wants to swap the board years later, "
                        "and Dell sells a kit for fitting one from "
                        "another maker. For the heat sums, the twin puts "
                        "the board together with the memory, the fans, "
                        "the pump and the power the supply wastes, and "
                        "calls it \"the rest\". It is the third source of "
                        "heat after the graphics card and the processor, "
                        "an example figure of 75 W when the machine is "
                        "working flat out."
                    ),
                    expert=(
                        "Standard-layout motherboard with VRMs and three "
                        "M.2 slots (one PCIe Gen5); Dell sells a "
                        "conversion kit for third-party boards. With "
                        "memory, fans, pump and supply losses it is the "
                        "third heat term, the rest: an illustrative 75 W "
                        "at full load."
                    ),
                )
            ),
        ),
        TowerRegion(
            id="memory", kind="memory", label="DDR5 × 2",
            x=44, y=18, w=10, h=11,
            description=(
                L(
                    standard=(
                        "Two DDR5 memory slots, up to 64 GB. Two slots where most "
                        "boards of this size have four is a deliberate choice for "
                        "signal quality at high memory speeds, and a limit an "
                        "owner should know about. The front fans' air crosses the "
                        "modules on its way to the rear."
                    ),
                    novice=(
                        "Memory is the fast, short-term storage a program "
                        "works in while it runs. This board has two slots "
                        "for DDR5 memory modules and takes at most 64 GB. "
                        "Most boards this size have four slots. Two was "
                        "chosen on purpose: fewer slots give a cleaner "
                        "electrical signal, and that lets the memory run "
                        "at high speeds. It is also a limit worth knowing "
                        "before buying, because there is no spare slot to "
                        "add to later. Air from the front fans passes "
                        "over the modules on its way to the back of the "
                        "case."
                    ),
                    expert=(
                        "Two DDR5 slots, 64 GB maximum. Two rather than "
                        "four for signal quality at high memory speeds. "
                        "In the front fans' stream."
                    ),
                )
            ),
        ),
        TowerRegion(
            id="cpu", kind="cpu", label="Ryzen 7 9850X3D",
            x=56, y=18, w=16, h=11,
            description=(
                L(
                    standard=(
                        "The processor, under the liquid cooler's cold plate. The "
                        "drawn build has AMD's Ryzen 7 9850X3D: eight Zen 5 cores, "
                        f"sixteen threads, up to 5.6 GHz, a {CPU_TDP_W} W thermal "
                        f"design power (up to {CPU_PPT_W} W at the socket), and "
                        "96 MB of L3 cache. The X3D in the name is 3D V-Cache: an "
                        "extra slab of cache memory bonded to the processor die in "
                        "a stack, so more of a game's working data stays in cache "
                        "and fewer requests go out to main memory. Its heat "
                        "reaches the air at the radiator, not here. The core, "
                        "clock, cache and power figures are taken from search "
                        "summaries of reviews and retail listings; AMD's own page "
                        "and the full reviews could not be opened when this twin "
                        "was written, and the 162 W socket figure is AMD's usual "
                        "1.35 times TDP, not a number read from AMD."
                    ),
                    novice=(
                        "The processor is the chip that runs the game's "
                        "logic. It sits under the cold plate, the metal "
                        "block where the liquid cooler picks up its heat. "
                        "The machine drawn here has AMD's Ryzen 7 "
                        "9850X3D. It has eight cores, which are eight "
                        "separate processors on one chip, and they can "
                        "run sixteen threads of work at up to 5.6 GHz. It "
                        f"is rated at {CPU_TDP_W} W of heat, called its "
                        "thermal design power, and it can draw up to "
                        f"{CPU_PPT_W} W at the socket. It also has 96 MB "
                        "of L3 cache, a small, very fast memory on the "
                        "chip itself. The X3D in the name stands for 3D "
                        "V-Cache: an extra slab of cache is bonded on top "
                        "of the processor in a stack. With more cache, "
                        "more of what a game is working on stays on the "
                        "chip, and the processor has to wait for the "
                        "slower main memory less often. The processor's "
                        "heat does not enter the air here. The liquid "
                        "carries it up to the radiator in the roof. A "
                        "caution about the numbers: the core, speed, "
                        "cache and power figures come from search "
                        "summaries of reviews and shop listings, because "
                        "AMD's own page and the full reviews could not be "
                        "opened when this twin was written. The 162 W "
                        "socket figure is AMD's usual rule of 1.35 times "
                        "the thermal design power, not a number read from "
                        "AMD."
                    ),
                    expert=(
                        "Ryzen 7 9850X3D under the cold plate: 8 Zen 5 "
                        f"cores, 16 threads, up to 5.6 GHz, {CPU_TDP_W} W "
                        f"TDP ({CPU_PPT_W} W PPT), 96 MB L3 with 3D "
                        "V-Cache. Heat is rejected at the radiator. "
                        "Figures are from search summaries of reviews and "
                        "listings, not AMD's page; the PPT is the usual "
                        "1.35 times TDP."
                    ),
                )
            ),
        ),
        TowerRegion(
            id="gpu", kind="gpu", label=f"GeForce RTX 5090 · up to {GPU_PEAK_W} W",
            x=20, y=33, w=66, h=10,
            description=(
                L(
                    standard=(
                        "The graphics card, the largest heat source in the case by "
                        f"a wide margin: NVIDIA gives the GeForce RTX 5090 a total "
                        f"graphics power of {GPU_PEAK_W} W. Its own fans take air "
                        "from the stream the bottom and front fans supply and "
                        "release it, heated, into the case, where the pressure "
                        "carries it to the rear. Dell quotes headroom for more "
                        "than 600 W of graphics power in this chassis. The "
                        "Alienware laptop twin shows the other end of the brand: "
                        "there the graphics chip's power is rationed by an adapter "
                        "and a battery, and here it is rationed by nothing but "
                        "air. What the frames look like when they arrive is the "
                        "Alienware OLED monitor twin's subject."
                    ),
                    novice=(
                        "The graphics card draws the pictures, and it "
                        "makes far more heat than anything else in the "
                        "case. NVIDIA says the GeForce RTX 5090 can use "
                        f"{GPU_PEAK_W} W in total, and nearly all of that "
                        "turns into heat. The card has its own fans. They "
                        "take in the cool air that the floor fans and "
                        "front fans send its way, push it through the "
                        "card, and let it out, now hot, inside the case. "
                        "The card does not blow that air out of the back "
                        "by itself. The higher pressure inside the case "
                        "carries it to the rear openings. Dell says this "
                        "case has room to cool more than 600 W of "
                        "graphics power. Two other twins continue the "
                        "story. The Alienware laptop twin shows a "
                        "graphics chip whose power is held back by a "
                        "power adapter and a battery, where here the only "
                        "limit is air. The Alienware OLED monitor twin is "
                        "about what the finished frames look like on the "
                        "screen."
                    ),
                    expert=(
                        f"GeForce RTX 5090, {GPU_PEAK_W} W total graphics "
                        "power (NVIDIA), the dominant heat source. Fed by "
                        "the bottom and front streams, it exhausts into "
                        "the case and the pressure carries the air "
                        "rearward. Dell quotes more than 600 W of "
                        "graphics headroom. See the Alienware laptop twin "
                        "for adapter-rationed graphics power and the OLED "
                        "monitor twin for the frames."
                    ),
                )
            ),
        ),
        TowerRegion(
            id="psu", kind="supply", label="ATX12VO supply",
            x=64, y=47, w=24, h=8,
            description=(
                L(
                    standard=(
                        "The power supply: 850 W (80 PLUS Gold) or 1,500 W (80 "
                        "PLUS Platinum), both ATX12VO, a standard in which the "
                        "supply delivers only 12 volts and the motherboard makes "
                        "the lower voltages. Its conversion losses are heat too "
                        "and are counted in the rest. Its exact position in the "
                        "chassis is drawn schematically. The Pro Max Tower T2 twin "
                        "is the place to read about how a supply's rating bounds "
                        "the graphics card."
                    ),
                    novice=(
                        "The power supply turns mains electricity from "
                        "the wall into the 12 volts the computer runs on. "
                        "Dell offers two: one rated 850 W and one rated "
                        "1,500 W. Their 80 PLUS Gold and 80 PLUS Platinum "
                        "labels are efficiency grades. Both follow a "
                        "standard called ATX12VO, in which the supply "
                        "puts out 12 volts only and the motherboard makes "
                        "the lower voltages some parts need. No supply is "
                        "perfect, and the power it loses in converting "
                        "becomes heat. The twin counts that heat in \"the "
                        "rest\". The drawing shows roughly where the "
                        "supply sits, not its exact position. If the "
                        "question is how a supply's rating limits which "
                        "graphics card a machine can run, the Pro Max "
                        "Tower T2 twin is the one to read."
                    ),
                    expert=(
                        "850 W 80 PLUS Gold or 1,500 W 80 PLUS Platinum, "
                        "both ATX12VO. Conversion losses are counted in "
                        "the rest. Position schematic. Supply rating "
                        "versus graphics card: see the Pro Max Tower T2 "
                        "twin."
                    ),
                )
            ),
        ),
        TowerRegion(
            id="fans-bottom", kind="fan", label="Bottom fans · 2 × 140 mm · in",
            x=20, y=53, w=40, h=5,
            description=(
                L(
                    standard=(
                        "Two 140 mm fans in the floor of the case, both intakes. "
                        "Per Dell's description they send air up to the graphics "
                        "card, so the hottest part gets air that has passed "
                        "nothing else first. Illustrative 140 CFM at full speed."
                    ),
                    novice=(
                        "Two fans in the floor of the case, each 140 mm "
                        "across, blowing room air upward. Dell says they "
                        "aim at the graphics card. That is the hottest "
                        "part in the machine, so it gets fresh air that "
                        "has not already been warmed by passing anything "
                        "else. The twin assumes the pair moves 140 CFM "
                        "(cubic feet per minute) at full speed, as an "
                        "example figure."
                    ),
                    expert=(
                        "Two 140 mm floor intakes aimed at the graphics "
                        "card (Dell): first-pass air for the hottest "
                        "part. Illustrative 140 CFM at full speed."
                    ),
                )
            ),
        ),
        TowerRegion(
            id="filter-bottom", kind="filter", label="Bottom filter",
            x=20, y=59, w=40, h=3.6,
            description=(
                L(
                    standard=(
                        "The dust filter under the floor fans. A floor intake sits "
                        "close to the desk or carpet, where the dust is, so this "
                        "filter does the most work of the three."
                    ),
                    novice=(
                        "The dust filter under the floor fans. Dust lives "
                        "low down, on the desk or in the carpet, and the "
                        "floor fans pull air in from right there. So of "
                        "the three filters this one catches the most and "
                        "fills up first."
                    ),
                    expert=(
                        "Bottom filter under the floor fans. Nearest the "
                        "dust, so the heaviest loaded of the three."
                    ),
                )
            ),
        ),
        TowerRegion(
            id="rear-vent", kind="vent", label="Rear vent · no fan",
            x=94, y=10, w=4, h=22,
            description=(
                L(
                    standard=(
                        "The main opening at the back of the case, where nearly "
                        "every other tower has an exhaust fan. Here there is a "
                        "grille and nothing behind it. Air leaves because the "
                        "inside is at a higher pressure than the room. A Gizmodo "
                        "reviewer fitted a 120 mm fan here and found no major "
                        "difference in benchmarks or game sessions. The twin sends "
                        "four fifths of the exhaust through this vent, an "
                        "illustrative split."
                    ),
                    novice=(
                        "The large opening at the back of the case. "
                        "Almost every other tower computer has a fan here "
                        "that pulls hot air out. This one has a metal "
                        "grille and no fan behind it. The air leaves "
                        "anyway. Seven fans are pushing air into a sealed "
                        "box, so the pressure inside is a little higher "
                        "than in the room, and air flows out through any "
                        "opening it is given. A reviewer at Gizmodo "
                        "fitted a 120 mm fan here to see what would "
                        "change, and found no major difference in "
                        "benchmarks or in game sessions. The twin sends "
                        "four fifths of the outgoing air through this "
                        "vent. That share is the twin's example, not a "
                        "measurement."
                    ),
                    expert=(
                        "Main rear opening: a grille and no fan. Exhaust "
                        "is driven by case pressure. Gizmodo's added 120 "
                        "mm fan made no major difference. The twin routes "
                        "four fifths of the exhaust here (illustrative)."
                    ),
                )
            ),
        ),
        TowerRegion(
            id="slot-vent", kind="vent", label="Slot vents",
            x=94, y=33, w=4, h=10,
            description=(
                L(
                    standard=(
                        "The perforated covers beside the graphics card's bracket "
                        "at the back. They are passive openings like the main "
                        "vent, and the nearest way out for air the card has "
                        "heated. Dell says only that heated air is expelled out of "
                        "the back; treating these as a second exit carrying a "
                        "fifth of the flow is the twin's reading."
                    ),
                    novice=(
                        "The covers with small holes in them, next to "
                        "where the graphics card is screwed to the back "
                        "of the case. Like the main vent they have no "
                        "fan. They are simply openings, and they are the "
                        "closest way out for the air the graphics card "
                        "has just heated. Dell says only that hot air is "
                        "pushed out of the back. Counting these covers as "
                        "a second exit that carries one fifth of the air "
                        "is the twin's own reading."
                    ),
                    expert=(
                        "Perforated slot covers beside the card's "
                        "bracket: passive, and the nearest exit for the "
                        "card's exhaust. A fifth of the flow here is the "
                        "twin's reading; Dell says only that air leaves "
                        "at the rear."
                    ),
                )
            ),
        ),
    ],
    stats=[
        Stat(label="Model", value="Alienware Area-51 Desktop (AAT2250)"),
        Stat(label="Chassis", value="Full tower, 80 L (Dell's figure), 569.0 × 231.6 × 610.5 mm, up to 34.5 kg"),
        Stat(label="Fans", value=f"{INTAKE_FANS} intake (2 × 180 mm front, 2 × 140 mm bottom, 3 × 120 mm top with the 360 mm cooler); {EXHAUST_FANS} exhaust"),
        Stat(label="Filters", value="3, removable"),
        Stat(label="Rear exhaust", value="Passive vents; no fan"),
        Stat(label="Dell's airflow claims", value="25% more airflow, up to 13% cooler, 45% quieter than the two previous Aurora desktops with comparable parts (Dell's claim)"),
        Stat(label="Processor (drawn)", value=f"AMD Ryzen 7 9850X3D: 8 cores, 96 MB L3 with 3D V-Cache, {CPU_TDP_W} W TDP (figures from search summaries of reviews and listings; AMD's page was not opened)"),
        Stat(label="Graphics", value=f"Up to NVIDIA GeForce RTX 5090 ({GPU_PEAK_W} W)"),
        Stat(label="Liquid cooling", value="240 mm or 360 mm; room for 420 mm"),
        Stat(label="Power supplies", value="850 W 80 PLUS Gold or 1,500 W 80 PLUS Platinum, ATX12VO"),
        Stat(label="Memory and storage", value="2 DDR5 slots, up to 64 GB; 3 M.2 slots, up to 12 TB"),
        Stat(label="Airflow at full speed", value=f"{FULL_SPEED_CFM} CFM (illustrative; Dell publishes none)"),
        Stat(label="Availability", value="Shipping since Q1 2025; 9850X3D configuration announced January 2026, on sale since early 2026"),
    ],
    photo=TOWER_ILLO,
    sources=[
        SourceLink(
            label="Dell — Alienware Area-51 Desktop (AAT2250) product page: dimensions, weight, supply, cooler, slots",
            url="https://www.dell.com/en-us/shop/desktop-computers/alienware-area-51-gaming-desktop/spd/alienware-area-51-aat2250-gaming-desktop",
        ),
        SourceLink(
            label="Engadget — Area-51 launch (January 2025): intake-only fans by size and position, passive exhaust, filters, Dell's 25% / 13% / 45% claims and their baseline, supplies",
            url="https://www.engadget.com/gaming/pc/alienware-resurrects-its-area-51-desktop-pc-040024043.html",
        ),
        SourceLink(
            label="Gizmodo — Area-51 review: gaskets and fitted panels, no exhaust fans, the added rear fan that made no major difference",
            url="https://gizmodo.com/alienware-area-51-review-it-would-be-my-forever-case-if-it-didnt-look-so-dated-2000588290",
        ),
        SourceLink(
            label="Full Cleared — Area-51 availability: three fan sizes all pointing inward, sealed chassis, passive rear exhaust",
            url="https://fullcleared.com/news/alienwares-rtx-5090-gaming-pc-is-now-available/",
        ),
        SourceLink(
            label="Notebookcheck — Area-51 with the Ryzen 7 9850X3D (CES 2026): supplies, memory and storage limits, cooler sizes",
            url="https://www.notebookcheck.net/DIY-friendly-Alienware-Area-51-desktop-gaming-PC-now-packs-latest-Ryzen-7-9850X3D-CPU.1197006.0.html",
        ),
        SourceLink(
            label="TweakTown — Area-51 gains the Ryzen 7 9850X3D (January 2026) (listed for reference; not opened when this twin was written)",
            url="https://www.tweaktown.com/news/109563/alienware-new-area-51-desktop-gaming-pc-now-has-world-fastest-cpu-amd-9850x3d/index.html",
        ),
        SourceLink(
            label="Tom's Hardware — Ryzen 7 9850X3D review (listed for reference; not opened when this twin was written)",
            url="https://www.tomshardware.com/pc-components/cpus/amd-ryzen-7-9850x3d-review",
        ),
        SourceLink(
            label="AMD — Ryzen 7 9850X3D product page (listed for reference; not opened when this twin was written)",
            url="https://www.amd.com/en/products/processors/desktops/ryzen/9000-series/amd-ryzen-7-9850x3d.html",
        ),
        SourceLink(
            label="NVIDIA — GeForce RTX 5090 specifications: total graphics power 575 W, 32 GB GDDR7 (Founders Edition or reference design)",
            url="https://www.nvidia.com/en-us/geforce/graphics-cards/50-series/rtx-5090/",
        ),
        SourceLink(
            label="Windows Central — how Dell engineered the Area-51's positive-pressure cooling (listed for reference; not opened when this twin was written)",
            url="https://www.windowscentral.com/hardware/dell/how-dell-designed-area-51-desktop-cooling",
        ),
    ],
)


# The trace page's landing prose, leveled like everything else.
AIRFLOW_INTRO_TITLE = L(
    novice="A gaming tower with seven fans, and every one of them blows in",
    plain="Positive pressure: all the fans push air in, and the pressure pushes it out",
    standard="The airflow ledger: intake equals exhaust, with no exhaust fan",
    technical="AAT2250 airflow ledger: spin-up, boot, load, GPU ramp, peak, heat soak, run-on",
    expert="Area-51 positive-pressure airflow trace",
)

AIRFLOW_INTRO = L(
    novice=(
        "A gaming computer makes a lot of heat, and air has to carry it "
        "away. Most cases blow air in at the front and pull it out at the "
        "back. This one only blows in. Seven fans push room air into the "
        "case through dust filters, the inside ends up at a slightly "
        "higher pressure than the room, and that pressure pushes the warm "
        "air out through grilles at the back with no fan to help. Watch "
        "the machine start, sit idle and then run a demanding game for "
        "hours. At every step the story counts the air going in and the "
        "air coming out, and the two always match. It also counts the "
        "fans that blow out and the air that sneaks in unfiltered. Both "
        "stay at zero. The table beside the counters shows what happens "
        "if the fans are arranged differently."
    ),
    plain=(
        "The Area-51's seven fans are all intakes, each group behind a "
        "filter, and the back of the case has vents with no fan. The "
        "trace powers the machine on, idles it, loads a game and plays "
        "for a long session. Each step shows the ledger: front plus "
        "bottom plus top fans is the intake, the rear vent plus the slot "
        "vents is the exhaust, and the two are equal. The pressure inside "
        "is whatever makes them equal, a few pascals above the room. "
        "Exhaust fans and unfiltered intake stay at zero. The table "
        "repeats the sum for a case with an added rear fan and for one "
        "with fans turned round."
    ),
    standard=(
        "Dell cools the Area-51 by pressurising it: every fan is an "
        "intake behind a filter, the chassis is sealed, and heated air "
        "leaves through passive rear vents. This trace takes a 9850X3D "
        "and RTX 5090 build from dark through a long gaming session and "
        "keeps one ledger on every step: intake = front + bottom + top, "
        "exhaust = rear vent + slot vents, intake = exhaust, with the "
        "case pressure solved from that balance. Exhaust fans are counted "
        "from the fan table and are zero; unfiltered intake is zero "
        "because a positive case leaks outward. A second ledger gives the "
        "exhaust's temperature rise as heat over airflow. The fan layout, "
        "filters and passive exhaust are Dell's description; every CFM, "
        "pascal, per-step watt and timing is illustrative. The table "
        "shows the same arithmetic for other fan layouts, including the "
        "one that goes negative."
    ),
    technical=(
        "9850X3D / 360 mm AIO / RTX 5090. Nine steps: off, spin-up "
        "(144 CFM, 1.4 Pa), boot, idle (120 CFM, 1 Pa), load (CPU 162 W), "
        "GPU ramp, peak (770 W, 288 CFM, 5.8 Pa), soak (384 CFM, 10.2 Pa, "
        "max dwell), run-on. intake == exhaust, exhaustFans = 0, "
        "unfilteredIntakeCfm = 0 on every step; dP = (Q/K)^2; dT = Q / "
        "(0.569 CFM). layouts[] repeats the balance per fan arrangement."
    ),
    expert=(
        "Spin-up to soak: in = out, 0 exhaust fans, 0 unfiltered, dP > 0. "
        "Layouts: as built, +rear fan, flipped (negative)."
    ),
)


# --- Flow paths (future_enhancements/11) -----------------------------------
# Where the air travels on this drawing, for the moving markers on the
# airflow page: in through each filtered fan bank, out through the two rear
# vents that have no fan. The geometry follows the regions above; the rates
# are never stated here: each line reads its own trace field (``front_cfm``,
# ``top_cfm``, ``bottom_cfm``, ``rear_vent_cfm``, ``slot_vent_cfm``). Air is
# this machine's coolant, so the lines take the coolant colour. Lines cross a
# filter or fan bank beside its label, and stop at a vent's inner face.
from twinkit.flow import FlowPath  # noqa: E402

_R = {r.id: r for r in ANATOMY.regions}
_AIR = dict(kind="coolant", unit="CFM")

ANATOMY = ANATOMY.model_copy(update={"flow_paths": [
    FlowPath(
        id="air-front", label="Air in, front fans", rate_field="front_cfm", **_AIR,
        points=[
            (0.3, _R["fans-front"].y + _R["fans-front"].h - 2),
            (_R["fans-front"].x + _R["fans-front"].w + 6, _R["fans-front"].y + _R["fans-front"].h - 2),
        ],
    ),
    FlowPath(
        id="air-top", label="Air in, top fans", rate_field="top_cfm", **_AIR,
        points=[
            (_R["fans-top"].x + 4, 0.3),
            (_R["fans-top"].x + 4, _R["radiator"].y + _R["radiator"].h + 2.5),
        ],
    ),
    FlowPath(
        id="air-bottom", label="Air in, bottom fans", rate_field="bottom_cfm", **_AIR,
        points=[
            (_R["fans-bottom"].x + 1.5, ANATOMY.height - 0.3),
            (_R["fans-bottom"].x + 1.5, _R["fans-bottom"].y - 6),
        ],
    ),
    FlowPath(
        id="air-rear", label="Air out, rear vent", rate_field="rear_vent_cfm", **_AIR,
        points=[
            (_R["cpu"].x + _R["cpu"].w + 4, _R["rear-vent"].y + 4),
            (_R["rear-vent"].x - 0.4, _R["rear-vent"].y + 4),
        ],
    ),
    FlowPath(
        id="air-slot", label="Air out, slot vents", rate_field="slot_vent_cfm", **_AIR,
        points=[
            (_R["gpu"].x + _R["gpu"].w + 0.6, _R["slot-vent"].y + _R["slot-vent"].h / 2),
            (_R["slot-vent"].x - 0.4, _R["slot-vent"].y + _R["slot-vent"].h / 2),
        ],
    ),
]})
