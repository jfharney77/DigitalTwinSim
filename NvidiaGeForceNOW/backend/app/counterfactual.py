"""The counterfactual's map for the side-by-side view (future_enhancements/12).

The other machine is a local gaming PC: the game, the GPU and the display are
in one box, and no stage of the round trip crosses a network. This twin
already draws where that GPU would be as a dashed outline on the device, and
``engine.local_ledger`` already computes that machine's round trip from the
same stage times (13 ms against 42.5).

Built with ``twinkit.compare.swap_roles``: the same regions in the same
places, with the dashed GPU outline promoted to a real GPU and the network
and the rented rig demoted to dashed, because a local PC has neither. The
trace is not touched. Both panes are stepped by the one cursor; the local
GPU lights on the steps where the rig's GPU is rendering.
"""

from __future__ import annotations

from pydantic import Field

from twinkit.compare import swap_roles
from twinkit.models import CamelModel

from .anatomy import ANATOMY
from .models import StackAnatomy


class CounterfactualResponse(CamelModel):
    """``GET /api/counterfactual``: the other machine, as a map."""

    # Pane headings: this design, and the one it is compared with.
    base_title: str
    title: str
    # What the right-hand drawing is and is not. Shown under the two maps.
    note: str
    # The two orientation captions the map prints under itself.
    captions: list[str] = Field(default_factory=list)
    anatomy: StackAnatomy
    # A promoted part the trace never lists lights when any of these do.
    lit_with: dict[str, list[str]] = Field(default_factory=dict)


#: Everything a local gaming PC does not have: both directions of the
#: network, and the rig that was rented on the far side of it.
NOT_IN_A_LOCAL_PC = [
    r.id for r in ANATOMY.regions if r.zone in ("network", "cloud")
]

COUNTERFACTUAL = CounterfactualResponse(
    base_title="GeForce NOW stream",
    title="A local gaming PC",
    note=(
        "The right-hand map is the machine this stream replaces, drawn with "
        "the same blocks in the same places: a gaming GPU is solid where the "
        "device has only a dashed outline, and the network and the rented "
        "rig are dashed, because a local PC has neither. Its GPU lights on "
        "the steps where the rig's GPU is rendering. The trace follows the "
        "stream; the local PC's round trip, computed from the same stage "
        "times with the four streaming stages removed, is in the telemetry "
        "panel. A local PC also holds the game's processor and storage in "
        "the same box, which this map does not draw separately."
    ),
    captions=[
        "LEFT — the PC: click in, photon out, GPU inside",
        "RIGHT — nothing rented, nothing crossed",
    ],
    anatomy=swap_roles(
        ANATOMY,
        name="The same click on a local gaming PC",
        promote={
            "gpu-space": {
                "kind": "gpu",
                "label": "Gaming GPU · render",
                "description": (
                    "On a local gaming PC the graphics card is here, in the "
                    "same box as the display and the controls. It renders "
                    "the frame and sends it straight down a display cable, "
                    "so the uplink, encode, downlink and decode stages do "
                    "not exist. The game's files and the watts spent "
                    "drawing it are on the device too."
                ),
            },
        },
        demote=NOT_IN_A_LOCAL_PC,
    ),
    lit_with={"gpu-space": ["gpu"]},
)
