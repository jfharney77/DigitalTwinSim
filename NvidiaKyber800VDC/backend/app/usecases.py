"""Use-case build sheets for the NVIDIA 800 VDC / Kyber twin: backend data.
Every ``category_id``/``option_id`` must resolve against catalog.py
(enforced in tests/test_catalog.py). None of these is a named customer
deployment. The first follows a product step NVIDIA and TrendForce both
describe, so its shape is sourced and its quantities are representative;
the other two are representative throughout. Quantities and outcomes are
illustrative."""

from __future__ import annotations

from .leveling import L
from .models import Stat, UseCase, UseCaseItem

USE_CASES: list[UseCase] = [
    UseCase(
        id="power-rack-in-an-ac-hall",
        title="An 800 V power rack in an existing AC hall",
        summary=(
            "Sourced product step, representative site: an operator adds "
            "NVIDIA's 800 VDC power rack beside new compute racks without "
            "changing the building's electrical system."
        ),
        narrative=[
            (
                L(
                    standard=(
                        "NVIDIA's August 2026 post describes the first step toward "
                        "800 V DC as an MGX-compatible power rack, due in the second half of "
                        "2026 (its white paper says production starts in the third "
                        "quarter), designed to fit existing AC "
                        "facilities and deliver 800 V DC to compute racks in the "
                        "row. TrendForce reported it as an optional configuration "
                        "for Vera Rubin with shipments expected in the third "
                        "quarter of 2026. An operator with a conventional hall "
                        "takes this step to get racks that accept DC now, ahead of "
                        "the heavier Rubin Ultra generation."
                    ),
                    novice=(
                        "NVIDIA's August 2026 post describes the first "
                        "step toward 800 V DC. It is a power rack: a rack "
                        "filled with rectifiers, the machines that turn "
                        "AC into DC. It follows MGX, NVIDIA's standard "
                        "design for racks. It is due in the second half "
                        "of 2026, and NVIDIA's white paper says "
                        "production starts in the third quarter. It is "
                        "made to fit into existing buildings that run on "
                        "AC, and it supplies 800 V DC to the racks of "
                        "computers standing beside it in the row. "
                        "TrendForce reported that it would be an optional "
                        "extra for NVIDIA's Vera Rubin systems, with "
                        "deliveries expected in the third quarter of "
                        "2026. Why would the operator of an ordinary hall "
                        "take this step? To have racks that accept DC "
                        "now, before the next and more power-hungry "
                        "generation, Rubin Ultra, arrives."
                    ),
                    expert=(
                        "The first step (NVIDIA, August 2026): an "
                        "MGX-compatible 800 VDC power rack, due in the "
                        "second half of 2026 (production from Q3 per the "
                        "white paper), fitting existing AC facilities and "
                        "feeding compute racks in the row. TrendForce: "
                        "optional for Vera Rubin, shipments expected Q3 "
                        "2026. An operator takes it to have DC-input "
                        "racks ahead of Rubin Ultra."
                    ),
                )
            ),
            (
                L(
                    standard=(
                        "On this twin's map the rectifier block moves from the "
                        "perimeter to the row. The compute rack is not yet the rack the map draws. "
                        "NVIDIA's 2026 white paper says racks at this step take 800 "
                        "V DC into a DC/DC power shelf that makes 54 V for the "
                        "existing busbar, so a shelf and the thick busbar are still "
                        "there. What has left the rack is the AC: the count of "
                        "AC-to-DC conversions inside it is zero. Everything "
                        "upstream is unchanged too. The building's transformer and "
                        "UPS still stand between the grid and the power rack, so "
                        "the conversion count upstream is the conventional one, "
                        "and the end-to-end efficiency gain NVIDIA claims for the "
                        "native design should not be expected in full. The site "
                        "and the quantities below are representative, not a "
                        "published deployment."
                    ),
                    novice=(
                        "On this twin's map, the rectifier block moves "
                        "from the edge of the site into the row. The rack "
                        "of computers is not yet the one the map draws. "
                        "NVIDIA's 2026 white paper says that at this step "
                        "a rack takes in 800 V DC and passes it to a "
                        "shelf of converters, which make 54 V for the "
                        "busbar the rack already has. So a shelf, and the "
                        "thick metal bar, are still there. What has left "
                        "the rack is the AC. The number of places inside "
                        "the rack where AC is turned into DC is now zero. "
                        "Nothing ahead of the power rack has changed, "
                        "though. The building's transformer and its UPS, "
                        "the backup power unit, still stand between the "
                        "grid and the power rack. The number of "
                        "conversions before the power reaches the row is "
                        "the usual one. So nobody should expect the full "
                        "gain in efficiency that NVIDIA claims for a "
                        "design built for 800 V from the start. The site "
                        "and the quantities listed below are typical "
                        "examples. They do not describe a real "
                        "installation that has been published."
                    ),
                    expert=(
                        "The rectifier block moves from perimeter to row. "
                        "The compute rack is not yet the one drawn: per "
                        "the 2026 white paper it takes 800 V DC into a "
                        "DC/DC shelf making 54 V for the existing busbar, "
                        "so shelf and thick busbar remain. What has left "
                        "is AC: zero AC-to-DC conversions in the rack. "
                        "Upstream is unchanged (transformer, UPS), so the "
                        "native design's end-to-end gain should not be "
                        "expected in full. Site and quantities are "
                        "representative."
                    ),
                )
            ),
        ],
        config=[
            UseCaseItem(
                category_id="deployment-stage", option_id="power-rack-hybrid", qty=1,
                rationale="One power rack per one or two compute racks (NVIDIA's white paper shows both; TrendForce says the same for Rubin Ultra).",
            ),
            UseCaseItem(
                category_id="compute-rack", option_id="vera-rubin-800v-option", qty=2,
                rationale="Two compute racks on the power rack (illustrative).",
            ),
            UseCaseItem(
                category_id="dc-protection", option_id="mccb", qty=2,
                rationale="A protected 800 V tap per compute rack; NVIDIA expects MCCBs in the first systems (quantity illustrative).",
            ),
            UseCaseItem(
                category_id="point-of-load", option_id="dcdc-shelf-800-to-54", qty=2,
                rationale="Counted per rack: a shelf of six 15 kW supplies making 54 V (NVIDIA's white paper).",
            ),
        ],
        outcomes=[
            Stat(label="AC-to-DC conversions in the compute rack", value="0"),
            Stat(label="Building electrical changes", value="None required (NVIDIA)"),
            Stat(label="Power shelf in the compute rack", value="Still present, as DC/DC: 800 V to 54 V (NVIDIA's white paper)"),
            Stat(label="Upstream transformer and UPS", value="Still present at this step"),
            Stat(label="Timing", value="2H 2026, production from Q3 (NVIDIA); 3Q26 shipments expected (TrendForce)"),
        ],
    ),
    UseCase(
        id="megawatt-row-on-a-busway",
        title="A row of megawatt-class racks on one busway",
        summary=(
            "Representative: a row of Kyber-class racks fed from a row "
            "power center, where the 54 V busbar stops being buildable."
        ),
        narrative=[
            (
                L(
                    standard=(
                        "At a few hundred kilowatts per rack a 54 V busbar is "
                        "heavy but possible. At a megawatt it is about 18,500 A, "
                        "and NVIDIA says the power shelves alone would take up to "
                        "64 U of rack height. An operator planning Kyber-class "
                        "racks therefore has no 54 V option to compare prices "
                        "with; the question is only how the 800 V DC reaches the "
                        "rack. The row power center NVIDIA dates to 2027 answers "
                        "it with one conversion unit and an overhead busway rated "
                        "for up to 2 MW per row."
                    ),
                    novice=(
                        "When a rack draws a few hundred kilowatts, a 54 "
                        "V busbar, the metal bar that carries the power, "
                        "is heavy but it can be built. At a megawatt the "
                        "current is about 18,500 A. NVIDIA says the "
                        "shelves of power supplies alone would then fill "
                        "up to 64 U of the rack's height, which leaves no "
                        "room for the computers. So an operator who is "
                        "planning racks of Kyber's class has no 54 V "
                        "design to compare prices with. The only question "
                        "left is how the 800 V DC gets to the rack. The "
                        "row power center, which NVIDIA dates to 2027, is "
                        "one answer. It has a single conversion unit for "
                        "the row and an overhead busway that can carry up "
                        "to 2 MW for that row."
                    ),
                    expert=(
                        "At a few hundred kilowatts a 54 V busbar is "
                        "heavy but possible. At a megawatt it is about "
                        "18,500 A and the shelves alone take up to 64 U "
                        "(NVIDIA). For Kyber-class racks there is no 54 V "
                        "option to price; the question is how 800 V "
                        "reaches the rack. The 2027 row power center: one "
                        "conversion unit, an overhead busway for up to 2 "
                        "MW per row."
                    ),
                )
            ),
            (
                L(
                    standard=(
                        "Two megawatt racks on that busway draw 2,500 A between "
                        "them at 800 V. The same two megawatts at 54 V would be "
                        "about 37,000 A. This is the trace's signature step at "
                        "row scale. The schedule is the uncertainty: NVIDIA tied "
                        "volume 800 VDC to Kyber in 2027, and reports in July "
                        "2026 said Kyber had slipped to 2028 while NVIDIA said "
                        "its roadmap was intact. This scenario is representative."
                    ),
                    novice=(
                        "Put two racks of one megawatt each on that "
                        "busway. At 800 V the two of them draw 2,500 A "
                        "together. At 54 V the same two megawatts would "
                        "need about 37,000 A. This is the signature step "
                        "of the trace again, at the size of a whole row. "
                        "What is uncertain is the timing. NVIDIA tied the "
                        "start of large-scale 800 V DC to its Kyber rack "
                        "in 2027. Reports in July 2026 said Kyber had "
                        "slipped to 2028, and NVIDIA's answer was that "
                        "its roadmap was intact. This scenario is a "
                        "typical example and not a real site."
                    ),
                    expert=(
                        "Two megawatt racks draw 2,500 A at 800 V against "
                        "about 37,000 A at 54 V: the signature step at "
                        "row scale. The uncertainty is schedule: volume "
                        "800 VDC was tied to Kyber in 2027, July 2026 "
                        "reports put Kyber in 2028, and NVIDIA said its "
                        "roadmap was intact. Representative."
                    ),
                )
            ),
        ],
        config=[
            UseCaseItem(
                category_id="deployment-stage", option_id="row-power-center", qty=1,
                rationale="One row power center, up to 2 MW per row (NVIDIA).",
            ),
            UseCaseItem(
                category_id="row-distribution", option_id="busway-800", qty=1,
                rationale="One overhead busway for the row.",
            ),
            UseCaseItem(
                category_id="compute-rack", option_id="kyber", qty=2,
                rationale="Two racks at this twin's 1 MW each fill the 2 MW row (illustrative).",
            ),
            UseCaseItem(
                category_id="rack-busbar", option_id="busbar-800v", qty=2,
                rationale="1,250 A per rack at full load.",
            ),
            UseCaseItem(
                category_id="energy-storage", option_id="supercapacitors", qty=1,
                rationale="Row-level buffering for the 30% to 100% load swing (sizes unpublished).",
            ),
            UseCaseItem(
                category_id="dc-protection", option_id="solid-state-breaker", qty=2,
                rationale="One per rack tap (illustrative).",
            ),
        ],
        outcomes=[
            Stat(label="Row current at 2 MW", value="2,500 A at 800 V; about 37,037 A at 54 V"),
            Stat(label="Busbar copper per rack", value="About 15 kg against about 221 kg (illustrative sizing)"),
            Stat(label="Rack space for power shelves", value="None; up to 64 U at 54 V (NVIDIA)"),
            Stat(label="Timing", value="2027 per NVIDIA, as soon as Q3; Kyber 2028 per reports"),
        ],
    ),
    UseCase(
        id="greenfield-dc-campus",
        title="A new campus built DC from the perimeter",
        summary=(
            "Representative: a greenfield AI campus that converts "
            "medium-voltage AC to 800 V DC once and never builds the AC "
            "distribution."
        ),
        narrative=[
            (
                L(
                    standard=(
                        "A new campus has no AC hall to preserve, so it can build "
                        "the native design the map draws: medium-voltage AC "
                        "converted once at the perimeter, 800 V DC everywhere "
                        "inside. The conventional transformer, the "
                        "double-conversion UPS and every in-rack power shelf are "
                        "never bought. In this twin's ledger that is three "
                        "conversions between grid and silicon where the "
                        "conventional path has five. NVIDIA's claims for the "
                        "result are up to 5% better end-to-end efficiency than "
                        "54 V systems, up to 70% lower maintenance cost from "
                        "fewer power supplies, and up to 30% lower total cost of "
                        "ownership. They are NVIDIA's projections."
                    ),
                    novice=(
                        "A site built from scratch has no existing AC "
                        "hall that has to be kept. So it can be built the "
                        "way the map is drawn. Medium-voltage AC from the "
                        "grid is turned into DC once, at the edge of the "
                        "site, and everything inside runs on 800 V DC. "
                        "The usual transformer is never bought. Nor is "
                        "the double-conversion UPS, the backup unit that "
                        "turns power into DC and back into AC. Nor are "
                        "the shelves of power supplies in every rack. In "
                        "this twin's ledger, the power is converted three "
                        "times between the grid and the chip. On the "
                        "usual path it is converted five times. NVIDIA "
                        "makes three claims for the result. Efficiency "
                        "from end to end is up to 5% better than with 54 "
                        "V systems. Maintenance costs up to 70% less, "
                        "because there are fewer power supplies. And the "
                        "total cost of owning the site is up to 30% "
                        "lower. These are NVIDIA's own forecasts."
                    ),
                    expert=(
                        "A greenfield campus can build the native design: "
                        "MV AC converted once at the perimeter, 800 V DC "
                        "inside, with no conventional transformer, "
                        "double-conversion UPS or in-rack shelves. Three "
                        "conversions grid to silicon against five. NVIDIA "
                        "projects up to 5% better end-to-end efficiency "
                        "than 54 V, up to 70% lower maintenance cost and "
                        "up to 30% lower TCO."
                    ),
                )
            ),
            (
                L(
                    standard=(
                        "At a gigawatt the copper argument becomes a supply "
                        "argument: NVIDIA's figure is up to 200,000 kg of busbar "
                        "copper for a gigawatt at 54 V. The costs sit on the "
                        "other side of the map. An 800 V DC building needs DC "
                        "protection that is still maturing, electricians trained "
                        "for it, and codes and standards that NVIDIA itself lists "
                        "as open challenges. NVIDIA gives the power block no date, and its white paper "
                        "expects the form that converts medium voltage directly "
                        "toward 2029. This scenario is representative, and the "
                        "ledger's efficiencies are illustrative."
                    ),
                    novice=(
                        "At the size of a gigawatt, the argument about "
                        "copper turns into an argument about whether "
                        "enough copper can be had. NVIDIA's figure is up "
                        "to 200,000 kg of copper busbar for one gigawatt "
                        "at 54 V. The costs of the new design are found "
                        "on the other side of the map. A building that "
                        "runs on 800 V DC needs protection equipment for "
                        "DC, and that equipment is still maturing. It "
                        "needs electricians who have been trained for it. "
                        "And it needs building codes and standards, which "
                        "NVIDIA itself lists as challenges still to be "
                        "solved. NVIDIA gives no date for the power "
                        "block. Its white paper expects the kind that "
                        "converts medium voltage directly toward 2029. "
                        "This scenario is a typical example, and the "
                        "efficiencies in the ledger are example figures."
                    ),
                    expert=(
                        "At a gigawatt copper becomes a supply question: "
                        "up to 200,000 kg of busbar at 54 V (NVIDIA). The "
                        "costs sit on the other side: maturing DC "
                        "protection, trained electricians, and codes and "
                        "standards NVIDIA lists as open. The power block "
                        "is undated; direct MV conversion is expected "
                        "toward 2029. Representative scenario, "
                        "illustrative ledger efficiencies."
                    ),
                )
            ),
        ],
        config=[
            UseCaseItem(
                category_id="deployment-stage", option_id="dc-power-block", qty=1,
                rationale="The native design: one conversion at the facility edge.",
            ),
            UseCaseItem(
                category_id="grid-conversion", option_id="solid-state-transformer", qty=4,
                rationale="Illustrative count; NVIDIA's white paper gives up to 7.5 MVA per unit, the OCP specification 5 or 10 MW.",
            ),
            UseCaseItem(
                category_id="energy-storage", option_id="batteries", qty=1,
                rationale="Facility-level storage on the DC bus, replacing the UPS (size unpublished).",
            ),
            UseCaseItem(
                category_id="dc-protection", option_id="insulation-monitoring", qty=1,
                rationale="Continuous insulation measurement on a floating or high-resistance-earthed bus, two of the earthing options NVIDIA's white paper is weighing.",
            ),
            UseCaseItem(
                category_id="standards", option_id="ocp-800vdc", qty=1,
                rationale="Multi-vendor hardware built to the OCP interfaces.",
            ),
            UseCaseItem(
                category_id="power-semiconductors", option_id="sic-gan-devices", qty=1,
                rationale="Counted once; the devices are inside every converter.",
            ),
        ],
        outcomes=[
            Stat(label="Conversions, grid to silicon", value="3 against 5 (this twin's stage tables)"),
            Stat(label="End-to-end efficiency", value="Up to 5% better than 54 V (NVIDIA's claim); 87.9% vs 83.6% in the illustrative ledger"),
            Stat(label="Busbar copper at 1 GW on 54 V", value="Up to 200,000 kg (NVIDIA's claim)"),
            Stat(label="Open items", value="DC protection, standards, workforce training (NVIDIA)"),
        ],
    ),
]
