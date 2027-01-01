"""The tour: from a password on every disk to a found order that opens nothing, and the fire after it."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "the-found-letter-opens-nothing"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk from a password that is on every disk to a seal that nobody can copy, and to the day the stamp is lost.",
            standard="Seven stops along the way of a sealed order, up to a thief who finds one and a safe that burns.", expert="Signed BIOS configuration: replay, tampering, key loss."),
    beats=[
        beat("a-secret-on-every-disk", "A secret on a thousand disks", "The old way: one password for all", ["old-way", "pcs"], dict(
            novice="On the right are a company's thousand PCs, five to a square. They all have the same password below Windows, and it has been sent to every one of them. Find it "
                   "on one laptop, and you have the key to all.",
            standard="A thousand PCs with one BIOS password. It travels in every package that changes a setting, so there are a thousand copies to find.",
            expert="Baseline: shared password, 1,000 copies."), ms=22_000),
        beat("stamp-and-pattern", "One stamp, many pictures of its seal", "A stamp, and the pattern of its seal", ["safe", "pattern", "one-pc"], dict(
            novice="Here is another way. At the top left, one stamp in a safe. At the bottom right, inside each PC, a picture of the seal it makes. With the picture you can tell a real "
                   "seal from a fake. You can't make a seal with it.",
            standard="The private key makes seals and stays in the safe. The PCs get the public key, which checks them. It may be read by anyone.",
            expert="Private key in the HSM, public key on the endpoint."), whole=True),
        beat("nine-hundred-learn-it", "Nine hundred learn the seal", "The pattern goes out", ["pcs", "desk"], dict(
            novice="The picture is sent out. Nine hundred PCs have it, the blue squares. The grey hundred are too old for this or could not be reached, and that is part of the "
                   "truth of every such plan.",
            standard="900 PCs hold the public key and wait. 100 can't take part and stay as they were.", expert="900 provisioned, 100 left out."), whole=True, ms=20_000),
        beat("the-first-order", "An order for each of them", "The first order: no start from USB", ["safe", "desk", "order", "pcs"], dict(
            novice="The server writes nine hundred orders, one for each PC, and has them sealed. Each says: do not start from a USB stick. Every PC checks the seal and obeys. The "
                   "used orders stay behind on the disks.",
            standard="900 orders, one for each PC, sealed with the key from the safe. All 900 switch off starting from USB. The spent orders stay on the disks.",
            expert="900 device-specific signed payloads applied. Spent payloads remain on disk."), whole=True, ms=26_000,
             question=question(L, dict(novice="A thief reads everything on one laptop's disk, and finds a sealed order. What can they change with it on the other laptops?",
                                       standard="A thief has the whole disk of one laptop, a sealed order included. What can they change on the others?",
                                       expert="One endpoint fully read, signed payload included. Blast radius?"),
                               [(dict(novice="Everything, as with the password", standard="Every setting", expert="The fleet"), False),
                                (dict(novice="Only the setting that the order is about", standard="The one setting in the order", expert="That one attribute"), False),
                                (dict(novice="Nothing at all", standard="Nothing", expert="None"), True)],
                               dict(novice="The order is addressed to one PC and works once. Change a word in it, and the seal no longer fits.",
                                    standard="The order names one PC, its number is spent, and any change breaks the seal.", expert="Device-bound, nonce spent, signature breaks on edit."))),
        beat(SIGNATURE_STEP_ID, "The found order opens nothing", "A found order opens nothing", ["stolen", "one-pc", "pattern", "order-number"], dict(
            novice="The thief tries the order on another laptop. The number is used up. They change the address, and now the seal is wrong. Look at the squares above: not one has "
                   "changed. They can read the picture of the seal too, and it doesn't help. Everything on this disk may be read by anyone. With the old password, the same disk "
                   "would have opened a thousand PCs.",
            standard="The stolen order fails on all three checks: it is for another PC, its number is spent, and a changed word breaks the seal. The public key beside it helps "
                     "nobody. The same disk with a password on it would have opened all 1,000.",
            expert="Replay and tampering both fail in firmware. Compromise of one endpoint yields nothing for the other 999."), whole=True, ms=38_000),
        beat("the-safe-burns", "The other side of one key", "The safe is lost, and nobody can seal", ["safe", "desk", "pcs"], dict(
            novice="Now the safe burns, with the only stamp in it. The PCs are still well protected. They are protected from their owner too. A new order can be written, and nobody can "
                   "seal it.",
            standard="The only private key is lost. 900 PCs keep their settings and refuse every new order, because none can be signed.",
            expert="Key loss: fleet frozen at its last configuration."), whole=True, ms=24_000),
        beat("a-second-safe", "A second stamp in another building", "The same day, with a second safe", ["second-safe", "desk", "pcs"], dict(
            novice="A PC can know seven seals. With a second stamp in another building, and its picture on every PC from the first day, the fire is an ordinary bad day. Try under the map "
                   "on the first page how many safes you can lose.",
            standard="Up to seven order keys fit on a PC. A second one, brought in at the start, keeps the fleet in hand. The panel on the first page lets you lose safes one by one.",
            expert="Provision a second off-site command key on day one. Max seven."), whole=True, ms=24_000),
    ],
)
