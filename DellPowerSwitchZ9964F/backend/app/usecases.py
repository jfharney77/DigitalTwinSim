"""Use-case build sheets for the Z9964F-ON twin — backend data. Every
``category_id``/``option_id`` must resolve against catalog.py (enforced in
tests/test_catalog.py). Switch counts come from the twin's own arithmetic
(engine.py); deployments are illustrative, not named customers."""

from __future__ import annotations

from .models import Stat, UseCase, UseCaseItem

USE_CASES: list[UseCase] = [
    UseCase(
        id="hundred-k-cluster",
        title="A 100,000-GPU training cluster in two tiers",
        summary=(
            "Four planes of 200 Gb/s, each a two-tier fabric at its "
            "131,072-endpoint ceiling, and no packet crossing more than three "
            "switches."
        ),
        narrative=[
            (
                "The target is the size of cluster Dell and Broadcom name "
                "for this chip: past 100,000 accelerators. Each GPU carries "
                "an 800 Gb/s NIC, split into four 200 Gb/s ports, and each "
                "port joins a different plane. Each plane is the fabric this "
                "twin's trace builds: 512 leaves, 256 spines, 131,072 "
                "endpoint ports. Four planes is 3,072 switches for up to "
                "131,072 GPUs at 800 Gb/s each (illustrative sizing)."
            ),
            (
                "The same cluster on 51.2 Tb/s switches at 200 Gb/s would "
                "need three tiers in every plane: 2,560 switches per plane, "
                "10,240 in all, and five-hop worst-case paths. The design "
                "question is rarely the switch's speed. It is whether the "
                "cluster fits under k squared over 2, and at radix 512 this "
                "one does."
            ),
        ],
        config=[
            UseCaseItem(
                category_id="platform", option_id="z9964fl-dlc", qty=3072,
                rationale=(
                    "768 switches per plane x 4 planes. Liquid-cooled 2U "
                    "bodies, because the network rows sit in the same "
                    "liquid-cooled halls as the GPUs."
                ),
            ),
            UseCaseItem(
                category_id="port-modes", option_id="ports-200", qty=3072,
                rationale="Every switch broken out to 512 x 200 Gb/s: radix 512.",
            ),
            UseCaseItem(
                category_id="topology", option_id="multi-plane", qty=4,
                rationale="Four planes, one per 200 Gb/s NIC port.",
            ),
            UseCaseItem(
                category_id="endpoints", option_id="nic-800-as-4x200", qty=131072,
                rationale="One 800 Gb/s NIC per GPU, split across the four planes.",
            ),
            UseCaseItem(
                category_id="fabric-manager", option_id="smartfabric-manager", qty=1,
                rationale="Blueprinted roles and cabling checks across 3,072 switches.",
            ),
            UseCaseItem(
                category_id="nos", option_id="enterprise-sonic", qty=3072,
                rationale="One NOS across the fleet.",
            ),
        ],
        outcomes=[
            Stat(label="Tiers per plane", value="2 (a 51.2T design needs 3)"),
            Stat(label="Worst-case switch hops", value="3 (vs 5)"),
            Stat(label="Switches, four planes", value="3,072 (vs 10,240)"),
        ],
    ),
    UseCase(
        id="enterprise-ai-pod",
        title="An enterprise AI fabric that never needs a spine upgrade",
        summary=(
            "Start with a few thousand GPUs, and grow to tens of thousands "
            "without adding a tier or re-cabling the spines."
        ),
        narrative=[
            (
                "Most enterprises do not build 100,000-GPU clusters. The "
                "radix still matters to them, because it sets how far a "
                "fabric can grow before its shape has to change. A company "
                "starting with 4,096 GPUs on 200 Gb/s ports needs 16 leaves "
                "and 8 spines of Z9964F-ON. It can grow to 131,072 endpoints "
                "by adding leaves and spines, without ever adding a third "
                "tier."
            ),
            (
                "The same start on 51.2 Tb/s switches reaches its two-tier "
                "ceiling at 32,768. A fabric that grows past that on "
                "lower-radix switches does not grow; it is rebuilt with a "
                "super-spine layer, re-cabled and re-validated. Headroom in "
                "the tier count is the real purchase here."
            ),
        ],
        config=[
            UseCaseItem(
                category_id="platform", option_id="z9964f-air", qty=24,
                rationale=(
                    "16 leaves + 8 spines for 4,096 endpoints; air-cooled, "
                    "because the enterprise hall is air-cooled."
                ),
            ),
            UseCaseItem(
                category_id="topology", option_id="two-tier", qty=1,
                rationale="One plane, two tiers, room to 131,072.",
            ),
            UseCaseItem(
                category_id="transport", option_id="roce", qty=1,
                rationale="RoCE for the GPU collectives.",
            ),
            UseCaseItem(
                category_id="nos", option_id="enterprise-sonic", qty=24,
                rationale="Supported SONiC on every switch.",
            ),
            UseCaseItem(
                category_id="services", option_id="ai-factory-design", qty=1,
                rationale="A validated design that plans the growth path.",
            ),
        ],
        outcomes=[
            Stat(label="Day-one fabric", value="24 switches, 4,096 endpoints"),
            Stat(label="Growth before a third tier", value="32x (to 131,072)"),
            Stat(label="Same start at radix 256", value="8x before a rebuild"),
        ],
    ),
    UseCase(
        id="upgrade-from-51t",
        title="Collapsing a three-tier 51.2T fabric into two tiers",
        summary=(
            "An operator at 65,536 endpoints on radix-256 switches replaces "
            "three tiers with two."
        ),
        narrative=[
            (
                "A cluster that grew past 32,768 endpoints on 51.2 Tb/s "
                "switches is running three tiers: 1,280 switches at 65,536 "
                "endpoints, five-hop worst-case paths, and three full sets "
                "of links. Rebuilt on Z9964F-ON at the same 200 Gb/s per "
                "endpoint, the same cluster needs 256 leaves and 128 "
                "spines, 384 switches in two tiers."
            ),
            (
                "The switch count falls by 70% and a whole set of links "
                "disappears, but a migration is a project, not a playback "
                "step: this is an illustrative sizing of the end state, and "
                "the transition plan (plane by plane, draining traffic) is "
                "the operator's to design."
            ),
        ],
        config=[
            UseCaseItem(
                category_id="platform", option_id="z9964f-air", qty=384,
                rationale="256 leaves + 128 spines at 65,536 endpoints.",
            ),
            UseCaseItem(
                category_id="topology", option_id="two-tier", qty=1,
                rationale="The third tier is the thing being removed.",
            ),
            UseCaseItem(
                category_id="optics", option_id="osfp-1600-optics", qty=16384,
                rationale=(
                    "65,536 leaf-to-spine links, eight per 1.6T module, at "
                    "the switch end (illustrative; the far ends are counted "
                    "the same way)."
                ),
            ),
            UseCaseItem(
                category_id="fabric-manager", option_id="smartfabric-manager", qty=1,
                rationale="Blueprints for the new roles and cabling map.",
            ),
        ],
        outcomes=[
            Stat(label="Switches", value="384 (from 1,280)"),
            Stat(label="Tiers", value="2 (from 3)"),
            Stat(label="Worst-case hops", value="3 (from 5)"),
        ],
    ),
]
