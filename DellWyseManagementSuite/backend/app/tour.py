"""Wyse Management Suite's tour: up to the rule for everyone that reaches 696."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "nearest-voice-wins"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk past six sheets of glass, to find out why an order to everyone doesn't arrive everywhere.",
            standard="Six stops through the layers of Wyse Management Suite, up to a new rule and the devices that never hear it.", expert="WMS policy inheritance and its blind spot."),
    beats=[
        beat("the-thousand", "A thousand small computers", "A thousand computers with nothing of their own", ["field"], dict(
            novice="On the right are a thousand thin clients, four to a square. They are small computers that keep nothing themselves. Even the moment when the screen locks has to be told to "
                   "them.",
            standard="A thousand thin clients. Everything about them is a setting that is handed out, and this tour follows one: when the screen locks.", expert="1,000 endpoints, one setting: lock timeout."), ms=18_000),
        beat("six-sheets", "Six sheets of glass", "Six sheets of glass", ["sheet-company", "sheet-group", "sheet-device", "sheet-users", "sheet-person", "sheet-own"], dict(
            novice="A setting can come from six places, drawn here as six sheets of glass. The top one belongs to the whole company, the lowest to a single person. Where a sheet says nothing, it "
                   "is clear, and you see through it.",
            standard="Six layers can say something about a setting, from the company at the top to one person at the bottom. A layer that says nothing lets the one above through.",
            expert="Six policy levels, unset means inherit."), ms=22_000),
        beat("one-sentence", "One sentence for a thousand", "The company says ten minutes", ["sheet-company", "office", "field"], dict(
            novice="The company says ten minutes. Nobody else says anything. A thousand computers obey one sentence, and the whole field turns yellow.",
            standard="One entry at the top, and all 1,000 devices follow it.", expert="Global 10 min: 1,000 of 1,000."), whole=True, ms=16_000),
        beat("the-exceptions", "Two good reasons to differ", "Four screens that must never lock", ["sheet-group", "sheet-device", "call-centre", "reception"], dict(
            novice="By June two others have spoken. The call center wants two minutes for its three hundred screens, in blue. Four screens at the receptions must never lock, in orange. Both "
                   "had good reasons. In October security makes a new rule for everyone: five minutes.",
            standard="The call center has a rule of two minutes for its 300 devices, and four reception screens have an exception that never locks them. Now security sets the company's figure "
                     "to five minutes, for all.",
            expert="Group override 300 × 2 min, 4 device exceptions with no lock. Next: global to 5 min."), whole=True, ms=28_000,
             question=question(L, dict(novice="The company now says five minutes. What does a screen at the reception do, the one with an exception?",
                                       standard="The company's figure becomes five. What does a device with the exception \"never\" do?", expert="Global set to 5 min; endpoint with exception \"never\"?"),
                               [(dict(novice="It locks after five minutes, because that is the newest rule", standard="It locks after five minutes", expert="Locks at 5 min"), False),
                                (dict(novice="It still never locks, because its own rule is nearer", standard="It still never locks", expert="Never locks"), True),
                                (dict(novice="The program notices that two rules disagree and asks somebody", standard="The program reports a conflict and waits", expert="Conflict raised"), False)],
                               dict(novice="The nearest sheet counts, however old it is. For the program that isn't a conflict. It is how the layers are meant to work.",
                                    standard="The lowest layer wins, whatever its age. The program sees an order of precedence and no conflict.", expert="Precedence by level, not by time."))),
        beat(SIGNATURE_STEP_ID, "The nearest voice wins", "The company changes its rule", ["sheet-company", "reception", "office", "field"], dict(
            novice="The new rule was meant for everyone, and it reached 696. The desk in the office now locks after five minutes. The call center goes on with two, and that does no harm. The screen "
                   "at the reception still never locks. Its exception lies nearer to it than anything the company can say, and somebody has to go looking to notice. The order went to all and arrived at "
                   "seven in ten.",
            standard="Security published five minutes for all 1,000 devices, and 696 took it. 304 have a voice nearer to them. For 300 of them that is the stricter rule of the call center. Four "
                     "still never lock. The nearest voice wins, even when it is older and even when the one above it was urgent.",
            expert="Global change effective on 696 of 1,000. 300 on a stricter group rule, 4 with the lock off. Precedence is positional, never temporal."), whole=True, ms=36_000),
        beat("walking-about", "Exceptions on two legs", "Exceptions that walk about", ["sheet-person", "manager", "field"], dict(
            novice="In December ten managers get an exception that belongs to them and not to a desk. It goes wherever they go. There is a job that clears the exceptions of all devices "
                   "in a group at once, the good ones too. For people nothing like it was found. The cheap cure is to make no exceptions, and to give the reception screens a small "
                   "group of their own.",
            standard="An exception tied to a person moves from device to device. Dell's job for clearing exceptions in bulk works on devices, and it takes the useful ones as well. It is better to "
                     "make a small group than an exception. Try other numbers under the map on the first page.",
            expert="User exceptions roam. Bulk delete covers device-level configuration only, all or nothing per group. Prefer groups."), whole=True, ms=30_000),
    ],
)
