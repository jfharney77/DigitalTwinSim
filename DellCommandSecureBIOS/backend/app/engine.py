"""A thousand PCs that obey only sealed orders, and what a thief, a fire and a second safe change.

The ledger sorts the 1,000 PCs into those that have carried out the newest order,
those that have a lock and wait, and those that have no lock. The total never moves.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import MAX_ORDER_KEYS, PCS, REACHED
from .leveling import L

ACT_PHASE = "order"
ACT_TITLE = "Send an order to a thousand PCs, and let a thief find one"
INTRO = L(
    novice="Every PC has settings that sit below Windows, for example whether it may start from a stranger's USB stick. A company wants to change them on all its PCs "
           "and wants nobody else to be able to. Here each PC learns to recognise a seal. It obeys an order that carries the seal and ignores all others. "
           "Watch what a thief can do with an order found on a stolen laptop, and what happens when the stamp that makes the seal is lost.",
    standard="Dell Command Secure BIOS Configuration changes the settings below Windows with signed orders. Each PC holds a public key, which checks a seal and cannot "
             "make one. The private key that makes seals lies in one safe. A stolen order opens nothing, and a lost safe stops every new order.",
    expert="PKI-signed BIOS configuration: public keys on the endpoint, private key in an HSM, a nonce in every payload. Replay fails; so does everything after key loss.")

#: One square of the PC block stands for this many machines.
PER_CELL = 5


def sort_pcs(reached: int, can_seal: bool, sent: bool = True) -> tuple[int, int, int]:
    """PCs that have done the newest order, that wait with a lock, and that have no lock."""
    done = reached if can_seal and sent else 0
    return done, reached - done, PCS - reached


def obeys(address_fits: bool, number_is_new: bool, seal_fits: bool) -> bool:
    """A PC carries out an order only if all three are right."""
    return address_fits and number_is_new and seal_fits


def book(done: int, waits: int, none: int):
    return ledger("Where the company's PCs stand", "PCs",
                  [("Have carried out the newest order", done), ("Have a lock and wait", waits), ("Have no lock", none)],
                  "All PCs of the company", "illustrative")


def _step(label: str, when: str, count: tuple[int, int, int], prose: dict[str, str], *, lit: list[str], text: str, looks=(), lines=(), keys: int, hold: int = 3) -> dict:
    done, waits, none = count
    pcs = look("pcs", text, tone="good" if done else "second" if waits else "off",
               cells=[("good", done // PER_CELL), ("second", waits // PER_CELL), ("off", none // PER_CELL)])
    spare = [] if any(k.region_id == "second-safe" for k in looks) else [look("second-safe", "empty", tone="off")]
    return step(L, ACT_PHASE, label, prose, when=when, lit=["pcs", *lit], looks=[pcs, *looks, *spare], lines=lines, hold=hold, book=book(*count),
                readouts=[readout("private keys on the PCs", "0"), readout("safes that can seal an order", str(keys))])


_SEALED = [line("safe", "desk", tone="on", weight=0.3), line("desk", "order", tone="on", weight=0.4), line("order", "pcs", tone="on", weight=0.7)]


def simulate() -> list[IdeaState]:
    none = (0, 0, PCS)
    waiting = sort_pcs(REACHED, True, sent=False)
    done = sort_pcs(REACHED, True)
    stuck = sort_pcs(REACHED, False)
    return number([
        step(L, SETUP, "The old way: one password for all", dict(
            novice="Many companies protect these settings with a password, the same one on every PC. To change a setting, they send out a small package with the password "
                   "inside. So the secret has been on a thousand disks. Whoever finds it on one laptop can change the settings on all of them.",
            standard="With one BIOS password for 1,000 PCs, the password travels in the package that changes the setting. That makes 1,000 copies, and one of them "
                     "is enough to open every PC.",
            expert="Shared BIOS password embedded in the package: 1,000 copies of one secret."),
             when="the years before", lit=["old-way", "pcs"],
             looks=[look("old-way", "1,000 copies", tone="warn"), look("pcs", "same password on all", tone="warn", cells=[("warn", PCS // PER_CELL)])]),
        step(L, SETUP, "A stamp, and the pattern of its seal", dict(
            novice="The new way works like a wax seal. There is one stamp, and it stays in a safe. Every PC gets a drawing of the seal, so that it can tell a real one "
                   "from a fake. Anyone may look at the drawing. Nobody can make a stamp from it.",
            standard="The stamp is a private key and lies in a safe. The drawing is the public key and lies on the PC in plain view. It can check a seal and cannot "
                     "make one, so there is nothing on the PC worth stealing.",
            expert="Private key in the HSM, public key in the BIOS. The endpoint holds no secret."),
             when="Monday, 09:00", lit=["safe", "one-pc", "pattern"],
             looks=[look("safe", "1 key", tone="on"), look("pattern", "in plain view", tone="second")]),
        _step("Nothing is prepared yet", "Monday, 10:00", none, dict(
            novice="The company has a thousand PCs. None of them knows the seal, so none would obey a sealed order. On each of them, a stranger with a USB stick could "
                   "start the PC with a system of their own.",
            standard="1,000 PCs without a lock. All of them may still be started from a USB stick.",
            expert="0 provisioned. USB boot enabled fleet-wide."),
            lit=["usb", "one-pc"], text="no lock on any", keys=1,
            looks=[look("safe", "1 key", tone="on"), look("usb", "allowed", tone="warn"), look("pattern", "none", tone="off")]),
        _step("The pattern goes out", "Tuesday", waiting, dict(
            novice="The drawing of the seal is brought to every PC that can be reached. Nine hundred have it now, shown in blue. A hundred are too old to understand the "
                   "procedure, or have been in a cupboard for months. No setting has changed yet.",
            standard="900 PCs get the public key. 100 are too old or out of reach and stay without a lock. The 900 now wait for an order.",
            expert="900 provisioned, 100 unsupported or offline. No setting changed yet."),
            lit=["desk", "pattern", "one-pc"], text="900 know the seal", keys=1,
            looks=[look("safe", "1 key", tone="on"), look("desk", "sends patterns", tone="second"), look("pattern", "1 of 7", tone="second"), look("usb", "allowed", tone="warn")],
            lines=[line("desk", "pcs", tone="second", weight=0.7)]),
        _step("The first order: no start from USB", "Wednesday", done, dict(
            novice="Now the order: do not start from USB. The server writes one for each PC, with that PC's address and a number that is good for one use, and the stamp in "
                   "the safe seals it. Each PC looks at the seal, finds it right and obeys. Green squares have done it.",
            standard="The server makes 900 orders, each for one PC and with a number that is used up on arrival. The key in the safe signs them. 900 PCs check the seal and "
                     "switch off starting from USB.",
            expert="900 payloads, each device-specific with a nonce, HSM-signed, verified in the BIOS. USB boot off."),
            lit=["safe", "desk", "order", "one-pc", "pattern", "usb"], text="900 have obeyed", keys=1, lines=_SEALED, hold=4,
            looks=[look("safe", "1 key", tone="on"), look("desk", "seals 900", tone="on"), look("order", "one PC, one use", tone="on"), look("pattern", "seal is right", tone="good"),
                   look("order-number", "used up", tone="good"), look("usb", "off", tone="good")]),
        _step("A found order opens nothing", "a week later", done, dict(
            novice="A thief steals a laptop and finds the old order on its disk. They try it on other PCs. It has the wrong address, and its number is used up. They change a "
                   "word in it, and now the seal is wrong as well. No PC does anything. With the old password, this one disk would have opened all thousand.",
            standard="A thief takes an order from a stolen disk and plays it to other PCs. It was made for another machine and its number is spent. With one word "
                     "changed, the seal no longer fits. Nothing moves in the ledger.",
            expert="Replayed payload: wrong target, spent nonce. Modified payload: bad signature. No state change."),
            lit=["stolen", "one-pc", "pattern", "order-number", "usb"], text="900 unchanged", keys=1, hold=5,
            looks=[look("safe", "1 key", tone="on"), look("stolen", "1 old order", tone="warn"), look("pattern", "seal is wrong", tone="warn"), look("order-number", "spent", tone="warn"), look("usb", "still off", tone="good")],
            lines=[line("stolen", "one-pc", tone="warn", weight=0.4)]),
        _step("The safe is lost, and nobody can seal", "one year later", stuck, dict(
            novice="The safe burns with the only stamp in it. The company writes a new order, and there is nothing to seal it with. Nine hundred PCs are fine and keep "
                   "their old settings. They also refuse every order from now on, the thief's and the company's alike. What Dell could still do at the PC itself is not on "
                   "the pages we read.",
            standard="The only private key is gone. A new order is written and nobody can sign it, so 900 PCs wait. They keep the settings they have, and they can't tell "
                     "their owner from a stranger any more.",
            expert="Sole key lost: nothing can be signed. 900 locked and unmanageable by this route."),
            lit=["safe", "desk", "order"], text="900 wait", keys=0, hold=4,
            looks=[look("safe", "lost", tone="warn"), look("desk", "cannot seal", tone="warn"), look("order", "no seal", tone="off"), look("pattern", "1 of 7", tone="second"), look("usb", "still off", tone="good")],
            lines=[line("desk", "order", tone="off", weight=0.2, moving=False)]),
        _step("The same day, with a second safe", "if it had been there", sort_pcs(REACHED, True), dict(
            novice="Now the same fire, with one thing done better at the start. A PC can know up to seven seals. The company had put a second stamp in a safe in another "
                   "building and sent its pattern out too. The new order gets the second seal, and nine hundred PCs obey. It had to be done before the fire.",
            standard="A PC takes up to seven keys for orders. With a second one in another building, and its pattern on the PCs from the start, the order goes out all the "
                     "same. After the fire it would be too late to add it.",
            expert="Second command key, held off-site and provisioned up front, signs instead. Max seven per client; not retrofittable after loss."),
            lit=["second-safe", "desk", "order", "pattern", "one-pc"], text="900 have obeyed", keys=1, hold=4,
            looks=[look("safe", "lost", tone="warn"), look("second-safe", "1 key", tone="on"), look("desk", "seals 900", tone="on"), look("order", "one PC, one use", tone="on"),
                   look("pattern", "2 of 7", tone="good"), look("order-number", "used up", tone="good"), look("usb", "still off", tone="good")],
            lines=[line("second-safe", "desk", tone="on", weight=0.3), line("desk", "order", tone="on", weight=0.4), line("order", "pcs", tone="on", weight=0.7)]),
    ])


def _answer(reached: int, safes: int, lost: int):
    left = max(0, safes - lost)
    count = sort_pcs(reached, left > 0)
    bare = f" {count[2]} without a lock never hear of it." if count[2] else ""
    if left:
        said = f"The order is sealed with a key from {'the one safe' if left == 1 else 'one of the ' + str(left) + ' safes'} that is left, and {count[0]} PCs carry it out.{bare}"
        return book(*count), said, "good"
    return book(*count), f"No key is left to seal the order, so {count[1]} PCs wait for good.{bare}", "warn"


WHAT_IF = what_if(
    "Plan the safes yourself",
    L(novice="Choose how many PCs know the seal, how many safes hold a stamp of their own, and how many of those safes are lost. Then a new order is sent. Look for the "
             "point where nothing works any more.",
      standard="Choose the PCs that hold the pattern, the safes with an order key of their own, and how many of those are lost before the next order. One key left is enough.",
      expert="Coverage × command keys × keys lost. One surviving command key keeps the fleet manageable."),
    [("reached", "PCs that know the seal", [(str(n), n) for n in (600, 700, 800, 900, 1000)], 3),
     ("safes", "Safes, each with its own key", [("1", 1), ("2", 2), ("3", 3), (f"{MAX_ORDER_KEYS}, the most", MAX_ORDER_KEYS)], 0),
     ("lost", "Safes lost before the order", [("none", 0), ("1", 1), ("2", 2)], 1)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="The secret key, and what it has sealed",
    second="Knows the seal, and waits for an order",
    good="Order carried out, or a door that is shut",
    warn="Open to a thief, refused or lost",
    off="No lock, or not there",
    ledger={"Have carried out the newest order": "good", "Have a lock and wait": "second", "Have no lock": "off"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
