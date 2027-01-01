"""The tour: a mouse, a guard, the wrong way out, the papers, and the next desk."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "the-reader-shows-its-papers"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk from a finger to a computer, to see why one reader is let in and another is turned away.",
            standard="Seven stops from the sensor in the mouse to the office of a hundred people.", expert="MS526C: ESS over USB, enrollment scope, and the toggle."),
    beats=[
        beat("a-mouse", "A mouse that knows a finger", "A mouse that knows a finger", ["sensor", "chip"], dict(
            novice="This is a mouse, seen from above. Behind the wheel is a field for a finger. The chip below it remembers the finger and compares it, all inside the mouse.",
            standard="A wired mouse with a fingerprint sensor. The chip under it stores the fingerprint and compares it. The cable carries only the result.",
            expert="Match-on-chip in a wired mouse."), ms=20_000),
        beat("the-guard", "A guard at the door", "A strict way to sign in", ["guard", "room", "pin"], dict(
            novice="On the PC's side there is a guard. Windows calls this Enhanced Sign-in Security. A reader without papers gets no further. A PIN always works.",
            standard="Windows' strict sign-in works with a certificate check and a walled-off part of the system. A PIN is always the way back.",
            expert="ESS: certificate gate, VBS isolation, PIN fallback."), whole=True, ms=20_000),
        beat("everybody-types", "Everybody types", "Nobody has a reader", ["pin", "account", "people"], dict(
            novice="A hundred people at a hundred desks. They have no reader, so all of them type a PIN. They are the blue squares.",
            standard="100 desktops without a reader. Protected, and everybody types a PIN.",
            expert="ESS on, 100 on PIN."), whole=True, ms=18_000),
        beat("the-wrong-way-out", "The wrong way out", "Forty bring their own reader", ["old-reader", "guard", "account"], dict(
            novice="Forty people plug in a reader of their own. To make it work they have to send the guard home. Now they sign in with a finger, and nobody checks what is at the other end of the cable.",
            standard="Forty people use a reader without a certificate, and switch the protection off for it. The finger works, and the check is gone.",
            expert="40 non-ESS sensors, ESS off."), whole=True, ms=24_000,
             question=question(L, dict(novice="Now the guard is back. This mouse hangs on a cable too, and it is let in. Why?", standard="With the protection on, readers on a cable are turned away. Why is this mouse accepted?",
                                       expert="ESS on, USB sensor accepted. Why?"),
                               [(dict(novice="It takes a sharper picture of the finger", standard="Its sensor has a higher resolution", expert="Better sensor"), False),
                                (dict(novice="It is a Dell mouse on a Dell computer", standard="It comes from the maker of the PC", expert="Same vendor"), False),
                                (dict(novice="It can prove what it is, and compares the finger itself", standard="It carries a certificate from the factory and compares the finger itself", expert="Embedded certificate, match on chip"), True)],
                               dict(novice="The guard doesn't care about the picture or the maker's name. It wants proof that this reader keeps fingers safe, and that proof is put in at the factory.",
                                    standard="Windows asks for two things: a comparison inside the reader, and a certificate that was burned in at the factory. Any maker can have both.",
                                    expert="Match-on-chip plus Microsoft-issued certificate. Vendor-neutral."))),
        beat(SIGNATURE_STEP_ID, "The reader shows its papers", "The mouse shows its papers", ["chip", "guard", "room", "account"], dict(
            novice="Follow the green line. The finger stays on the left, inside the mouse. The mouse says \"yes\", and it shows the papers it got at the factory. The guard checks them, and then the \"yes\" may go into the "
                   "sealed room and open the account. A stranger's box that only shouted \"yes\" would be stopped at the door. All hundred squares are green.",
            standard="The comparison happens in the mouse, and the answer \"yes\" goes over the cable. What makes it worth something is the certificate: Windows knows that the answer comes from a reader of the right kind "
                     "and not from any box that has learned to say yes. All 100 people sign in with a finger, with the protection on.",
            expert="Certificate-backed secure session makes the match result trustworthy. ESS on, 100 of 100 by fingerprint."), whole=True, ms=36_000),
        beat("the-next-desk", "The price: the next desk", "Ten people change desks", ["chip", "pin", "people"], dict(
            novice="Ten people sit at other desks this week. The mouse there knows somebody else. It says \"no\", and the ten type their PIN. What makes the finger safe, that it never leaves the mouse, also keeps it from coming along.",
            standard="At another desk the mouse doesn't know you, and you're back to the PIN. The finger is safe because it never leaves the mouse, and for the same reason it can't follow you.",
            expert="Device-bound templates: roamers fall back to PIN."), whole=True, ms=24_000),
        beat("undone", "How it gets undone", "A small nuisance undoes it", ["old-reader", "guard", "people"], dict(
            novice="After a few days the ten bring their old readers and send the guard home. That counts for everybody who uses these ten PCs. A safeguard that annoys people needs a lock on its switch.",
            standard="The ten switch the protection off, and it is off for the whole PC. So let IT lock that setting, and if people often change desks, choose something they can carry. Try it with your own office under the map "
                     "on the first page.",
            expert="System-wide toggle: enforce by policy. For hot desks use FIDO2 keys."), whole=True, ms=24_000),
    ],
)
