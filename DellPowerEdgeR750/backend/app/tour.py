"""The R750's tour: five shared beats round a boot drive that leaves by the back."""

from __future__ import annotations

from twinkit.poweredge_tour import build, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L
from .machine import C

SIGNATURE_STEP_ID = "boot-drive-out-the-back"

TOUR_RESPONSE = build(
    L, C, ANATOMY, simulate(), outside=("bay", "backplane", "boss", "ocp"),
    intro=L(
        novice="A short walk through the R750, ending at the small card in its back wall that means a broken start-up drive no "
               "longer stops the server.",
        standard="A walk through the R750, ending at the boot card in its rear wall.",
        expert="R750 walk-through; ends at BOSS-S2."),
    sources=ANATOMY.sources,
    setup=dict(
        id="where-the-system-lives", title="One of two boot drives has failed", at="One boot drive fails",
        regions=["boss", "riser1", "riser3"],
        script=dict(
            novice="This slim card between the risers holds the operating system, twice, on two small drives. One of them has just "
                   "broken. The other is doing all the work, so nobody has noticed, but there is only one copy left.",
            standard="The slim card between risers 1 and 3 is the BOSS-S2: two M.2 drives in a mirror that hold the operating "
                     "system. One has just failed. The host is running from the other, with no spare copy.",
            expert="BOSS-S2 between risers 1 and 3. One M.2 down, mirror degraded, host up."),
        question=question(L, dict(
            novice="What does the technician have to do to replace the broken start-up drive in this server?",
            standard="What does replacing the failed boot drive take on the R750?",
            expert="R750 boot-drive swap: what does it take?"),
            [(dict(novice="Switch the server off, take the lid off and unplug a card from inside",
                   standard="Shut the host down, open the lid and pull a card from a riser",
                   expert="Host down, lid off, pull the riser card"), False),
             (dict(novice="Pull it out through the back of the server while everything keeps running",
                   standard="Slide it out through the rear wall with the host running",
                   expert="Rear hot-swap, host up"), True),
             (dict(novice="Put the operating system back from a backup copy on another machine",
                   standard="Reinstall the operating system from a backup",
                   expert="Restore the OS image"), False)],
            dict(novice="The card's slot opens through the back wall, and the other drive carries on alone meanwhile. The server in "
                        "the generation before kept this card under the lid.",
                 standard="The bay opens at the rear and is hot-plug, and the surviving mirror half keeps the host up. On the R740 "
                          "the same card sat under the lid.",
                 expert="Rear hot-plug bay plus a live mirror half. The R740's card was internal."))),
    signature=dict(
        id=SIGNATURE_STEP_ID, title="Out through the back, still running", at="Out through the back",
        regions=["boss"],
        script=dict(
            novice="The technician stands behind the rack and pulls the broken drive straight out. The lid is still on. The fans "
                   "have not changed their note. Look at the ledger: shutting down, zero. Lid off, zero. Powering on again, zero. "
                   "In the server this one replaced, the R740, every one of those lines had a number in it.",
            standard="The failed drive slides out through the rear wall. The lid stays on, the server stays on its rails and the "
                     "host stays up. The ledger has four lines for the time a repair takes the server away: shutting down, opening "
                     "it, closing it, powering on again. Here all four are zero. In the R740 twin none of them is.",
            expert="Rear extraction, host up. All four host-off rows are zero; in the R740 twin none are.")),
    closing=dict(
        novice="A new drive goes in, copies itself from the good one, and the server has two copies again. From outside, nothing "
               "ever happened. That is the whole idea.",
        standard="The new drive resynchronises in the background and the mirror is whole. Nobody using the server saw anything, "
                 "which is what moving one card to the back wall bought.",
        expert="Resync complete, mirror whole, no host-off time."),
)
