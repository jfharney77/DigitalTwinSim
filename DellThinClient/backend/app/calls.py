"""A video call on the thin client: the two ways it can run (TI-024).

Pure data, like ``engine.py``: the constants and the three steps (``invite``,
``call``, ``end``) that follow the recorded session's first five, for each of
two scenarios.

*Offloaded*: a call plugin on the endpoint encodes and decodes the call and
exchanges the media directly with the meeting service; the display protocol
carries the meeting window around it. *Not offloaded*: there is no plugin, so
the camera is compressed for the trip to the desktop, the call is processed in
the datacentre, and the call's pictures come back down the display protocol.

What is read and what is not (see the README and ``sources.json``):

- 1,500 kbit/s each way is Microsoft's recommended bandwidth for one-to-one
  Teams video.
- That offloaded media flows directly between the endpoint and the other end,
  and that without it the virtual machine does all the multimedia work, is
  Microsoft's description of Teams on virtual desktops.
- That redirected webcam video is compressed on the client and not transcoded
  on the desktop host is Citrix's description of HDX webcam compression.
- The display protocol's rate for moving video, the processor figures on both
  sides, and the rate of the redirected camera are this twin's estimates.
- Which call plugins ThinOS 10 ships was not read (Dell's release notes PDF
  refused the request), so no plugin is named.

Read: https://learn.microsoft.com/en-us/microsoftteams/prepare-network
https://learn.microsoft.com/en-us/microsoftteams/vdi-2
https://docs.citrix.com/en-us/citrix-virtual-apps-desktops/multimedia/webcam-compression.html
"""

from __future__ import annotations

from .latency import TRACE_RTT_MS
from .leveling import L

OFFLOADED = "call-offloaded"
NOT_OFFLOADED = "call-not-offloaded"

# The camera before compression: 720p, a 16-bit pixel format, 30 frames a second.
CAMERA_W, CAMERA_H, CAMERA_BITS, CAMERA_FPS = 1280, 720, 16, 30
CAMERA_RAW_MBPS = CAMERA_W * CAMERA_H * CAMERA_BITS * CAMERA_FPS / 1_000_000
#: One raw camera frame, held in volatile memory on its way to the encoder.
CAMERA_FRAME_MB = round(CAMERA_W * CAMERA_H * CAMERA_BITS / 8 / 1_000_000, 1)

#: One-to-one video, each way (Microsoft, recommended).
CALL_MBPS = 1.5
#: The webcam compressed for the trip to the desktop (estimate: same rate).
REDIRECTED_CAMERA_MBPS = CALL_MBPS
#: Display stream while the call's pictures arrive by another route (estimate).
WINDOW_MBPS = 0.3
#: Display stream carrying the call's moving pictures (estimate).
DISPLAY_VIDEO_MBPS = 4.0
INPUT_KBPS = 2.0

#: Processor figures on both sides. Estimates; no vendor table was read.
ENDPOINT_CPU_PCT = {OFFLOADED: 55.0, NOT_OFFLOADED: 30.0}
DESKTOP_CPU_CORES = {OFFLOADED: 0.2, NOT_OFFLOADED: 2.0}

MEDIA_PATH = {
    OFFLOADED: ["soc", "link", "meeting-service"],
    NOT_OFFLOADED: ["soc", "link", "gateway", "desktop", "hosts", "meeting-service"],
}

_DESK = ["monitor", "soc", "thinos", "link", "gateway", "desktop", "hosts"]


def _step(**over) -> dict:
    base = dict(
        powered=True, link=True, status="active", typed=0, save=False,
        input=INPUT_KBPS, rtt=TRACE_RTT_MS, paused=0,
    )
    base.update(over)
    return base


def _call_fields(scenario: str) -> dict:
    offloaded = scenario == OFFLOADED
    camera = CALL_MBPS if offloaded else REDIRECTED_CAMERA_MBPS
    down = CALL_MBPS if offloaded else 0.0
    pixels = WINDOW_MBPS if offloaded else DISPLAY_VIDEO_MBPS
    return dict(
        pixels=pixels,
        camera_uplink_mbps=camera,
        media_down_mbps=down,
        link_mbps=round(camera + down + pixels + INPUT_KBPS / 1000, 3),
        media_path=MEDIA_PATH[scenario],
        endpoint_cpu_pct=ENDPOINT_CPU_PCT[scenario],
        desktop_cpu_cores=DESKTOP_CPU_CORES[scenario],
    )


def _offloaded(frame_mb: float) -> list[dict]:
    return [
        _step(
            phase="invite",
            label="Meeting invite — the endpoint has a call plugin",
            description=L(
                novice=(
                    "A meeting is about to start, and the person clicks to "
                    "join it on their desktop, which is in the datacentre. "
                    "A camera is the one thing this design handles badly. "
                    "Before compression, an ordinary camera produces about "
                    "442 million bits every second, far more than a home "
                    "connection can send. So this box has a small extra "
                    "program, a call plugin, that the meeting application "
                    "in the desktop can talk to. The two agree that the box "
                    "will do the camera work itself. Nothing is saved on "
                    "the box to do this in the twin."
                ),
                plain=(
                    "The user joins a meeting from the virtual desktop. Raw "
                    "720p camera video at 30 frames a second is about 442 "
                    "Mbit/s, so it has to be compressed before it crosses "
                    "any link. This endpoint has a call plugin: the meeting "
                    "application in the desktop finds it and hands the "
                    "audio and video to the endpoint, keeping the meeting "
                    "window and controls in the desktop. This is usually "
                    "called media offload or media optimisation."
                ),
                standard=(
                    "The user joins a meeting from the virtual desktop. A "
                    "camera breaks the pixels-down, keystrokes-up rule: "
                    "720p at 30 frames a second in a 16-bit format is 1280 "
                    "x 720 x 16 x 30 = 442 Mbit/s uncompressed, far past a "
                    "home uplink. Here the endpoint has a call plugin. The "
                    "meeting application in the desktop detects it and "
                    "offloads the media: the endpoint will encode and "
                    "decode, and the desktop keeps the window and the "
                    "controls. Which plugins ThinOS 10 ships was not read "
                    "for this twin, so none is named."
                ),
                technical=(
                    "Join from the VDI session. Raw capture 1280x720, "
                    "16 bpp, 30 fps = 442 Mbit/s. Endpoint plugin detected: "
                    "media offload negotiated; signalling and UI stay in "
                    "the VM. ThinOS package list not read."
                ),
                expert=(
                    "Plugin present; media offload negotiated. Raw camera "
                    "442 Mbit/s."
                ),
            ),
            active_regions=list(_DESK),
            writes=[("frame", frame_mb)], pixels=1.2, cost=1,
        ),
        _step(
            phase="call",
            label="Call — the endpoint encodes and decodes it",
            description=L(
                novice=(
                    "Now the call is live. The small box squeezes the camera "
                    "picture down to about 1.5 million bits a second and "
                    "sends it straight to the meeting company's computers. "
                    "Their picture comes straight back and the box unpacks "
                    "it. The datacentre only draws the window around the "
                    "video. So the desk is no longer just showing a picture: "
                    "it is doing real work, the one job that could not be "
                    "left in the datacentre. It still keeps nothing. Camera "
                    "pictures pass through memory and are gone. One caution: "
                    "on Windows boxes Microsoft's plugin does write some "
                    "files locally. What the plugin on this box writes was "
                    "not checked."
                ),
                plain=(
                    "The call runs. The endpoint encodes the camera and "
                    "microphone, sends about 1.5 Mbit/s straight to the "
                    "meeting service, and decodes the 1.5 Mbit/s coming "
                    "back. The display protocol carries only the meeting "
                    "window, and the video never passes through the "
                    "datacentre. The endpoint is busy (about 55% of its "
                    "processor, an estimate) and the desktop is not. User "
                    "data kept on the device stays zero in this twin: camera "
                    "frames are held in memory only. Microsoft's Windows "
                    "plugin keeps logs and settings on the endpoint; what a "
                    "ThinOS plugin keeps was not read."
                ),
                standard=(
                    "The call runs offloaded. The endpoint encodes the "
                    "camera and sends about 1.5 Mbit/s directly to the "
                    "meeting service, and decodes about 1.5 Mbit/s coming "
                    "back (Microsoft's recommended rate for one-to-one "
                    "video). The display stream carries the window frame "
                    "only, and the call's media never touches the "
                    "datacentre. Work is now done on the desk: about 55% of "
                    "the endpoint's processor against about 0.2 of a core "
                    "on the desktop (estimates). Camera frames are volatile, "
                    "so user data on the device stays zero here. That zero "
                    "is an assumption about the plugin: Microsoft's Windows "
                    "plugin keeps logs and settings locally, and what "
                    "ThinOS's keeps was not read."
                ),
                technical=(
                    "Offloaded: SRTP direct between endpoint and service, "
                    "~1.5 Mbit/s each way (Microsoft, recommended 1:1); "
                    "display stream = window chrome (~0.3 Mbit/s, est.). "
                    "Endpoint ~55% CPU, desktop ~0.2 core (est.). Device "
                    "persistence assumed nil; Windows SlimCore does keep a "
                    "local profile."
                ),
                expert=(
                    "Media bypasses the DC, 1.5/1.5 Mbit/s. Endpoint ~55%, "
                    "VM ~0.2 core (est.)."
                ),
            ),
            active_regions=_DESK + ["meeting-service"],
            writes=[("frame", frame_mb), ("camera-frame", CAMERA_FRAME_MB)],
            cost=4, **_call_fields(OFFLOADED),
        ),
        _step(
            phase="end",
            label="Call ends — the frames are gone, nothing was saved",
            description=L(
                novice=(
                    "The call is over and the camera turns off. The box goes "
                    "back to showing the desktop and sending key presses. "
                    "The camera pictures it held for a moment are gone. The "
                    "price of a good call was that the box had to do the "
                    "work, and that it needed the extra plugin to be there."
                ),
                plain=(
                    "The call ends. The link goes back to pixels down and "
                    "keystrokes up, and the camera frames in memory are "
                    "gone. The call worked well because the endpoint could "
                    "do the media itself, which depends on the plugin being "
                    "installed and kept up to date."
                ),
                standard=(
                    "The call ends and the camera stops. The link is back to "
                    "pixels down and keystrokes up, and no camera frame "
                    "remains in memory. The offloaded call cost the "
                    "datacentre almost nothing and kept the video off it, "
                    "and it depended on one thing on the desk: the plugin "
                    "being present and matching what the desktop expects."
                ),
                technical=(
                    "Call torn down; capture buffers released; display "
                    "stream only. Offload depends on a matching endpoint "
                    "plugin."
                ),
                expert="Teardown; buffers freed. Offload is plugin-dependent.",
            ),
            active_regions=list(_DESK),
            writes=[("frame", frame_mb)], pixels=1.2, cost=1,
        ),
    ]


def _not_offloaded(frame_mb: float) -> list[dict]:
    return [
        _step(
            phase="invite",
            label="Meeting invite — no call plugin on the endpoint",
            description=L(
                novice=(
                    "A meeting is about to start, and the person clicks to "
                    "join it on their desktop, which is in the datacentre. "
                    "This box does not have the call plugin, or has one that "
                    "does not match. The meeting still opens. The camera "
                    "will be squeezed down so it can travel to the "
                    "datacentre, and the desktop there will do all the call "
                    "work. Before squeezing, the camera makes about 442 "
                    "million bits a second, so it can never be sent as it is."
                ),
                plain=(
                    "The user joins a meeting. There is no call plugin on "
                    "the endpoint, or it does not match, so the meeting "
                    "application in the desktop falls back: the webcam will "
                    "be redirected to the desktop, compressed for the trip "
                    "because raw 720p is about 442 Mbit/s, and the call "
                    "will be processed in the datacentre."
                ),
                standard=(
                    "The user joins a meeting, and no matching call plugin "
                    "answers. The meeting application stays in its "
                    "unoptimised mode: the webcam is redirected to the "
                    "virtual desktop, compressed for the trip (raw 720p30 is "
                    "442 Mbit/s and is never put on the link), and the call "
                    "is processed in the datacentre. Nothing tells the user "
                    "that the desk could have done this."
                ),
                technical=(
                    "No matching plugin: unoptimised fallback, server-side "
                    "rendering; webcam redirection compresses on the "
                    "client. Raw 442 Mbit/s never on the wire."
                ),
                expert="No plugin: server-side rendering, redirected webcam.",
            ),
            active_regions=list(_DESK),
            writes=[("frame", frame_mb)], pixels=1.2, cost=1,
        ),
        _step(
            phase="call",
            label="Call — processed in the datacentre, over the link twice",
            description=L(
                novice=(
                    "The call is live, and every picture now makes a long "
                    "trip. The camera picture goes to the datacentre, the "
                    "desktop there does the call work and passes it on to "
                    "the meeting company. The other person's picture goes "
                    "to the datacentre first, is drawn on the desktop, and "
                    "is then sent down to the box as moving screen pictures. "
                    "The connection carries more, the datacentre works much "
                    "harder, and the delay grows because of the detour. The "
                    "box does less. It still keeps nothing."
                ),
                plain=(
                    "The call runs through the datacentre. The camera goes "
                    "up the link compressed, the desktop processes it and "
                    "sends it to the meeting service, and the incoming "
                    "video is rendered in the desktop and sent back down "
                    "the display protocol, which is not built for video as "
                    "a meeting codec is (about 4 Mbit/s here, an estimate). "
                    "The desktop uses about 2 processor cores instead of a "
                    "fraction of one, and both directions cross the link to "
                    "the datacentre before reaching anyone."
                ),
                standard=(
                    "The call runs unoptimised. The camera is compressed for "
                    "the trip and processed in the datacentre, and the "
                    "incoming video is rendered in the virtual desktop and "
                    "re-encoded onto the display protocol: the media "
                    "crosses the user's link and then travels on from the "
                    "datacentre, and comes back the same way. With the "
                    "display stream at about 4 Mbit/s (estimate) the link "
                    "carries more than the offloaded call, and the desktop "
                    "spends about 2 cores on it against about 0.2 "
                    "(estimates). The endpoint works less, about 30%. User "
                    "data on the device is still zero."
                ),
                technical=(
                    "Unoptimised: redirected webcam up (~1.5 Mbit/s, est.), "
                    "server-side rendering, call video inside the display "
                    "protocol (~4 Mbit/s, est.). Hairpin through the DC. "
                    "VM ~2 cores, endpoint ~30% (est.)."
                ),
                expert=(
                    "Hairpinned via the DC; VM ~2 cores, display stream ~4 "
                    "Mbit/s (est.)."
                ),
            ),
            active_regions=_DESK + ["meeting-service"],
            writes=[("frame", frame_mb), ("camera-frame", CAMERA_FRAME_MB)],
            cost=4, **_call_fields(NOT_OFFLOADED),
        ),
        _step(
            phase="end",
            label="Call ends — the datacentre gets its cores back",
            description=L(
                novice=(
                    "The call is over. The datacentre stops the extra work "
                    "and the box goes back to showing the desktop. Nothing "
                    "was saved on the box. The same meeting would have been "
                    "lighter on the connection and the datacentre if the box "
                    "had had the plugin."
                ),
                plain=(
                    "The call ends. The desktop's cores are free again and "
                    "the link returns to pixels and keystrokes. Every user "
                    "on a call without the plugin costs the datacentre this "
                    "much again, so a missing plugin is a capacity problem "
                    "as well as a quality one."
                ),
                standard=(
                    "The call ends. The desktop's cores are released and the "
                    "link returns to its usual two directions. Nothing was "
                    "stored on the endpoint. The cost of the missing plugin "
                    "was paid in the datacentre and on the link, and it is "
                    "paid once for every user in a meeting at the same time."
                ),
                technical=(
                    "Call torn down; VM load released. Unoptimised cost "
                    "scales with concurrent callers."
                ),
                expert="Teardown. Fallback cost scales with concurrency.",
            ),
            active_regions=list(_DESK),
            writes=[("frame", frame_mb)], pixels=1.2, cost=1,
        ),
    ]


def call_steps(scenario: str, frame_mb: float) -> list[dict]:
    """The three steps after ``connect`` for one call scenario."""
    return {OFFLOADED: _offloaded, NOT_OFFLOADED: _not_offloaded}[scenario](frame_mb)
