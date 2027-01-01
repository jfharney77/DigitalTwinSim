"""SEKM's tour: from the key taped to the door to the garage where nobody answers, and the bill for it."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "nobody-answers-in-the-garage"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short story about a server, the key to its drives, and a thief. It ends with a power cut, because the same lock that stops the thief can stop you.",
            standard="Seven stops with a server whose key is kept in another building, from an ordinary morning to a theft and a power cut.", expert="SEKM: theft coverage against boot dependency."),
    beats=[
        beat("drives-that-lock", "Drives that lock themselves", "Drives that lock themselves", ["server", "drives", "raid"], dict(
            novice="At the top is a server with eight drives. They scramble everything they store, and whenever the power goes off they lock. The card next to them gives them the key that opens them.",
            standard="Eight self-encrypting drives behind a RAID card. They lock whenever they lose power, and the card gives them the key at the next start.", expert="8 SEDs, PERC supplies the KEK."), ms=20_000),
        beat("key-on-the-door", "The key taped to the door", "The weak spot: the key travels along", ["garage", "garage-raid", "garage-drives"], dict(
            novice="At the bottom is the same server in a thief's garage. In the older way the card has the key in it. The thief plugs the server in, and it opens its own drives, politely, as it does every "
                   "morning. The lock only helped against someone who takes a single drive.",
            standard="With the key stored in the card, a server that is stolen whole opens its own drives in the garage. Locking protected single drives and nothing more.",
            expert="LKM: whole-server theft defeats it.")),
        beat("asks-every-morning", "The key moves out", "It asks for its key, and gets it", ["idrac", "key-server", "raid", "drives"], dict(
            novice="So the key moves to another building, at the top right. Now the server has to ask for it at every start. This morning the answer comes at once and the drives open. The people "
                   "who work with it notice nothing.",
            standard="Now the key sits on a key server in another building. The iDRAC asks for it at each start and passes it on. On an ordinary morning nobody notices.",
            expert="iDRAC fetches over KMIP per boot, nothing persisted."), whole=True, ms=26_000,
             question=question(L, dict(novice="That night a thief carries off the whole server, with all its drives and cards, and plugs it in at home. What can they read?",
                                       standard="A thief takes the whole server and starts it at home. What can they read?", expert="Whole-server theft, cold boot off-net?"),
                               [(dict(novice="Everything, because the server opened its drives only this morning", standard="Everything, the key was used this morning", expert="All, key cached"), False),
                                (dict(novice="Nothing, because the key isn't in the server and nobody will send it", standard="Nothing, nobody sends the key", expert="Nothing, no KMS"), True),
                                (dict(novice="Everything, if they take the drives out and put them into another computer", standard="Everything, in another computer", expert="All, via another host"), False)],
                               dict(novice="The drives locked the moment the plug was pulled. The key was only borrowed this morning, and in another computer the drives are just as locked.",
                                    standard="The drives locked when they lost power, and the key was never stored in the server.", expert="Power loss locks, key not persisted."))),
        beat(SIGNATURE_STEP_ID, "Nobody answers in the garage", "In the garage nobody answers", ["garage", "garage-idrac", "garage-drives"], dict(
            novice="The server starts in the garage. It looks for its key server, as it was taught to. There is no cable to the office, no one who knows it, and no answer. Eight dark squares. The "
                   "thief has the drives, the cards and the case, everything that was ever in that rack. The one thing missing was never there.",
            standard="In the garage the server asks as always, and there is no line from it to anywhere. All eight drives stay locked. The thief holds the entire server, and the key was in another "
                     "building the whole time.",
            expert="No KMS, no KEK: 8 locked. Possession of the chassis is not enough."), whole=True, ms=36_000),
        beat("nothing-seems-wrong", "A fault nobody sees", "Key server down, and a restart from the menu", ["idrac", "key-server", "drives"], dict(
            novice="Now an honest day. The key server has broken down, and our server is restarted from its menu. The drives had power all the time, so they stay open. Everything seems fine, and "
                   "that is the danger.",
            standard="The key server is down and the server is restarted warm. The drives never lost power and stay open. Unless somebody reads the warnings, the fault stays hidden.",
            expert="Warm reboot masks a dead KMS."), whole=True),
        beat("locked-out-at-home", "Locked out of your own server", "Then the power fails", ["drives", "idrac", "key-server"], dict(
            novice="Then the lights go out for a minute. The drives lock. The server asks, and nobody answers. Compare it with the garage: eight dark squares, there and here. The lock can't tell a "
                   "burglary from a power cut. This is the price of keeping the key elsewhere.",
            standard="After a power cut the drives are locked and the key server is still down. The server at home is now in the same state as the stolen one. The rule makes no exception for the owner.",
            expert="Cold boot, KMS down: indistinguishable from theft."), whole=True, ms=30_000),
        beat("the-spare", "Buy the spare first", "A spare key server answers", ["spare", "idrac", "drives"], dict(
            novice="A second key server answers, and the drives open. It should have been there from the start, in a different place. If all you have is one room, a key server in that room adds "
                   "little but a new way to be locked out. Try it under the map.",
            standard="The spare answers and the server is back. Set up a spare in another place before the first server depends on this. With a single room there is no other place, and a key "
                     "in the server may serve you better.",
            expert="Redundant KMS at a second site is part of the design, not an option. Single-site: consider LKM."), whole=True, ms=28_000),
    ],
)
