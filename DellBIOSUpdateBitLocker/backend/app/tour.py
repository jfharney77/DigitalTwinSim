"""The tour: a silent chip, two messengers with one file, and a blue morning on which nothing is broken."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "nobody-told-the-lock"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk into a locked laptop on the night when it gets a new version of the program that starts it.", standard="Seven stops through one BIOS update, delivered in two ways.", expert="BIOS update against a TPM-sealed BitLocker key."),
    beats=[
        beat("a-chip-with-a-key", "A chip with a key", "The chip opens the disk every morning", ["laptop"], dict(
            novice="In the middle is the inside of a laptop. Its disk is locked. Each morning a small chip looks at the machine, finds it as it was yesterday, and opens the disk. Nobody notices that there is a lock at all.",
            standard="Inside one laptop. The disk is encrypted, and the chip releases the key at each start if the machine is as it was.", expert="TPM-sealed BitLocker, silent unlock."), ms=20_000),
        beat("a-number-for-emergencies", "A number for emergencies", "For emergencies there is a number", ["numbers", "fleet"], dict(
            novice="There is a second way in, for bad days: a number with 48 digits. Every laptop has its own. Whether anybody kept them is a good question.",
            standard="If the chip refuses, a recovery key of 48 digits opens the disk. Each laptop has its own, and somebody has to have kept it.", expert="48-digit recovery keys, escrow unknown."), whole=True),
        beat("one-parcel", "One parcel, two messengers", "The evening before", ["dell-tool", "windows-update", "bios"], dict(
            novice="Tonight the program that starts the laptop gets a new version. Two messengers can bring it, one on the left and one on the right. What they bring is exactly the same.",
            standard="A new BIOS is due for 200 laptops. Dell's tool on the left and Windows Update on the right carry the same file.", expert="One BIOS image, two channels."), whole=True, ms=20_000),
        beat("a-tap-on-the-shoulder", "A word beforehand", "Dell's tool tells the lock first", ["dell-tool", "chip", "bios", "fleet"], dict(
            novice="Dell's tool has a word with the lock first: look away tonight, something will change. It delivers, the laptop restarts, and the chip learns the new state. In the morning everything is as always.",
            standard="Dell's tool suspends the lock, delivers and lets the laptop restart. The chip learns the new state, and all 200 start as usual.", expert="Suspend, flash, reseal: 200 clean boots."), whole=True, ms=26_000,
             question=question(L, dict(novice="On another morning, after an update, the screen is blue and asks for 48 digits. What is broken?", standard="After an update a laptop asks for 48 digits. What is broken?",
                                       expert="Recovery prompt after an update. What failed?"),
                               [(dict(novice="The disk, because the laptop can't read it any more", standard="The disk", expert="The drive"), False),
                                (dict(novice="The update, because it was fine before", standard="The update", expert="The firmware image"), False),
                                (dict(novice="Nothing. The lock saw a change that nobody had told it about", standard="Nothing: the lock saw a change and nobody had told it", expert="Nothing: no suspend before the flash"), True)],
                               dict(novice="The chip compares today with yesterday. It can't tell a repair from a break-in, so it asks.", standard="The chip sees a changed machine and can't tell an update from tampering. It asks for the key.",
                                    expert="A PCR change is a PCR change; the TPM can't judge intent."))),
        beat(SIGNATURE_STEP_ID, "Nobody told the lock", "The same file, and nobody told the lock", ["windows-update", "chip", "screen", "fleet"], dict(
            novice="The same file came from the right this time, and the messenger said nothing. In the morning the chip compares, finds something new, and keeps the key. Behind it the disk is whole and every file is there. In the worst case all 200 laptops ask for their "
                   "number at once. The file is good. The lock did what it was bought for, because this is exactly what a thief's tampering would look like.",
            standard="Windows Update delivered the same BIOS and didn't suspend the lock. The chip sees a changed machine and keeps the key. In the worst case all 200 stop. The file is good, the disk is whole, and the lock can't tell an update from tampering.",
            expert="Same binary, no suspend: 200 prompts at worst. TPM and BitLocker behave as designed."), whole=True, ms=36_000),
        beat("reading-out-digits", "31 hours on the telephone", "185 numbers are found", ["numbers", "help-desk"], dict(
            novice="Now it matters who kept the numbers. For 185 laptops somebody did, and reading them out takes almost 31 hours. Fifteen squares are empty.",
            standard="185 keys are found, and reading them out takes almost 31 hours. For 15 laptops nobody kept one.", expert="185 keys, 31 h. 15 gaps in escrow.")),
        beat("fifteen-empty", "Settled long before", "Fifteen begin again, empty", ["fleet", "numbers"], dict(
            novice="Those fifteen are emptied and begin again. The blue squares are laptops that work, without anything that was on them. It costs ten minutes to look for your own number, and it can be done only while the laptop still starts. Under the map on the first page you can "
                   "see how much hangs on it.",
            standard="Fifteen laptops are installed anew and lose what was only on them. So find the keys while the laptops still start, and let a tool bring the update that suspends the lock. The panel under the map shows both.",
            expert="15 reinstalls. Verify escrow first, then push firmware by a channel that suspends."), whole=True, ms=26_000),
    ],
)
