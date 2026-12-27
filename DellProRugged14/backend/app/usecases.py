"""Use-case build sheets for the Pro Rugged 14 twin — backend data. Every
``category_id``/``option_id`` must resolve against catalog.py (enforced in
tests/test_catalog.py). All three deployments are representative, not
reported customers, and the hours and watts in the outcomes are the twin's
illustrative arithmetic: this twin quotes no Dell battery-life figure."""

from __future__ import annotations

from .models import Stat, UseCase, UseCaseItem
from .leveling import L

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
                L(
                    standard=(
                        "A representative utility crew after a storm works where "
                        "the grid is down, which is the one place a charger is no "
                        "help. Their laptop holds switching orders, circuit maps "
                        "and the outage system, and losing the session mid-job "
                        "means signing in again over a weak mobile link. The two "
                        "bays change the plan. The machine is never shut down to "
                        "change a battery, so the question becomes how many "
                        "charged packs to load into the truck."
                    ),
                    novice=(
                        "Picture a typical repair crew from an electricity company, out "
                        "after a storm. They work where the power is off, and that is "
                        "the one place where a charger is useless. Their laptop holds "
                        "the instructions for switching circuits on and off, the maps "
                        "of the circuits, and the system that tracks which customers "
                        "are without power. If the laptop goes off in the middle of a "
                        "job, they have to sign in all over again across a weak mobile "
                        "signal. Having two battery bays changes how they plan. The "
                        "laptop is never shut down to change a battery. So the only "
                        "question left is how many charged packs to put in the truck."
                    ),
                    expert=(
                        "A storm crew works where the grid is down and a charger is no "
                        "help. The laptop holds switching orders, circuit maps and the "
                        "outage system, and a lost session means signing in again over "
                        "a weak link. With two bays the machine never shuts down for a "
                        "battery; the question is how many charged packs go in the "
                        "truck."
                    ),
                )
            ),
            (
                L(
                    standard=(
                        "That number is arithmetic. In the twin a pack usefully "
                        "holds about 48 Wh before the load moves off it. A "
                        "sixteen-hour day split evenly between the cab at 8.5 W "
                        "and the roadside at 17 W takes about 204 Wh, a little "
                        "over four packs' worth, so five packs cover it: two "
                        "seated and three spares. All of these watts are "
                        "illustrative, and a vehicle dock that charges while "
                        "driving would reduce the count."
                    ),
                    novice=(
                        "That number comes from a sum. In this twin, a pack gives about "
                        "48 watt-hours of useful energy before the laptop moves over "
                        "to the other pack. A watt-hour is one watt used for one hour. "
                        "Suppose a working day of sixteen hours, half of it in the "
                        "truck's cab where the laptop uses 8.5 watts, and half at the "
                        "roadside where it uses 17 watts. Eight hours at 8.5 watts and "
                        "eight hours at 17 watts come to about 204 watt-hours. That is "
                        "a little more than four packs can supply, so five packs are "
                        "enough: two in the laptop and three spares. All of these power "
                        "figures are illustrative. A dock in the truck that charges "
                        "the packs while driving would bring the number down."
                    ),
                    expert=(
                        "In the twin a pack usefully holds about 48 Wh. Sixteen hours "
                        "split evenly between 8.5 W in the cab and 17 W at the roadside "
                        "is about 204 Wh, just over four packs, so five cover it: two "
                        "seated, three spare. Watts are illustrative; a vehicle dock "
                        "would cut the count."
                    ),
                )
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
                L(
                    standard=(
                        "A representative survey team spends the whole day "
                        "outdoors, with the panel at 1,100 nits, the GNSS receiver "
                        "fixing positions and the 5G modem streaming measurements "
                        "back. In the twin that is the 17 W stretch, held all day. "
                        "At that draw a full pack carries the machine alone for "
                        "about three hours, against about six in a vehicle."
                    ),
                    novice=(
                        "Picture a typical team of surveyors, who measure and map land. "
                        "They are outdoors all day. The laptop's screen is at its "
                        "brightest setting, 1,100 nits, so it can be read in sunlight. "
                        "Its satellite-positioning receiver (GNSS) is working out where "
                        "they are, and its 5G modem is sending their measurements back "
                        "over the mobile network. In this twin, that is the stretch "
                        "where the laptop uses 17 watts, and here it lasts the whole "
                        "day. At that rate a full pack can run the laptop alone for "
                        "about three hours. In a vehicle it would be about six."
                    ),
                    expert=(
                        "A survey team is outdoors all day at 1,100 nits with GNSS "
                        "fixing and 5G streaming: the twin's 17 W stretch, held all "
                        "day. A full pack carries the machine alone for about three "
                        "hours, against about six in a vehicle."
                    ),
                )
            ),
            (
                L(
                    standard=(
                        "So the team swaps about twice as often as a crew working "
                        "from a cab, and the open-bay window deserves more care: "
                        "the pack left in the machine is the only source, and it "
                        "is emptying at twice the rate. The practical rules follow "
                        "from the ledger. Swap soon after the load moves to the "
                        "second pack, while that pack is still nearly full, and "
                        "dim the screen for the half minute the bay is open if the "
                        "remaining pack is not fresh."
                    ),
                    novice=(
                        "So this team changes packs about twice as often as a crew "
                        "working from a vehicle. The moment when one bay is open also "
                        "needs more care. The pack still in the laptop is then the only "
                        "source of power, and it is emptying twice as fast. Two "
                        "practical rules come out of the twin's energy ledger. First, "
                        "change the empty pack soon after the laptop has moved over to "
                        "the second pack, while that second pack is still almost full. "
                        "Second, if the pack staying in the laptop is not fresh, turn "
                        "the screen down for the half minute that the bay is open."
                    ),
                    expert=(
                        "They swap about twice as often as a cab crew, and the open-bay "
                        "window matters more: the one remaining pack is draining at "
                        "twice the rate. Swap soon after handover, while the second "
                        "pack is nearly full, and dim the screen for the half minute "
                        "the bay is open if that pack is not fresh."
                    ),
                )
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
                L(
                    standard=(
                        "A representative depot keeps one laptop per vehicle and "
                        "runs three shifts. With a single battery, every handover "
                        "would be a shutdown or a wait at a socket. With two bays "
                        "the outgoing crew leaves the machine running, the "
                        "incoming crew swaps in packs from the depot's charger, "
                        "and the session, the mobile connection and the open work "
                        "orders carry across."
                    ),
                    novice=(
                        "Picture a typical depot that keeps one laptop in each vehicle "
                        "and works three shifts a day. If the laptop had a single "
                        "battery, every change of shift would mean shutting it down or "
                        "waiting beside a wall socket. With two bays, the crew going "
                        "off duty leaves the laptop running. The crew coming on takes "
                        "charged packs from the depot's charger and swaps them in. The "
                        "work on screen, the mobile connection and the open job sheets "
                        "all carry over from one crew to the next."
                    ),
                    expert=(
                        "One laptop per vehicle, three shifts. A single battery would "
                        "make each handover a shutdown or a wait at a socket. With two "
                        "bays the machine stays up, the incoming crew swaps in packs "
                        "from the depot charger, and session, connection and work "
                        "orders carry across."
                    ),
                )
            ),
            (
                L(
                    standard=(
                        "The laptop is no longer the limit; the pool of packs is. "
                        "A pack out of the machine has to be back on charge long "
                        "enough to be full before its turn comes round again, so "
                        "the pool has to be larger than the two bays. This twin "
                        "does not model charging time, and Dell's long-life-cycle "
                        "pack exists for exactly this pattern of daily cycling. "
                        "The twin's own trace shows the first two swaps of such a "
                        "rotation."
                    ),
                    novice=(
                        "The laptop is no longer what limits the work. The supply of "
                        "packs is. A pack that has come out of the laptop has to sit on "
                        "the charger long enough to be full before its turn comes "
                        "again. So the depot needs more packs than the two that fit in "
                        "the laptop. This twin does not work out charging times. Dell's "
                        "long-life-cycle pack is made for exactly this kind of use, "
                        "where a pack is emptied and refilled every day. The trace in "
                        "this twin shows the first two swaps of such a rotation."
                    ),
                    expert=(
                        "The pack pool is now the limit: a pulled pack must recharge "
                        "fully before its turn, so the pool exceeds the two bays. "
                        "Charging time is not modelled. Dell's long-life-cycle pack "
                        "targets this daily cycling. The trace shows the first two "
                        "swaps of such a rotation."
                    ),
                )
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
