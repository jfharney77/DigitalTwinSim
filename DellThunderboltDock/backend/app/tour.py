"""The narrated tour of the Dell Pro Thunderbolt 5 Smart Dock — pure data.

``build_tour(anatomy)`` returns a :class:`twinkit.tour.Tour`: eight beats
that follow one plug-in across the map, from the cold socket through the
power ladder to the trained link and the displays, pin the trace at the
moments that carry the story, and narrate each one. The frontend player owns
the clock; nothing here knows about time, IO or the web (AST-checked in
``tests/test_tour.py``, the same rule as ``engine.py``).

The signature beat is ``handshake-decides-the-wattage``: the contract reaches
300 W for a Dell laptop where any other laptop would have stopped at 240 W or
lower, on the same dock and the same cable. Every claim the scripts make is
one the engine, the anatomy or ``tests/test_engine.py`` already makes; each
beat's ``trace_cursor`` is the step whose description says the same thing.

Layers (region id -> layer) ride with the tour rather than on the anatomy
model, so ``DockAnatomy`` is unchanged. The peel goes from power to data:

    0  the power plant: adapter, power stage, fan, management
    1  the handshake: the PD controller
    2  the data path: laptop, host cable, router and every port behind it
"""

from __future__ import annotations

from twinkit.tour import (
    CameraTarget,
    Tour,
    TourChoice,
    TourPhoto,
    TourQuestion,
    TourResponse,
    TourSource,
    TourStep,
    camera_around,
    whole_map,
)

from .leveling import L
from .models import DockAnatomy

#: The step the tests pin: the product's one idea lives here.
SIGNATURE_STEP_ID = "handshake-decides-the-wattage"

_PLANT = 0
_HANDSHAKE = 1
_DATA = 2


def layer_map(anatomy: DockAnatomy) -> dict[str, int]:
    """Every region's layer, derived from its kind so a new region lands
    somewhere sensible without an edit here."""
    layers: dict[str, int] = {}
    for region in anatomy.regions:
        if region.kind in {"adapter", "power", "cooling", "management"}:
            layers[region.id] = _PLANT
        elif region.kind == "pd":
            layers[region.id] = _HANDSHAKE
        else:
            layers[region.id] = _DATA
    return layers


#: What each tour photo shows, as region ids: a step may show a photo only
#: while it lights at least one of them (checked in ``tests/test_tour.py``).
PHOTO_REGIONS: dict[str, tuple[str, ...]] = {
    "dell-wd19-dock": ("host-cable", "pd-controller", "power-stage", "tb-router"),
}


def _photos() -> list[TourPhoto]:
    """Licensed photographs, locked in ``photos.lock.json``; the strings are
    literals copied from ``scripts/fetch_images.py --show`` (docs/IMAGE_PIPELINE.md)."""
    return [
        TourPhoto(
            id="dell-wd19-dock",
            url="/photos/dell-wd19-dock-1600.webp",
            caption="A Dell WD19 (model K20A), an earlier USB-C dock from the same family, not the Thunderbolt 5 dock this twin models. The idea is the same: the one attached cable on the left carries power, displays and data to the laptop.",
            credit="© Raimond Spekking / CC BY-SA 4.0 (via Wikimedia Commons) · CC BY-SA 4.0 · Wikimedia Commons",
        ),
    ]


def build_tour(anatomy: DockAnatomy) -> Tour:
    """The dock tour, framed against ``anatomy``."""

    def frame(*ids: str, pad: float = 2.0) -> CameraTarget:
        return camera_around(anatomy, ids, pad=pad)

    steps = [
        TourStep(
            id="a-desk-behind-one-cable",
            title="A desk behind one cable",
            script=L(
                novice=(
                    "This is a map of a dock, the box that lets a laptop "
                    "connect to a whole desk with one plug. The laptop is on "
                    "the left. The dock is the large group of blocks on the "
                    "right, and its power brick is at the far right edge. "
                    "Between the laptop and the dock there is exactly one "
                    "thin shape: the cable. Everything in this tour "
                    "happens on it. Right now it is not plugged in. The dock "
                    "is awake all the same, drawing about four watts, an "
                    "illustrative figure, and one block is lit that you "
                    "might not expect: the dock has its own small Wi-Fi "
                    "radio, so that an IT department can update it even "
                    "when no computer is attached. That is Dell's claim, "
                    "and it is why this is called a smart dock."
                ),
                standard=(
                    "The Dell Pro Thunderbolt 5 Smart Dock, drawn as a "
                    "block diagram: the laptop on the left, the dock's "
                    "functions on the right, the 330 W adapter at the far "
                    "edge. One shape lies between laptop and dock, the "
                    "host cable, and it is drawn thin on purpose. Nothing "
                    "is attached yet. The dock idles at about 4 W "
                    "(illustrative) with its management controller and "
                    "Wi-Fi radio awake; Dell says a Pro Smart Dock can be "
                    "configured and updated over Wi-Fi with no PC "
                    "connected. Cables to host: zero."
                ),
                expert=(
                    "SD25TB5 block map. Host left, 330 W brick right, one "
                    "cable between. Idle ~4 W, mgmt WLAN up, no host."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_PLANT,
            trace_cursor=0,
            duration_ms=28_000,
        ),
        TourStep(
            id="cold-socket-then-five-volts",
            photo_id="dell-wd19-dock",
            title="A cold plug, then 5 V",
            script=L(
                novice=(
                    "The cable goes in. A USB-C plug works either way up, "
                    "so two small wires inside it first work out which way "
                    "round it is and whether anything is there at all. "
                    "Until they have, the plug's power pins carry nothing, "
                    "which is why a dangling USB-C cable is harmless. Then "
                    "the dock switches on five volts, the same gentle "
                    "voltage a phone charger from years ago would offer. "
                    "This dock can supply sixty times more, but every USB-C "
                    "connection starts at the bottom so that nothing "
                    "plugged in by mistake is ever damaged. At this level "
                    "the laptop may take fifteen watts at most. More has "
                    "to be asked for. The counter of cables now reads one."
                ),
                standard=(
                    "The cable is attached. The two CC (configuration "
                    "channel) wires settle orientation and tell the dock a "
                    "sink is present; only then does the dock energise "
                    "VBUS, at 5 V, the default every USB-C source starts "
                    "from. The strength of its pull-up advertises up to "
                    "3 A, so the laptop may draw 15 W without asking. "
                    "Everything above that needs a contract, negotiated in "
                    "messages on the CC wire by the Power Delivery "
                    "controller lit here. Cables to host: one."
                ),
                expert=(
                    "Rp/Rd attach, orientation, then vSafe5V. 3 A "
                    "advertised: 15 W implicit. cablesToHost = 1."
                ),
            ),
            camera=frame("host", "host-cable", "pd-controller"),
            region_ids=["host-cable", "pd-controller"],
            layer_reveal=_PLANT,
            trace_cursor=2,
            duration_ms=28_000,
        ),
        TourStep(
            id="the-ladder-to-240",
            title="The ladder to 240 W",
            script=L(
                novice=(
                    "Now the dock and the laptop bargain, in short digital "
                    "messages. The dock lists what it can offer, the laptop "
                    "picks, the dock agrees and raises the voltage. The "
                    "first agreement tops out at twenty volts and five "
                    "amps, one hundred watts. To go higher the laptop must "
                    "ask to enter a newer mode called Extended Power Range. "
                    "The current cannot rise, because five amps is all a "
                    "USB-C cable may carry, so the voltage climbs instead: "
                    "to twenty-eight, thirty-six or forty-eight volts. "
                    "Forty-eight volts at five amps is 240 watts. That is "
                    "the top of the USB standard, and by Dell's own figure "
                    "it is what a laptop from any other maker can get from "
                    "this dock, if it is built to accept forty-eight "
                    "volts. Many are not, and stop lower."
                ),
                standard=(
                    "USB Power Delivery climbs in contracts. The dock "
                    "offers, the laptop requests, the dock accepts and "
                    "moves the voltage. The first contract is in the "
                    "Standard Power Range: at most 20 V and 5 A, 100 W. A "
                    "laptop that supports Extended Power Range then asks "
                    "to enter it, and the dock offers 28, 36 and 48 V. "
                    "Current is pinned at the cable's 5 A, so 48 V gives "
                    "240 W, the standard's ceiling and Dell's figure for "
                    "non-Dell systems. A laptop whose input stops at 36 V "
                    "or 28 V gets 180 W or 140 W from the same dock."
                ),
                expert=(
                    "SPR 20 V / 5 A = 100 W, then EPR entry: 28/36/48 V at "
                    "5 A. 240 W is the PD 3.1 ceiling and the non-Dell "
                    "rung."
                ),
            ),
            camera=frame("host", "host-cable", "pd-controller", "power-stage"),
            region_ids=["host-cable", "pd-controller", "power-stage"],
            layer_reveal=_PLANT,
            trace_cursor=4,
            duration_ms=30_000,
            # Spec 29: asked after this beat is narrated; the signature beat that
            # follows is the answer.
            question=TourQuestion(
                prompt=L(
                    novice=(
                        "The standard charging rules stop at 240 watts: 48 volts at the "
                        "5 amps a cable may carry. The laptop on this desk is a recent "
                        "Dell Pro Max, and it wants about 280 watts. What do you think "
                        "the dock does next?"
                    ),
                    standard=(
                        "The standard's ceiling is 48 V at 5 A, 240 W. The laptop here "
                        "is a recent Dell Pro Max that wants about 280 W. What does the "
                        "dock do next?"
                    ),
                    expert=(
                        "EPR tops out at 240 W; a recent Dell Pro Max wants about 280 "
                        "W. Next?"
                    ),
                ),
                choices=[
                    TourChoice(text=L(
                        novice=(
                            "It stays at 240 watts, because that is the most the rules "
                            "allow, and the laptop makes up the difference from its battery"
                        ),
                        standard=(
                            "It holds the contract at 240 W, and the laptop covers the "
                            "shortfall from its battery"
                        ),
                        expert=(
                            "Holds 240 W; battery supplements"
                        ),
                    )),
                    TourChoice(correct=True, text=L(
                        novice=(
                            "It recognises the Dell laptop and agrees to send it more than "
                            "the standard allows, as much as 300 watts, in a way Dell has "
                            "not published"
                        ),
                        standard=(
                            "It recognises the Dell laptop and raises the contract to as "
                            "much as 300 W, by an unpublished mechanism"
                        ),
                        expert=(
                            "Raises to 300 W for Dell; mechanism unpublished"
                        ),
                    )),
                    TourChoice(text=L(
                        novice=(
                            "It keeps to the standard rules and simply pushes more current "
                            "through the cable: 48 volts at 6.25 amps, which is 300 watts"
                        ),
                        standard=(
                            "It makes an ordinary Extended Power Range offer of 48 V at "
                            "6.25 A, which is 300 W"
                        ),
                        expert=(
                            "Plain EPR at 48 V, 6.25 A"
                        ),
                    )),
                ],
                explanation=L(
                    novice=(
                        "The dock has recognised a recent Dell Pro Max laptop, and it "
                        "raises the agreed power past the standard's limit, to as much "
                        "as 300 watts. That is Dell's figure, and it is for Dell "
                        "laptops only. The adapter, the dock and the cable are the same "
                        "as one step ago; a laptop from another maker would still be at "
                        "240 watts or lower. Dell does not publish how it is done or "
                        "what volts and amps are used. It cannot be an ordinary offer "
                        "under the standard rules, because 300 watts at 48 volts would "
                        "need 6.25 amps and a cable is limited to 5."
                    ),
                    standard=(
                        "The dock has recognised a recent Dell Pro Max laptop and "
                        "raises the contract past the standard's ceiling, to as much as "
                        "300 W: Dell's figure, for Dell systems. Same adapter, same "
                        "dock, same cable; a non-Dell laptop would still be at 240 W or "
                        "lower. Dell does not publish the mechanism or the voltage and "
                        "current, and it cannot be a plain Extended Power Range offer, "
                        "since 300 W at 48 V would be 6.25 A against a 5 A cable limit."
                    ),
                    expert=(
                        "Contract raised to as much as 300 W for a recognised Dell "
                        "laptop (Dell's figure). Mechanism, volts and amps unpublished; "
                        "not plain EPR, since 300 W at 48 V is 6.25 A against 5 A."
                    ),
                ),
            ),
        ),
        TourStep(
            id=SIGNATURE_STEP_ID,
            photo_id="dell-wd19-dock",
            title="The handshake decides the wattage",
            script=L(
                novice=(
                    "This is the moment the whole tour is about. The laptop "
                    "on this cable is one of Dell's own recent workstation "
                    "models, and for those the dock goes one step past the "
                    "USB standard: up to 300 watts. That is Dell's figure, "
                    "and it is for Dell computers only. Nothing about the "
                    "socket, the cable or the power brick changed between "
                    "the last step and this one. A different laptop "
                    "plugged into this very cable would have stopped at "
                    "240 watts, or 140, or 100. The number was decided by "
                    "the conversation between the two machines. Dell does "
                    "not say how they recognise each other or what voltage "
                    "they use, so the display shows those as not "
                    "published, and this twin does not guess. Power now "
                    "runs from the brick on the right, across the dock, "
                    "and down the one cable."
                ),
                standard=(
                    "The twin's one idea. The dock has recognised a recent "
                    "Dell Pro Max laptop and raises the contract past the "
                    "standard's ceiling, to as much as 300 W: Dell's "
                    "figure, for Dell systems. Same adapter, same dock, "
                    "same cable as one step ago; a non-Dell laptop here "
                    "would still be at 240 W or lower. Dell does not "
                    "publish the mechanism or the voltage and current, and "
                    "it cannot be a plain Extended Power Range offer, "
                    "since 300 W at 48 V would be 6.25 A against a 5 A "
                    "cable limit. The twin shows volts and amps as not "
                    "published. The laptop draws about 280 W "
                    "(illustrative), from the adapter, through the power "
                    "stage, down one cable."
                ),
                expert=(
                    "Dell rung: 300 W contract, V and A unpublished; "
                    "non-Dell stays at 240 W. Same dock, same cable."
                ),
            ),
            camera=frame("host", "host-cable", "pd-controller", "power-stage", "adapter"),
            region_ids=["host", "host-cable", "pd-controller", "power-stage", "adapter"],
            layer_reveal=_PLANT,
            trace_cursor=5,
            duration_ms=34_000,
        ),
        TourStep(
            id="the-link-trains",
            title="The link trains",
            script=L(
                novice=(
                    "With power settled we set the power parts aside and "
                    "look at data. The same cable contains four very fast "
                    "lanes. The laptop and the block lit here, the dock's "
                    "Thunderbolt 5 router, send each other test signals "
                    "and tune themselves until the lanes run cleanly. This "
                    "is called training the link. When it is done, two "
                    "lanes carry data towards the dock and two carry data "
                    "back, eighty gigabits a second each way. Those are "
                    "Intel's figures for Thunderbolt 5. Nothing useful "
                    "travels yet. In real life this overlaps with the "
                    "power bargaining; the tour shows them in turn so you "
                    "can follow each."
                ),
                standard=(
                    "Power settled, the data path comes up. The "
                    "Thunderbolt 5 router in the dock and the one in the "
                    "laptop train the cable's four high-speed lanes to "
                    "40 Gb/s each and run them two each way: 80 Gb/s down "
                    "and 80 Gb/s up (Intel's figures). No tunnel is open "
                    "yet. On real hardware this overlaps with the power "
                    "ladder; the twin draws them in sequence."
                ),
                expert=(
                    "USB4 v2 link training, 2+2 lanes, 80/80 Gb/s. No "
                    "tunnels yet."
                ),
            ),
            camera=frame("host", "host-cable", "tb-router", "pd-controller"),
            region_ids=["host-cable", "tb-router"],
            layer_reveal=_HANDSHAKE,
            trace_cursor=6,
            duration_ms=26_000,
        ),
        TourStep(
            id="displays-are-the-bandwidth",
            title="Displays are the bandwidth",
            script=L(
                novice=(
                    "Now the screens. A monitor signal, a USB signal and a "
                    "storage signal are different languages, so the link "
                    "wraps each one in its own envelope, called a tunnel, "
                    "and sends them all down the same lanes. Two sharp, "
                    "fast monitors light up. This is the step you actually "
                    "wait for at a desk: each monitor has to introduce "
                    "itself and tune its own connection, which takes a "
                    "second or two, longer than the whole power bargain "
                    "took. And pixels are heavy. Each screen needs about "
                    "32 gigabits a second, so two of them use 64 of the 80 "
                    "available. On a dock, the screens are most of the "
                    "traffic. The power did not change at all."
                ),
                standard=(
                    "Tunnels are open for DisplayPort, USB 3 and PCIe, and "
                    "two 4K 120 Hz monitors light on the DisplayPort "
                    "outputs. This is the trace's longest dwell: each "
                    "monitor reports its modes and its output trains its "
                    "own DisplayPort link, a second or two per screen. "
                    "Uncompressed at 10 bits per colour each stream is "
                    "about 32 Gb/s (illustrative), so pixels take 64 of "
                    "the link's 80 Gb/s. The power ledger is unchanged."
                ),
                expert=(
                    "DP/USB3/PCIe tunnels; 2 x 4K120 = 64 of 80 Gb/s. Max "
                    "dwell is DP training."
                ),
            ),
            camera=frame("tb-router", "dp-1", "dp-2", "hdmi", "usbc-dp", "usb-hub"),
            region_ids=["tb-router", "dp-1", "dp-2"],
            layer_reveal=_DATA,
            trace_cursor=8,
            duration_ms=28_000,
        ),
        TourStep(
            id="one-lane-turns-around",
            title="One lane turns around",
            script=L(
                novice=(
                    "A third monitor is plugged in, and now the sums do not "
                    "work: three screens need 96 gigabits a second and "
                    "only 80 travel each way. So the link does something "
                    "neat. Pictures only go one way, from the laptop to "
                    "the screens, so one of the two lanes that was "
                    "bringing data back is turned around. Three lanes now "
                    "carry 120 gigabits a second out to the dock, and one "
                    "lane carries 40 back. Intel calls this Bandwidth "
                    "Boost. No capacity was created: 80 and 80 make 160, "
                    "and so do 120 and 40. The third screen lights, and "
                    "the cost is a narrower road back to the laptop for "
                    "the webcam, the network and anything read from a "
                    "drive."
                ),
                standard=(
                    "A third 4K 120 Hz monitor brings displays to 96 Gb/s, "
                    "more than the 80 the link carries each way. The link "
                    "goes asymmetric, which Intel calls Bandwidth Boost: "
                    "three lanes towards the dock at 120 Gb/s, one back at "
                    "40 Gb/s. Capacity is conserved, 160 Gb/s either way "
                    "it is split. The third display lights on HDMI, and "
                    "everything returning to the laptop now shares "
                    "40 Gb/s."
                ),
                expert=(
                    "3 x 32 = 96 > 80: asymmetric 120/40, sum 160. Third "
                    "stream on HDMI."
                ),
            ),
            camera=frame("host-cable", "tb-router", "dp-1", "dp-2", "hdmi", "usbc-dp"),
            region_ids=["host-cable", "tb-router", "dp-1", "dp-2", "hdmi"],
            layer_reveal=_DATA,
            trace_cursor=9,
            duration_ms=28_000,
        ),
        TourStep(
            id="the-contract-is-a-ceiling",
            title="Both ledgers, one cable",
            script=L(
                novice=(
                    "Step back and look at the whole desk. At its busiest, "
                    "the brick supplied about 314 watts: 280 to the "
                    "laptop, 16.5 to the things plugged into the dock, and "
                    "18 that the dock used itself. Those three always add "
                    "up to the first number, and only the last one warms "
                    "the dock. The data added up the same way, with about "
                    "110 gigabits a second inside a link of 120. Now, an "
                    "hour and a half later, the battery is full and the "
                    "laptop takes only 95 watts. The agreement still says "
                    "300. An agreement is a limit, not a delivery: the "
                    "laptop uses what it needs. The fan has stopped, the "
                    "screens carry on, and the dock reports in to its "
                    "management service. One cable went in, and one cable "
                    "is still all there is."
                ),
                standard=(
                    "The whole map again. At the peak the adapter supplied "
                    "314.5 W: 280 to the laptop, 16.5 to downstream ports "
                    "and 18 kept by the dock, the only part that becomes "
                    "heat there. The link carried 109.8 of 120 Gb/s. "
                    "Ninety minutes later the battery is full and the "
                    "laptop draws 95 W under an unchanged 300 W contract, "
                    "because a contract is a ceiling and the sink sets "
                    "the draw. The fan stops, the displays continue, and "
                    "the dock checks in with the Dell Device Management "
                    "Console. All figures for draw and traffic are "
                    "illustrative; the two sums are checked on every "
                    "step. Cables to host: one."
                ),
                expert=(
                    "Peak 314.5 = 280 + 16.5 + 18; 109.8/120 Gb/s. Now "
                    "95 W under Dell's 300 W contract. One cable."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_PLANT,
            trace_cursor=12,
            duration_ms=32_000,
        ),
    ]

    return Tour(
        id="sd25tb5-tour",
        title="One plug-in, start to finish",
        intro=L(
            novice=(
                "A guided walk through what happens in the seconds after a "
                "laptop is plugged into this dock, narrated beat by beat. "
                "Sit back and watch, or pause and click anything to look "
                "closer; the tour waits for you."
            ),
            standard=(
                "A narrated walk through one plug-in. Watch it play, or "
                "pause and explore; Resume tour brings the camera back."
            ),
            expert="Narrated plug-in. Pause to explore; resume restores framing.",
        ),
        steps=steps,
        photos=_photos(),
        sources=[TourSource(label=s.label, url=s.url) for s in anatomy.sources],
    )


def build_response(anatomy: DockAnatomy) -> TourResponse:
    """The ``GET /api/tour`` payload: the tour plus the layer map and bounds."""
    return TourResponse(
        tour=build_tour(anatomy),
        layers=layer_map(anatomy),
        map_width=anatomy.width,
        map_height=anatomy.height,
    )


# Built once at import, like ANATOMY: importing the module registers the
# narration's reading-level variants, which tests/test_leveling.py relies on.
from .anatomy import ANATOMY  # noqa: E402  (after the builders it feeds)

TOUR_RESPONSE = build_response(ANATOMY)
