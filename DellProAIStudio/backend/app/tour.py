"""The Studio's tour: up to the name that brings three different files, and the place where it brings none."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "one-name-three-files"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="One program, a thousand laptops and three kinds of chip. A short walk to see how one word can bring the right file to each of them.",
            standard="Seven stops with one name for a model, three makers of chips, and an empty place on the shelf.", expert="Model aliases against per-vendor NPU builds."),
    beats=[
        beat("a-thousand-laptops", "A mixed company", "A thousand laptops, bought over the years", ["intel-laptops", "amd-laptops", "qualcomm-laptops", "old-laptops"], dict(
            novice="These squares are the laptops of one company, ten to a square. Their chips come from three makers, because every year another offer was the best one. A hundred are old.",
            standard="A thousand laptops, ten to a square. Half have Intel chips, and AMD and Qualcomm have two hundred each. The hundred at the bottom have no fast part for AI work.",
            expert="500 Intel, 200 AMD, 200 Qualcomm, 100 legacy."), ms=20_000),
        beat("the-shelf", "A shelf with nine places", "A shelf with a place for each chip", ["intel-shelf", "amd-shelf", "qualcomm-shelf"], dict(
            novice="In the middle is a shelf that Dell has filled. It holds three small models, with a place for each kind of chip. Eight of the nine places have something in them.",
            standard="Dell's catalogue holds separate files for separate chips. Three models are drawn, for writing, for dictation and for searching. Eight of the nine places are filled.",
            expert="Catalogue v1.1, three models by three vendors, eight builds."), ms=20_000),
        beat("one-file", "One file for everybody", "One file for everybody", ["program", "intel-shelf", "intel-laptops", "amd-laptops", "qualcomm-laptops"], dict(
            novice="A developer prepares the writing model on an Intel laptop and sends the file to everybody. It works on half of the laptops. On the others it's like a key for another lock.",
            standard="One file, prepared on an Intel laptop, goes to the whole company. It works on 500 laptops and is useless on the 400 with other chips.",
            expert="One Intel build fleet-wide: 500 of 1,000."), whole=True, ms=24_000,
             question=question(L, dict(novice="With Dell's Studio the same command runs on an Intel laptop and on a Qualcomm laptop. What ends up on them?",
                                       standard="The same command runs on an Intel laptop and on a Qualcomm laptop. What is installed?", expert="dpais model install --model phi3.5 on both. What lands?"),
                               [(dict(novice="The same file on both, because the command is the same", standard="The same file", expert="One portable build"), False),
                                (dict(novice="Two different files that go by the same name", standard="Different files with the same name", expert="A build per vendor"), True),
                                (dict(novice="Only a link, and the model stays on a server", standard="A link to a server", expert="A remote endpoint"), False)],
                               dict(novice="Each laptop looks at its own chip and fetches the file that was made for it. The model then runs on the laptop itself.",
                                    standard="The name stands for several files. Each laptop takes the one for its chip and runs it locally.", expert="The alias resolves per silicon; inference is local."))),
        beat(SIGNATURE_STEP_ID, "One name, three files", "One name, three files", ["program", "studio", "intel-shelf", "amd-shelf", "qualcomm-shelf", "reach"], dict(
            novice="The program says one word: phi3.5. The Studio on each laptop looks at the chip inside and takes the file from the right row. Three different files travel to nine hundred laptops, and "
                   "the program doesn't notice. The person who wrote it never had to ask who made the chip.",
            standard="Every laptop gets the same request, and the Studio fetches the file for its chip. Three files that have nothing in common but their name now serve 900 laptops. The developer "
                     "writes the program once and prepares nothing.",
            expert="One alias, three NPU builds, 900 of 1,000 machines, no per-vendor work in the app."), whole=True, ms=36_000),
        beat("the-empty-place", "The place with nothing in it", "Dictation, and an empty place", ["amd-shelf", "amd-laptops", "program"], dict(
            novice="Next the program should listen. The name is whisper, and for AMD's chips there is no such file. Two hundred people get nothing. The developer tried it on an Intel laptop and "
                   "has no idea.",
            standard="Whisper has no file for AMD, so 200 laptops get nothing. A name that hides the chip also hides the gap. Whoever plans a program has to look at the catalogue.",
            expert="No AMD Whisper. The abstraction hides the hole as well."), whole=True, ms=26_000),
        beat("the-rarest-part", "As far as the rarest part", "A program that needs all three", ["reach", "intel-laptops", "amd-laptops", "qualcomm-laptops"], dict(
            novice="The finished program writes, listens and searches. It works on 700 laptops, where all three files exist. If all your laptops were alike, one file would have been enough. Try your own "
                   "mix in the panel under the map.",
            standard="A program that needs three models reaches only the laptops that have all three: 700. With a single kind of laptop, a single file would do as well. The panel under the map lets "
                     "you try other mixes.",
            expert="Intersection of the matrix: 700. A uniform fleet gains nothing from the alias."), whole=True, ms=26_000),
    ],
)
