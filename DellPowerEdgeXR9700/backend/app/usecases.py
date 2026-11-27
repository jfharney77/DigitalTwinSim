"""Use-case build sheets for the XR9700 twin: backend data. Every
``category_id``/``option_id`` must resolve against catalog.py (enforced in
tests/test_catalog.py). All three are representative: no customer
deployment of the XR9700 is named in the sources this twin opened.
Quantities and outcomes are illustrative."""

from __future__ import annotations

from .models import Stat, UseCase, UseCaseItem


def _base(platform_note: str) -> list[UseCaseItem]:
    return [
        UseCaseItem(
            category_id="platform", option_id="xr9700", qty=1,
            rationale=platform_note,
        ),
        UseCaseItem(
            category_id="enclosure", option_id="ip66-gr3108-class4", qty=1,
            rationale="The seal is the reason the box can stand in the open.",
        ),
        UseCaseItem(
            category_id="cooling", option_id="closed-loop-liquid", qty=1,
            rationale="Heat leaves through the outer exchanger; no outside air through the box.",
        ),
        UseCaseItem(
            category_id="processor", option_id="xeon6-soc-vran-boost", qty=1,
            rationale="Baseband processing with the error-correction accelerator built in.",
        ),
        UseCaseItem(
            category_id="software", option_id="cloud-ran-stack", qty=1,
            rationale="The same radio software the operator runs on its sheltered sites.",
        ),
        UseCaseItem(
            category_id="management", option_id="idrac-ztp", qty=1,
            rationale="Configured from the network; no laptop at the top of a ladder.",
        ),
    ]


USE_CASES: list[UseCase] = [
    UseCase(
        id="street-pole-densification",
        title="Adding capacity on a street with no room for a cabinet",
        summary=(
            "Representative: a city operator puts baseband on the pole "
            "itself because there is nowhere on the pavement to put it."
        ),
        narrative=[
            (
                "A mobile operator needs more capacity along a busy city "
                "street. The radios are small enough to go on lamp posts, "
                "but the baseband has traditionally lived in a cabinet at "
                "ground level, and in a dense city each cabinet means a "
                "plot, a planning application, a power connection for its "
                "air conditioner and a door for someone to force. The "
                "sealed box changes the question from where the cabinet "
                "goes to whether the pole can carry 18 kg."
            ),
            (
                "What makes that possible is the one idea of this twin. A "
                "roadside is a bad place for electronics: brake dust, "
                "exhaust soot, rain driven sideways and, in winter, road "
                "salt. A server that pulled that air through itself would "
                "need a filter and somebody to change it. The XR9700 pulls "
                "no outside air through itself, so there is no filter, and "
                "the box is configured over the network after one visit to "
                "hang it. The sector count below is Dell's maximum; a real "
                "street site would be sized to its radios."
            ),
        ],
        config=_base("One box per pole (illustrative quantity).") + [
            UseCaseItem(
                category_id="connectivity", option_id="fronthaul-15-sectors", qty=1,
                rationale="Several small radios on neighbouring poles share one server.",
            ),
            UseCaseItem(
                category_id="deployment", option_id="zero-footprint-mount", qty=1,
                rationale="No ground space, no cabinet, no air conditioner.",
            ),
        ],
        outcomes=[
            Stat(label="Ground footprint", value="None (Dell calls the design zero-footprint)"),
            Stat(label="Outside air through the electronics", value="0, on every step of the trace"),
            Stat(label="Filters to change", value="None: there is no airflow to filter"),
            Stat(label="Basis", value="Representative; no named deployment"),
        ],
    ),
    UseCase(
        id="hot-climate-site",
        title="A site where the afternoon is the constraint",
        summary=(
            "Representative: in a hot climate the box is planned around "
            "its warmest hours, because the weather is its only heat sink."
        ),
        narrative=[
            (
                "An operator in a hot, dry region wants baseband at remote "
                "roadside sites where a cooled shelter is expensive to "
                "build and to power. Sand and dust make air-cooled "
                "equipment a maintenance problem, so a sealed box is "
                "attractive. The same seal sets the planning rule. Dell "
                "rates the XR9700 to 46 °C, and the hot-afternoon step of "
                "this twin's trace shows why a rating like that is a real "
                "edge and not a formality: the coolant must be hotter "
                "than the air to give heat to it, and the processor "
                "hotter than the coolant."
            ),
            (
                "So the engineer sizes the site for its worst hour. In "
                "the twin's model a full radio and AI load leaves about "
                "2 °C of margin at 46 °C in direct sun and about 26 °C in "
                "the evening, with nothing changed but the weather. "
                "Shade over the exchanger, a lighter afternoon workload "
                "or fewer sectors per box all buy margin, and the "
                "engine's ceiling function shows each of them moving the "
                "limit. Those numbers are illustrative; what a real "
                "XR9700 does above its rating is not published, and a "
                "site that regularly exceeds 46 °C is outside what Dell "
                "says the product is for."
            ),
        ],
        config=_base("One box per site (illustrative quantity).") + [
            UseCaseItem(
                category_id="connectivity", option_id="fronthaul-15-sectors", qty=1,
                rationale="Sectors per box chosen with the afternoon heat budget in mind.",
            ),
            UseCaseItem(
                category_id="power", option_id="site-feed", qty=1,
                rationale="No air conditioner to power; the box's own draw is the site's compute load.",
            ),
        ],
        outcomes=[
            Stat(label="Rated maximum", value="46 °C (Dell)"),
            Stat(label="Margin at 46 °C in sun, full load", value="About 2 °C (the twin's model)"),
            Stat(label="Margin the same evening at 30 °C", value="About 26 °C (the twin's model)"),
            Stat(label="Basis", value="Representative; thermal values illustrative"),
        ],
    ),
    UseCase(
        id="cold-coast-edge-ai",
        title="A northern port: salt air, hard winters, and video analytics",
        summary=(
            "Representative: one sealed box serves a private 5G network "
            "and runs AI inference on camera feeds, through winters that "
            "need the heater."
        ),
        narrative=[
            (
                "A port authority in a cold coastal region runs a private "
                "5G network across its quays and wants to analyse camera "
                "video on site, to track containers and spot people in "
                "hazardous areas, without sending the video elsewhere. "
                "Salt fog corrodes exposed electronics, and winter "
                "mornings fall far below freezing. Dell positions the "
                "XR9700 for both jobs at once: Cloud RAN and edge AI in "
                "one enclosure, with inference on the Xeon's AMX "
                "instructions."
            ),
            (
                "Both ends of the trace matter here. The salt never "
                "reaches the board, because the air that carries it "
                "never enters the enclosure. And after a power cut on a "
                "winter night the box does not simply switch back on: in "
                "the twin's model the management controller wakes first, "
                "the heater warms the board for about 18 minutes from "
                "-40 °C, and only then does the processor start. A "
                "heater module is reported for the product; that "
                "sequence and its timing are the twin's reading, and an "
                "operator would plan recovery time from Dell's "
                "documentation, not from this model."
            ),
        ],
        config=_base("One box per quay mast (illustrative quantity).") + [
            UseCaseItem(
                category_id="processor", option_id="amx-inference", qty=1,
                rationale="Video analytics on the same processor as the radio workload.",
            ),
            UseCaseItem(
                category_id="cold-start", option_id="heater-module", qty=1,
                rationale="Warms the electronics before a start in deep cold.",
            ),
            UseCaseItem(
                category_id="deployment", option_id="zero-footprint-mount", qty=1,
                rationale="Mounted on existing lighting masts along the quay.",
            ),
        ],
        outcomes=[
            Stat(label="Rated minimum", value="-40 °C (Dell)"),
            Stat(label="Preheat from -40 °C before boot", value="About 18 minutes (the twin's model)"),
            Stat(label="Salt air over the electronics", value="None: no outside air enters the enclosure"),
            Stat(label="Basis", value="Representative; no named deployment"),
        ],
    ),
]
