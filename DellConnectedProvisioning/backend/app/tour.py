"""The tour: up to the first morning with one square missing, and the box that waited too long."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "seven-gigabytes-before-the-door"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk with a new laptop, from the factory to a kitchen table, to see what it should have with it when it arrives.",
            standard="Seven stops with one laptop from the factory to the first sign-in, and with its twin that waited too long.", expert="Factory pre-provisioning: payload, user flow, six-month window."),
    beats=[
        beat("two-lines", "Two lines", "Two ways onto one laptop", ["factory-line", "bench", "home-line", "table"], dict(
            novice="On the left is a factory with a fast line. On the right is a living room with a slow one. A new laptop has to travel from left to right. On one side or the other it must be filled with the "
                   "programs its company uses.",
            standard="Factory on the left, the employee's home on the right, each with a line of its own. The laptop's programs have to come through one of them.", expert="Factory LAN against user WAN."), ms=20_000),
        beat("half-gigabytes", "What goes onto it", "Seventeen gigabytes in three parts", ["drive"], dict(
            novice="These squares are the laptop's drive. Each is half a gigabyte. The twenty green ones are for Windows. Thirteen yellow ones are for programs that everybody in the company gets. The blue one is personal.",
            standard="17 GB in squares of half a gigabyte: 20 for Windows, 13 for common programs, one for the person who will use it.", expert="20 OS, 13 device-targeted, 1 user-targeted."), whole=True),
        beat("in-the-factory", "Loaded and sealed", "The company's programs follow, and the box is sealed", ["factory-line", "bench", "drive"], dict(
            novice="In the factory the laptop signs in to the company, and the company tells it what belongs on it. The squares fill up through the thick line. Then the box is closed and a truck takes it away.",
            standard="The laptop enrolls from the factory and loads what the company's management service assigns to it. Then it is sealed and shipped.", expert="Technician flow, then reseal and ship."),
             whole=True, ms=26_000,
             question=question(L, dict(novice="A week later a new employee opens the box at home and signs in. How much still has to come through the line in the living room?",
                                       standard="How much comes over the home line at the first sign-in?", expert="Payload of the user flow?"),
                               [(dict(novice="All seventeen gigabytes, because a new laptop is empty", standard="17 GB", expert="All 17 GB"), False),
                                (dict(novice="Seven gigabytes, because the factory only puts Windows on", standard="7 GB, the programs", expert="7 GB of apps"), False),
                                (dict(novice="Half a gigabyte, the part that belongs to this person", standard="0.5 GB, the personal part", expert="0.5 GB, user-targeted"), True)],
                               dict(novice="The factory didn't know who would open the box. All else is already there.",
                                    standard="Only what depends on the person has to wait for the person.", expert="Device-targeted content was applied in the technician flow."))),
        beat(SIGNATURE_STEP_ID, "Seven gigabytes before the door", "The first morning, a week later", ["drive", "home-line", "table", "minutes"], dict(
            novice="Look at the drive. Thirty-three squares are yellow: they were on the laptop when it came through the door. One is blue. It came just now, in a little more than a minute, after the employee had typed "
                   "a password. Of the seven gigabytes that the company needs on it, six and a half made the journey in the box. Work can begin.",
            standard="Of the 7 GB of programs, 6.5 came in the box and 0.5 over the line at home, in 1.3 minutes. 97% of all that is on the laptop was there before the employee was. That is what the company pays for.",
            expert="33 of 34 cells preloaded. User flow: 0.5 GB, 1.3 min."), whole=True, ms=38_000),
        beat("the-cupboard", "The same laptop in a cupboard", "Its twin stays in the cupboard", ["shelf", "calendar", "drive"], dict(
            novice="This one came with the same delivery and was kept as a spare. The calendar has passed the sixth leaf. Thirteen squares have turned orange. The programs are there, and the passes they need have run out. "
                   "The box says nothing about it. A laptop from last week would be fine, and so would one from last month.",
            standard="Seven months in the box, and Microsoft's window was six. The programs are on the drive, and their certificates may be invalid. Nothing on the outside shows it.", expert="Month 7: device-targeted apps suspect, no external sign."),
             whole=True, ms=28_000),
        beat("begin-again", "The morning nobody wanted", "It has to begin again", ["home-line", "drive", "minutes"], dict(
            novice="So this laptop starts over. Somebody deletes its old record, and fourteen blue squares come through the thin line. The service was paid for, and the new employee still watches a bar.",
            standard="The worse case: record deleted, laptop reset, 7 GB over the home line. That is the price of the service. It has a shelf life, and a cupboard full of spares runs past it.",
            expert="Reset and re-enroll: 7 GB on the WAN. Prepaid work written off."), whole=True, ms=26_000),
        beat("who-it-is-for", "Who should order it", "It has to begin again", ["shelf", "calendar"], dict(
            novice="It suits a company that hires every week and sends each laptop straight home. If you keep laptops in a cupboard, write a date on every box, or order those without the service.",
            standard="Good for laptops that go straight to people. For stock, use the oldest first and stay under six months, or let them load on the day.", expert="Ship-to-user yes, deep stock no."), whole=True, ms=20_000),
    ],
)
