"""The KB813's tour: from a forgotten lock to a door that does the reminding, and what is left open."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "the-door-does-the-reminding"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk through one working day, to see how a door can remind people to lock their PC.",
            standard="Six stops with one badge, from the keyboard's slot to the canteen and back.", expert="KB813: lock on card removal, and what it depends on."),
    beats=[
        beat("the-slot", "A keyboard with a slot", "A keyboard with a slot", ["keyboard", "slot", "pin"], dict(
            novice="In the middle is the keyboard, with a slot for a card. Put the card in, type a short secret number, and the PC on the right opens.",
            standard="The keyboard in the middle reads a card with a chip. The card and its PIN together open the PC on the right.",
            expert="KB813: contact reader, card plus PIN."), ms=20_000),
        beat("one-card", "The same card opens the doors", "The same card opens the doors", ["badge", "door", "canteen", "printer"], dict(
            novice="The card is the company badge. The three places on the left ask for it too. It can only be in one place at a time: in the slot, or at a door.",
            standard="The card is also the badge for the door, the canteen and the printer. It can't be there and in the slot at once.",
            expert="Converged badge. It can't be in two readers."), whole=True, ms=20_000),
        beat("good-intentions", "A day with good intentions", "Good intentions", ["day", "pc"], dict(
            novice="The strip at the bottom is one day with an old keyboard. In the orange squares the owner is away and has forgotten to lock the PC. That is an hour in all. "
                   "Tomorrow everybody gets the new keyboard, and takes the badge along to the doors.",
            standard="The strip shows a day with a password. Orange is time with the owner away and the PC open: 60 minutes. Next, the new keyboards are handed out, and people take "
                     "their badges along on every outing.",
            expert="Baseline: 60 min exposed. Next: KB813 rolled out, badges carried."), whole=True, ms=26_000,
             question=question(L, dict(novice="The new keyboards are on the desks, and nobody has changed anything else. How many of the 60 orange minutes go away?",
                                       standard="The keyboards are handed out, the badges go along, and nothing else is changed. How many of the 60 open minutes disappear?",
                                       expert="Hardware rolled out, no policy change. How much exposure goes away?"),
                               [(dict(novice="All 60, because the badge is pulled out every time", standard="All 60", expert="All of it"), False),
                                (dict(novice="None, because Windows does nothing when a card is pulled until someone changes that", standard="None, until a Windows setting is changed",
                                      expert="None: policy defaults to No Action"), True),
                                (dict(novice="About half, because the short trips are too quick for the PC to notice", standard="Only the longer outings", expert="Long outings only"), False)],
                               dict(novice="The keyboard only reports that the card is gone. Windows decides what to do, and it comes set to do nothing.",
                                    standard="Windows ships with \"no action\" for a pulled card on a client PC. The keyboard can't change that.",
                                    expert="Default No Action. The reader only raises the event."))),
        beat(SIGNATURE_STEP_ID, "The door does the reminding", "The setting is changed to lock", ["windows", "badge", "day"], dict(
            novice="At first nothing got better, because Windows had been left on \"do nothing\". Now somebody has moved that switch to \"lock\". Follow the lines: the owner needs the badge "
                   "at the door, pulls it out, and the PC locks. All the orange is gone. Nobody has a better memory than before. They just can't have lunch without their badge.",
            standard="With the keyboards alone the hour stayed open, since Windows does nothing by default. Now the setting is on \"lock\". The owner needs the badge at the door, pulls it "
                     "from the slot, and the PC locks. All 90 minutes away are covered, and nobody had to think of it.",
            expert="Policy to Lock Workstation, service running: exposure 60 to 0. The access system provides the discipline."), whole=True, ms=36_000),
        beat("held-door", "A friendly colleague", "A colleague holds the door", ["badge", "slot", "day"], dict(
            novice="Here a colleague holds the door open. The badge isn't needed and stays in the slot, and the PC is open for ten minutes. If the doors in your building are always open, "
                   "this happens all day.",
            standard="Someone holds the door, and the badge stays in the slot for ten minutes with the PC open. In an office without doors that is every outing.",
            expert="No door, no incentive: the card stays in the reader."), whole=True),
        beat("left-at-home", "The other price", "The badge is at home", ["spare", "day", "pc"], dict(
            novice="And on some mornings the badge is at home. Then the owner is a stranger too, until reception has made a spare. The dark squares are that hour. Under the map on the "
                   "first page you can set up your own office.",
            standard="Without the badge the owner is shut out as well. The spare costs the dark hour. Try your own doors and settings under the map on the first page.",
            expert="Forgotten badge: 60 min lockout. Budget for spares."), whole=True),
    ],
)
