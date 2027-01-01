"""From image to desk, drawn as blocks: the images on the left, Dell's factory in the middle, the PCs on the right."""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


REGIONS = [
    _r("fixed-images", "image", "One image for each model", (2, 2, 25, 20), dict(
        novice="The old way. Each square is a complete copy of Windows, made for one model and with that model's drivers inside. It does not work properly on any other model.",
        standard="Static images, one to a square. Each holds the drivers of one model and works only there. Every change has to be made in each of them.",
        expert="Static images, one per model. Every change × 20."), grid=[5, 4]),
    _r("one-image", "image", "One image, no drivers", (2, 26, 25, 11), dict(
        novice="The new way. A single copy of Windows with the company's programs and settings, and with nothing in it that belongs to a particular PC.",
        standard="A dynamic image: Windows, programs and settings, and no drivers. It fits every model and is finished for none.",
        expert="Dynamic image: hardware-agnostic, driverless.")),
    _r("virtual-pc", "tool", "Virtual PC", (2, 41, 25, 11), dict(
        novice="A PC that exists only as a program on another computer. It has no real network chip and no real sound chip, so nothing about them can get into the copy.",
        standard="The virtual machine on which the image is built. It has no real parts, so no maker's drivers end up in the image.",
        expert="Build VM (Hyper-V or VMware). Keeps vendor drivers out.")),
    _r("copy-station", "factory", "Dell's factory copies the image", (33, 2, 15, 33), dict(
        novice="The place in Dell's factory where the customer's copy of Windows is put on each new PC before it is packed.",
        standard="The station in Dell's factory that writes the customer's image onto each new PC.",
        expert="Factory image load.")),
    _r("rebuild-counter", "ledger", "Rebuilds in a year", (33, 39, 15, 13), dict(
        novice="Not a machine but a count. It shows how often in a year somebody in IT has to make a copy of Windows again, with one change every month.",
        standard="Drawn here, not a part. Images times changes: 20 times 12 is 240, and 1 times 12 is 12.",
        expert="Images × changes. 240 against 12."), gauge="up"),
    _r("driver-station", "factory", "Factory adds the drivers", (54, 2, 16, 14), dict(
        novice="The last station in the factory. It looks at which model has arrived and adds the software for exactly its parts. It only does this if the customer asked for it.",
        standard="Adds the newest drivers for the model at hand. It works only on orders where the customer has opted in.",
        expert="Dynamic driver injection, opt-in.")),
    _r("order-option", "order", "Option on the order", (54, 29, 16, 9), dict(
        novice="A choice on the order form: please add the drivers. It is easy to overlook, because nothing about the copy of Windows itself is wrong without it.",
        standard="The customer's request that the factory add drivers. Dell's data sheet from 2021 says customers must opt in.",
        expert="Opt-in flag for driver injection.")),
    _r("checker", "tool", "Checking tool", (54, 43, 16, 9), dict(
        novice="A part of Image Assist that searches the finished copy for anything that would tie it to one kind of PC, and says how to remove it.",
        standard="Looks through registry, services, programs, drivers, files and policies for whatever would tie the image to one model.",
        expert="Image validation: registry, services, software, drivers, files, policies.")),
    _r("pcs", "pcs", "20 models, 50 PCs each", (76, 2, 22, 36), dict(
        novice="The thousand PCs of the year. Each square is one model, fifty PCs. Green ones can be used at once, orange ones lack drivers, dark ones are still waiting for a copy "
               "of Windows.",
        standard="1,000 PCs of 20 models, one model to a square. Green is ready, orange has the image without its drivers, dark waits for an image.",
        expert="20 models × 50. Green ready, orange driverless, dark no image."), grid=[4, 5]),
    _r("driver-packs", "tool", "Dell's driver packs, used by IT", (76, 43, 22, 9), dict(
        novice="Large files on Dell's website, each with the drivers for a whole generation of PCs. The company's own IT can use them if the factory hasn't done the job.",
        standard="Packs with the drivers of a whole generation of models, for companies that add drivers themselves.",
        expert="Family driver packs, applied on restore by IT.")),
]

ANATOMY = IdeaAnatomy(
    id="image-assist", name="Dell Image Assist", tagline="A tool that builds one finished Windows for all of a company's PCs",
    height=54, left_caption="The company makes the image", right_caption="Green: ready. Orange: drivers missing. Dark: no image yet",
    kind_labels={"image": "images", "tool": "tools", "factory": "Dell's factory", "ledger": "a count, not a part", "order": "the order form", "pcs": "PCs"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="Companies like all their PCs to be set up alike. So they make one finished copy of Windows, with all programs, and put it on every PC. The trouble is that each kind of "
               "PC needs its own small pieces of software for its parts, called drivers. Image Assist makes the copy without any drivers, so that one copy fits every kind. Dell's factory "
               "then adds the right drivers at the end, if the company has asked for it.",
        plain="A tool that makes one copy of Windows for all kinds of PC in a company by leaving out the drivers. Dell's factory adds them at the end, but only if you ask.",
        standard="Dell Image Assist builds a finished Windows with a company's programs on a virtual PC, with no drivers in it. One such image serves every model, where fixed images need one "
                 "each. For 20 models and a change a month that is 12 rebuilds a year instead of 240. The drivers have to be added at the end, by Dell's factory if the customer opts in, or by IT.",
        technical="Dynamic images are captured from a VM without vendor drivers and validated for hardware neutrality. Drivers come from factory injection (opt-in) or from family driver "
                  "packs on site. Static images remain model-bound. 1 image against 20: 12 rebuilds against 240.",
        expert="VM-built driverless image plus opt-in factory injection. O(changes), not O(models × changes)."),
    stats=[Stat(label="PCs in the story", value="1,000 a year, 20 models"), Stat(label="Images", value="20 the old way, 1 the new"),
           Stat(label="Rebuilds in a year", value="240 or 12"), Stat(label="Windows", value="64-bit 10 and 11"), Stat(label="Drivers", value="added by the factory if asked"),
           Stat(label="Version read about", value="11.2.0, February 2026")],
)
