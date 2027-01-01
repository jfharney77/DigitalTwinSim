"""Forty broken drives, and where each of them and its data end up.

The ledger counts the drives: unreadable when they left, kept in the building, or
gone with data that can still be read. The three always add to forty.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import ANSWERING, FAILED
from .leveling import L

ACT_PHASE = "replace"
ACT_TITLE = "Forty drives fail in five years. Follow the data on them"
INTRO = L(
    novice="When a disk drive in a server breaks, Dell sends a new one and the broken one goes back. The names of the customers may still be on it, and because it is broken, it can't be "
           "wiped any more. Watch where forty broken drives go, and which of them can still be read when they leave.",
    standard="A failed drive goes back under guarantee, often with its data on it, because a dead drive takes no order to wipe itself. Forty of them are followed here: without the service, "
             "with it, and with encryption in its place.",
    expert="RMA of 40 failed drives: sanitize if responsive, retain under KYHD, or rely on encryption at rest.")


def may_buy(failures_so_far: int) -> bool:
    """The service is sold for a system only until its first drive has failed."""
    return failures_so_far == 0


def fates(encrypted: int, covered: int, answering: int) -> tuple[int, int, int]:
    """Unreadable, kept, and gone with readable data.

    ``covered`` and ``answering`` count among the drives that don't encrypt, and
    ``answering`` among those of them that have to go back.
    """
    going_back = FAILED - encrypted - covered
    assert 0 <= going_back and 0 <= answering <= going_back
    return encrypted + answering, covered, going_back - answering


def book(unreadable: int, kept: int, gone: int):
    return ledger("Where the broken drives are", "drives",
                  [("Sent back, and nobody can read them", unreadable), ("Kept in the building", kept), ("Gone, and still readable", gone)],
                  "Drives that failed in five years", "illustrative")


def _step(label: str, when: str, prose: dict[str, str], *, encrypted: int = 0, covered: int = 0, wiped: int = 0, missing: int = 0, hold: int = 3) -> dict:
    unreadable, kept, gone = fates(encrypted, covered, wiped)
    kept, gone = kept - missing, gone + missing
    back = FAILED - encrypted - covered
    sent = encrypted + back
    looks = [
        look("drives", f"{gone} readable and gone" if gone else "none lost", tone="warn" if gone else "good", cells=[("good", unreadable), ("second", kept), ("warn", gone)]),
        look("wiper", f"{wiped} fit through" if wiped else ("not needed" if not back else "none answers"), tone="good" if wiped else "off"),
        look("parcel", f"{sent} drives" if sent else "none", tone=("warn" if back - wiped else "good") if sent else "off"),
        look("dell", f"{back - wiped} can be read" if back - wiped else ("none can be read" if sent else "nothing arrives"),
             tone=("warn" if back - wiped else "good") if sent else "off", cells=[("good", encrypted + wiped), ("warn", back - wiped)]),
        look("cupboard", (f"{kept} kept" if not missing else f"{kept} of {covered} there") if covered else "empty", tone=("warn" if missing else "second") if covered else "off",
             cells=[("second", kept), ("warn", missing)]),
        look("contract", "bought in time" if covered == FAILED else (f"for {covered} drives" if covered else "not bought"), tone="second" if covered else "off"),
        look("hammer", "allowed" if covered == FAILED else ("if kept" if covered else "forbidden"), tone="second" if covered else "warn"),
        look("keys", "elsewhere" if encrypted else "no keys", tone="good" if encrypted else "off"),
        look("list", ("2 missing" if missing else "all there") if covered else "no use", tone=("warn" if missing else "second") if covered else "off"),
        look("shredder", "0 done" if covered else "no use", tone="on" if missing else "off"),
    ]
    lines = []
    if wiped:
        lines += [line("drives", "wiper", f"{wiped}", tone="good", weight=wiped / FAILED), line("wiper", "parcel", tone="good", weight=wiped / FAILED)]
    if sent - wiped:
        lines.append(line("drives", "parcel", f"{sent - wiped}", tone="warn" if back - wiped else "good", weight=(sent - wiped) / FAILED))
    if sent:
        lines.append(line("parcel", "dell", tone="warn" if back - wiped else "good", weight=sent / FAILED))
    if covered:
        lines.append(line("drives", "cupboard", f"{covered}", tone="second", weight=covered / FAILED))
    lit = ["drives", *(["wiper"] if wiped else []), *(["parcel", "dell"] if sent else []), *(["cupboard", "contract"] if covered else ["hammer"]), *(["keys"] if encrypted else []),
           *(["list", "shredder"] if missing else [])]
    return step(L, ACT_PHASE, label, prose, when=when, lit=lit, looks=looks, lines=lines, hold=hold, book=book(unreadable, kept, gone),
                readouts=[readout("readable and out of the building", f"{gone} of {FAILED}"), readout("still in the building", str(kept))])


def simulate() -> list[IdeaState]:
    return number([
        step(L, SETUP, "A drive fails, and a new one comes", dict(
            novice="A server keeps its data on a row of drives, each about the size of a paperback. One of them stops working. Dell sends a new one under the guarantee, and in return it wants the broken one back. "
                   "In this story that happens forty times in five years.",
            standard="Under guarantee a failed drive is swapped for a new one, and the old one belongs to Dell again. The squares on the left are forty such drives, the failures of five years in one firm.",
            expert="Standard exchange: replacement ships, failed part is returned. 40 failures over five years."),
             when="over five years", lit=["drives", "parcel", "dell"], looks=[look("drives", f"{FAILED} failed", cells=[("off", FAILED)]), look("parcel", "to Dell")],
             lines=[line("drives", "parcel"), line("parcel", "dell")]),
        step(L, SETUP, "Some still take an order, most don't", dict(
            novice=f"What is on them? A drive can be told to wipe itself, but only if it still listens. Of these forty, {ANSWERING} still do: they are yellow. The other {FAILED - ANSWERING} are silent. Perhaps only the motor is "
                   "dead, and the surface with the names on it is in good order.",
            standard=f"{ANSWERING} of the {FAILED} still answer, in yellow, and could be wiped. {FAILED - ANSWERING} don't, in grey. A dead motor or a dead circuit board says nothing about the data, which may be complete.",
            expert=f"{ANSWERING} responsive, {FAILED - ANSWERING} not. Failure of motor or electronics leaves the media intact."),
             when="on the workbench", lit=["drives", "wiper"], looks=[look("drives", f"{ANSWERING} still answer", cells=[("on", ANSWERING), ("off", FAILED - ANSWERING)]), look("wiper", "small door")]),
        _step("No service: wipe what you can, send the rest", "with nothing bought", dict(
            novice=f"Nothing was bought beforehand, so all forty have to go back. The {ANSWERING} that listen are wiped first. The other {FAILED - ANSWERING} can't be. And they mustn't be smashed either, because Dell charges for a drive that "
                   "comes back damaged. So they travel in an honest parcel with everything still on them.",
            standard=f"All forty go back. {ANSWERING} are wiped. {FAILED - ANSWERING} no longer take the order, and Dell asks customers not to destroy a drive before they return it and charges for damaged ones. So {FAILED - ANSWERING} leave the building "
                     "and could be read by someone with the right tools.",
            expert=f"{ANSWERING} sanitized, {FAILED - ANSWERING} returned with recoverable data. Physical destruction before return is chargeable."), wiped=ANSWERING, hold=5),
        _step("With the service, bought with the servers", "paid beforehand", dict(
            novice="Now the firm paid for the service on the day it bought the servers. Dell still sends a new drive each time, and gives up its claim to the old one. All forty go into a steel cupboard in the same building. "
                   "None of them has travelled anywhere.",
            standard="The service was bought with the servers. Each replacement comes as before, and the failed drive stays. Forty drives in the cupboard, none on the road, and it no longer matters which of them still answer.",
            expert="KYHD in place from purchase: 40 retained, none returned."), covered=FAILED, hold=4),
        _step("No service, but every drive encrypts itself", "with keys elsewhere", dict(
            novice="Another way. These drives write everything in a secret code, and the key to it is kept on a different machine. Without the key, a drive holds only noise, whether it is dead or alive. All forty can go "
                   "back in the parcel, and nobody can read a word.",
            standard="Every drive encrypts what it stores, and the keys are held on another system. Then a dead drive is as unreadable as a wiped one, and all forty can travel. This does the job without the service.",
            expert="Encryption at rest with external key management: all 40 returnable, KYHD redundant."), encrypted=FAILED, hold=4),
        _step("Half and half, and one server too late", "a mixed firm", dict(
            novice="Most firms are a mixture. Twenty of the drives encrypt, and they travel safely. For the others the service was bought, but one server had already lost a drive when somebody thought of it, and then it can't "
                   "be bought any more. Its three dead drives go back as they are.",
            standard="Twenty drives encrypt and go back. Seventeen are covered and stay. Three came from a server that had already had a failure when the service was ordered. Dell sells it only before the first one, so "
                     "those three go back, and none of them can be wiped.",
            expert="20 encrypted, 17 retained, 3 exposed: ineligible after the first failure."), encrypted=20, covered=17, hold=4),
        _step("A year later, somebody counts the cupboard", "one year later", dict(
            novice="Back to the firm that keeps them all. A year on, somebody opens the cupboard with the list in hand. There should be forty drives, and there are thirty-eight. Nobody has destroyed any, and nobody knows where the "
                   "two are. The service left the drives with the firm, and the job of guarding and destroying them came along.",
            standard="Forty were put in, and 38 are there. Dell doesn't have the drives, so nobody shreds them unless the customer does. A cupboard that isn't counted and emptied is a slower way to lose the same data.",
            expert="38 of 40 accounted for. Custody and destruction are the customer's under KYHD."), covered=FAILED, missing=2, hold=4),
    ])


def _answer(encrypted: int, covers: float, answers: float):
    plain = FAILED - encrypted
    covered = int(plain * covers)
    wiped = int((plain - covered) * answers)
    unreadable, kept, gone = fates(encrypted, covered, wiped)
    if not gone:
        said = "No drive leaves the building with readable data." + (f" {kept} are yours to guard and to destroy." if kept else " There is nothing to guard either.")
        return book(unreadable, kept, gone), said, "good"
    verb = "drive leaves" if gone == 1 else "drives leave"
    return book(unreadable, kept, gone), f"{gone} {verb} the building with data that can still be read.", "warn"


WHAT_IF = what_if(
    "Your own forty drives",
    L(novice="Choose how many of the drives write in code, for how many of the others the service was bought, and how many broken drives still listen. Look for the ways to get the last line of the ledger to nothing.",
      standard="Choose how many drives encrypt, how much of the rest the service covers, and how many dead drives still answer. Only two things bring the last row to nothing whatever state the drives are in: "
               "encryption for all, or the service for all that don't encrypt.",
      expert="Exposure by encryption share, KYHD coverage and responsiveness at failure."),
    [("encrypted", "Drives that encrypt", [("none", 0), ("half of them", FAILED // 2), ("all of them", FAILED)], 0),
     ("covers", "Service bought for the others", [("no", 0.0), ("for half", 0.5), ("for all, in time", 1.0)], 0),
     ("answers", "Broken drives that still answer", [("none", 0.0), (f"{ANSWERING} of {FAILED}", ANSWERING / FAILED), ("three in four", 0.75), ("every one", 1.0)], 1)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="Broken, and not yet sent or kept",
    second="Kept in the building, and what allows it",
    good="Nobody can read it",
    warn="Gone and readable, or forbidden",
    ledger={"Sent back, and nobody can read them": "good", "Kept in the building": "second", "Gone, and still readable": "warn"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
