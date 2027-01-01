"""The desk, the badge and the doors as blocks, with one working day below them.

The strip is time and not a part. The three positions of the Windows setting are
drawn one under the other, so that the way from the slot to the PC can be seen to
go through one of them.
"""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import AWAY_MIN, DAY_MIN, FACTS, SQUARE_MIN
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


REGIONS = [
    _r("door", "place", "Corridor door", (2, 2, 14, 9.5), dict(
        novice="The door between the offices and the corridor. It opens for people who hold their badge against it. It isn't part of the keyboard.",
        standard="A door with a card reader. It is the building's and not part of the keyboard, and it is why the badge goes along.",
        expert="Access control on the corridor. Not part of the product.")),
    _r("canteen", "place", "Canteen turnstile", (2, 13.75, 14, 9.5), dict(
        novice="The gate at the canteen. It wants the badge too, so lunch can't be had without it.",
        standard="The gate at the canteen reads the same badge. Lunch is the longest outing of many days.",
        expert="Turnstile, same credential.")),
    _r("printer", "place", "Printer", (2, 25.5, 14, 9.5), dict(
        novice="A shared printer that prints a page only once its owner stands there with the badge.",
        standard="A shared printer that holds a page back until its owner shows the badge.",
        expert="Pull printing with the same badge.")),
    _r("pin", "badge", "The secret PIN", (22, 2, 14, 7.5), dict(
        novice="A short number that only the owner knows. Someone who finds the badge still can't open the PC with it.",
        standard="The card alone is not enough. Its PIN has to be typed as well, so a badge that was found or stolen doesn't open the PC.",
        expert="Second factor: card plus PIN.")),
    _r("badge", "badge", "The owner's badge", (22, 12.5, 14, 12), dict(
        novice="One plastic card for everything: doors, lunch, printer and PC. It is in one place at a time, and that is the trick.",
        standard="One card for the building and the PC. It can be in the slot or at a door, never in both. To do so it has to hold a chip with contacts for the keyboard and "
                 "whatever the doors read.",
        expert="Converged card: ISO 7816 contacts for logon, plus whatever the doors read.")),
    _r("spare", "badge", "Spare from reception", (22, 27.5, 14, 7.5), dict(
        novice="What the owner needs on the day the badge is at home. Someone at reception has to make it.",
        standard="A badge for a day, made at reception when somebody has left their own at home.",
        expert="Temporary credential.")),
    _r("keyboard", "device", "Keyboard KB813", (42, 5, 17, 27), dict(
        novice="The product itself: a normal keyboard on a cable, with a slot for a card. It tells the PC when a card comes or goes. It decides nothing.",
        standard="A wired keyboard of 615 g with a card reader inside. It reports to Windows that a card is there or gone. What follows is up to Windows.",
        expert="KB813, wired USB, 615 g, integrated ISO 7816-3 reader. Reports events, enforces nothing.")),
    _r("slot", "device", "Slot for the badge", (43.5, 9, 14, 10), dict(
        novice="Here the badge sits while its owner works. When it is pulled out, the PC hears about it at once.",
        standard="The reader takes cards with metal contacts. Cards that are only held near a reader don't work in it.",
        expert="Contact reader, class A/B/C. No contactless listed.", ), parent="keyboard"),
    _r("keys", "device", "Keys", (43.5, 20.4, 14, 10.4), dict(
        novice="The keys, for typing the PIN and everything else.",
        standard="A full set of keys. The PIN is typed here as well.",
        expert="Full-size layout, plunger keys."), parent="keyboard", grid=[14, 3]),
    _r("windows", "setting", "Windows setting", (65, 2, 15, 33), dict(
        novice="A switch hidden deep in the settings of Windows. It says what should happen when the card is pulled out. It has more positions than these three, but these "
               "are the ones that matter at a desk.",
        standard="The Windows setting \"Interactive logon: Smart card removal behavior\". An administrator sets it, for one PC or for the whole company. A fourth position, for "
                 "remote sessions, is left out here.",
        expert="Security option \"Interactive logon: Smart card removal behavior\". The remote-session value is left out.")),
    _r("set-nothing", "setting", "Do nothing", (66.5, 6, 12, 8.4), dict(
        novice="How Windows comes. The card may come and go, and the PC stays as it is.",
        standard="The default on a client PC. Pulling the card changes nothing.",
        expert="No Action (0), the client default."), parent="windows"),
    _r("set-lock", "setting", "Lock the PC", (66.5, 15.6, 12, 8.4), dict(
        novice="The PC locks, and everything that was open is still there when the owner comes back.",
        standard="The PC is locked and the programs keep running behind the lock. Microsoft advises this one.",
        expert="Lock Workstation (1), Microsoft's recommendation."), parent="windows"),
    _r("set-sign-off", "setting", "Sign the user off", (66.5, 25.2, 12, 8.4), dict(
        novice="The PC closes everything and is ready for the next person. Right for a counter where many people share one PC.",
        standard="The session is closed and the PC is free for the next person. Meant for shared machines.",
        expert="Force Logoff (2), for shared or kiosk PCs."), parent="windows"),
    _r("pc", "device", "The PC", (85, 5, 13, 18.6), dict(
        novice="The computer on the desk, with the owner's mail and files. The question is when a stranger could use it.",
        standard="The PC and everything its owner has open on it. \"Open\" here means that the owner is away and nothing is locked.",
        expert="The endpoint. \"Open\" is an unattended, unlocked session.")),
    _r("service", "setting", "Card watcher in Windows", (85, 27, 13, 8), dict(
        novice="A small program inside Windows that keeps an eye on the slot. If it isn't running, the switch beside it does nothing at all.",
        standard="The Windows service \"Smart Card Removal Policy\". The setting works only while it is running, and it watches the card that was used to sign in.",
        expert="ScPolicySvc. Must be running; set it to start automatically.")),
    _r("day", "time", f"One working day, 8:00 to 16:00, in squares of {SQUARE_MIN} minutes", (2, 40, 96, 12), dict(
        novice="Not a thing you can touch. It is the day, cut into ten-minute squares. Blue: the owner is at the desk. Green: the PC is locked. Orange: the owner is away and the "
               "PC is open. Dark: the owner can't get in.",
        standard="Drawn here, not a part. Blue is time at the desk, green is locked, orange is open with nobody there, and dark is time lost waiting for a spare badge.",
        expert="Timeline, 48 × 10 min. Blue attended, green locked, orange exposed, dark locked out."), grid=[DAY_MIN // SQUARE_MIN, 1]),
]

ANATOMY = IdeaAnatomy(
    id="kb813", name="Dell Pro 3 Smartcard Keyboard KB813", tagline="A keyboard with a slot for the badge that also opens the doors",
    height=54, left_caption="Where the badge is needed", right_caption="What is to be protected",
    kind_labels={"place": "places that ask for the badge", "badge": "what the owner has and knows", "device": "keyboard and PC", "setting": "settings in Windows",
                 "time": "the day, not a part"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="This is a keyboard with a slot. People put their company badge into it to open their PC. The same badge opens the doors in the building, so nobody walks off without "
               "it. When it is pulled out, the PC can lock by itself, and nobody has to think of it. There is a catch: Windows does nothing when the badge is pulled, until someone "
               "changes a setting.",
        plain="A keyboard with a slot for the company badge. Whoever leaves the desk needs the badge for the door, pulls it out, and the PC locks. That only works after someone has "
              "changed a setting in Windows.",
        standard="The KB813 is a wired keyboard with a reader for smart cards. If the card is also the badge for the doors, it leaves the slot whenever its owner leaves the desk, and "
                 "the PC can lock at that moment. The keyboard only reports that the card is gone. Windows decides what happens, and its default is to do nothing.",
        technical="USB keyboard with an ISO 7816-3 contact reader. Lock on removal needs the policy \"Smart card removal behavior\" on Lock Workstation and the Smart Card Removal Policy "
                  "service running. The default is No Action.",
        expert="Contact reader in a keyboard. Converged badge as the incentive, policy plus ScPolicySvc as the mechanism. Default: No Action."),
    stats=[Stat(label="Card reader", value="ISO/IEC 7816-3, cards with contacts"), Stat(label="Cable", value="1.8 m, USB"), Stat(label="Weight", value="615 g, 710 g with palm rest"),
           Stat(label="Works with", value="Windows 7 to 11, Ubuntu, Red Hat"), Stat(label="Warranty", value="1 year"),
           Stat(label="Away from the desk in this story", value=f"{AWAY_MIN} of {DAY_MIN} minutes")],
)
