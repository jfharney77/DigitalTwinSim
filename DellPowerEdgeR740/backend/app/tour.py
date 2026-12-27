"""The R740's tour: five shared beats round a boot drive nobody can reach."""

from __future__ import annotations

from twinkit.poweredge_tour import build, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L
from .machine import C

SIGNATURE_STEP_ID = "boot-drive-under-the-lid"

TOUR_RESPONSE = build(
    L, C, ANATOMY, simulate(), outside=("bay", "backplane", "ndc"),
    intro=L(novice="A short walk through the R740, ending at a small card under the lid and what it costs to reach it.",
            standard="A walk through the R740, ending at the boot card under its lid.", expert="R740 walk-through; ends at the internal BOSS card."),
    sources=ANATOMY.sources,
    setup=dict(
        id="where-the-system-lives", title="One of two boot drives has failed", at="One boot drive fails", regions=["boss", "riser2"],
        script=dict(
            novice="The operating system lives on a card with two small drives that hold the same thing. One has just broken and the other "
                   "is carrying on alone. The server is fine for now. But look where the card is: under the lid, among the other cards.",
            standard="The boot card holds the operating system on two mirrored M.2 drives. One has failed and the host runs from the "
                     "other. The card is an ordinary PCIe card in a riser, under the lid.",
            expert="Internal BOSS mirror, one M.2 down, host up."),
        question=question(L, dict(
            novice="Which part of this repair will keep the server switched off the longest?",
            standard="Which line will be the largest in the ledger of time switched off?", expert="Largest host-off row?"),
            [(dict(novice="Getting to the part: cords out, lid off, card out", standard="Reaching the part: cords, lid, riser, card", expert="Physical access"), True),
             (dict(novice="Starting up again, because of the memory tuning", standard="The second power-on, memory training included", expert="The second POST"), False),
             (dict(novice="Copying the operating system to the new drive", standard="Copying the mirror to the new drive", expert="Mirror resync"), False)],
            dict(novice="The hands-on work takes the longest. Copying takes longer still, but it happens after the server is back, so it "
                        "does not count as time switched off.",
                 standard="Physical access is the largest row. The resync is longer than any of them, but the host is up while it runs, so it "
                          "never enters this ledger.",
                 expert="Access dominates. Resync is longer but runs with the host up."))),
    signature=dict(
        id=SIGNATURE_STEP_ID, title="Everything stops to reach one small part", at="Lid off, card out", regions=["boss", "riser2"],
        script=dict(
            novice="The server is dark. Its cords are out, it has been pulled forward out of the rack, and its lid is off, all to reach a part "
                   "the size of a stick of gum. When the new one is in, the whole start happens again from the beginning. Every line of the "
                   "ledger now has a number in it. In the next generation, the R750, this card moved to the back wall, and every one of "
                   "those numbers became zero.",
            standard="The host is down, the cords are out and the lid is off to reach a drive the size of a stick of gum. Shutting down, "
                     "opening, closing and powering on again each add a line to the ledger. The R750 twin runs the same repair with a card "
                     "that opens through the rear wall, and all four of its lines are zero.",
            expert="Cold swap: drain, access, reassembly, full POST. The R750's rear hot-plug bay zeroes all four rows.")),
    closing=dict(
        novice="The server is working again and the two copies are being made equal. The time it was off is on the ledger for good.",
        standard="The host is back and the mirror is resynchronising. The time it was off stays on the ledger, and it is the reason the card "
                 "moved.",
        expert="Host up, resync running, host-off total fixed."))
