"""The narrated tour of the Dell Pro Precision 7 R1 — pure data.

``build_tour(anatomy)`` returns a :class:`twinkit.tour.Tour`: eight beats
that move a camera across the map of the desk, the link and the rack
chassis, peel it from the things you could point at to the software and
then to the parts inside, pin the session trace at the moments that carry
the story, and narrate each one. The frontend player owns the clock; nothing
here knows about time, IO or the web (AST-checked in ``tests/test_tour.py``,
the same rule as ``engine.py``).

The signature beat is ``workstation-leaves-the-desk``: the long job runs at
full power and full fans, and the camera holds the graphics card and the
empty space under the desk in one frame. Every claim the scripts make is one
the engine, the anatomy or ``tests/test_engine.py`` already makes; each
beat's ``trace_cursor`` is the step whose description says the same thing.

Layers (region id -> layer) ride with the tour rather than on the anatomy
model, so ``StackAnatomy`` is unchanged:

    0  what you could point at: the monitor, the input devices, the empty
       space under the desk, the link, the graphics card
    1  what connects and manages: the desk client, the Ethernet ports, the
       remote-display host, Intel vPro
    2  what is inside the chassis: the processor, the memory, the storage
       bays, the supplies, the fans
"""

from __future__ import annotations

from twinkit.tour import (
    CameraTarget,
    Tour,
    TourChoice,
    TourQuestion,
    TourResponse,
    TourSource,
    TourStep,
    camera_around,
    whole_map,
)

from .leveling import L
from .models import StackAnatomy

#: The step the tests pin: the product's one idea lives here.
SIGNATURE_STEP_ID = "workstation-leaves-the-desk"

_SURFACE = 0
_SERVICES = 1
_INSIDE = 2

_LAYER_OF_KIND = {
    "display": _SURFACE, "input": _SURFACE, "ghost": _SURFACE,
    "link": _SURFACE, "gpu": _SURFACE,
    "client": _SERVICES, "nic": _SERVICES, "sender": _SERVICES,
    "management": _SERVICES,
}


def layer_map(anatomy: StackAnatomy) -> dict[str, int]:
    """Every region's layer, derived from its kind so a new region lands
    somewhere sensible without an edit here."""
    return {r.id: _LAYER_OF_KIND.get(r.kind, _INSIDE) for r in anatomy.regions}


def build_tour(anatomy: StackAnatomy) -> Tour:
    """The Pro Precision 7 R1 tour, framed against ``anatomy``."""

    def frame(*ids: str, pad: float = 2.0) -> CameraTarget:
        return camera_around(anatomy, ids, pad=pad)

    steps = [
        TourStep(
            id="desk-and-rack",
            title="A desk, a link, and a rack somewhere else",
            script=L(
                novice=(
                    "This is a map of one person's workstation, drawn in "
                    "two places. A workstation is a powerful computer for "
                    "heavy work such as engineering models or film. On the "
                    "left is the desk: a monitor, a keyboard and mouse, a "
                    "small box that shows the picture, and a dashed outline "
                    "where a big computer tower would normally stand. The "
                    "tall strip in the middle is the network. On the right "
                    "is the workstation itself, the Dell Pro Precision 7 "
                    "R1, a flat tray in a rack in a machine room. It is "
                    "switched off. Watch two counters through this tour: "
                    "project data at the desk, and workstation watts at "
                    "the desk. Both start at zero."
                ),
                standard=(
                    "One workstation, drawn in the two places it now "
                    "occupies. Left of the narrow strip is the desk: "
                    "monitor, input devices, a decoding client, and a "
                    "dashed outline where a tower would stand. The strip "
                    "is the network link. Right of it is the Dell Pro "
                    "Precision 7 R1, a 1U rack workstation: management, "
                    "supplies and fans across the top, and below them the "
                    "path a session takes. The machine is off, with Intel "
                    "vPro listening on standby power. The counters to "
                    "watch are project data at desk and workstation watts "
                    "at desk, which start at zero."
                ),
                expert=(
                    "Desk left, link, 1U chassis right. Host off, AMT "
                    "listening. Desk data and watts both 0."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_SURFACE,
            trace_cursor=0,
            duration_ms=26_000,
        ),
        TourStep(
            id="woken-from-elsewhere",
            title="Switched on by someone who is not there",
            script=L(
                novice=(
                    "We look at the top of the tray. Nobody sits beside "
                    "this computer, so nobody can press its power button. "
                    "A small management feature called Intel vPro stays "
                    "awake even when the computer is off, and listens on "
                    "the network. An administrator sends it an "
                    "instruction, and it switches the computer on. The "
                    "power supplies wake and the fans start to turn. vPro "
                    "is only for looking after the machine. It will not "
                    "carry the user's picture, and after this moment it "
                    "steps aside."
                ),
                standard=(
                    "The top row of the chassis: Intel vPro, the 800 W "
                    "supplies, the fans. vPro Enterprise is Dell's default "
                    "manageability option for this machine, and its "
                    "Active Management Technology answers on the network "
                    "independently of the operating system, so an "
                    "administrator powers the workstation on without "
                    "visiting the rack. Dell lists no BMC or iDRAC here. "
                    "This is the last beat vPro is lit: it sits beside "
                    "the session path and is never in it. Using it for a "
                    "daily power-on is this twin's reading."
                ),
                expert=(
                    "Out-of-band AMT power-on; no BMC. vPro is beside "
                    "the session path, not in it."
                ),
            ),
            camera=frame("vpro", "psus", "fans", "nic", pad=3.0),
            region_ids=["vpro", "psus", "fans"],
            layer_reveal=_SERVICES,
            trace_cursor=1,
            duration_ms=26_000,
        ),
        TourStep(
            id="one-user-one-machine",
            title="One user, the whole machine",
            script=L(
                novice=(
                    "The person signs in from their desk, and the "
                    "workstation accepts them. From now on it is theirs "
                    "alone: Dell calls this a one-to-one arrangement, one "
                    "person for one workstation. Now follow the picture. "
                    "The graphics card draws the screen and squeezes it "
                    "into video. A program on the workstation sends that "
                    "video out through the network sockets, across the "
                    "strip in the middle, to the small box on the desk, "
                    "which unpacks it for the monitor. Dell does not say "
                    "which program to use for this, so the twin does not "
                    "name one. The box on the desk holds one picture at a "
                    "time in its memory, and nothing else."
                ),
                standard=(
                    "The user signs in and the session connects. Dell "
                    "describes the R1 as built for secure, remote 1:1 "
                    "workstation deployments: users on host reads 1 and "
                    "can never read 2. The GPU renders and encodes; the "
                    "remote-display host sends frames out through the "
                    "Ethernet ports and across the link; the desk client "
                    "decodes them. Dell names no remote-display protocol, "
                    "so the rates here are illustrative. The desk holds "
                    "one 33.2 MB frame in volatile memory, which the "
                    "ledger counts apart from project data."
                ),
                expert=(
                    "1:1 session up. GPU encodes, host sends, client "
                    "decodes. Desk: one volatile frame. Protocol unnamed."
                ),
            ),
            camera=frame("monitor", "desk-client", "link", "nic", "remote-host", "gpu"),
            region_ids=["monitor", "desk-client", "link", "nic", "remote-host", "gpu"],
            layer_reveal=_SERVICES,
            trace_cursor=3,
            duration_ms=30_000,
        ),
        TourStep(
            id="project-stays-in-the-rack",
            title="112 GB moves, a few centimetres",
            script=L(
                novice=(
                    "The person opens a very large project, 112 "
                    "gigabytes. Look at where it travels. It is read from "
                    "the drives in the tray's front bays into the "
                    "workstation's memory and the graphics card's memory. "
                    "All of those are inside one flat metal tray, so the "
                    "project moves a few centimetres. It does not cross "
                    "the network. What crosses the network is a picture "
                    "of a loading bar. The counter for project data in "
                    "the rack now reads 112 gigabytes. The counter for "
                    "project data at the desk still reads zero."
                ),
                standard=(
                    "The user opens a 112 GB project (illustrative). The "
                    "application runs in the rack, so the project is read "
                    "from the lockable front bays into system memory and "
                    "the GPU's memory, entirely inside the chassis. The "
                    "link carries a loading screen. Project data in rack "
                    "reads 112 GB, which shows the session is moving real "
                    "data, and project data at desk reads 0, because the "
                    "data ledger routed all of it to this side. The only "
                    "storage on the map is here; Dell states it holds up "
                    "to 64 TB."
                ),
                expert=(
                    "112 GB bays to RAM and GPU memory, in-chassis. Rack "
                    "112 GB, desk 0."
                ),
            ),
            camera=frame("flexbays", "memory", "cpu", "gpu", "remote-host"),
            region_ids=["flexbays", "memory", "cpu", "gpu"],
            layer_reveal=_INSIDE,
            trace_cursor=4,
            duration_ms=30_000,
        ),
        TourStep(
            id="every-movement-a-round-trip",
            title="Every movement pays a round trip",
            script=L(
                novice=(
                    "Now the person turns the model with the mouse, and "
                    "this is where the design costs something. The "
                    "movement goes from the desk, across the network, to "
                    "the rack. The graphics card redraws the model and "
                    "sends a new picture back. That loop takes 22 "
                    "thousandths of a second in this example. A computer "
                    "under the desk would have no such delay. The traffic "
                    "is also very lopsided: a trickle of mouse movements "
                    "goes one way, and a river of picture, about 45 "
                    "million bits every second, comes back the other."
                ),
                standard=(
                    "Interactive work, and the first honest cost. Each "
                    "movement goes up the link as input, is rendered and "
                    "encoded by the GPU, and returns as a frame: about 22 "
                    "ms round trip here, paid on every interaction, where "
                    "a tower pays none. The second cost is bandwidth, "
                    "about 40 kbit/s up against 45 Mbit/s down, because a "
                    "4K viewport changes all at once. That is roughly "
                    "forty times the office desktop in the DellThinClient "
                    "twin. All figures are illustrative."
                ),
                expert=(
                    "40 kbit/s up, 45 Mbit/s down, 22 ms RTT per "
                    "interaction. The link's cost."
                ),
            ),
            camera=frame("keyboard-mouse", "monitor", "link", "nic", "remote-host", "gpu"),
            region_ids=["keyboard-mouse", "monitor", "link", "nic", "remote-host", "gpu"],
            layer_reveal=_INSIDE,
            trace_cursor=5,
            duration_ms=30_000,
            question=TourQuestion(
                prompt=L(
                    novice=(
                        "So far the user has only been turning a model on "
                        "screen. Now they start a long job, and the "
                        "graphics card in the rack goes to its full power "
                        "of 300 watts for hours. What do you think changes "
                        "at the desk, where the user is sitting?"
                    ),
                    standard=(
                        "The user now starts the long job and the GPU goes "
                        "to 100% and 300 W. What changes at the desk?"
                    ),
                    expert=(
                        "Long job starts: GPU at 300 W. Effect at the "
                        "desk?"
                    ),
                ),
                choices=[
                    TourChoice(
                        text=L(
                            novice=(
                                "The small device on the desk gets hot and "
                                "its fan gets loud, because it now has to "
                                "keep up with a much harder job."
                            ),
                            standard=(
                                "The desk client heats up and gets louder, "
                                "because it has more work to keep up with."
                            ),
                            expert=(
                                "The desk client runs hot."
                            ),
                        ),
                    ),
                    TourChoice(
                        text=L(
                            novice=(
                                "The desk pulls much more electricity from "
                                "its wall socket, because the "
                                "workstation's power use shows up wherever "
                                "the user is."
                            ),
                            standard=(
                                "The desk's power draw climbs with the "
                                "job, since the session carries the load."
                            ),
                            expert=(
                                "Desk power rises with load."
                            ),
                        ),
                    ),
                    TourChoice(
                        correct=True,
                        text=L(
                            novice=(
                                "Nothing the user can feel or hear. The "
                                "heat and the fan noise are made in the "
                                "rack, and none of the workstation's watts "
                                "are used at the desk."
                            ),
                            standard=(
                                "Nothing: the heat and fan noise are in "
                                "the rack, and workstation watts at desk "
                                "reads 0."
                            ),
                            expert=(
                                "Nothing: desk watts stay 0."
                            ),
                        ),
                    ),
                ],
                explanation=L(
                    novice=(
                        "The long job puts the graphics card at 100% and "
                        "300 watts and the processor at 125 watts. The "
                        "whole machine uses about 500 watts, and in a case "
                        "42.8 mm tall its fans run at 95%. All of that "
                        "happens in the rack. The dashed outline under the "
                        "desk is where a tower would put this heat and "
                        "noise, and it is never lit. The twin counts each "
                        "watt at the place where its part is drawn, and "
                        "workstation watts at desk reads 0. Dell publishes "
                        "no noise figure, so the twin shows fan speed and "
                        "makes no claim in decibels."
                    ),
                    standard=(
                        "The long job puts the GPU at 100% and 300 W and "
                        "the processor at 125 W; the chassis draws about "
                        "500 W and its fans run at 95%, all in the rack. "
                        "The dashed outline under the desk is where a "
                        "tower would put this heat and noise, and it is "
                        "never lit. The power ledger places each watt by "
                        "where its component is drawn, and workstation "
                        "watts at desk reads 0. Dell publishes no noise "
                        "figure, so the twin claims no decibels."
                    ),
                    expert=(
                        "GPU 300 W, CPU 125 W, about 500 W and fans at "
                        "95%, all in the rack. The ledger places watts by "
                        "component location: workstation watts at desk "
                        "reads 0. No published noise figure."
                    ),
                ),
            ),
        ),
        TourStep(
            id=SIGNATURE_STEP_ID,
            title="300 W and full fans, in another room",
            script=L(
                novice=(
                    "This is the moment the whole design is for. The "
                    "person starts a long job, and the graphics card goes "
                    "to full power: 300 watts, with the processor adding "
                    "more, about 500 watts for the whole tray. All of "
                    "that turns into heat. The tray is only 4.3 "
                    "centimetres tall, so its small fans must spin almost "
                    "flat out, and small fast fans are loud. Now look at "
                    "the dashed outline under the desk, where this "
                    "computer would be if it were a tower. It is empty "
                    "and dark. The desk is as quiet and cool as before, "
                    "showing a progress bar. The heat and noise are real, "
                    "and they are in a room built for them. Workstation "
                    "watts at the desk: still zero."
                ),
                standard=(
                    "The signature beat. The long job puts the GPU at "
                    "100% and 300 W and the processor at 125 W; the "
                    "chassis draws about 500 W, under the 800 W one "
                    "supply provides, and in 42.8 mm of height the fans "
                    "run at 95%. The camera holds the GPU and the dashed "
                    "outline under the desk in one frame: that outline is "
                    "where a tower would put this heat and noise, and it "
                    "is never lit. The power ledger places each watt by "
                    "where its component is drawn, and workstation watts "
                    "at desk reads 0. Dell publishes no noise figure for "
                    "the chassis, so the twin shows fan speed and claims "
                    "no decibels; the watts are illustrative."
                ),
                expert=(
                    "GPU 300 W, chassis ~504 W, fans 95%: all rack-side. "
                    "Desk 0 W; the ghost is unlit. No dBA published."
                ),
            ),
            camera=frame("tower-space", "link", "gpu", "cpu", "fans", "psus"),
            region_ids=["gpu", "cpu", "fans", "psus"],
            layer_reveal=_INSIDE,
            trace_cursor=6,
            duration_ms=40_000,
        ),
        TourStep(
            id="the-link-drops",
            title="The picture stops, the job does not",
            script=L(
                novice=(
                    "The network to the desk fails for ninety seconds. "
                    "The monitor freezes on the last picture it was sent. "
                    "The person cannot see their work or touch it, and "
                    "the desk has nothing of its own to use instead. That "
                    "is the price of this design. But look at the rack. "
                    "The graphics card is still at full power and the "
                    "fans are still at full speed. The job has gone from "
                    "40 to 55 percent with nobody watching. The "
                    "workstation has kept the person's place and is "
                    "waiting for them. They lose their view for a while. "
                    "They do not lose their work."
                ),
                standard=(
                    "The desk's link drops for 90 seconds (illustrative). "
                    "Pixels and input fall to zero, the monitor holds the "
                    "last frame, and interaction paused starts counting; "
                    "there is no local fallback. In the rack the session "
                    "is marked disconnected and kept for its one user, "
                    "and the workload is untouched: GPU at 100%, about "
                    "500 W, job progress 40% to 55%. In the "
                    "DellThinClient twin a drop pauses the work. Here it "
                    "takes the view and leaves the work running."
                ),
                expert=(
                    "Link down 90 s: user blind, session held, job 40 to "
                    "55%, GPU still at 300 W."
                ),
            ),
            camera=frame("monitor", "desk-client", "link", "gpu", "fans"),
            region_ids=["monitor", "desk-client", "gpu", "fans"],
            layer_reveal=_INSIDE,
            trace_cursor=7,
            duration_ms=32_000,
        ),
        TourStep(
            id="empty-desk-full-rack",
            title="An empty desk and a full rack",
            script=L(
                novice=(
                    "The whole map again, after the person has signed "
                    "out. The job finished and its results, 38 "
                    "gigabytes, were written to the drives in the tray. "
                    "The desk has a dark screen and nothing else of the "
                    "session: no project, no results, no heat. The rack "
                    "holds everything, and the workstation stays switched "
                    "on, ready for tomorrow. The price was a small delay "
                    "on every movement, a fast network that has to keep "
                    "working, and ninety seconds when it did not. A tower "
                    "under the desk makes the opposite trade."
                ),
                standard=(
                    "The whole map, after sign-out. Project data at desk "
                    "and workstation watts at desk read zero on every "
                    "step, and the outline under the desk was never lit. "
                    "The session's product is on the right: the project "
                    "and 38 GB of output on the bays, 176 GB placed in "
                    "the rack in all, in a chassis that idles at about 85 "
                    "W and stays on. The bill was latency on every "
                    "interaction, tens of megabits of pixels, and 90 "
                    "seconds of interaction lost. The DellProMaxTowerT2 "
                    "twin in this repo makes the opposite choice, and "
                    "the DellThinClient twin is the other end of this "
                    "link."
                ),
                expert=(
                    "Desk: 0 GB, 0 W throughout. Rack: 176 GB, idle ~85 "
                    "W. Cost: latency, bandwidth, 90 s."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=["flexbays", "psus", "fans"],
            layer_reveal=_SURFACE,
            trace_cursor=10,
            duration_ms=28_000,
        ),
    ]

    return Tour(
        id="pro-precision-7-r1-tour",
        title="A session on a workstation in another room",
        intro=L(
            novice=(
                "A guided walk through one working session on a "
                "workstation that sits in a rack while its user sits at a "
                "desk, narrated beat by beat. Sit back and watch, or pause "
                "and click anything to look closer; the tour waits for "
                "you."
            ),
            standard=(
                "A narrated walk through one remote session on a rack "
                "workstation. Watch it play, or pause and explore; Resume "
                "tour brings the camera back."
            ),
            expert="Narrated session trace. Pause to explore; resume restores framing.",
        ),
        steps=steps,
        photos=[],
        sources=[TourSource(label=s.label, url=s.url) for s in anatomy.sources],
    )


def build_response(anatomy: StackAnatomy) -> TourResponse:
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
