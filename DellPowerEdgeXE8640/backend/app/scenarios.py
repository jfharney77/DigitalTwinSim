"""The traces a reader can pick: the happy path and the pump failure."""

from __future__ import annotations

from .anatomy import SOURCES
from .engine import SCENARIO_ID
from .leveling import L
from .models import ScenarioInfo

SCENARIOS = [
    ScenarioInfo(
        id="power-on", name="Power on", hero_metric="Facility water: 0 W",
        summary=L(
            standard="Dark to full load: every watt in leaves as air.",
            novice="Switch the server on and watch where all of its heat goes.",
            expert="Bring-up to full load.",
        ),
        basis=L(
            standard="GPU, processor and supply figures are Dell's; the other watts and all timings are estimates.",
            novice="The chip and power-supply numbers come from Dell. The other numbers are our own estimates.",
            expert="Dell TDPs and PSUs; rest estimated.",
        ),
        sources=SOURCES[:4],
    ),
    ScenarioInfo(
        id=SCENARIO_ID, name="A loop pump stops", hero_metric="Pumps running: 4 to 3 to 2",
        summary=L(
            standard=(
                "One loop pump fails and the fans go to full; a second fails "
                "and the server shuts itself down."
            ),
            novice=(
                "A little pump stops and the server carries on with louder "
                "fans. A second one stops and the server turns itself off."
            ),
            expert="N+1 continue, then pFAULT shutdown.",
        ),
        basis=L(
            standard=(
                "The two responses are from Dell's installation and service "
                "manual, read on a mirror. The pump count, the loop behaviour "
                "and the fan watts are this twin's assumptions, and it makes "
                "no claim about GPU speed."
            ),
            novice=(
                "What the server does is taken from Dell's manual. How many "
                "pumps there are and how much power the fans use are our "
                "guesses. We say nothing about how fast the chips run."
            ),
            expert="Responses: Dell manual. Count, loops, watts: assumed.",
        ),
        sources=SOURCES[3:4],
    ),
]
