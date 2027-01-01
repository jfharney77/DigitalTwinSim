"""The low-bandwidth tour: up to the night on which only the word is sent, and to the line that is too fast for it."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "send-only-the-word"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk along a very thin line between two buildings, to see how a backup gets through it by morning.",
            standard="Seven stops along a thin line between two backup stores, and on to a fast one where the same setting does harm.", expert="LBO: link-bound against machine-bound."),
    beats=[
        beat("two-houses", "Two houses and a thin line", "A second house for the backup", ["pile", "wire", "store"], dict(
            novice="On the left is a branch's backup of tonight, on the right the building where the copy should lie by morning. In between is a line, and it is very thin.",
            standard="1,000 GB of backup, a second store, and 5 Mb/s between them.", expert="1,000 GB, 5 Mb/s."), ms=18_000),
        beat("two-clerks", "Two clerks go through the pile", "Two clerks", ["known", "compare"], dict(
            novice="Two clerks thin the pile before it is sent. The first takes out what the other house has already. What the second one does, you will see in a moment.",
            standard="The first step leaves out what is there already. The second is the function that this tour is about.", expert="Stage 1 dedupe, stage 2 LBO."), whole=True, ms=20_000),
        beat("the-first-copy", "The first time, everything", "The very first copy", ["pile", "wire", "clock"], dict(
            novice="The first time the other house is empty. Everything goes over, and the clock says 444 hours. That happens only once, and most people avoid it.",
            standard="The first copy sends all 1,000 GB, 444 hours at this speed.", expert="Seed: 444 h."), whole=True, ms=18_000),
        beat("only-what-is-new", "Only what is new, and still too late", "The next night, only what is new", ["pile", "known", "wire", "clock"], dict(
            novice="Now 950 of the 1,000 GB are over there, in blue. Only 50 are new. The first clerk has done well, and still the line needs 22 hours. By morning not much more than half is there.",
            standard="Leaving out the known 95% brings it down to 50 GB. On 5 Mb/s that is still 22.2 hours, and the night has 12.", expert="50 GB, 22.2 h against a 12 h window."), whole=True, ms=25_000,
             question=question(L, dict(novice="These 50 gigabytes are not in the other house. Is there anything among them that still needn't be sent?",
                                       standard="None of these 50 GB is at the far end exactly as it is here. What can still be left out?", expert="50 GB of unique segments remain. What is still redundant?"),
                               [(dict(novice="No, what is new has to be sent", standard="Nothing, all of it is new", expert="Nothing: unique is unique"), False),
                                (dict(novice="Yes, the part of each page that is the same as on a similar old page", standard="The parts that a similar piece over there already has", expert="Whatever a similar segment at the far end shares"), True),
                                (dict(novice="Yes, the oldest pages, which nobody needs", standard="The oldest pieces", expert="Expired segments"), False)],
                               dict(novice="Most new pages are old ones with a small change. If the other house has the old page, the change is all it needs.",
                                    standard="New often means changed. Where a similar piece is stored over there, the difference is enough.", expert="Unique segments often differ from a stored one by a few bytes. Send the delta."))),
        beat(SIGNATURE_STEP_ID, "Send only the word", "The second clerk joins in", ["compare", "dial", "wire", "rebuild"], dict(
            novice="The second clerk holds each new page against an old one that is nearly the same. Only the word that changed goes into the line. On the other side it is put into the old page. So 25 GB are sent in place of 50, in green you see "
                   "what was saved. After 11 hours the copy is complete, long before the shop opens, and the line is no faster than yesterday.",
            standard="For every new piece a similar one is found over there, and the difference is sent. 25 GB in place of 50, 11.1 hours in place of 22.2. The dial shows 2.00. Both machines work harder, and it costs no time, because they would "
                     "only be waiting for the line.",
            expert="Delta against a similar base: ratio 2.00, 25 GB, 11.1 h. Link-bound, so the extra CPU and reads are free."), whole=True, ms=36_000),
        beat("the-line-waits", "Now the line waits", "The branch gets a faster line", ["compare", "wire", "rebuild"], dict(
            novice="The branch has a new line, twenty times as fast. Look at it: nine tenths are empty. It is waiting for the clerks, who can't search any faster.",
            standard="At 100 Mb/s the machines are the limit. They fill a tenth of the line while they compare.", expert="Machine-bound at 10% utilisation."), whole=True, ms=22_000),
        beat("send-the-page", "Quicker to send the page", "The second clerk goes home", ["pile", "wire", "clock", "sign"], dict(
            novice="With the comparing turned off twice as much is sent, and it takes a fifth of the time. So this setting has an end to its use, and Dell names it: 6 megabits a second. The day a branch gets a better line is the day to turn it "
                   "off. Dell's pages name no way in which it would do that by itself.",
            standard="Off, the copy sends 50 GB in 1.1 hours. Dell sets the limit at 6 Mb/s. Its pages name nothing that would turn the setting off when the line changes, so somebody has to remember it.",
            expert="Off above 6 Mb/s. No automatic switch is documented: put it on the checklist for a link upgrade."), whole=True, ms=27_000),
    ],
)
