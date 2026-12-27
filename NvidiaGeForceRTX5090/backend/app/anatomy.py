"""Card-anatomy data: the NVIDIA GeForce RTX 5090, drawn as a power map.

Like the other twins, the layout is *data*, not code: regions placed in a
normalized coordinate space the frontend renders as SVG. The drawing is a
logical map of where power goes, not a photograph of the card — favor a
correct mental model over millimetres (project scope guardrail). ``GPU/``
draws the GB202 die; this draws the card around it.

Read it bottom to top. Along the bottom is the PC's power supply. Above it
are the card's two feeds: on the left the motherboard and the slot, on the
right the one 12V-2x6 cable ending in a row of pins — six 12 V pins and,
beside them, the two short sense pins. Above the six power pins is a single
bar, the card's 12 V input plane, where six pins become one. Above that are
the regulators and the power logic, then the GPU, memory and outputs, and
across the top the cooler. Geometry lessons, all pinned by tests: the six
power pins are identical and in one row; the sense pins share the row and
are drawn shorter (they mate last); the input plane spans all six power
pins and nothing above the pins belongs to any one of them (no per-pin
measurement is drawn because the Founders Edition has none); the sense
pins sit under the power logic and outside the power plane (they carry a
message, not current); and the six-pin span is drawn eight times the
slot's width, 600 W to 75 W.
"""

from __future__ import annotations

from twinkit.glossary import term

from .engine import (
    CARD_TGP_W,
    CONNECTOR_LIMIT_W,
    PIN_RATING_A,
    PINS_MONITORED_INDIVIDUALLY,
    POWER_PINS,
    SLOT_AT_FULL_W,
    SLOT_LIMIT_W,
)
from .leveling import L
from .models import CardAnatomy, CardRegion, Photo, SourceLink, Stat

# Photographs of real parts, attached to the regions they illustrate. Local
# files under frontend/public/photos, fetched and locked by
# scripts/fetch_images.py (images.json, photos.lock.json); url, caption and
# credit are literals copied from the lock.
PHOTO_PLUG_16_PIN = Photo(
    url="/photos/plug-16-pin-1600.webp",
    caption=(
        "The 16-pin plug, end on: twelve large power contacts in two rows and"
        " four small sideband contacts in a short row of their own, two of "
        "which are the sense pins. This is the 12VHPWR end of the adapter "
        "NVIDIA shipped with RTX 4090 cards; the 12V-2x6 revision the RTX "
        "5090 uses changed the socket on the card, not this layout."
    ),
    credit="Benlisquare · CC BY-SA 4.0 · Wikimedia Commons",
)
PHOTO_RTX5090_SOCKET = Photo(
    url="/photos/rtx5090-socket-1600.webp",
    caption=(
        "The long edge of an RTX 5090 (a Palit GameRock), the edge that faces"
        " the side of the case. The card's one 12V-2x6 socket is in the notch"
        " at the centre. Everything the card draws beyond the slot's 75 W "
        "arrives there, and the sense pins are read there."
    ),
    credit="PantheraLeo1359531 · CC BY 4.0 · Wikimedia Commons",
)
PHOTO_RTX5090_PALIT_CARD = Photo(
    url="/photos/rtx5090-palit-card-1600.webp",
    caption=(
        "A GeForce RTX 5090 as sold: a Palit GameRock, a partner card, not "
        "NVIDIA's Founders Edition. Nearly all of what you see is cooler; the"
        " 16-pin socket is in the notch on the top edge."
    ),
    credit="PantheraLeo1359531 · CC BY 4.0 · Wikimedia Commons",
)

# The only shipped visual is a self-contained schematic drawn for this
# project — not an NVIDIA product image — with an honest credit line.
CARD_ILLO = Photo(
    url="/rtx5090-one-connector.svg",
    caption=(
        "A graphics card's two feeds, schematically: a slot good for 75 W "
        "and one 16-pin connector whose two sense pins state the limit for "
        "its six 12 V pins."
    ),
    credit="Schematic illustration by this project — not an NVIDIA product image",
)

FULL_CONNECTOR_W = CARD_TGP_W - SLOT_AT_FULL_W  # 563

_PIN_X0 = 24.0
_PIN_W = 6.0
_PIN_PITCH = 8.4
_PIN_DESCRIPTIONS = (
    L(
        standard=(
            "One of the connector's six 12 V pins. Each is rated for 9.2 A "
            "(Intel's ATX 3.1 design guide, after the card specification), and at full power each carries "
            "about 7.8 A if the six share evenly. On the Founders Edition no pin is "
            "measured individually."
        ),
        novice=(
            "One of the six pins in the plug that bring 12-volt power into "
            "the card. Each pin is rated to carry 9.2 amps of current. That "
            "figure is from Intel's ATX 3.1 design guide, which takes it from "
            "the standard for cards. At full power each pin carries about 7.8 "
            "amps, as long as all six share the current equally. On NVIDIA's "
            "own card, the Founders Edition, nothing measures any one pin "
            "separately, so the card cannot tell whether they are sharing "
            "equally."
        ),
        expert=(
            "One of six 12 V pins, rated 9.2 A (Intel's ATX 3.1 design guide); "
            "about 7.8 A each at full power on an even share. Not measured "
            "individually on the Founders Edition."
        ),
    ),
)


def _pins() -> list[CardRegion]:
    return [
        CardRegion(
            id=f"pin-{i + 1}", kind="powerpin", label="12 V",
            x=round(_PIN_X0 + i * _PIN_PITCH, 2), y=42, w=_PIN_W, h=5,
            description=_PIN_DESCRIPTIONS[0],
        )
        for i in range(POWER_PINS)
    ]


ANATOMY = CardAnatomy(
    id="geforce-rtx-5090",
    name="NVIDIA GeForce RTX 5090 · graphics card",
    vendor="NVIDIA",
    form_factor="PCIe add-in card; Founders Edition 304 × 137 mm, 2-slot",
    generation="GeForce RTX 50 Series (Blackwell), GB202 GPU",
    year=2025,
    width=100,
    height=62,
    overview=L(
        novice=(
            "A graphics card is the part of a PC that draws the picture, "
            "and increasingly the part that runs AI software. The GeForce "
            "RTX 5090 is NVIDIA's most powerful one for home PCs, on sale "
            "since January 2025, and it uses a great deal of electricity: "
            "up to 575 watts. A card gets power in two ways. A little comes "
            "through the slot it plugs into, at most 75 watts. The rest "
            "comes through a cable from the PC's power supply, and on this "
            "card that is a single plug with sixteen pins. Six of the pins "
            "bring the power in. Two small ones, called sense pins, carry "
            "no power at all. They are a message: by how they are wired "
            "at the supply's end they tell the card how much power the cable "
            "and supply can safely deliver, 600 watts at most, and the card "
            "reads that message before it draws anything. This twin follows "
            "the card from being plugged in to running a game for hours, "
            "and counts the watts it takes above that stated limit, "
            "averaged over a second, which stay at zero. It is also honest about what the message cannot "
            "say. It gives a total. It does not say whether the six power "
            "pins are sharing that total fairly, and on NVIDIA's own "
            "version of the card nothing checks."
        ),
        plain=(
            "The GeForce RTX 5090 is NVIDIA's flagship consumer graphics "
            "card: a GB202 graphics processor with 32 GB of GDDR7 memory, "
            "rated by NVIDIA at 575 W. This twin is about the card's power "
            "input, not its chip (the GPU twin draws the chip). The PCIe "
            "slot can supply at most 75 W, so nearly everything arrives "
            "through one 16-pin connector, called 12V-2x6, rated for 600 W. "
            "It has six 12 V pins, six grounds and four small sideband "
            "pins. Two of those, SENSE0 and SENSE1, are grounded or left "
            "open by the supply or in the plug, and the combination states the limit: "
            "600, 450, 300 or 150 W, or no power if neither is connected. "
            "The card reads them before it loads the cable. The twin keeps "
            "the ledger card = slot + connector on every step and counts "
            "sustained connector watts above the stated limit, a "
            "one-second average that stays at zero. It "
            "also carries a second number: how many of the six power pins "
            "the card measures individually. On NVIDIA's Founders Edition "
            "that is none, so an uneven share between pins cannot be seen "
            "by the card."
        ),
        standard=(
            "The GeForce RTX 5090 is NVIDIA's flagship consumer graphics "
            "card, on sale since January 2025: a GB202 GPU, 32 GB of GDDR7, "
            "and a total graphics power of 575 W (NVIDIA's figure). This "
            "twin draws the card, not the die, and the one idea is its "
            "power input: one connector carries the whole card. A PCIe x16 "
            "slot delivers at most 75 W, so the remaining 500 W or more "
            "arrives through a single 16-pin 12V-2x6 connector, the 2023 "
            "revision of 12VHPWR, rated for 600 W: six 12 V pins, six "
            "grounds and four sideband pins. Two sideband pins, SENSE0 and "
            "SENSE1, are strapped to ground or left open by the supply "
            "(or in the plug of a fixed cable or adapter), and "
            "the code states what the supply can deliver through it: 600, "
            "450, 300 or 150 W sustained, with a lower figure at power-up, "
            "and zero if both are open. The card reads the code before it "
            "draws connector current. The twin keeps card = slot + "
            "connector on every step and counts the sustained connector "
            "watts above the limit in force, an average over one second, "
            "which are zero throughout. The honest "
            "half is what the code does not cover. At 575 W the connector "
            "carries about 47 A, which is 7.8 A per pin on an even share "
            "against a 9.2 A rating, and the sense pins say nothing about "
            "the share. The board analyses published in 2025 describe "
            "NVIDIA's Founders Edition joining the six pins into one plane "
            "and measuring only the total, so the twin carries a second "
            "counter, pins measured individually, which is zero, and a "
            "table showing the same total shared unevenly with the first "
            "sustained counter unmoved. NVIDIA recommends a 1,000 W system supply. "
            "Related twins: GPU (the GB202 die), DellProMaxTowerT2 (the "
            "supply-side budget this connector draws on), "
            "DellAlienwareArea51 (a case built to cool a card like this) "
            "and DellThunderboltDock (another handshake that decides a "
            "wattage, there negotiated and here strapped)."
        ),
        technical=(
            "GeForce RTX 5090: GB202, 32 GB GDDR7, TGP 575 W (NVIDIA), "
            "launched January 2025. Inputs: PCIe x16 slot (75 W max) and "
            "one 12V-2x6 (600 W; 6 x 12 V, 6 x GND, SENSE0/1, "
            "CARD_PWR_STABLE, CARD_CBL_PRES#). Sense strap: GND/GND "
            "600/375 W sustained/initial, open/GND 450/225, GND/open "
            "300/150, shorted 150/100, open/open 0. Ledger: card = slot + "
            "connector = GPU + memory + regulator loss + rest; "
            "wattsDrawnAboveSensedLimit = max(0, connector - active limit) "
            "= 0 sustained (1 s average). At TGP the connector carries ~563 W (46.9 A): 7.82 A/pin "
            "even, margin 1.18 vs 9.2 A. Founders Edition merges the six "
            "12 V pins ahead of a single shunt (reported), so "
            "pinsMonitoredIndividually = 0 and sharing[] shows an "
            "unobservable imbalance. See GPU, DellProMaxTowerT2, "
            "DellAlienwareArea51, DellThunderboltDock."
        ),
        expert=(
            "RTX 5090 card power map: 75 W slot + one 600 W 12V-2x6. Sense "
            "strap sets the limit at zero load; sustained above-limit 0. 46.9 A at "
            "TGP, 7.82 A/pin even vs 9.2 A; FE observes 0 of 6 pins."
        ),
    ),
    regions=[
        CardRegion(
            id="cooler", kind="cooling", label="Cooler · every watt in leaves here as heat",
            photo=PHOTO_RTX5090_PALIT_CARD,
            x=4, y=4, w=92, h=6,
            description=L(
                standard=(
                    "The fans, fins and vapor chamber. A graphics card does no "
                    "mechanical work, so all 575 W that enters ends as heat and "
                    "has to be moved into the case air. The Founders Edition is "
                    "a two-slot card with two fans that blow through the fin "
                    "stack (as reported from NVIDIA's design material); partner "
                    "cards are usually larger. NVIDIA lists a maximum GPU "
                    "temperature of 90 °C."
                ),
                novice=(
                    "The cooler is the card's fans, its metal fins and a flat sealed "
                    "plate called a vapor chamber that spreads heat out. A graphics "
                    "card does not move anything or do any physical work, so all 575 "
                    "watts of electricity that goes in ends up as heat, and that heat "
                    "has to be pushed out into the air inside the PC's case. NVIDIA's "
                    "own version, the Founders Edition, is two slots thick and has "
                    "two fans that blow through the stack of fins, as reported from "
                    "NVIDIA's design material. Cards from other makers are usually "
                    "bigger. NVIDIA lists 90 °C as the highest temperature the "
                    "graphics chip should reach."
                ),
                expert=(
                    "Fans, fins and vapor chamber. No mechanical work, so all 575 W "
                    "in leaves as heat to the case air. Founders Edition: two slots, "
                    "two fans blowing through the fin stack (as reported). Maximum "
                    "GPU temperature 90 °C (NVIDIA)."
                ),
            ),
        ),
        CardRegion(
            id="gddr7", kind="memory", label="32 GB GDDR7",
            x=4, y=12, w=24, h=14,
            description=L(
                standard=(
                    "The card's own memory: 32 GB of GDDR7 on a 512-bit "
                    "interface (NVIDIA's figures), soldered around the GPU. Its "
                    "share of the card's power in this trace, up to about 45 W, "
                    "is illustrative."
                ),
                novice=(
                    "This is the card's own memory, separate from the PC's main "
                    "memory. It is 32 GB of a fast type called GDDR7, connected to "
                    "the graphics chip by a 512-bit-wide link; both are NVIDIA's "
                    "figures. The memory chips are soldered to the board around the "
                    "graphics chip. In this trace the memory uses up to about 45 "
                    "watts of the card's power. That number is illustrative."
                ),
                expert=(
                    "32 GB GDDR7 on a 512-bit interface (NVIDIA), soldered around the "
                    "GPU. Up to about 45 W in this trace, illustrative."
                ),
            ),
        ),
        CardRegion(
            id="gpu", kind="gpu", label="GB202 GPU · most of the 575 W",
            x=30, y=12, w=40, h=14,
            description=L(
                standard=(
                    "The graphics processor, GB202, with 21,760 CUDA cores "
                    "(NVIDIA's figure). It runs at roughly 1 V and several "
                    "hundred amps, which is why the regulators below it exist. "
                    "The GPU twin in this repo draws this die's floorplan; here "
                    "it is one block that takes most of the power. Its 420 W "
                    "share at full load is illustrative."
                ),
                novice=(
                    "This is the graphics processor itself, the chip that does the "
                    "card's work. It is called GB202 and has 21,760 CUDA cores, which "
                    "are its small processing units, by NVIDIA's count. It runs on "
                    "about 1 volt, but needs several hundred amps of current at that "
                    "voltage. That is why the voltage regulators drawn below it "
                    "exist. This repo's GPU twin draws the detailed layout of this "
                    "chip. Here it is shown as one block that takes most of the "
                    "power. Its 420-watt share at full load is illustrative."
                ),
                expert=(
                    "GB202, 21,760 CUDA cores (NVIDIA). About 1 V at several hundred "
                    "amps, hence the regulators below. The GPU twin draws its "
                    "floorplan; here it is one block, 420 W at full load "
                    "(illustrative)."
                ),
            ),
        ),
        CardRegion(
            id="outputs", kind="rest", label="Fans · display outputs",
            x=72, y=12, w=24, h=14,
            description=(
                "Everything else on the card that draws power: the fan "
                "motors, three DisplayPort 2.1b outputs and one HDMI 2.1b "
                "output (NVIDIA's list), and small controllers. About 35 W "
                "at full load in this trace, illustrative."
            ),
        ),
        CardRegion(
            id="vrm", kind="vrm", label="Voltage regulators · 12 V in, about 1 V out",
            x=4, y=28, w=66, h=7,
            description=L(
                standard=(
                    "The voltage regulator module: "
                    + term("voltage regulator module", "many small switching stages in parallel that convert the 12 V input to the GPU's core voltage and the memory's supply")
                    + ". Conversion is not free. "
                    "The trace shows about 75 W lost here as heat at full load "
                    "(illustrative), which is why the card's input power is "
                    "larger than what the chip receives. Note that the "
                    "regulators' many phases share current by design and "
                    "measurement; that balancing is downstream of the "
                    "connector and does nothing for the six input pins."
                ),
                novice=(
                    "The voltage regulator module turns the 12 volts that comes into "
                    "the card into the much lower voltages the graphics chip and the "
                    "memory need. It is made of many small converters working side by "
                    "side. Converting always wastes some power. The trace shows about "
                    "75 watts lost here as heat at full load (an illustrative "
                    "figure), which is why the card takes in more power than its chip "
                    "receives. One thing to note. The converters share the current "
                    "among themselves, by their design and by measuring it. But that "
                    "sharing happens after the plug. It does nothing for the six pins "
                    "that bring the power in."
                ),
                expert=(
                    "Parallel switching stages converting 12 V to the core and memory "
                    "rails. About 75 W lost at full load (illustrative). Phase "
                    "current sharing is downstream of the connector and does nothing "
                    "for the six input pins."
                ),
            ),
        ),
        CardRegion(
            id="controller", kind="controller", label="Power logic · reads sense",
            x=72, y=28, w=24, h=7,
            description=L(
                standard=(
                    "The card's power management logic. It wakes on slot power, "
                    "reads SENSE0 and SENSE1, and holds the card inside the "
                    "limit they state: the lower power-up figure until software "
                    "has configured the card, the sustained figure afterwards. "
                    "NVIDIA does not publish this sequence; the order shown is "
                    "the twin's reading of the specification. What this logic "
                    "can measure on the Founders Edition is the total input "
                    "current, after the six pins have been joined."
                ),
                novice=(
                    "This is the part of the card that manages its power. It wakes up "
                    "on the small amount of power from the slot. It reads the two "
                    "sense pins, SENSE0 and SENSE1. Then it keeps the card within the "
                    "limit those pins state. Until the PC's software has set the card "
                    "up, it keeps to a lower start-up figure. After that it keeps to "
                    "the figure for steady running. NVIDIA does not publish this "
                    "sequence. The order shown is how this twin reads the written "
                    "standard. On the Founders Edition, the one thing this part can "
                    "measure is the total current coming in, after the six pins have "
                    "been joined together."
                ),
                expert=(
                    "Wakes on slot power, reads SENSE0 and SENSE1, enforces the "
                    "stated limit: the power-up figure until software configures the "
                    "card, then the sustained one. Sequence unpublished; this is the "
                    "twin's reading of the specification. On the Founders Edition it "
                    "measures total input current only."
                ),
            ),
        ),
        CardRegion(
            id="input-plane", kind="merge", label="One 12 V plane · total current only",
            x=24, y=37, w=48, h=3.5,
            description=L(
                standard=(
                    "Where six pins become one. On the Founders Edition, as "
                    "the board analyses published in 2025 describe it, the six "
                    "12 V pins are joined into a single copper plane as soon as "
                    "they reach the board, and current is measured after the "
                    "join, by one shunt resistor as heise reports that "
                    "analysis. From here on the card knows the sum and has no way "
                    "to know the parts. The RTX 3090 Ti of 2022 split the pins "
                    "into three measured groups and balanced between them; some "
                    "RTX 5090 partner cards (the ASUS ROG Astral is the "
                    "reported example) fit a shunt per pin and report each "
                    "current without correcting it. Nothing is drawn between "
                    "any single pin and this plane because on this card "
                    "nothing is there."
                ),
                novice=(
                    "This is where six pins become one. On NVIDIA's Founders Edition, "
                    "according to studies of the circuit board published in 2025, the "
                    "six 12-volt pins are joined into a single sheet of copper as "
                    "soon as they reach the board. The current is measured after they "
                    "join. By heise's account of that study, a single small measuring "
                    "resistor, called a shunt, does it. From this point on, the card "
                    "knows the total current and has no way to know how much came "
                    "through each pin. Other designs differ. The RTX 3090 Ti of 2022 "
                    "divided the pins into three groups, measured each, and balanced "
                    "between them. Some RTX 5090 cards from other makers (the ASUS "
                    "ROG Astral is the reported example) put a shunt on every pin and "
                    "report each current, though they do not correct it. Nothing is "
                    "drawn between any single pin and this sheet, because on this "
                    "card nothing is there."
                ),
                expert=(
                    "Six pins merge into one copper plane at the board edge and "
                    "current is measured after the join, by one shunt per heise's "
                    "account. The card knows the sum only. Contrast the RTX 3090 Ti's "
                    "three balanced groups and partner cards with per-pin shunts that "
                    "report without correcting (ASUS ROG Astral)."
                ),
            ),
        ),
        CardRegion(
            id="pcie-slot", kind="slot", label="Slot",
            x=12, y=37, w=6, h=10,
            description=L(
                standard=(
                    "The PCIe x16 slot's own power pins. The card specification "
                    "allows a card to take at most 75 W here. The RTX 5090 "
                    "takes far less than that at load, about 12 W in this trace "
                    "(illustrative; KitGuru measured 13 W on a partner card). "
                    "It is drawn one eighth as "
                    "wide as the six-pin span because 75 W is one eighth of "
                    "600 W."
                ),
                novice=(
                    "These are the power contacts in the slot on the motherboard that "
                    "the card plugs into. The rules for cards let a card take at most "
                    "75 watts here. The RTX 5090 takes far less than that when "
                    "working hard: about 12 watts in this trace. That figure is "
                    "illustrative; KitGuru measured 13 watts on a card from another "
                    "maker. The slot is drawn one eighth as wide as the six power "
                    "pins because 75 watts is one eighth of 600 watts."
                ),
                expert=(
                    "Slot power, 75 W maximum by specification. About 12 W at load "
                    "here (illustrative; KitGuru measured 13 W on a partner card). "
                    "Drawn at one eighth of the six-pin span, as 75 W is to 600 W."
                ),
            ),
        ),
        *_pins(),
        CardRegion(
            id="sense0", kind="sense", label="SENSE0",
            photo=PHOTO_RTX5090_SOCKET,
            x=76, y=43.4, w=7, h=3.6,
            description=L(
                standard=(
                    "The first of two sense pins. It carries no power. At the "
                    "supply, or inside the plug of a fixed cable or adapter, it "
                    "is either tied to ground or left open, and "
                    "together with SENSE1 that states the limit. In 12V-2x6 the "
                    "sense pins are 1.25 mm shorter than in the earlier "
                    "12VHPWR connector, so they are the last to make contact, "
                    "and it is drawn shorter than the power pins for that "
                    "reason."
                ),
                novice=(
                    "This is the first of the two sense pins. It carries no power. It "
                    "is part of a simple signal. At the power supply, or inside the "
                    "plug if the cable or adapter is fixed, this pin is either "
                    "connected to ground or left unconnected. Together with the other "
                    "sense pin, SENSE1, that tells the card how much power it may "
                    "take. In the current plug, 12V-2x6, the sense pins are 1.25 mm "
                    "shorter than in the earlier 12VHPWR plug. So they are the last "
                    "pins to touch as the plug goes in. That is why this pin is drawn "
                    "shorter than the power pins."
                ),
                expert=(
                    "First of two sense pins; no power. Grounded or open at the "
                    "supply or in a fixed plug, and with SENSE1 it encodes the limit. "
                    "1.25 mm shorter in 12V-2x6 than in 12VHPWR, so last to mate, and "
                    "drawn short for that reason."
                ),
            ),
        ),
        CardRegion(
            id="sense1", kind="sense", label="SENSE1",
            x=86, y=43.4, w=7, h=3.6,
            description=L(
                standard=(
                    "The second sense pin. Both grounded means 600 W "
                    "sustained; SENSE0 open and SENSE1 grounded, 450 W; SENSE0 "
                    "grounded and SENSE1 open, 300 W; the two shorted to each "
                    "other, 150 W; both open, no power. The two remaining "
                    "sideband pins, CARD_PWR_STABLE and CARD_CBL_PRES#, are "
                    "status signals and are not drawn."
                ),
                novice=(
                    "This is the second sense pin. The two pins together make a code "
                    "that tells the card its power limit. Both connected to ground "
                    "means 600 watts for steady running. SENSE0 unconnected and "
                    "SENSE1 grounded means 450 watts. SENSE0 grounded and SENSE1 "
                    "unconnected means 300 watts. The two connected to each other "
                    "means 150 watts. Both unconnected means no power at all. The "
                    "plug has two more small signal pins, called CARD_PWR_STABLE and "
                    "CARD_CBL_PRES#. They report status and are not drawn."
                ),
                expert=(
                    "Both grounded: 600 W sustained. SENSE0 open, SENSE1 grounded: "
                    "450 W. SENSE0 grounded, SENSE1 open: 300 W. Shorted together: "
                    "150 W. Both open: none. CARD_PWR_STABLE and CARD_CBL_PRES# are "
                    "status sidebands, not drawn."
                ),
            ),
        ),
        CardRegion(
            id="board", kind="board", label="Motherboard",
            x=4, y=49, w=16, h=4,
            description=(
                "The motherboard, which powers the slot from the same "
                "supply. It is the card's small feed and the one that wakes "
                "the card's logic first."
            ),
        ),
        CardRegion(
            id="cable", kind="cable",
            photo=PHOTO_PLUG_16_PIN,
            label="12V-2x6 cable · 6 × 12 V, 6 × ground, 4 sideband",
            x=24, y=49, w=72, h=5,
            description=L(
                standard=(
                    "The one cable. NVIDIA lists two forms: a single 600 W "
                    "cable from a supply with a native 16-pin output, or the "
                    "adapter in the box that joins four 8-pin leads. Either "
                    "way the card end is one 16-pin plug. The sense code is "
                    "set by this cable (or by the supply behind it), so the "
                    "limit the card reads is a property of the cable. The "
                    "condition of its six power contacts is not something the "
                    "sense pins report."
                ),
                novice=(
                    "This is the one cable that brings the card nearly all of its "
                    "power. NVIDIA lists two kinds. One is a single 600-watt cable "
                    "from a power supply that has its own 16-pin output. The other is "
                    "the adapter in the box, which joins four older 8-pin leads. "
                    "Either way, the end that goes into the card is one 16-pin plug. "
                    "The signal on the sense pins is set by this cable, or by the "
                    "power supply behind it. So the limit the card reads is really a "
                    "fact about the cable. What the sense pins do not report is the "
                    "condition of the cable's six power contacts."
                ),
                expert=(
                    "Either a native 600 W cable or the boxed four-lead adapter; one "
                    "16-pin plug at the card. The sense code is set by the cable or "
                    "the supply behind it, so the limit is a property of the cable. "
                    "Contact condition is not reported."
                ),
            ),
        ),
        CardRegion(
            id="psu", kind="supply", label="Power supply · NVIDIA recommends 1,000 W for the system",
            x=4, y=55, w=92, h=5,
            description=L(
                standard=(
                    "The PC's power supply. NVIDIA's page gives a required "
                    "system power of 1,000 W, based on a PC with a Ryzen 9 "
                    "9950X, and recommends a supply built to the PCIe CEM 5.1 "
                    "specification. The DellProMaxTowerT2 twin keeps the "
                    "supply-side ledger, where a 600 W card is one term in a "
                    "sum; this twin keeps the card-side one."
                ),
                novice=(
                    "This is the PC's power supply, the box that turns mains "
                    "electricity into the kind the parts use. NVIDIA's page says the "
                    "whole system needs a 1,000-watt supply, a figure based on a PC "
                    "with a Ryzen 9 9950X processor. It also recommends a supply "
                    "built to the PCIe CEM 5.1 standard. This repo's "
                    "DellProMaxTowerT2 twin keeps the accounts from the supply's "
                    "side, where a 600-watt card is one item in a sum. This twin "
                    "keeps the accounts from the card's side."
                ),
                expert=(
                    "NVIDIA: 1,000 W required system power, based on a Ryzen 9 9950X "
                    "build, and a PCIe CEM 5.1 supply. DellProMaxTowerT2 keeps the "
                    "supply-side ledger; this twin keeps the card-side one."
                ),
            ),
        ),
    ],
    stats=[
        Stat(label="Product", value="NVIDIA GeForce RTX 5090 (Founders Edition drawn)"),
        Stat(label="Status", value="On sale since January 2025; product page live in November 2026"),
        Stat(label="Total graphics power", value=f"{CARD_TGP_W} W (NVIDIA)"),
        Stat(label="Required system power", value="1,000 W, based on a Ryzen 9 9950X system (NVIDIA)"),
        Stat(label="Power connectors", value="4× PCIe 8-pin cables (adapter in box) or 1× 600 W PCIe Gen 5 cable (NVIDIA)"),
        Stat(label="Slot limit", value=f"{SLOT_LIMIT_W} W (PCIe card specification)"),
        Stat(label="Connector limit", value=f"{CONNECTOR_LIMIT_W} W sustained with both sense pins grounded; 375 W at power-up"),
        Stat(label="Other sense codes", value="450 W, 300 W, 150 W; both open, 0 W"),
        Stat(label="Connector at full power", value=f"{CARD_TGP_W} − {SLOT_AT_FULL_W} = {FULL_CONNECTOR_W} W, 46.92 A (the {SLOT_AT_FULL_W} W slot share is illustrative)"),
        Stat(label="Per 12 V pin", value=f"7.82 A on an even share; rated {PIN_RATING_A} A (Intel ATX 3.1 design guide)"),
        Stat(label="Pins measured individually", value=f"{PINS_MONITORED_INDIVIDUALLY} of {POWER_PINS} on the Founders Edition: one shunt after the six pins join (as reported by board analyses)"),
        Stat(label="GPU and memory", value="GB202, 21,760 CUDA cores; 32 GB GDDR7 (NVIDIA)"),
        Stat(label="Card size", value="304 × 137 mm, 2-slot (NVIDIA, Founders Edition)"),
    ],
    photo=CARD_ILLO,
    sources=[
        SourceLink(
            label="NVIDIA — GeForce RTX 5090 product page: 575 W, 1,000 W system power, connectors, size (opened)",
            url="https://www.nvidia.com/en-us/geforce/graphics-cards/50-series/rtx-5090/",
        ),
        SourceLink(
            label="Intel — ATX Version 3 Multi Rail Desktop Platform Power Supply Design Guide, rev. 2.1a (ATX 3.1), November 2023: Table 3-6 sense-pin limits, 9.2 A per power pin, 75 W slot and 600 W connector, 7.0 A per 8-pin contact (opened 2026-11-25; reproduces PCIe CEM 5.1, which is not public and was not read)",
            url="https://cdrdv2-public.intel.com/336521/336521_Rev2p1a.pdf",
        ),
        SourceLink(
            label="HWBusters — 12VHPWR and 12V-2x6 compatibility: pin lengths in millimetres (opened; second-hand for PCIe CEM 5.1)",
            url="https://hwbusters.com/gpu/will-my-atx-v3-0-psu-or-my-gpu-be-compatible-with-12v-2x6-do-i-need-a-new-cable-psu-gpu-everything-you-need-to-know/",
        ),
        SourceLink(
            label="Hackaday — current balancing with multi-wire power inputs: der8auer's measurement, the 3090 Ti's shunts; it quotes 9.5 A per pin where Intel's guide says 9.2 A (opened)",
            url="https://hackaday.com/2025/02/24/the-importance-of-current-balancing-with-multi-wire-power-inputs",
        ),
        SourceLink(
            label="Overclocking.com — RTX 5090 Founders Edition review, power: 558.99 W average in Cyberpunk 2077 at 4K (opened)",
            url="https://en.overclocking.com/review-nvidia-rtx-5090-founders-edition/12/",
        ),
        SourceLink(
            label="ComputerBase — RTX 5090 on three 8-pin leads: Asus ROG Astral and Zotac Solid capped at 450 W, 5 percent slower at UHD, no start on two leads (opened 2026-11-25, in German)",
            url="https://www.computerbase.de/news/grafikkarten/rtx-5090-an-zu-wenig-kabeln-nur-3x8-pin-pcie-geht-aber-bei-450-watt-tdp-ist-dann-schluss.91265/",
        ),
        SourceLink(
            label="heise online — the Founders Edition's single shunt after the six pins join, 9.2 A per wire, the Astral's six shunts (opened 2026-11-25)",
            url="https://heise.de/-10279963",
        ),
        SourceLink(
            label="PCGamesN — der8auer's test: over 20 A on one wire, 153 °C at the supply end and 90 °C at the card after about four minutes (opened 2026-11-25)",
            url="https://www.pcgamesn.com/nvidia/cable-temperature",
        ),
        SourceLink(
            label="Igor's Lab — RTX 5090 Founders Edition review, power page: peaks up to 900 W at 10 µs resolution (opened 2026-11-25, in German; the binned 901 W under 1 ms figure is in its charts and was read via SlashGear)",
            url="https://www.igorslab.de/nvidia-geforce-rtx-5090-founders-edition-im-test-das-600-watt-kraftpaket-im-gaming-und-labortest/14/",
        ),
        SourceLink(
            label="SlashGear — Igor's Lab's RTX 5090 figures: 738 W for up to 10 ms, 901.1 W under 1 ms (opened 2026-12-12)",
            url="https://www.slashgear.com/1902896/rtx-5090-how-much-power-can-pull-nvidia-geforce-gpu",
        ),
        SourceLink(
            label="KitGuru — Palit RTX 5090 GameRock review: 13 W through the slot, about 607 W through the cable, 7.5 to 8.6 A per 12 V wire (opened 2026-11-25)",
            url="https://www.kitguru.net/components/graphic-cards/dominic-moass/palit-rtx-5090-gamerock-review/all/1/",
        ),
        SourceLink(
            label="TechPowerUp — RTX 5090 runs on a 3× 8-pin adapter at 450 W, citing ComputerBase (still not opened: 403 on 2026-11-25; superseded by ComputerBase's own article above)",
            url="https://techpowerup.com/332019/nvidia-geforce-rtx-5090-runs-on-3x8-pin-pci-power-adapter-rtx-5080-not-booting-on-2x8-pin-configuration",
        ),
        SourceLink(
            label="Tom's Hardware — RTX 5090 cable at 150 °C, uneven current distribution (article body still not retrievable on 2026-11-25; headline only)",
            url="https://www.tomshardware.com/pc-components/gpus/rtx-5090-cable-overheats-to-150-degrees-celsius-uneven-current-distribution-likely-the-culprit",
        ),
        SourceLink(
            label="LanOC — RTX 5090 Founders Edition review, power: 613 W average and 648 W peak across its tests, slot included (opened 2026-11-25)",
            url="https://lanoc.org/review/video-cards/nvidia-rtx-5090-founders-edition?start=8",
        ),
        SourceLink(
            label="Tom's Hardware — the Founders Edition's main board: 30-phase power delivery, three-piece PCB (opened 2026-11-25)",
            url="https://www.tomshardware.com/pc-components/gpus/nvidia-shows-off-geforce-rtx-5090-fe-pcb-30-phases-of-stable-575w-power",
        ),
    ],
)


# The trace page's landing prose, leveled like everything else.
POWER_INTRO_TITLE = L(
    novice="One plug powers this whole graphics card, and two small pins tell the card how much it may take",
    plain="One connector, one stated limit: the card reads the sense pins before it draws",
    standard="One connector carries the card: slot + connector against a limit the sense pins state first",
    technical="RTX 5090 input ledger: sense strap read at zero load, boot under 375 W, 575 W held under 600 W",
    expert="RTX 5090 12V-2x6 sense and load trace",
)

POWER_INTRO = L(
    novice=(
        "This graphics card can use 575 watts, and the slot it sits in can "
        "give it only a small part of that. Nearly all of it comes through "
        "one cable. Watch the card being plugged in, the PC starting, and a "
        "game running for hours. Before the card takes anything through the "
        "cable, it reads two small pins in the plug that say how much the "
        "cable can deliver: 600 watts here. From then on the story adds up "
        "what comes through the slot and what comes through the cable, and "
        "counts any sustained watts above the limit, averaged over a "
        "second. There are none. Then look at the "
        "second table. The limit is about the total. Six pins share that "
        "total, and this card cannot see how they share it."
    ),
    plain=(
        "The trace seats an RTX 5090, connects its one 12V-2x6 cable, "
        "powers the PC on, and runs a game for hours. The card reads "
        "SENSE0 and SENSE1 before loading the cable: both grounded, so "
        "600 W sustained and 375 W during power-up. Each step then shows "
        "the ledger: slot plus connector is the card's power, the limit "
        "minus the connector's share is headroom, and connector watts "
        "above the limit, a sustained figure, stay at zero. The first table lists every sense "
        "code and what it would mean for this card. The second divides the "
        "same full-load current between the six power pins evenly and "
        "unevenly; the total and the sustained counter are the same in both rows, and "
        "the card cannot tell them apart."
    ),
    standard=(
        "A graphics card is fed twice, and on the RTX 5090 one of the two "
        "feeds does nearly all the work: the slot gives about 12 W of the "
        "575 W and a single 16-pin 12V-2x6 connector gives the rest. This "
        "trace follows the card from seated to hours at full power and "
        "keeps one ledger on every step: card = slot + connector, headroom "
        "= limit in force minus connector, and a counter of sustained "
        "connector watts above that limit, which is zero throughout. The limit comes "
        "from two sense pins the card reads before it draws connector "
        "current. The sense table repeats the arithmetic for the other "
        "codes, including a card that ignores them. The sharing table is "
        "the honest half: the same 46.92 A divided evenly and unevenly "
        "between six pins rated 9.2 A, with the sustained counter unmoved, because "
        "the sense pins bound a total and the Founders Edition measures no "
        "pin individually. NVIDIA's 575 W, the specification's limits and "
        "the pin rating are published; the slot share, per-part "
        "watts, contact resistances, start-up order and timings are "
        "illustrative."
    ),
    technical=(
        "GND/GND strap, 600 W cable. Ten steps: seated, cabled (sense "
        "last-mate), rails up (slot only), sense sampled at zero connector "
        "current, boot under the 375 W initial limit, driver up (600 W), "
        "ramp, 575 W = 12 slot + 563 connector (46.92 A, 7.82 A/pin even, "
        "margin 1.18), the same held ~3 h (max dwell), done. "
        "wattsDrawnAboveSensedLimit = 0 (sustained) and card = slot + connector on "
        "every step. senseTable[] repeats it per code; sharing[] is a "
        "current divider at the same total."
    ),
    expert=(
        "Seat, cable, strap read at zero load, boot under 375 W, 563 W on "
        "a 600 W connector for hours: sustained above 0. Sharing table: same total, "
        "two pins at 19.85 A, invisible to the FE."
    ),
)
