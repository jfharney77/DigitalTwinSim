"""The tour: three lists, a link, and the day the link stops without a sound."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "three-boards-one-word"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk past three lists that are about the same broken disk, and the program that keeps them telling one story.",
            standard="Seven stops at three lists of the same 40 faults, before and after they are linked.", expert="OME, ServiceNow and Dell cases: consistency of 40 faults."),
    beats=[
        beat("one-bad-disk", "A disk begins to fail", "One disk begins to fail", ["server", "console"], dict(
            novice="At the top left is a server with a disk that is failing. It tells the console below it. The console is the list of the people who look after servers, and it now has one red line.",
            standard="A server reports a failing disk, and the console lists it. The server team knows about it now, and nobody else does.",
            expert="One alert in OpenManage Enterprise."), ms=18_000),
        beat("three-lists", "Three lists, three teams", "Three lists about one disk", ["console", "dell-cases", "help-desk"], dict(
            novice="On the right is the help desk. It sends people out to repair things, and it goes only by its own list of tickets. In the middle at the top is Dell's list, because Dell is sending a new disk. "
                   "That is three lists for one disk, each kept by other people.",
            standard="The help desk works from tickets, on the right. Dell keeps its own cases, at the top. Three teams keep three lists about the same disk.",
            expert="Alert, incident, support case."), whole=True, ms=20_000),
        beat("by-hand", "Somebody types when they think of it", "Tickets typed in by hand", ["typist", "help-desk"], dict(
            novice="This is a month with 40 faults and no link. Somebody types tickets by hand. Look at the help desk's squares. Only the ten green ones are right. The orange ones say something old, and the dark ones "
                   "are faults nobody typed in.",
            standard="A month by hand: ten tickets are right, twelve are out of date and eighteen were never written.",
            expert="Manual: 10 right, 12 stale, 18 missing."), whole=True, ms=20_000),
        beat("console-linked", "The first connection", "The console is linked to the help desk", ["console", "link", "help-desk"], dict(
            novice="Now the program in the middle is switched on. Every 15 minutes it looks at the console and writes a ticket for anything new. No dark square is left. Twelve squares are still orange, though, and the "
                   "program is working as it should.",
            standard="The link opens a ticket for every critical alert and every warning. All 40 faults have one now. Twelve of the tickets are still orange, and the link has no fault.",
            expert="OME profile live: no gaps, 12 still inconsistent."), whole=True, ms=26_000,
             question=question(L, dict(novice="Every fault has a ticket now. Why do twelve of them still not tell the whole story?",
                                       standard="All 40 have a ticket. Why are twelve still wrong?", expert="40 incidents exist. Why do 12 disagree?"),
                               [(dict(novice="Because 15 minutes is too long to wait", standard="The link looks too seldom", expert="Sync interval"), False),
                                (dict(novice="Because Dell keeps a third list, and nobody has linked that one", standard="Dell's cases aren't linked yet", expert="Dell's cases not synced"), True),
                                (dict(novice="Because somebody typed them in wrongly", standard="Mistakes in typing", expert="Typing errors"), False)],
                               dict(novice="For twelve faults Dell has written a note as well, for example that a new disk is on its way. The help desk can't know that until Dell's list is linked too.",
                                    standard="Twelve faults have a case at Dell, and what happens there doesn't reach the ticket until the cases are fetched as well.", expert="12 of 40 have a Dell case outside the sync."))),
        beat(SIGNATURE_STEP_ID, "Three lists, one story", "Dell's cases come along", ["dell-cases", "link", "help-desk"], dict(
            novice="Dell's list is connected too, with the blue line from the top. When one list changes, the help desk's list follows within a quarter of an hour. All forty squares are green. The server team, the help desk "
                   "and Dell now read the same about every disk, and nobody has copied anything by hand. The technician at the top right goes to the disk that is really broken.",
            standard="With the blue line from Dell's cases, all 40 squares are green. A change on one list shows in the tickets within 15 minutes, and nobody types. The technician is sent to the part that is broken.",
            expert="Both profiles live: 40 of 40 consistent within one sync interval, no manual entry."), whole=True, ms=36_000),
        beat("closed-too-early", "People can untie it", "Four tickets closed too early", ["help-desk", "way-back"], dict(
            novice="Four squares turn orange again. Somebody closed those tickets although the parts are still broken. Below the program is the way back to the console, dotted, because Dell's guide doesn't describe one. "
                   "The program opens tickets. When a repair is finished is still for people to say.",
            standard="Four tickets are closed with the part still broken. The guide describes no way back to the console, so the lists disagree again. Closing stays a person's job.",
            expert="Premature closure, no documented write-back."), whole=True),
        beat("a-quiet-week", "An empty list isn't good news", "The password runs out", ["password", "help-desk"], dict(
            novice="Last, the password with which the link signs in has run out. Nine faults have come up since, and the help desk has none of them. Nothing on its list looks wrong. It is only quiet. So if your list "
                   "has been empty for a week, check first whether the link still works. Try other numbers under the map on the first page.",
            standard="The link's password has run out, and the last nine faults have no ticket. The help desk sees a quiet week. When a list is empty for long, check the link first.",
            expert="Expired credential, 9 silent misses. Test the integration on a schedule."), whole=True, ms=26_000),
    ],
)
