"""1,000 PCs, their BIOS passwords, and the one list that knows them.

The ledger splits the PCs into those whose own password is in the list, those with the
old shared one, those whose own password is in no list, and those without one. The rule never touches a PC that
already has a password, and no change to the list ever changes a PC.
"""

from __future__ import annotations

from dataclasses import dataclass, replace

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import PCS, PER_SQUARE, SOLD, WITH_OLD_PASSWORD
from .leveling import L

ACT_PHASE = "list"
ACT_TITLE = "Give every PC a password of its own, and see where the secret goes"
INTRO = L(
    novice="Below Windows every PC has some deep settings, and a password guards them. Many companies use the same one on every PC, because nobody can remember a thousand. So whoever learns it "
           "from one laptop can open them all. Here every PC gets its own, and nobody has to know it. Watch what that does to a leak, and to the company that stops paying for the list.",
    standard="With Dell's Management Portal and Microsoft's Intune every PC gets its own BIOS password, and a list keeps them all. One leaked password then opens one PC. The passwords stay in the "
             "PCs, though, even when the list is gone.",
    expert="Per-device BIOS passwords through Intune, looked up in Dell Management Portal: smaller blast radius, one custodian.")


@dataclass(frozen=True)
class Fleet:
    #: PCs whose own password is in the list.
    listed: int = 0
    #: PCs with the old password that all of them share. It isn't in the list.
    old: int = 0
    #: PCs with a password of their own that the list no longer shows.
    unlisted: int = 0
    #: PCs with no BIOS password.
    bare: int = 0

    @property
    def outside(self) -> int:
        return self.old + self.unlisted


def send_rule(f: Fleet) -> Fleet:
    """Every PC without a password gets its own. A PC that has one from elsewhere is left alone."""
    return replace(f, listed=f.listed + f.bare, bare=0)


def clear_old(f: Fleet) -> Fleet:
    return replace(f, old=0, bare=f.bare + f.old)


def remove(f: Fleet, n: int, cleared_first: bool = False) -> Fleet:
    """``n`` managed PCs leave the management. Their passwords stay unless they were cleared first."""
    n = min(n, f.listed)
    return replace(f, listed=f.listed - n, bare=f.bare + n) if cleared_first else replace(f, listed=f.listed - n, unlisted=f.unlisted + n)


def end_subscription(f: Fleet, cleared_first: bool = False) -> Fleet:
    return remove(f, f.listed, cleared_first)


def one_leak_opens(f: Fleet) -> int:
    """PCs that the worst single password opens."""
    return f.old if f.old else (1 if f.listed + f.unlisted else 0)


def pcs(n: int) -> str:
    return f"{n:,} PC" + ("" if n == 1 else "s")


def book(f: Fleet):
    return ledger("Where each PC's password is known", "PCs", [("Own password, in the list", f.listed), ("The old password that all share", f.old), ("Own password, not in the list", f.unlisted), ("No password", f.bare)],
                  "All the PCs, sold ones included", "arithmetic")


START = Fleet(old=WITH_OLD_PASSWORD, bare=PCS - WITH_OLD_PASSWORD)
RULED = send_rule(START)
ALL_LISTED = send_rule(clear_old(RULED))
AFTER_SALE = remove(ALL_LISTED, SOLD)
ENDED = end_subscription(AFTER_SALE)


def _step(label: str, when: str, prose: dict[str, str], f: Fleet, *, subscription: str = "running", copy: str = "none", lit, lines=(), extra=(), hold: int = 3) -> dict:
    opens = one_leak_opens(f)
    q = PER_SQUARE
    looks = [
        look("fleet", f"{f.listed + f.outside:,} have a password", tone="warn" if f.old or not f.listed else "on",
             cells=[("warn", f.old // q), ("on", f.listed // q), ("second", f.unlisted // q), ("off", f.bare // q)]),
        look("list", f"{f.listed:,} listed" if f.listed else "empty" if subscription == "running" else "can't be read", tone="on" if f.listed else "off",
             cells=[("off", f.old // q), ("on", f.listed // q), ("off", (PCS - f.listed - f.old) // q)]),
        look("leak", pcs(opens), tone="warn" if opens > 1 else "good"),
        look("subscription", subscription, tone="good" if subscription == "running" else "off"),
        look("copy", copy, tone="off" if subscription == "running" else "warn"),
        *extra,
    ]
    return step(L, ACT_PHASE, label, prose, when=when, lit=["fleet", "list", "leak", *lit], looks=looks, lines=lines, hold=hold, book=book(f),
                readouts=[readout("one leaked password opens", pcs(opens)), readout("passwords that nobody can look up", f"{f.unlisted if subscription != 'running' else 0:,}")])


_RULE = [line("subscription", "agent"), line("agent", "fleet"), line("fleet", "list")]


def simulate() -> list[IdeaState]:
    return number([
        step(L, SETUP, "A thousand PCs, ten to a square", dict(
            novice="These are the PCs of one company, ten to a square. Below Windows each has settings that decide what it starts from. Whoever can change them can start the PC from a stick and go around "
                   "Windows. A password can guard these settings. It is called the BIOS password.",
            standard="The company's 1,000 PCs, ten to a square. A BIOS password guards the settings below Windows, such as what the PC starts from.",
            expert="1,000 clients, 10 per square. BIOS admin password as the control."),
             when="one morning", lit=["fleet"]),
        step(L, SETUP, "A list, and what it stands on", dict(
            novice="In the middle is a list, shown in Dell's Management Portal. It has a line for every PC, and in the line is that PC's password, covered up. The passwords are made up and kept by "
                   "Intune, a service from Microsoft that the company pays for. A small program from Dell on each PC sets them.",
            standard="Dell's portal shows a list with the password of each PC, covered until someone asks. Microsoft's Intune makes the passwords up and stores them, and a small Dell program on each PC "
                     "sets them.",
            expert="Intune generates and stores; Dell Command | Endpoint Configure applies; the portal reads."),
             when="before the change", lit=["list", "subscription", "agent", "administrator"],
             lines=[line("subscription", "list", moving=False), line("subscription", "agent", moving=False), line("list", "administrator", moving=False)]),
        _step("The old way: one password, shared", "before the change", dict(
            novice="A hundred PCs, in orange, have a password that someone chose years ago, and it is the same on all of them. The other nine hundred have none. If the old password gets out, a hundred "
                   "PCs are open at once.",
            standard="100 PCs share one old password and 900 have none. One leak opens 100 PCs, and the other 900 were never shut.",
            expert="100 on a shared password, 900 with none. Blast radius of a leak: 100."), START, lit=[]),
        _step("The rule goes out", "Monday", dict(
            novice="The company switches the rule on. Nine hundred PCs get a password each, no two the same, and turn yellow. But the rule needs a PC without a password. It passes by the hundred orange "
                   "ones, and those are the dangerous ones.",
            standard="Intune gives 900 PCs a password of their own. It can't manage a PC that already has a password from elsewhere, so the 100 with the shared one are left as they were.",
            expert="900 get unique passwords. The 100 with a pre-existing password are skipped."), RULED, lit=["subscription", "agent"], lines=_RULE),
        _step("The old password is taken away", "three weeks later", dict(
            novice="The old password has to go before the rule can do its work. Someone takes it off, PC by PC. As soon as a PC has none, the rule gives it one of its own. Now all thousand are in the list.",
            standard="The shared password is removed from the 100 PCs, one after the other. Then the rule reaches them too, and all 1,000 are in the list.",
            expert="Shared password cleared on the 100, policy re-applies. 1,000 of 1,000 escrowed."), ALL_LISTED, lit=["subscription", "agent", "administrator"], lines=_RULE,
              extra=[look("administrator", "100 by hand", tone="second")]),
        _step("One password gets out", "a month later", dict(
            novice="The administrator uncovers one line to help a user on the phone, and somebody overhears. With that password they can open one PC out of a thousand. Once it has been used, the PC gets a "
                   "new one by itself, and the overheard one is worth nothing.",
            standard="One line is uncovered for a repair, and the password is overheard. It opens one PC and no other. After it has been used, it is changed by itself.",
            expert="One credential exposed: one device, until rotation after use."), ALL_LISTED, lit=["administrator"], lines=[line("list", "administrator", tone="second", weight=0.2)], hold=5,
              extra=[look("administrator", "one line read", tone="second")]),
        _step("Fifty PCs are sold", "in the autumn", dict(
            novice="Fifty old PCs are sold, and somebody takes them off the management. Nobody cleared their passwords first. The buyers get PCs with a lock and no key, drawn in blue. The company can still "
                   "read those passwords through a service from Microsoft, if anybody asks in time.",
            standard="50 PCs leave the management with their passwords still in them. The buyer can't change the deep settings. An administrator can still read the passwords through Microsoft's "
                     "interface, but somebody has to think of it.",
            expert="50 unenrolled without clearing. BIOS passwords persist; still readable through Graph."), AFTER_SALE, lit=["sold"], lines=[line("fleet", "sold", tone="second", weight=0.2)],
              extra=[look("sold", "still locked", tone="second")]),
        _step("The subscription ends", "the next year", dict(
            novice="The company moves to another program and stops paying for Intune. The list can't be read any more, and nobody made a copy. In the PCs nothing has changed. They all still have their "
                   "passwords, and nobody is left who can say what they are. Dell can help, one PC at a time, if the company proves that it owns them.",
            standard="The Intune subscription ends and there is no copy. All 1,000 PCs keep their passwords, and nobody can look them up. What is left is Dell's support, which asks for proof of ownership "
                     "PC by PC and may have to replace a main board.",
            expert="Tenant subscription ends, no backup: 1,000 unrecoverable BIOS passwords. OEM recovery per device, with proof of ownership."), ENDED, subscription="ended", copy="never made",
              lit=["subscription", "copy", "support"], extra=[look("sold", "still locked", tone="second"), look("support", "proof, PC by PC", tone="second")], hold=4),
    ])


def _answer(old: int, cleared: bool, ending: str):
    f = send_rule(Fleet(old=old, bare=PCS - old))
    if cleared:
        f = send_rule(clear_old(f))
    left = f.old
    if ending != "stays":
        f = end_subscription(f, cleared_first=ending == "cleared")
    danger = f" The old password still opens {pcs(left)} at once." if left else ""
    if ending == "stays":
        said = f"{pcs(f.listed)} {'is' if f.listed == 1 else 'are'} in the list." if f.listed else "The rule reached no PC, because every one already had the old password."
        said += danger or " One leaked password opens one PC."
        tone = "warn" if left else "good"
    elif not f.unlisted and ending != "cleared":
        said, tone = f"There was nothing in the list to lose.{danger}", "warn"
    elif ending == "none":
        said, tone = f"{pcs(f.unlisted)} keep a password that nobody can look up.{danger}", "warn"
    elif ending == "copy":
        said, tone = f"{pcs(f.unlisted)} keep their passwords, and the copy says what they are. Now the copy is the thing to guard.{danger}", "warn" if left else "second"
    else:
        said = f"{pcs(f.bare)} have no password any more, and can be handed to the next program." if f.bare else "There was no password from the rule to clear."
        said, tone = said + danger, "warn" if left else "good"
    return book(f), said, tone


WHAT_IF = what_if(
    "Run it for your own company",
    L(novice="Choose how many PCs had the old common password, whether somebody took it away, and how the subscription ends. Look for the endings after which nobody is locked out.",
      standard="Choose how many PCs share an old password, whether it is removed, and how the subscription ends. Two of the endings leave nobody locked out.",
      expert="Legacy shared passwords, remediation and tenant exit against escrow coverage."),
    [("old", "PCs with the old common password", [("None", 0), ("100", 100), ("400", 400), ("All 1,000", 1000)], 1),
     ("cleared", "The old password", [("Taken away first", True), ("Left where it is", False)], 0),
     ("ending", "The subscription", [("Goes on", "stays"), ("Ends, no copy of the list", "none"), ("Ends, with a copy", "copy"), ("Ends, passwords cleared first", "cleared")], 1)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="A password of its own, in the list",
    second="Own password, not in the list; or a helper",
    good="One leak opens one PC, or Intune is running",
    warn="The old shared password, or a danger",
    off="No password, nothing listed, or not there",
    ledger={"Own password, in the list": "on", "The old password that all share": "warn", "Own password, not in the list": "second", "No password": "off"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
