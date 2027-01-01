"""The TPM card's tour: what it is good for, and the day on which a repair looks like a theft."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "a-repair-looks-like-a-theft"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short visit to a server that protects itself so well that it doesn't recognise its own repair.",
            standard="Eight stops around a small card, a broken board and a number with 96 digits.", expert="Board-bound TPM, sealed ESXi, and the board swap."),
    beats=[
        beat("a-small-card", "A card for one board", "A card that is plugged in once", ["card", "board"], dict(
            novice="In the middle is a server with its lid off. On its main board sits a card, no larger than a thumbnail. Once it is plugged in, the two belong together. If you pull the card out, it will never work again.",
            standard="The TPM card, plugged into the main board of a server. The two are bound to each other. Once removed, the card works on no board.", expert="TPM 2.0 module, bound to its system board."), ms=20_000),
        beat("it-keeps-the-key", "It keeps the key", "The settings are locked with it", ["card", "settings", "screen"], dict(
            novice="The system on this server has locked away its settings, and the key is in the card. Every morning the card looks around, finds everything as it was, and opens the lock. Nobody sees any of this.",
            standard="ESXi has locked its settings, and the card holds the key. At each start it finds the machine unchanged and opens them. Nobody has to know.", expert="Configuration sealed; unsealed at every unchanged boot.")),
        beat("a-thief", "What it is good for", "What it is good for", ["taken-out", "seen-from-inside"], dict(
            novice="If a thief takes the card or the disks, they get nothing. The card is dead, and the settings stay locked. So far it is a good purchase.",
            standard="A stolen card is dead, and stolen disks hold settings that stay locked. That is what it was bought for.", expert="Theft case: module unusable, configuration sealed."), ms=18_000),
        beat("eight-of-twelve", "Eight notes in a safe", "Eight keys go into the safe", ["fleet", "safe"], dict(
            novice="There are twelve servers. The key of each can be written down while it is running, and somebody has done it for eight. The four dark places in the safe belong to the bottom row of servers.",
            standard="Twelve servers, and eight keys in the safe. The four dark places belong to the bottom row above.", expert="8 of 12 recovery keys escrowed."), ms=26_000,
             question=question(L, dict(novice="Now the main board of one server breaks. The technician takes the card from the old board and puts it on the new one. What happens?",
                                       standard="A board breaks. The technician moves the old TPM card to the new board. What happens?", expert="Old TPM moved to the new board. Result?"),
                               [(dict(novice="Everything is as before, because the card has the key", standard="All is as before, the card has the key", expert="Unseals normally"), False),
                                (dict(novice="The card doesn't work there, and the written number is needed", standard="The card doesn't work there, and the recovery key is needed", expert="TPM dead, recovery key required"), True),
                                (dict(novice="The card thinks of theft and wipes the disks", standard="The card erases the disks", expert="Disks wiped"), False)],
                               dict(novice="The card belonged to the old board and to no other. It wipes nothing. It just keeps silent.", standard="Taking the card out breaks its bond, and it can't be used on any board. The disks aren't "
                                                                                                                                         "touched.", expert="Removal breaks the binding. No data is erased."))),
        beat(SIGNATURE_STEP_ID, "A repair looks like a theft", "A board breaks, and a new one goes in", ["card", "settings", "screen", "seen-from-inside"], dict(
            novice="So a new card comes with the new board. Now try to see it as the server does. It wakes up, and the board is strange, the card is strange, and somebody wants to get in. It can't tell a technician from a "
                   "thief. The disks are whole, the technician has done everything right, and the server refuses. It asks for a number with 96 digits.",
            standard="The new board has a new card, and that card has never seen the lock. From inside, an honest repair and a theft look the same: strange board, strange card. Nothing has been stolen and every disk is whole, "
                     "and still the server stops and asks for its recovery key.",
            expert="Board and TPM swapped: unseal fails by design. Repair and tamper are indistinguishable; recovery key prompt."), whole=True, ms=36_000),
        beat("out-of-the-safe", "The number from the safe", "Somebody types in the key", ["safe", "screen"], dict(
            novice="This server was one of the eight. The number is in the safe, and after ten minutes everything runs again. A minute's work two years ago has been worth it.",
            standard="It was one of the eight. The key is typed in, the settings are saved again, and the new card takes over.", expert="Key from escrow, boot, save. Done."), whole=True, ms=20_000),
        beat("one-of-the-four", "One of the other four", "A board breaks in one of the other four", ["safe", "taken-out", "screen"], dict(
            novice="A year later it hits the bottom row. Its place in the safe is dark. The only key was in the old card, and the old card is dead. The system has to be installed from the beginning. The card protected the server "
                   "from everybody, and its owner was one of them. So write the numbers down today, all of them.",
            standard="The next board breaks in the bottom row, where nobody had written the key down. It was only in the dead card, so ESXi has to be installed anew. The card keeps everyone out who has no key, and that "
                     "includes its owner. All twelve belong in the safe.",
            expert="No escrowed key: reinstall. Escrow all hosts, and re-export after repairs."), whole=True, ms=28_000),
    ],
)
