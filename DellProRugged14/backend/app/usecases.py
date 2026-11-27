"""Use-case build sheets for the Pro Rugged 14 twin — backend data. Every
``category_id``/``option_id`` must resolve against catalog.py (enforced in
tests/test_catalog.py). All three deployments are representative, not
reported customers, and the hours and watts in the outcomes are the twin's
illustrative arithmetic: this twin quotes no Dell battery-life figure."""

from __future__ import annotations

from .models import Stat, UseCase, UseCaseItem

USE_CASES: list[UseCase] = [
    UseCase(
        id="storm-restoration-crew",
        title="A line crew on a storm-restoration double shift",
        summary=(
            "Sixteen hours restoring power where there is none to plug "
            "into: the day is run on packs carried in the truck."
        ),
        narrative=[
            (
                "A representative utility crew after a storm works where "
                "the grid is down, which is the one place a charger is no "
                "help. Their laptop holds switching orders, circuit maps "
                "and the outage system, and losing the session mid-job "
                "means signing in again over a weak mobile link. The two "
                "bays change the plan. The machine is never shut down to "
                "change a battery, so the question becomes how many "
                "charged packs to load into the truck."
            ),
            (
                "That number is arithmetic. In the twin a pack usefully "
                "holds about 48 Wh before the load moves off it. A "
                "sixteen-hour day split evenly between the cab at 8.5 W "
                "and the roadside at 17 W takes about 204 Wh, a little "
                "over four packs' worth, so five packs cover it: two "
                "seated and three spares. All of these watts are "
                "illustrative, and a vehicle dock that charges while "
                "driving would reduce the count."
            ),
        ],
        config=[
            UseCaseItem(category_id="batteries", option_id="two-packs", qty=1,
                        rationale="Both bays filled is what makes a live swap possible."),
            UseCaseItem(category_id="hot-swap", option_id="spare-packs", qty=3,
                        rationale="About 204 Wh of work against about 48 usable Wh per pack: five packs, two of them seated."),
            UseCaseItem(category_id="hot-swap", option_id="swap-discipline", qty=1,
                        rationale="Pull the low pack only, and never open both bays."),
            UseCaseItem(category_id="display", option_id="panel-1100", qty=1,
                        rationale="Roadside work is in daylight; the brightness is paid for in swaps."),
            UseCaseItem(category_id="connectivity", option_id="five-g", qty=1,
                        rationale="The outage system is reached over the mobile network."),
            UseCaseItem(category_id="ruggedness", option_id="ip53", qty=1,
                        rationale="Rain and road dust are the working conditions."),
        ],
        outcomes=[
            Stat(label="Shutdowns to change a battery", value="0"),
            Stat(label="Energy for the day", value="~204 Wh (illustrative)"),
            Stat(label="Packs needed", value="5: two seated, three spares (illustrative)"),
        ],
    ),
    UseCase(
        id="survey-in-direct-sun",
        title="A survey team working all day in direct sun",
        summary=(
            "Full brightness and a constant 5G uplink: the heaviest draw "
            "this machine sees in the field, and the shortest margin "
            "during a swap."
        ),
        narrative=[
            (
                "A representative survey team spends the whole day "
                "outdoors, with the panel at 1,100 nits, the GNSS receiver "
                "fixing positions and the 5G modem streaming measurements "
                "back. In the twin that is the 17 W stretch, held all day. "
                "At that draw a full pack carries the machine alone for "
                "about three hours, against about six in a vehicle."
            ),
            (
                "So the team swaps about twice as often as a crew working "
                "from a cab, and the open-bay window deserves more care: "
                "the pack left in the machine is the only source, and it "
                "is emptying at twice the rate. The practical rules follow "
                "from the ledger. Swap soon after the load moves to the "
                "second pack, while that pack is still nearly full, and "
                "dim the screen for the half minute the bay is open if the "
                "remaining pack is not fresh."
            ),
        ],
        config=[
            UseCaseItem(category_id="generation", option_id="pr514260", qty=1,
                        rationale="The refresh offers the 1,100-nit panel without touch and the newer modem."),
            UseCaseItem(category_id="batteries", option_id="two-packs", qty=1,
                        rationale="The second pack is what the machine runs on while the first is out."),
            UseCaseItem(category_id="batteries", option_id="long-life-pack", qty=2,
                        rationale="Packs swapped several times a day are cycled hard."),
            UseCaseItem(category_id="display", option_id="panel-1100", qty=1,
                        rationale="Nothing less is readable in direct sun."),
            UseCaseItem(category_id="connectivity", option_id="gnss", qty=1,
                        rationale="A dedicated receiver for position fixes."),
            UseCaseItem(category_id="connectivity", option_id="five-g", qty=1,
                        rationale="Measurements are streamed back as they are taken."),
            UseCaseItem(category_id="hot-swap", option_id="swap-discipline", qty=1,
                        rationale="At 17 W the lone-pack margin is half the cab's."),
        ],
        outcomes=[
            Stat(label="Draw outdoors", value="~17 W (illustrative)"),
            Stat(label="One full pack alone at that draw", value="~3.1 h (53.5 Wh / 17 W)"),
            Stat(label="Same pack at the cab's draw", value="~6.3 h (53.5 Wh / 8.5 W)"),
        ],
    ),
    UseCase(
        id="handed-between-shifts",
        title="One laptop handed from shift to shift",
        summary=(
            "A depot machine that three crews share around the clock: the "
            "packs rotate through a charger and the laptop does not stop."
        ),
        narrative=[
            (
                "A representative depot keeps one laptop per vehicle and "
                "runs three shifts. With a single battery, every handover "
                "would be a shutdown or a wait at a socket. With two bays "
                "the outgoing crew leaves the machine running, the "
                "incoming crew swaps in packs from the depot's charger, "
                "and the session, the mobile connection and the open work "
                "orders carry across."
            ),
            (
                "The laptop is no longer the limit; the pool of packs is. "
                "A pack out of the machine has to be back on charge long "
                "enough to be full before its turn comes round again, so "
                "the pool has to be larger than the two bays. This twin "
                "does not model charging time, and Dell's long-life-cycle "
                "pack exists for exactly this pattern of daily cycling. "
                "The twin's own trace shows the first two swaps of such a "
                "rotation."
            ),
        ],
        config=[
            UseCaseItem(category_id="batteries", option_id="two-packs", qty=1,
                        rationale="Two seated packs let the handover happen with the machine running."),
            UseCaseItem(category_id="batteries", option_id="long-life-pack", qty=4,
                        rationale="A rotating pool cycled every day; four is illustrative."),
            UseCaseItem(category_id="hot-swap", option_id="spare-packs", qty=1,
                        rationale="The pool on the depot charger is the real capacity of the system."),
            UseCaseItem(category_id="charging", option_id="vehicle-dock", qty=1,
                        rationale="Charging while driving stretches each pack's turn."),
            UseCaseItem(category_id="memory", option_id="lpcamm2", qty=1,
                        rationale="A machine kept running for years should have memory that can be replaced."),
            UseCaseItem(category_id="ruggedness", option_id="mil-std-810h", qty=1,
                        rationale="Shared equipment is dropped more often than personal equipment."),
        ],
        outcomes=[
            Stat(label="Shutdowns at handover", value="0"),
            Stat(label="What limits uptime", value="The pool of charged packs, not the laptop"),
            Stat(label="Charging time", value="Not modelled by this twin"),
        ],
    ),
]
