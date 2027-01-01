"""The tour: up to the drive that can be neither wiped nor smashed, and the two ways out."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .facts import ANSWERING, FAILED
from .leveling import L

SIGNATURE_STEP_ID = "cannot-wipe-must-not-smash"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk with forty broken drives, to see what happens to the names that are on them.",
            standard="Seven stops with forty failed drives: the guarantee, the data on them, the paid way out and the other one.", expert="KYHD in seven stops: exposure in the return flow, retention, encryption, custody."),
    beats=[
        beat("a-fair-swap", "A new drive for a broken one", "A drive fails, and a new one comes", ["drives", "parcel", "dell"], dict(
            novice="When a drive in a server breaks, Dell sends a new one and wants the old one back. That is a fair swap. The forty squares on the left are all the drives that broke in one firm in five years.",
            standard="Under guarantee a failed drive is exchanged, and the old one goes back to Dell. On the left are forty of them, five years' worth in one firm.",
            expert="Exchange under warranty, 40 failures in five years."), ms=20_000),
        beat("who-still-listens", "Most of them no longer listen", "Some still take an order, most don't", ["drives", "wiper"], dict(
            novice=f"A drive can wipe itself, if it can still be told to. {ANSWERING} of these can, the yellow ones. The others are silent, and what is written on them is probably still there.",
            standard=f"{ANSWERING} still take commands. {FAILED - ANSWERING} don't, and their data is probably intact.",
            expert=f"{ANSWERING} of {FAILED} responsive."), ms=26_000,
             question=question(L, dict(novice="A drive with customers' names on it has died, and you haven't bought any service. What may you do to it before it goes back?",
                                       standard="A drive with customer data has died, and there is no service. What may you do before it goes back?", expert="No KYHD, failed drive with customer data: permitted action before return?"),
                               [(dict(novice="Smash it, so that nobody can read it", standard="Destroy it", expert="Physical destruction"), False),
                                (dict(novice="Wipe it, if it still listens", standard="Wipe it, if it still answers", expert="Sanitize, if responsive"), True),
                                (dict(novice="Keep it and say nothing", standard="Keep it", expert="Retain it"), False)],
                               dict(novice="Dell wants the drive back and wants it whole, and it charges for one that is broken on purpose or doesn't arrive. Wiping is fine, if the drive still takes the order.",
                                    standard="Drives that are damaged or not returned are charged. Wiping is allowed, and Dell asks for it. It only works on a drive that answers.", expert="Damaged or missing returns are billable. Sanitization is expected where possible."))),
        beat(SIGNATURE_STEP_ID, "It can't be wiped, and it mustn't be smashed", "No service: wipe what you can, send the rest", ["drives", "wiper", "parcel", "dell", "hammer"], dict(
            novice=f"Look at the orange squares. {FAILED - ANSWERING} drives don't listen, so they can't be wiped. They have to go back whole, so they mustn't be smashed. That leaves the parcel. The drives that nobody could clean are the ones that "
                   "leave the building with everything on them.",
            standard=f"{ANSWERING} drives go through the wiping machine. The other {FAILED - ANSWERING} can't be wiped and may not be destroyed, so they travel as they are. The drives that can't be cleaned are exactly the ones that have to be handed over readable.",
            expert=f"{FAILED - ANSWERING} of {FAILED} returned with recoverable data: unresponsive to sanitize, destruction not permitted."), whole=True, ms=36_000),
        beat("they-stay", "Paid beforehand, they stay", "With the service, bought with the servers", ["drives", "contract", "cupboard"], dict(
            novice="With the service, Dell gives up its claim to the old drives. All forty stay in the building, in blue. The new ones still come, at no extra cost. It has to be bought before the first drive breaks.",
            standard="With Keep Your Hard Drive all forty stay, and the replacements come as before. The one condition is the date: it has to be bought before the system's first failure.",
            expert="KYHD: 40 retained, pre-failure purchase."), whole=True, ms=24_000),
        beat("without-the-key", "The other way: a drive without its key", "No service, but every drive encrypts itself", ["drives", "keys", "parcel", "dell"], dict(
            novice="Here is a way that needs no cupboard. These drives write everything in code, and the key stays at home. Then the parcel holds forty drives full of noise, and it can go.",
            standard="Drives that encrypt, with the keys kept elsewhere, can all go back. Whoever has this throughout may not need the service.",
            expert="Encryption at rest with off-box keys makes returns safe."), whole=True, ms=24_000),
        beat("too-late", "One server came too late", "Half and half, and one server too late", ["drives", "parcel", "dell", "cupboard"], dict(
            novice="In most firms some drives write in code and some don't. This firm bought the service for the second kind, but one server had already lost a drive. For that one it was too late, and its three drives are in the parcel, readable.",
            standard="Twenty encrypt, seventeen are covered, and three come from a server whose first drive had already failed when the service was ordered.",
            expert="20 encrypted, 17 retained, 3 ineligible and exposed."), whole=True, ms=22_000),
        beat("who-counts", "And who counts the cupboard?", "A year later, somebody counts the cupboard", ["cupboard", "list", "shredder"], dict(
            novice="This is the price. The drives are yours now, and so is the work. A year later two of the forty are missing, and none has been destroyed. If nobody locks, counts and shreds, the names get out by another door.",
            standard="The service leaves you the drives and the duty to destroy them. After a year two of forty can't be found and none has been shredded. Try your own mixture under the map on the first page.",
            expert="Custody is yours: 38 of 40 accounted for, none destroyed."), ms=26_000),
    ],
)
