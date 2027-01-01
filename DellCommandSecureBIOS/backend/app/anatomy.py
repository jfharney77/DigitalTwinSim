"""The way of a sealed order from the safe to a thousand PCs, drawn as blocks."""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


REGIONS = [
    _r("safe", "vault", "The safe with the stamp", (2, 2, 19, 16), dict(
        novice="A well guarded place for the one thing that must stay secret: the stamp that makes the seal. In practice it is a special computer that uses the stamp and "
               "never hands it out.",
        standard="Holds the private key that signs orders. It can be a hardware safe of the company, or in the cloud version the company's own safe at Microsoft. Dell can't get in.",
        expert="HSM with the private command key: on-prem, or Azure Managed HSM or Premium Key Vault in the cloud version.")),
    _r("second-safe", "vault", "A second safe", (2, 22, 19, 13), dict(
        novice="A second place, in another building, with a second stamp. It is empty for most of this story, and that turns out to be the mistake.",
        standard="Room for a second order key in another building. A PC accepts up to seven, but each pattern has to be on the PC before it is needed.",
        expert="Off-site second command key. Must be provisioned before the first is lost.")),
    _r("old-way", "password", "The old way: a password", (2, 39, 19, 13), dict(
        novice="Not a part of this product. It shows what it takes the place of: one password for all PCs, sent out with every change.",
        standard="Drawn for comparison, not a part. One password for all PCs travels in every package and can be read there.",
        expert="Comparison only: shared BIOS password in the package.")),
    _r("desk", "server", "The company's server", (28, 2, 18, 16), dict(
        novice="The computer where the company writes its orders. It has each one sealed and hands it to the PC that it is for.",
        standard="Makes a separate order for each PC, has it signed with the key from the safe, and gives it to the PC when that asks.",
        expert="DCSBC server: builds device-specific payloads, has them signed, serves them to the endpoint.")),
    _r("order", "order", "A sealed order", (28, 22, 18, 13), dict(
        novice="One instruction, such as: do not start from USB. It has the address of one PC, a number that works once, and the seal.",
        standard="A setting to change, the PC it is for, a random number that is used up on arrival, and the seal over all of it.",
        expert="Signed payload: setting, target, nonce, signature.")),
    _r("stolen", "thief", "A stolen disk", (28, 39, 18, 13), dict(
        novice="The disk of a laptop that was taken from a car. The thief can read all of it, including the last order that this laptop was given.",
        standard="Drawn here, not a part. It stands for everything a thief can read on one PC: the public key and an old order.",
        expert="Attacker's view of one endpoint: public key and a spent payload.")),
    _r("pcs", "pcs", "The company's 1,000 PCs, five to a square", (54, 2, 44, 30), dict(
        novice="Every small square is five PCs. Green ones have done what the newest order says. Blue ones know the seal and wait. Grey ones never learned it.",
        standard="Five PCs to a square. Green has carried out the newest order, blue has the lock and waits, grey has no lock.",
        expert="Fleet, five a cell: applied (green), provisioned and pending (blue), unprovisioned (grey)."), grid=[20, 10]),
    _r("one-pc", "firmware", "Inside one of those PCs, below Windows", (54, 36, 44, 16), dict(
        novice="A close look at a single PC. All three things in here belong to the small program that wakes the PC before Windows starts, called the BIOS.",
        standard="One PC's BIOS, the program that runs before Windows. It checks the order by itself. Nothing has to be installed in Windows.",
        expert="BIOS of one endpoint. Agentless; verification happens in firmware.")),
    _r("pattern", "check", "Pattern of the seal", (55.5, 40, 13, 10.5), dict(
        novice="The drawing that the PC compares every seal with. Up to seven drawings fit. Anyone may read them, because a drawing is no stamp.",
        standard="The public key. It checks a seal and can't make one. There is room for seven keys for orders, and one more that is used to set the PC up.",
        expert="Public command keys, max seven, plus one provisioning key."), parent="one-pc"),
    _r("order-number", "check", "Number on the order", (69.5, 40, 13, 10.5), dict(
        novice="Every order carries a number that nobody can guess. The PC accepts it once. After that, the same order is worth nothing.",
        standard="A random number that both the server and the PC check. It expires as soon as the order has arrived.",
        expert="Nonce, verified on both sides, spent on arrival."), parent="one-pc"),
    _r("usb", "setting", "Start from a USB stick", (83.5, 40, 13, 10.5), dict(
        novice="The setting in this story. When it is allowed, somebody can put in a stick and start the PC with a system of their own, past Windows and its password.",
        standard="One of many settings below Windows, and the one that this order changes.",
        expert="USB boot setting, the example attribute."), parent="one-pc"),
]

ANATOMY = IdeaAnatomy(
    id="secure-bios-configuration", name="Dell Command | Secure BIOS Configuration", tagline="Changes the settings below Windows with sealed orders and no password",
    height=54, left_caption="Where the secret is", right_caption="Where no secret is",
    kind_labels={"vault": "safes", "password": "the old way", "server": "server", "order": "order", "thief": "the thief, not a part", "pcs": "PCs",
                 "firmware": "below Windows", "check": "what an order is checked against", "setting": "the setting"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="A PC has settings that sit below Windows. One of them decides whether it may start from any USB stick. A company wants to change such settings on all its PCs "
               "and wants to keep strangers out. A password would have to be on every PC, and there it can be found. This program uses a seal. The stamp stays in a safe, "
               "and each PC only has a picture of the seal. An order found on a stolen laptop opens nothing. If the safe is lost, though, nobody can give orders any more.",
        plain="Changes settings below Windows on many PCs at once. Orders are sealed with a key that stays in a safe, and the PCs can check the seal and not copy it. "
              "A thief finds nothing useful on a PC. Losing the only key stops everything.",
        standard="Dell Command Secure BIOS Configuration replaces the BIOS password with signed orders. The private key lies in one safe, and each PC holds only the public key. "
                 "Every order is made for one PC and works once. What a thief reads on a PC changes nothing on any other. The price is that all control hangs on the key: "
                 "keep a second one in a second safe, and give the PCs its pattern before you need it.",
        technical="Signed BIOS configuration: public command keys (at most seven) in the BIOS, private key in an HSM, per-device payloads with a nonce. No agent and no "
                  "stored password. Key loss leaves provisioned clients unmanageable unless a second command key was provisioned.",
        expert="PKI in place of the shared BIOS password. Device-bound, nonce-protected payloads; nothing secret on the client. Single point of failure: the command key."),
    stats=[Stat(label="Replaces", value="the BIOS password"), Stat(label="Keys on one PC", value="1 for setting up, at most 7 for orders"),
           Stat(label="An order works", value="on one PC, once"), Stat(label="To install in Windows", value="nothing"),
           Stat(label="Where the secret is", value="in a safe, never on a PC"), Stat(label="The story's company", value="1,000 PCs, 900 with a lock (illustrative)")],
)
