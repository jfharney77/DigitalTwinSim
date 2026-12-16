"""Failure scenarios of the write trace: the server does not start afterwards.

The energy pack and the save did their job; the 20,480 unflushed writes are
in the flash on the controller. Two scripts follow the default trace through
``dark`` and then part:

* ``card-replaced``: the card does not start, a different card is fitted, the
  drives' configuration is imported and a consistency check runs. The writes
  are on the old card, so the array never gets them.
* ``card-refitted``: the fault was in the connection, the original card goes
  back and the preserved writes are replayed.

Both are run by ``engine._run`` under the engine's own rules; no count here is
authored. Pure, like the engine.

What the wording rests on (Dell PERC13 and PERC12 User's Guide, June 2025,
read from a third-party mirror): cache is transferred to non-volatile flash on
the controller and stays until power is restored and the system is started;
auto-import of foreign virtual drives is enabled by default on PERC 12 and
later and happens when a controller is reset or replaced; a consistency check
verifies and corrects the mirror or parity data. The guide, as read here,
describes no warning on a new controller about cache left on the old one, and
no way to move that flash to another card; the scenario assumes there is none.
"""

from __future__ import annotations

from .engine import PACK_NEW_J, _run, _steps, arm_threshold_joules
from .leveling import L
from .models import ScenarioInfo, WriteState

CARD_REPLACED = "card-replaced"
CARD_REFITTED = "card-refitted"

#: How long the consistency check takes, ms. Illustrative.
CHECK_MS = 2 * 3600 * 1000


def _shared() -> list[dict]:
    """The default script up to and including the three days in the dark."""
    steps = _steps()
    end = next(i for i, s in enumerate(steps) if s["phase"] == "dark")
    return steps[: end + 1]


def _dead_card() -> dict:
    return dict(
        phase="deadcard",
        label="Power returns — the controller does not start",
        description=L(
            novice=(
                "The power comes back, the server starts up, and the RAID "
                "controller does not answer. The drives are there, but the "
                "server cannot use them, so it cannot start its operating "
                "system. The tempting repair is to take the card out and put "
                "a new one in. Stop first. The 20,480 pieces of data that "
                "the computer was told were saved, and that had not reached "
                "the drives, are in the flash chip on this card. They are "
                "not on the drives. A card that will not start may still be "
                "holding them perfectly well. So the question to answer "
                "before swapping anything is: was this server cut off in the "
                "middle of writing, and does the old card still hold that "
                "data? Here the answer is yes. Check the cables and the "
                "connector, and ask Dell support, before fitting another "
                "card. Keep the old card whatever you decide. The same goes for "
                "pulling the drives and putting them in another server: the "
                "data in that chip does not travel with them."
            ),
            standard=(
                "The server has power again and the controller does not "
                "start, so there is no array to boot from. This is where the "
                "loss is still avoidable. The ledger says 20,480 "
                "acknowledged writes are in flash, and that flash is part of "
                "the controller: the drives hold 14,336 writes and nothing "
                "of the rest that can be relied on. A card that will not "
                "start is not evidence that its flash is empty; the fault "
                "may be in a cable, a connector or somewhere else in the "
                "path to it. Before anyone fits a replacement, find out "
                "whether the old card holds preserved cache. It does if the "
                "server lost power or was shut down improperly with writes "
                "outstanding, as here. Reseat the card and its cables, try "
                "to get the original running, open a case with Dell, and "
                "keep the old card. Moving the drives to another server "
                "leaves the same data behind."
            ),
            expert=(
                "Controller dead. 20,480 acked writes exist only in its "
                "flash. Establish that before swapping card or moving "
                "drives."
            ),
        ),
        active_regions=["server-power", "host", "idrac"],
        ops=dict(dead_card=True),
        duration=60_000, cost=4,
    )


def _replaced() -> list[dict]:
    threshold = arm_threshold_joules()
    return [
        _dead_card(),
        dict(
            phase="replace",
            label="A new card is fitted — its flash is empty",
            description=L(
                novice=(
                    "A new controller is fitted and it starts. Its own flash "
                    "chip has never seen this server's data, so it is empty. "
                    "Look at the counters: the 20,480 pieces have moved from "
                    "'in flash' to 'lost'. They may still be sitting on the "
                    "old card on the workbench, but nothing in the running "
                    "server can reach them. This is the number this whole "
                    "twin exists to keep at zero, and it has just left zero "
                    "with no new power cut and no drive failure. The new "
                    "card cannot warn anyone about them, because it does "
                    "not know they ever existed."
                    " One more thing about the new card: its energy pack is "
                    "not yet full, so for now it works the slow, careful "
                    "way."
                ),
                standard=(
                    "A replacement controller is fitted and starts. Its "
                    "flash is empty. The 20,480 acknowledged writes move "
                    "from 'in flash' to 'lost': 14,336 + 20,480 = 34,816, so "
                    "the ledger still closes, and the last term is no longer "
                    "zero. No drive failed and the save worked. The twin "
                    "assumes the old card's flash cannot be moved to the new "
                    "one; Dell's guide, as read here, describes no way to do "
                    "it. It describes no warning either: the new card has no "
                    "record of what the old one was holding. The new card's "
                    "pack is below threshold, so it starts in write-through."
                ),
                expert=(
                    "New card, flash empty. 20,480 acked writes lost; drives "
                    "14,336. Assumed: no flash transfer."
                ),
            ),
            active_regions=["server-power", "idrac", "roc", "cache", "flash", "energy-pack"],
            ops=dict(replace_card=True, charge_to=0.4 * threshold),
            duration=30_000, cost=3,
        ),
        dict(
            phase="import",
            label="The drives are imported — the array comes online",
            description=L(
                novice=(
                    "The new card looks at the drives and finds that they "
                    "already belong to a group, set up by a card that is not "
                    "this one. That is called a foreign configuration. The "
                    "card takes it over, which is called importing it, and "
                    "on this generation it does so by itself unless someone "
                    "has switched that off. The array comes online and the "
                    "server can start. Everything looks repaired. It is "
                    "not quite: the drives are missing the newest writes, "
                    "and some groups that were half written when the power "
                    "failed have a data part and a check part that no longer "
                    "agree. Everything that had already been safely written "
                    "is untouched."
                    " Before anyone trusts the server again, it is worth "
                    "writing down that the newest saves are missing."
                ),
                standard=(
                    "The new controller finds the drives' configuration, "
                    "marks it foreign and imports it. Dell's guide says "
                    "auto-import of foreign virtual drives is enabled by "
                    "default on PERC 12 and later, including after a "
                    "controller is replaced, so no one is asked; with it "
                    "off, the import is done by hand under Manage Foreign "
                    "Configurations. Check the virtual disk number, which "
                    "the guide says may change. The array comes online and "
                    "looks healthy. It holds the 14,336 writes that were "
                    "whole on the drives. The stripes that were mid-flush at "
                    "the cut may be part old and part new, with parity that "
                    "matches neither, until a consistency check has run. "
                    "Data outside the unflushed writes is not touched."
                ),
                expert=(
                    "Foreign config auto-imported (PERC 12+ default). Online "
                    "at 14,336; interrupted stripes unverified."
                ),
            ),
            active_regions=[
                "server-power", "host", "host-link", "idrac", "roc",
                "backplane", "drive-1", "drive-2", "drive-3", "drive-4",
                "energy-pack",
            ],
            ops=dict(charge_to=0.7 * threshold),
            duration=30_000, cost=3,
        ),
        dict(
            phase="check",
            label="A consistency check — parity agrees again, the writes stay lost",
            description=L(
                novice=(
                    "The last job is a consistency check. The controller "
                    "reads every group on the drives and makes sure the "
                    "check piece matches the data next to it, fixing the "
                    "check piece where it does not. That matters, because a "
                    "group whose check piece is wrong would rebuild nonsense "
                    "if a drive died. What it cannot do is bring back the "
                    "20,480 lost pieces: it can only agree with what is on "
                    "the drives, and they were never there. The counter "
                    "stays where it is. The next step is for people, not "
                    "the controller: check the database or file system, and "
                    "restore what is missing from a backup or a copy "
                    "elsewhere."
                ),
                standard=(
                    "A consistency check is started by hand. Dell's guide "
                    "says it verifies and corrects the mirror or parity data "
                    "and reports the inconsistencies it finds as events. "
                    "After it the array's parity agrees with its data, so a "
                    "later drive failure will not rebuild garbage from those "
                    "stripes. It does not recover anything: drives stay at "
                    "14,336, lost stays at 20,480. A stripe can be "
                    "consistent and still hold the old contents. What "
                    "remains is application work, checking the database or "
                    "file system and restoring from a backup or a replica. "
                    "The duration shown is illustrative."
                ),
                expert=(
                    "CC: parity consistent. Drives 14,336, lost 20,480. "
                    "Recover above the controller."
                ),
            ),
            active_regions=[
                "server-power", "idrac", "roc", "cache", "backplane",
                "drive-1", "drive-2", "drive-3", "drive-4", "energy-pack",
            ],
            ops=dict(charge_to="full"),
            duration=CHECK_MS, cost=3,
        ),
    ]


def _refitted() -> list[dict]:
    threshold = arm_threshold_joules()
    flush = next(s for s in _steps() if s["phase"] == "flush")
    done = next(s for s in _steps() if s["phase"] == "consistent")
    return [
        _dead_card(),
        dict(
            phase="restore",
            label="The original card is refitted — it starts and finds the preserved cache",
            description=L(
                novice=(
                    "This time somebody checked first. The card itself was "
                    "fine: a connection to it was not. The same card is "
                    "seated again, it starts, and it finds in its flash chip "
                    "the data it put there before the power went. Nothing "
                    "has been lost by waiting, because flash keeps data "
                    "without power."
                ),
                standard=(
                    "The fault was in the path to the card, not in the card: "
                    "the original is reseated with its cables, it starts, "
                    "and it finds the preserved cache in its flash. This "
                    "works only when the card itself survived. The wait cost "
                    "nothing, since the flash holds its image without power. "
                    "The pack is below threshold, so new writes would go in "
                    "write-through."
                ),
                expert=(
                    "Original card reseated; preserved image read back. "
                    "20,480 in flash."
                ),
            ),
            active_regions=["server-power", "idrac", "roc", "cache", "flash", "energy-pack"],
            ops=dict(power=True, restore=True, charge_to=0.4 * threshold),
            duration=20_000, cost=2,
        ),
        flush,
        {
            **done,
            "description": L(
                novice=(
                    "All 34,816 pieces the computer was told were saved are "
                    "on the drives, and none is lost. The only difference "
                    "from the other ending is which card went back into the "
                    "server."
                ),
                standard=(
                    "The array ends with 34,816 acknowledged writes on the "
                    "drives and none lost, against 14,336 and 20,480 when a "
                    "different card is fitted. Same drives, same cut, same "
                    "three days. The difference is that the card holding the "
                    "preserved cache was the card that started."
                ),
                expert=(
                    "34,816 on drives, lost 0: the original card flushed its "
                    "own preserved cache."
                ),
            ),
        },
    ]


#: id -> the steps that follow the shared script.
SCENARIOS = {CARD_REPLACED: _replaced, CARD_REFITTED: _refitted}

#: id -> (title, what the page says above the map).
INTROS = {
    CARD_REPLACED: (
        "The saved writes are on the card, not on the drives",
        L(
            novice=(
                "Same write, same power cut. But when the power returns the "
                "controller does not start, and someone fits a new one. The "
                "data that was rescued is in a chip on the old card, so it "
                "does not come with the drives."
            ),
            standard=(
                "The cache was saved to flash, and the flash is part of the "
                "controller. When the card does not start and a different "
                "one is fitted, or the drives move to another server, the "
                "20,480 unflushed writes stay behind. Find out whether the "
                "old card holds preserved cache before replacing it."
            ),
            expert=(
                "Preserved cache lives on the controller. Card swap orphans "
                "20,480 acked writes."
            ),
        ),
    ),
    CARD_REFITTED: (
        "The recovery that works: the original card goes back",
        L(
            novice=(
                "Same fault, but the card turns out to be fine and a "
                "connection to it was not. The same card goes back and "
                "finishes the job."
            ),
            standard=(
                "If only the connection to the controller failed, reseating "
                "the original card lets it replay its preserved cache, and "
                "nothing acknowledged is lost."
            ),
            expert="Original card refitted: preserved cache replays, lost 0.",
        ),
    ),
}

_SUMMARIES = {
    CARD_REPLACED: (
        "Card replaced",
        L(
            novice="A new controller is fitted. The rescued data stays on the old one.",
            standard="A different controller is fitted and the drives are imported.",
            expert="Controller swapped, foreign import.",
        ),
    ),
    CARD_REFITTED: (
        "Original card refitted",
        L(
            novice="The same controller goes back and finishes writing.",
            standard="The original controller is reseated and replays its cache.",
            expert="Same controller, preserved cache replayed.",
        ),
    ),
}


def simulate_scenario(scenario_id: str) -> list[WriteState]:
    """One scenario's whole trace. ``KeyError`` for an unknown id."""
    return _run(PACK_NEW_J, True, steps=_shared() + SCENARIOS[scenario_id]())


def scenario_infos() -> list[ScenarioInfo]:
    """Every scenario with the counts its own run ends on."""
    infos = []
    for scenario_id, (title, summary) in _SUMMARIES.items():
        last = simulate_scenario(scenario_id)[-1]
        infos.append(
            ScenarioInfo(
                id=scenario_id,
                title=title,
                summary=summary,
                writes_on_drives=last.writes_on_drives,
                acknowledged_writes_lost=last.acknowledged_writes_lost,
            )
        )
    return infos
