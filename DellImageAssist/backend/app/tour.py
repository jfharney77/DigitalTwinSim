"""The tour: twenty images, then one that fits everywhere because something is missing from it."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "fits-everywhere-because-it-lacks-something"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk from a finished Windows to a thousand desks, to see how one copy can fit twenty kinds of PC.",
            standard="Seven stops from the image to the PCs, first with twenty images and then with one.", expert="Image Assist: static against dynamic."),
    beats=[
        beat("made-once", "Make it once, copy it often", "A finished Windows, made once", ["copy-station", "pcs"], dict(
            novice="On the right are a thousand new PCs, one square for each of the twenty models. All of them should get the same finished Windows with the same programs. A finished "
                   "Windows that is copied like this is called an image. Dell's factory in the middle puts it on each PC.",
            standard="On the right are the year's 1,000 PCs, one square to a model. Each gets a copy of the company's finished Windows, an image, in Dell's factory.",
            expert="1,000 PCs, 20 models, factory-loaded image."), ms=20_000),
        beat("two-kinds", "PCs differ inside", "Two ways to make the copy", ["fixed-images", "one-image", "virtual-pc"], dict(
            novice="Every part of a PC needs a small piece of software called a driver, and different models have different parts. That is the whole difficulty. You can make a copy for "
                   "each model, or you can try to make one for all.",
            standard="Models differ in their parts, and each part needs its driver. So a company makes either one image for each model or a single one for all.",
            expert="Drivers are the only model-specific payload.")),
        beat("twenty-copies", "Twenty images to look after", "One image for each model", ["fixed-images", "rebuild-counter"], dict(
            novice="This is the old way, with twenty copies. They all work. But every month something changes, and then all twenty have to be made again. The tank below counts it: 240 times "
                   "a year.",
            standard="Twenty images, each complete for its own model. A monthly change means rebuilding all of them, 240 rebuilds a year.", expert="20 static images, 240 rebuilds a year."), whole=True),
        beat("a-new-model", "And a twenty-first on the way", "One model is replaced", ["fixed-images", "pcs"], dict(
            novice="Dell has replaced a model. The old copy doesn't fit the new one, and fifty laptops stay in their boxes until somebody has made another.",
            standard="One model has been replaced, its image no longer fits, and 50 PCs wait.", expert="Refresh: 50 PCs without a matching image."), whole=True, ms=24_000,
             question=question(L, dict(novice="Image Assist gets by with one copy for all twenty kinds of PC. How can one copy suit them all?",
                                       standard="How can a single image serve 20 different models?", expert="What makes one image fit 20 models?"),
                               [(dict(novice="It holds the drivers for all twenty kinds", standard="It holds the drivers for all 20", expert="All 20 driver sets inside"), False),
                                (dict(novice="It holds no drivers, and the right ones are added at the end", standard="It holds none, and they are added at the end", expert="None inside, injected last"), True),
                                (dict(novice="The PCs are the same inside and only look different", standard="The models have the same parts", expert="Identical hardware"), False)],
                               dict(novice="The copy is made on a PC without real parts, so nothing in it belongs to one model. The drivers come last.",
                                    standard="The image is built on a virtual PC and has no drivers. The factory adds the right ones to each PC.", expert="VM build, driver injection at the end."))),
        beat(SIGNATURE_STEP_ID, "It fits everywhere because something is missing", "One image with the drivers left out", ["one-image", "driver-station", "pcs", "rebuild-counter"], dict(
            novice="There is one copy now, at the lower left. It was made on a PC with no real parts, so it contains nothing that belongs to one model. That is why it fits all twenty. It is "
                   "also why it isn't finished. The last station in the factory knows which model is in front of it and adds what is missing. The tank has almost emptied: twelve times a "
                   "year, and not 240.",
            standard="One image, built on a virtual PC with no drivers in it. It fits all 20 models for that reason, and for the same reason it is complete on none. The factory adds each "
                     "model's drivers at the end. Rebuilds fall from 240 a year to 12.",
            expert="Driverless, so universal; driverless, so incomplete until injection. 12 rebuilds, not 240."), whole=True, ms=38_000),
        beat("nobody-asked", "The price: one box on a form", "An order without the option", ["order-option", "driver-station", "pcs"], dict(
            novice="The last station works only for customers who have asked for it. On this order nobody did. A hundred PCs, two orange squares, have gone past the station. Their Windows "
                   "is perfect, and parts of the PC don't work with it.",
            standard="The factory adds drivers only if the customer opts in. An order for 100 PCs went out without that, and they arrive with a good image and missing drivers.",
            expert="Opt-in missed: 100 PCs shipped driverless."), whole=True, ms=28_000),
        beat("own-hands", "Then somebody else has to do it", "IT adds the drivers itself", ["driver-packs", "pcs"], dict(
            novice="The company's own people can do the last step, with packs of drivers from Dell. It costs them a week. With one or two models, a finished copy for each is simpler. You can "
                   "try your own number under the map on the first page.",
            standard="IT adds the drivers from Dell's packs, a week late. The last step never goes away; it only changes hands. With one or two models, fixed images are simpler. Try it "
                     "under the map on the first page.",
            expert="Family packs on site. Injection is mandatory work, whoever does it."), whole=True, ms=24_000),
    ],
)
