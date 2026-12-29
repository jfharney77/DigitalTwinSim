"""The Cloud Tier tour: sixty up, fifteen free, and the bill that is slow to fall."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "sixty-up-fifteen-free"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk round a full box of backups, to find out how much room you really get by sending the old ones away.",
            standard="Seven stops round a Data Domain that sends its old backups to the cloud.", expert="Cloud Tier: shared segments and what the active tier gains."),
    beats=[
        beat("a-box-of-pieces", "A box that keeps every piece once", "A box that keeps every piece once", ["home"], dict(
            novice="This is a box for backups. Whatever comes in is cut into pieces, and a piece that is already here is not stored again. That is how a year of backups fits "
                   "into a hundred terabytes. Each square is one terabyte.",
            standard="A Data Domain, 100 TB, one square to the terabyte. It stores each piece of data once, however many backups need it.",
            expert="Active tier, 100 TB of unique segments."), ms=20_000),
        beat("three-colors", "Who needs which piece", "Old and new backups share pieces", ["new", "home", "old"], dict(
            novice="A backup is a list of pieces. Yellow squares are only on the lists of new backups, blue ones only on the lists of old ones. The green ones are on both.",
            standard="Colored by who needs them: yellow only the new backups, blue only the old ones, green both.",
            expert="Yellow new-only, blue aged-only, green shared."), whole=True, ms=20_000),
        beat("send-them-up", "Full, so the old ones must go", "The box is full", ["home", "old"], dict(
            novice="The box is full. The old backups need sixty of its hundred terabytes, so somebody decides to send all of them to rented storage in the cloud. It "
                   "will work: every old backup will arrive, complete and checked.",
            standard="100 of 100 TB are in use, and the old backups need 60 of them. All of them are to go to the cloud, and all of them will arrive.",
            expert="Full. The aged set references 60 TB and will be moved."), whole=True, ms=24_000,
             question=question(L, dict(novice="Sixty terabytes of old backups go to the cloud, and the box is cleaned up afterwards. How much room is there at home? Look at "
                                              "the colors.",
                                       standard="60 TB of old backups are moved and the clean-up has run. How much comes free at home?",
                                       expert="60 TB aged set moved, GC done. Active-tier gain?"),
                               [(dict(novice="Sixty terabytes, as much as was sent", standard="60 TB", expert="60 TB, the moved set"), False),
                                (dict(novice="Only the blue part, because the green pieces are still needed", standard="Only the blue part", expert="Aged-only segments"), True),
                                (dict(novice="Nothing, because the box keeps a copy of everything", standard="Nothing", expert="0, active keeps all"), False)],
                               dict(novice="A piece can be thrown out only when no backup at home needs it. The green ones are on the lists of new backups.",
                                    standard="Green pieces are needed by newer backups and have to stay. Only the blue ones lose their last reason to be there.",
                                    expert="Shared segments stay referenced at home."))),
        beat(SIGNATURE_STEP_ID, "Sixty up, fifteen free", "The clean-up runs", ["home", "cloud", "twice"], dict(
            novice="On the right are the sixty that went up. On the left are fifteen empty squares, and no more. Compare the green ones: they are on both sides. At home "
                   "last night's backup needs them. In the cloud the old backups need them, and the cloud can't reach into the box. So forty-five terabytes "
                   "that used to be stored once are now stored twice.",
            standard="60 TB went up, and the clean-up freed 15. The 45 green ones stay because newer backups need them, and the cloud has its own copy because it "
                     "shares pieces only within itself. What used to be 100 TB is now 145.",
            expert="60 TB in the cloud unit, 15 TB reclaimed, 45 TB in both tiers. Total footprint 145 TB."), whole=True, ms=36_000),
        beat("one-comes-back", "When an old one is needed", "An old backup is wanted back", ["cloud", "old", "home"], dict(
            novice="Sharing also has a good side. When an old backup is needed, it has to come home, but most of its pieces are here already. Of sixteen terabytes only one "
                   "has to be fetched.",
            standard="Reading an old backup means fetching it first. Because 15 of its 16 TB are still at home, only one comes down.",
            expert="Recall transfers missing segments only: 1 of 16 TB."), whole=True, ms=20_000),
        beat("slow-to-fall", "A bill that is slow to fall", "A third of the old backups expire", ["cloud", "bill-cloud"], dict(
            novice="A year later a third of the old backups is no longer needed. The orange squares belong to nobody. They are still paid for, because the cloud throws out "
                   "whole blocks only, and nearly every block has something alive in it. A third fewer backups, and the bill falls by a twentieth.",
            standard="A third of the old backups are gone and 12 TB in the cloud are dead. Only one block is dead from end to end, so 57 of 60 TB are still billed.",
            expert="12 TB dead, 3 TB reclaimed: no copy-forward in cloud GC."), whole=True, ms=26_000),
        beat("ask-the-box", "Ask the box first", "A third of the old backups expire", ["home", "cloud", "twice"], dict(
            novice="The forty-five are made up for this story. Your own box can work out its figure before anything is sent. Under the map on the first page "
                   "you can see how much depends on it: with nothing in common, all sixty come free.",
            standard="The overlap here is invented. A real box can estimate what would come free before anything moves. Try other shares under the map on the first page.",
            expert="Run the eligibility check per MTree. Overlap decides the case."), whole=True, ms=20_000),
    ],
)
