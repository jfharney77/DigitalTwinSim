"""The tour of Data Domain Virtual Edition: up to the day when the list is full."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "the-list-is-full-first"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk through a backup store in a cloud, to find out why it can refuse a copy while there is plenty of room.",
            standard="Seven stops through Data Domain Virtual Edition, up to the day it takes no more backups.", expert="DDVE on object storage: what is it bound by?"),
    beats=[
        beat("a-store-in-a-cloud", "A store that is a program", "Each piece is kept once", ["servers", "software"], dict(
            novice="On the left are a company's servers. Every night a copy of them goes to the store in the middle. The store is a program on a rented machine. It cuts the copies into pieces and "
                   "keeps equal pieces only once.",
            standard="The servers on the left send their nightly backup to a program on a rented machine. It cuts the data into pieces and keeps each piece once, so many backups fit into the room "
                     "of one.",
            expert="Clients to DDVE; inline dedupe."), ms=22_000),
        beat("two-places", "Two places for two things", "Pieces to the warehouse, cards to the cabinet", ["cabinet", "warehouse"], dict(
            novice="The pieces go to the big warehouse on the right. The index cards that say what belongs together go to the small cabinet. The warehouse is cheap. The cabinet is quick, and it costs "
                   "several times as much for the same room.",
            standard="Pieces go to cheap object storage, on the right. The list of them goes to quick disks in the machine, because it is read all the time.",
            expert="Segments on object, metadata on block."), whole=True),
        beat("the-plan", "What was planned", "The plan: a tenth for the list", ["cabinet", "warehouse"], dict(
            novice="The company buys a hundred shelves and ten quick disks. That is Dell's rule: a tenth, for data that squeezes ten to one. Green is free. The five dark places in the cabinet have "
                   "no disk in them.",
            standard="100 TB of shelves and 10 TB of quick disk: Dell's plan for a squeeze of ten to one. Everything green is free, and dark is not bought.",
            expert="100 TB object, 10 TB metadata, assumes 10x."), whole=True),
        beat("better-than-planned", "The data squeezes better", "200 TB saved", ["servers", "software"], dict(
            novice="Now the copies come in. This company's servers are so alike that the data squeezes twenty to one, twice as well as the plan assumed. After two months it has saved 200 TB of "
                   "copies.",
            standard="The data turns out to squeeze twenty to one, twice as well as planned. After two months 200 TB of backups are saved.", expert="Actual dedupe is 20x. 200 TB logical in."), whole=True, ms=26_000,
             question=question(L, dict(novice="The data squeezes twice as well as planned. If the company goes on saving, which place is full first?",
                                       standard="Your backups squeeze twice as well as planned. Which part of the store runs out first?", expert="20x on a 10x plan: what binds first?"),
                               [(dict(novice="The big warehouse, because all the data goes there", standard="The object storage", expert="Object capacity"), False),
                                (dict(novice="The small cabinet with the cards", standard="The quick disks with the list", expert="Metadata disks"), True),
                                (dict(novice="Neither, because data that squeezes well needs less room everywhere", standard="Neither: a good squeeze saves room in both", expert="Neither"), False)],
                               dict(novice="Every copy needs its cards, however few new pieces it brings. More copies fit into the warehouse, so more cards are written.",
                                    standard="The list grows with what was saved. The shelves grow only with what is left after the squeeze.", expert="Metadata follows logical, object follows physical."))),
        beat(SIGNATURE_STEP_ID, "The list is full first", "The cabinet is full, the warehouse half empty", ["cabinet", "warehouse", "software"], dict(
            novice="After ten months all ten disks in the cabinet are yellow: full. In the warehouse half of the shelves are still green. The next copy is turned away, because nobody could write "
                   "down where its pieces lie. An alarm had rung two months before, but people looked at the half-empty warehouse and did not believe it.",
            standard="At 1,000 TB saved the list has filled its 10 TB, and the store takes no more backups. The warehouse is half empty. The alarm at 80% had come two months earlier, when the "
                     "warehouse stood at 40%, and it was easy to take for a mistake.",
            expert="1 PB logical: metadata 100%, object 50%, ingest stopped. The 80% alert came at 800 TB."), whole=True, ms=38_000),
        beat("the-dear-kind", "What it costs to go on", "Five more disks, and it goes on", ["cabinet", "software"], dict(
            novice="Five more disks are put in while the store runs, and the copies go on. That is the easy part. The other part is the bill: this is the dear kind of storage, and nobody had "
                   "planned for it.",
            standard="Five disks of 1 TB are added without a stop, and backups go on. It is the dear kind, and half as much again as was budgeted.", expert="+5 TB block, online, unbudgeted."), whole=True, ms=24_000),
        beat("or-keep-less", "Or keep less", "Old copies go, and their cards with them", ["old-backups", "cleaning", "cabinet"], dict(
            novice="The other way is to keep fewer copies. When old ones are given up, the weekly cleaning throws out their cards and there is room again. On the first page you can try your own "
                   "numbers, and find where both places are full on the same day.",
            standard="Letting old backups go is the other way: the weekly cleaning removes their entries. Under the map on the first page you can look for the point where both are full together.",
            expert="Shorter retention plus GC frees both. Break-even: metadata % equals the factor."), whole=True, ms=26_000),
    ],
)
