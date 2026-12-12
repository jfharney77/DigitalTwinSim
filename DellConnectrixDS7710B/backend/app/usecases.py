"""Use-case build sheets for the DS-7710B twin — backend data. Every
``category_id``/``option_id`` resolves against catalog.py (enforced in
tests/test_catalog.py). Deployments are illustrative, not named customers."""

from __future__ import annotations

from .leveling import L
from .models import Stat, UseCase, UseCaseItem

USE_CASES: list[UseCase] = [
    UseCase(
        id="small-site-san",
        title="A small site's first SAN",
        summary="Six hosts and two arrays today, a seventh host next quarter.",
        narrative=[
            L(
                novice=(
                    "A small company runs its virtual machines on six "
                    "servers that keep their disks on two storage arrays. "
                    "It buys two of these switches, keeps them apart as two "
                    "networks, and plugs every server and array into both. "
                    "When a seventh server arrives, it buys one licence kit "
                    "for each switch."
                ),
                standard=(
                    "Six hosts and two arrays, one port each on fabric A "
                    "and fabric B: eight devices per switch, the base "
                    "licence. The seventh host is the ninth device on each "
                    "switch and needs one Ports on Demand kit per switch, "
                    "which is the trace's grow and pod steps."
                ),
                expert="6 hosts + 2 arrays dual-fabric = 8/switch; host 7 -> 1 POD kit per switch.",
            ),
            (
                "The switch's single power-and-fan unit is a single point "
                "of failure for the switch and not for the SAN: the trace's "
                "unitfail step leaves every host on its fabric-B path."
            ),
        ],
        config=[
            UseCaseItem(category_id="san-design", option_id="two-fabric", qty=1,
                        rationale="One switch per fabric, no ISL."),
            UseCaseItem(category_id="ports", option_id="ports-16", qty=2,
                        rationale="One kit per switch once the ninth device arrives."),
            UseCaseItem(category_id="speed", option_id="speed-32", qty=1,
                        rationale="Existing 32G HBAs; the ports auto-negotiate (illustrative)."),
            UseCaseItem(category_id="power-cooling", option_id="unit-rear-to-front", qty=2,
                        rationale="One integrated unit per switch, as Dell's page describes."),
            UseCaseItem(category_id="management", option_id="sannav", qty=1,
                        rationale="One tool for both fabrics."),
            UseCaseItem(category_id="management", option_id="zoning-single-initiator", qty=2,
                        rationale="A zone set per fabric."),
        ],
        outcomes=[
            Stat(label="Paths per host", value="2, one per fabric"),
            Stat(label="Hosts without a path when a switch stops", value="0 (one switch: all 7)"),
        ],
    ),
    UseCase(
        id="the-one-switch-mistake",
        title="Two cables into one switch",
        summary="What the counterfactual column is: a SAN that looks redundant and is not.",
        narrative=[
            L(
                novice=(
                    "To save money, a site buys one switch and plugs both "
                    "of each server's cables into it. Every cable has a "
                    "spare, so it looks safe. Then the switch's power unit "
                    "fails, and every server loses its storage at once, "
                    "because both spares ran through the same box."
                ),
                standard=(
                    "One DS-7710B with every host dual-cabled to it "
                    "protects against a failed cable or HBA port, not "
                    "against the switch. outage(one-switch, switch-a) is "
                    "every host in service. It also needs more ports: seven "
                    "hosts and two arrays dual-cabled are 18 ports, two "
                    "kits."
                ),
                expert="Single switch, 2 cables/host: 18 ports, 2 kits, outage = 7 on unit loss.",
            ),
            (
                "The trace page shows this build beside the real one on "
                "every step, in the hero counter's comparison line."
            ),
        ],
        config=[
            UseCaseItem(category_id="san-design", option_id="one-switch", qty=1,
                        rationale="The counterfactual: one box carries both of every host's paths."),
            UseCaseItem(category_id="ports", option_id="ports-24", qty=1,
                        rationale="18 cabled ports need both kits."),
        ],
        outcomes=[
            Stat(label="Hosts without a path when the switch stops", value="7 of 7"),
        ],
    ),
]
