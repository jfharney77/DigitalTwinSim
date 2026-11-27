"""Pure session engine for the Dell Pro Precision 7 R1 twin.

``simulate()`` returns the deterministic trace of one session on a 1U rack
workstation used from a desk somewhere else: dark in the rack, woken out of
band, booted, connected to by its one user, a project loaded, interactive
work, a long GPU job, a link drop at the desk during that job, the
reconnect, the job finishing, and sign-out. Same purity rule as every twin
in this repo: no FastAPI, no IO, no timers, no randomness — the frontend
owns the playback clock.

The one idea is two counters that read zero on every step,
``project_data_at_desk_gb`` and ``workstation_watts_at_desk``. Neither is a
constant. Each step declares what it places, as ``(kind, gigabytes)`` pairs,
and what draws power, as ``{region id: watts}``:

* :func:`data_ledger` routes each placement to where that kind of data is
  kept. Project data routes to the rack; the picture on screen routes to the
  desk client's volatile memory; a kind the ledger has no route for lands at
  the desk, which is where a tower keeps everything.
* :func:`power_ledger` routes each load by where its region is drawn on the
  anatomy map. A region in a rack zone counts in the rack; a region at the
  desk, or one that is not on the map at all, counts at the desk.

``tests/test_engine.py`` checks both halves of each: the session really
moves gigabytes and draws hundreds of watts (counted on the far side), and
an unrouted placement or a load placed at the desk really would move the
desk counters.

The honest cost is the link, and it is smaller than in the DellThinClient
twin in one specific way: a drop takes away the user's view and control but
not the work. ``job_progress_percent`` rises across the ``drop`` step. The
long job holds the unique longest dwell, because that is where a
workstation's time actually goes, and it is the step the rack exists for:
full power and full fans for as long as it takes, in a room nobody sits in.
Dell names no remote-display protocol for this machine; every rate, size,
wattage, fan percentage and timing here is illustrative.
"""

from __future__ import annotations

from .anatomy import ANATOMY
from .leveling import L
from .models import SessionState

#: Where each kind of placement is kept. The values are ledger columns.
ROUTES: dict[str, str] = {
    "scene": "rack",     # the project, read from the bays into RAM and GPU memory
    "scratch": "rack",   # caches and intermediate files the applications write
    "output": "rack",    # the finished result, written to the bays
    "frame": "volatile", # the picture on screen, in the desk client's RAM
}

#: A placement of a kind the ledger has no route for is kept where a tower
#: workstation keeps everything: at the desk.
DEFAULT_ROUTE = "desk"

#: Zones of the anatomy that are inside the rack chassis.
RACK_ZONES = ("service", "compute")

#: One power supply's rating, in watts (Dell). With the optional second
#: supply fitted, either one must be able to carry the whole load.
PSU_WATTS = 800.0

#: One uncompressed 3840 x 2160 frame at 4 bytes per pixel, in megabytes.
FRAME_MB = round(3840 * 2160 * 4 / 1_000_000, 1)
_FRAME_GB = FRAME_MB / 1000

DESK_REGIONS = tuple(r.id for r in ANATOMY.regions if r.zone == "desk")
_ZONE_OF = {r.id: r.zone for r in ANATOMY.regions}


def data_ledger(placements: list[tuple[str, float]]) -> dict[str, float]:
    """Route each ``(kind, gigabytes)`` placement to where it is kept.

    Returns gigabytes per destination: ``rack``, ``volatile`` and ``desk``.
    Unknown kinds fall to ``DEFAULT_ROUTE``.
    """
    totals = {"rack": 0.0, "volatile": 0.0, "desk": 0.0}
    for kind, gigabytes in placements:
        totals[ROUTES.get(kind, DEFAULT_ROUTE)] += gigabytes
    return totals


def power_ledger(loads: dict[str, float]) -> dict[str, float]:
    """Sum each load's watts by where its region is drawn on the map.

    Returns watts per side: ``rack`` and ``desk``. A region that is not in a
    rack zone, including one that is not on the map, counts at the desk.
    """
    totals = {"rack": 0.0, "desk": 0.0}
    for region_id, watts in loads.items():
        side = "rack" if _ZONE_OF.get(region_id) in RACK_ZONES else "desk"
        totals[side] += watts
    return totals


def _loads(cpu=0.0, gpu=0.0, memory=0.0, bays=0.0, fans=0.0, nic=0.0, vpro=3.0) -> dict[str, float]:
    """Illustrative component draws, keyed by the region that draws them."""
    raw = {
        "cpu": cpu, "gpu": gpu, "memory": memory, "flexbays": bays,
        "fans": fans, "nic": nic, "vpro": vpro,
    }
    return {k: v for k, v in raw.items() if v}


_RENDER_LOADS = dict(cpu=125.0, gpu=300.0, memory=16.0, bays=14.0, fans=40.0, nic=6.0)


def _steps() -> list[dict]:
    """The session as a list of moments, before the ledgers are run over it."""
    return [
        dict(
            phase="racked",
            label="Racked and dark — a desk with a screen and no computer",
            description=L(
                novice=(
                    "Start by looking at both rooms. In the machine room, a "
                    "flat metal tray sits in a rack, switched off. It is a "
                    "complete workstation: graphics card, processor, memory "
                    "and drives. In an office somewhere else there is a "
                    "desk with a monitor, a keyboard and mouse, and a small "
                    "box that will show the picture. Under the desk, where "
                    "a big workstation tower would normally stand, there is "
                    "nothing; the map draws that spot as a dashed outline. "
                    "Even switched off, one small part of the tray stays "
                    "awake on a trickle of power: a management feature "
                    "called Intel vPro, which listens on the network for "
                    "an administrator's instructions. Two counters read "
                    "zero: project data at the desk, and workstation watts "
                    "at the desk. The session that follows tests whether "
                    "they stay there while real work is done."
                ),
                plain=(
                    "The workstation is off in its rack. The desk has a "
                    "monitor, input devices and a small client device, and "
                    "an empty space where a tower would be. On standby "
                    "power, Intel vPro stays reachable on the network so an "
                    "administrator can manage the machine without visiting "
                    "it; this twin gives it about 3 W (illustrative). "
                    "Project data at the desk and workstation watts at the "
                    "desk both read zero. The session tests whether they "
                    "stay at zero while the workstation does real work."
                ),
                standard=(
                    "The Pro Precision 7 R1 is powered off in its rack. At "
                    "the desk there is a monitor, a keyboard and mouse, a "
                    "client device, and no computer in the usual sense: the "
                    "map's dashed outline is where a tower would stand. The "
                    "one thing awake in the chassis is Intel vPro "
                    "Enterprise, whose Active Management Technology (AMT) "
                    "runs on standby power and answers on the network "
                    "independently of the operating system, about 3 W in "
                    "this twin (illustrative). The two hero counters, "
                    "project data at desk and workstation watts at desk, "
                    "start at zero. What follows is a session that loads "
                    "over a hundred gigabytes and draws about 500 W, and "
                    "the claim under test is that neither counter moves."
                ),
                technical=(
                    "Host in S5 in the rack; vPro/AMT reachable on standby "
                    "power (~3 W, illustrative). Desk: display, HID, a "
                    "decoding client, no workstation. "
                    "projectDataAtDeskGb = 0, workstationWattsAtDesk = 0; "
                    "the trace tests that both stay 0 under load."
                ),
                expert=(
                    "Host off, AMT listening (~3 W, illustr.). Desk "
                    "counters both 0."
                ),
            ),
            active_regions=["vpro", "psus"],
            powered=False, link=False, status="none", users=0,
            placements=[], loads=_loads(),
            gpu_load=0, fan=0, job=0,
            pixels=0.0, input=0.0, rtt=0.0, paused=0, cost=1,
        ),
        dict(
            phase="wake",
            label="Wake — powered on over the network, with nobody in the room",
            description=L(
                novice=(
                    "The person who will use the workstation cannot press "
                    "its power button, because it is in another room, "
                    "possibly another building. An administrator does it "
                    "for them from a management screen. The instruction "
                    "travels over the network to the vPro feature, the "
                    "small part that stayed awake, and vPro switches the "
                    "main computer on exactly as a finger on the button "
                    "would. This matters more than it looks. A computer "
                    "nobody sits beside has to be operable by people who "
                    "are not beside it, or every frozen screen becomes a "
                    "walk to the machine room. Notice also what vPro is "
                    "not doing: it will not carry the user's picture or "
                    "their mouse movements. It gets the machine running "
                    "and then stays out of the way."
                ),
                plain=(
                    "An administrator powers the workstation on remotely. "
                    "The command goes over the network to Intel vPro's "
                    "Active Management Technology (AMT), which runs "
                    "separately from the operating system and can switch "
                    "the machine on, off or reset it. Nobody visits the "
                    "rack. The supplies and fans start. vPro's part ends "
                    "here: it is for management, and no session traffic "
                    "passes through it. That vPro Enterprise is the default "
                    "option is from Dell's configurator; using it this way "
                    "for a daily power-on is this twin's reading."
                ),
                standard=(
                    "An administrator powers the workstation on out of "
                    "band. vPro Enterprise is the default manageability "
                    "option on Dell's configurator for this machine, and "
                    "its Active Management Technology accepts a power "
                    "command over the network whether or not an operating "
                    "system is running. The supply comes out of standby "
                    "and the fans start. For a machine in a rack this is "
                    "not a convenience: nobody is beside it to press a "
                    "button or read a boot error, so the management path "
                    "is part of what makes the design workable. Dell lists "
                    "no baseboard management controller or iDRAC for this "
                    "chassis, so it is managed the way Dell's desktop "
                    "workstations are. This is the last step vPro is lit: "
                    "it is beside the session path and never in it. Dell "
                    "publishes no R1-specific power-on procedure; this "
                    "step is the twin's reading of what vPro provides."
                ),
                technical=(
                    "AMT power-on over the management network (vPro "
                    "Enterprise is Dell's default option; no BMC or iDRAC "
                    "listed). Supply leaves standby, fans start. vPro is "
                    "lit in racked and wake only and carries no session "
                    "traffic. The procedure is the twin's reading; Dell "
                    "documents none for the R1."
                ),
                expert=(
                    "Out-of-band AMT power-on. vPro stands aside from "
                    "here."
                ),
            ),
            active_regions=["vpro", "psus", "fans"],
            powered=True, link=False, status="none", users=0,
            placements=[], loads=_loads(cpu=15.0, memory=5.0, fans=5.0),
            gpu_load=0, fan=20, job=0,
            pixels=0.0, input=0.0, rtt=0.0, paused=0, cost=2,
        ),
        dict(
            phase="boot",
            label="Boot — the workstation starts and begins listening",
            description=L(
                novice=(
                    "The workstation starts up the way any computer does. "
                    "It tests its own parts, then loads its operating "
                    "system from a drive; Dell offers Windows 11 Pro or "
                    "Ubuntu Linux. One extra program starts with it, and "
                    "it is the program the whole arrangement depends on. "
                    "This twin calls it the remote-display host. Its job "
                    "is to take the picture the workstation would have "
                    "sent to a monitor, send it across the network "
                    "instead, and accept keyboard and mouse input coming "
                    "back the other way. For now it only waits for "
                    "someone to connect. Dell does not say which such "
                    "program to use, so this twin does not name one. The "
                    "rack is drawing about a hundred watts. The desk is "
                    "still drawing none of it."
                ),
                plain=(
                    "The workstation runs its power-on self-test and boots "
                    "its operating system (Windows 11 Pro or Ubuntu 24.04, "
                    "per Dell and Intel). The remote-display host software "
                    "starts and listens on the Ethernet ports for its "
                    "user. Dell names no remote-display product for this "
                    "machine, so the twin leaves it generic. The chassis "
                    "draws about 100 W (illustrative), all of it in the "
                    "rack. No session exists yet and nothing has crossed "
                    "the link to the desk."
                ),
                standard=(
                    "The workstation runs its power-on self-test and boots "
                    "from an M.2 drive into Windows 11 Pro or Ubuntu 24.04 "
                    "LTS, the two operating systems Dell and Intel list. "
                    "The remote-display host starts as a service and "
                    "listens on the rear Ethernet ports. This is the "
                    "software that turns a workstation into something "
                    "usable from elsewhere: it will capture the rendered "
                    "desktop, encode it, and inject the input that comes "
                    "back. Dell's materials describe remote 1:1 access and "
                    "name no protocol or product, so the twin does not "
                    "guess. The chassis idles at about 100 W in this twin "
                    "(illustrative), the power ledger places every one of "
                    "those watts in the rack, and the link to the desk is "
                    "still dark."
                ),
                technical=(
                    "POST, then Windows 11 Pro or Ubuntu 24.04 LTS from "
                    "M.2. Remote-display host service up, listening on "
                    "the RJ45 ports; protocol unnamed by Dell. Idle "
                    "~100 W (illustrative), all rack-side. No session, no "
                    "desk link traffic."
                ),
                expert=(
                    "POST, OS, remote host listening. ~100 W rack-side. "
                    "No session."
                ),
            ),
            active_regions=["cpu", "memory", "flexbays", "remote-host", "nic", "psus", "fans"],
            powered=True, link=False, status="none", users=0,
            placements=[],
            loads=_loads(cpu=45.0, gpu=25.0, memory=8.0, bays=10.0, fans=8.0, nic=4.0),
            gpu_load=0, fan=30, job=0,
            pixels=0.0, input=0.0, rtt=0.0, paused=0, cost=2,
        ),
        dict(
            phase="connect",
            label="Connect — one user signs in and the first frame arrives",
            description=L(
                novice=(
                    "At the desk, the person opens the connection on their "
                    "small box and signs in. Across the network, the "
                    "workstation accepts them, and from this moment it is "
                    "theirs alone. That is what Dell means by a one-to-one "
                    "deployment: one person per workstation, with all of "
                    "its graphics card and memory, not a slice of a shared "
                    "machine. The first picture comes down. Be exact about "
                    "what it is. The workstation draws its desktop as "
                    "usual, and the graphics card squeezes each picture "
                    "into compressed video, like a very sharp video call. "
                    "The desk's box unpacks each picture and shows it. One "
                    "full picture on a 4K screen takes about 33 megabytes "
                    "of the box's memory while it is on show, and that "
                    "memory forgets everything when the power goes. The "
                    "users-on-host counter reads one. It will never read "
                    "two."
                ),
                plain=(
                    "The user signs in from the desk client, and the "
                    "workstation's remote-display host accepts the "
                    "session. Dell describes the deployment as 1:1: the "
                    "whole machine serves one user. The graphics card "
                    "encodes the desktop as video and the first full "
                    "frame goes down the link, about 60 Mbit/s for a "
                    "moment (illustrative). The desk client decodes it "
                    "and holds the current frame in memory, about 33 MB "
                    "for a 3840 x 2160 screen. That memory is volatile "
                    "and is not project data. Users on host reads 1."
                ),
                standard=(
                    "The user signs in from the desk client and the "
                    "remote-display host accepts the session. Dell "
                    "describes the R1 as built for secure, remote 1:1 "
                    "workstation deployments, so this is the whole "
                    "machine going to one person: users on host reads 1 "
                    "and has a ceiling of 1. The GPU captures and encodes "
                    "the desktop, and the first full frame goes out "
                    "through the Ethernet ports, a burst of around 60 "
                    "Mbit/s here. The desk client decodes it and holds "
                    "the current frame in memory: 3840 x 2160 pixels at "
                    "four bytes each is 33.2 MB. That is the most the "
                    "desk ever holds of the user's work, it is volatile, "
                    "and the data ledger counts it separately from "
                    "project data for that reason. How a user is "
                    "authenticated and assigned to a machine depends on "
                    "the remote-display product, which Dell does not "
                    "name. Figures are illustrative."
                ),
                technical=(
                    "1:1 session established with the remote-display "
                    "host: usersOnHost = 1 (ceiling 1). GPU encodes; "
                    "first full frame ~60 Mbit/s down via the RJ45 ports. "
                    "Desk client holds one decoded 4K frame in RAM: 3840 "
                    "x 2160 x 4 B = 33.2 MB, volatile, not project data. "
                    "Authentication and assignment depend on the unnamed "
                    "protocol. Illustrative."
                ),
                expert=(
                    "1:1 session up; first frame ~60 Mbit/s. Desk: one "
                    "33.2 MB frame in RAM, volatile."
                ),
            ),
            active_regions=["monitor", "keyboard-mouse", "desk-client", "link", "nic", "remote-host", "gpu", "psus", "fans"],
            powered=True, link=True, status="active", users=1,
            placements=[("frame", _FRAME_GB)],
            loads=_loads(cpu=40.0, gpu=45.0, memory=8.0, bays=8.0, fans=8.0, nic=5.0),
            gpu_load=5, fan=30, job=0,
            pixels=60.0, input=4.0, rtt=22.0, paused=0, cost=2,
        ),
        dict(
            phase="load",
            label="Load — 112 GB of project moves, and none of it moves here",
            description=L(
                novice=(
                    "The person opens their project, and it is big: 112 "
                    "gigabytes, the size of a detailed engineering model "
                    "or a stretch of raw film. On a computer under the "
                    "desk, this is when the drives would rattle and the "
                    "fans would speed up beside you. Here, the click "
                    "travels across the network, and all the moving "
                    "happens in the machine room. The project is read "
                    "from the drives in the tray's front bays into the "
                    "workstation's memory and the graphics card's memory, "
                    "a journey of a few centimetres inside one metal "
                    "tray. What comes to the desk is a picture of a "
                    "progress bar. Read the counters together. Project "
                    "data in the rack: 112 gigabytes. Project data at the "
                    "desk: zero. The network between them carried "
                    "pictures and clicks, and none of the project."
                ),
                plain=(
                    "The user opens a 112 GB project (illustrative). The "
                    "command goes up the link as input; the workstation "
                    "reads the project from the front bays into its "
                    "memory and the GPU's memory. All of that data "
                    "movement is inside the chassis. The link to the desk "
                    "carries only the picture of a loading screen, about "
                    "8 Mbit/s. Project data in the rack reads 112 GB and "
                    "project data at the desk reads zero. The rack draws "
                    "a little over 200 W; the desk draws none of it."
                ),
                standard=(
                    "The user opens a project of 112 GB (illustrative: a "
                    "large assembly, a long timeline, or a model and its "
                    "dataset). The click goes up the link; the "
                    "application, which runs in the rack, reads the "
                    "project from the NVMe drives in the front bays into "
                    "system memory and the GPU's memory. Every byte of "
                    "that travels inside a 1U chassis. The link carries "
                    "the picture of a loading screen, about 8 Mbit/s, and "
                    "a few input events. This is the step that gives the "
                    "first hero counter its meaning: project data in rack "
                    "reads 112 GB, so the session has demonstrably moved "
                    "data, and project data at desk reads 0, because the "
                    "ledger routed all of it to the far side. A desk with "
                    "a tower would need those 112 GB under it, or would "
                    "have to pull them across the building network first. "
                    "The chassis draws about 215 W."
                ),
                technical=(
                    "Project open: 112 GB (illustrative) read from the "
                    "FlexBay NVMe into RAM and GPU memory, all "
                    "intra-chassis. Link: a loading screen at ~8 Mbit/s "
                    "plus sparse input. projectDataInRackGb = 112, "
                    "projectDataAtDeskGb = 0. ~215 W rack-side."
                ),
                expert=(
                    "112 GB bays to RAM and GPU memory, in-chassis. Desk "
                    "0 GB; link carries a loading screen."
                ),
            ),
            active_regions=["monitor", "desk-client", "link", "nic", "remote-host", "flexbays", "memory", "cpu", "gpu", "psus", "fans"],
            powered=True, link=True, status="active", users=1,
            placements=[("scene", 112.0), ("frame", _FRAME_GB)],
            loads=_loads(cpu=95.0, gpu=60.0, memory=14.0, bays=22.0, fans=14.0, nic=5.0),
            gpu_load=15, fan=40, job=0,
            pixels=8.0, input=2.0, rtt=22.0, paused=0, cost=2,
        ),
        dict(
            phase="interact",
            label="Interact — every movement pays a round trip",
            description=L(
                novice=(
                    "The person grabs the model with the mouse and turns "
                    "it. Follow one small movement. The mouse reports it "
                    "to the desk's box, which sends that fact across the "
                    "network. In the rack, the graphics card redraws the "
                    "model from the new angle, squeezes the new picture "
                    "into video and sends it back. The desk's box unpacks "
                    "it and the monitor shows it. In this example the "
                    "whole loop takes 22 thousandths of a second. That is "
                    "quick, but it is not nothing, and it is the first "
                    "honest cost of this design: a workstation under the "
                    "desk has no such delay at all. Look at how lopsided "
                    "the traffic is. About 40 thousand bits a second of "
                    "movement go up, and about 45 million bits a second "
                    "of picture come down, because a detailed picture "
                    "that changes sixty times a second takes a great deal "
                    "of describing."
                ),
                plain=(
                    "The user rotates and edits the model. Each movement "
                    "goes up the link as input, the GPU renders the new "
                    "view and encodes it, and the frame comes back down. "
                    "The round trip is about 22 ms here (illustrative), "
                    "and every interaction pays it; a tower at the desk "
                    "pays none. The traffic is lopsided: roughly 40 "
                    "kbit/s of input up against 45 Mbit/s of pixels down, "
                    "far more than an office desktop needs, because a 4K "
                    "viewport changes completely many times a second. The "
                    "GPU is at about 55% and the rack draws about 290 W. "
                    "The application writes 6 GB of scratch files, in the "
                    "rack."
                ),
                standard=(
                    "The user works: orbiting the model, scrubbing the "
                    "timeline, sketching with a pen. Each movement leaves "
                    "the desk as an input event, is applied in the rack, "
                    "rendered by the GPU, captured, encoded and sent back "
                    "as a frame. The round trip, movement to changed "
                    "pixel, is about 22 ms here, and that latency is the "
                    "link's first cost: every interaction pays it, and "
                    "for pen and viewport work users notice it sooner "
                    "than they do when typing. The second cost is "
                    "bandwidth. About 40 kbit/s of input goes up against "
                    "45 Mbit/s of pixels down, some forty times what the "
                    "DellThinClient twin's office desktop needs, because "
                    "a 4K viewport at full colour changes all at once. "
                    "The GPU sits near 55%, the chassis draws about 290 "
                    "W, and the application writes 6 GB of scratch to the "
                    "bays. Both ledgers route all of it to the rack. All "
                    "figures are illustrative."
                ),
                technical=(
                    "Interactive viewport work. Input ~40 kbit/s up, "
                    "encoded 4K frames ~45 Mbit/s down, ~22 ms round trip "
                    "(illustrative; protocol unnamed). GPU ~55%, ~290 W "
                    "rack-side, scratch +6 GB rack-side. Costs: latency "
                    "per interaction, and bandwidth well above office "
                    "VDI."
                ),
                expert=(
                    "40 kbit/s up, 45 Mbit/s down, 22 ms RTT. GPU 55%, "
                    "290 W, all rack-side."
                ),
            ),
            active_regions=["keyboard-mouse", "monitor", "desk-client", "link", "nic", "remote-host", "gpu", "cpu", "memory", "psus", "fans"],
            powered=True, link=True, status="active", users=1,
            placements=[("scratch", 6.0), ("frame", _FRAME_GB)],
            loads=_loads(cpu=70.0, gpu=170.0, memory=14.0, bays=10.0, fans=18.0, nic=6.0),
            gpu_load=55, fan=55, job=0,
            pixels=45.0, input=40.0, rtt=22.0, paused=0, cost=2,
        ),
        dict(
            phase="render",
            label="The long job — 300 W and full fans, in another room",
            description=L(
                novice=(
                    "The person starts the long job: a final render, a "
                    "simulation, or a round of AI training. This is the "
                    "work a workstation is bought for, and the twin stays "
                    "on this step longer than any other because the job "
                    "does. The graphics card goes to full power, 300 "
                    "watts, about as much as three old-fashioned bright "
                    "light bulbs, and the processor adds its own share. "
                    "The whole tray draws about 500 watts. All of that "
                    "becomes heat, and the tray is only 4.3 centimetres "
                    "tall, so its small fans have to spin nearly flat out "
                    "to push the heat away. Small fans spinning fast are "
                    "loud. Now look at the desk. Nothing there has "
                    "changed. The room is as quiet and as cool as it was "
                    "a minute ago, and the screen shows a progress bar "
                    "creeping along. The heat and the noise are real, and "
                    "they are in a room built for them. The counter for "
                    "workstation watts at the desk still reads zero."
                ),
                plain=(
                    "The user starts a long GPU job. The graphics card "
                    "runs at 100% and 300 W, the processor at its 125 W "
                    "rating, and the chassis draws about 500 W in all "
                    "(illustrative), under the 800 W one supply can "
                    "deliver. In a 1U chassis that heat is moved by small "
                    "fans running near full speed, 95% here, and that is "
                    "loud. All of it is in the machine room. At the desk, "
                    "workstation watts read zero and nothing has become "
                    "louder or warmer; the link carries a progress view "
                    "at about 6 Mbit/s. This is the longest step of the "
                    "trace. The job reaches 40%."
                ),
                standard=(
                    "The user starts the long job: a final-frame render, a "
                    "solver run, a fine-tuning pass. The GPU goes to 100% "
                    "and its full 300 W, the Core Ultra 9 285K to its 125 "
                    "W rating, and with memory, drives and fans the "
                    "chassis draws about 500 W. That stays under the 800 "
                    "W a single supply provides, which is what makes the "
                    "optional second supply redundancy and not a "
                    "requirement. In 42.8 mm of height the heat leaves on "
                    "small fans at 95%, and Dell rates the machine to do "
                    "this in a 35 °C room. This step holds the trace's "
                    "longest dwell on purpose: it is where a workstation "
                    "spends its hours, and it is the step the rack exists "
                    "for. The power ledger places every watt by where its "
                    "component is drawn on the map, and workstation watts "
                    "at desk reads 0. The desk gets a progress view at "
                    "about 6 Mbit/s. Dell publishes no noise figure, so "
                    "the twin shows fan speed and claims no decibels. The "
                    "job stands at 40%."
                ),
                technical=(
                    "Long GPU job: GPU 100% at 300 W, CPU 125 W, chassis "
                    "~504 W (illustrative) against one 800 W supply, so a "
                    "second is true redundancy. Fans 95% in 1U; rated to "
                    "35 °C ambient (Dell). workstationWattsAtDesk = 0 by "
                    "the power ledger. Link: progress view ~6 Mbit/s. "
                    "Unique max cycleCost. No acoustic figure published. "
                    "Job 40%."
                ),
                expert=(
                    "GPU 300 W, chassis ~504 W, fans 95%, all rack-side. "
                    "Desk 0 W. Longest stage. Job 40%."
                ),
            ),
            active_regions=["monitor", "desk-client", "link", "nic", "remote-host", "gpu", "cpu", "memory", "flexbays", "psus", "fans"],
            powered=True, link=True, status="active", users=1,
            placements=[("scratch", 20.0), ("frame", _FRAME_GB)],
            loads=_loads(**_RENDER_LOADS),
            gpu_load=100, fan=95, job=40,
            pixels=6.0, input=2.0, rtt=22.0, paused=0, cost=6,
        ),
        dict(
            phase="drop",
            label="Link drop — the picture stops, the job does not",
            description=L(
                novice=(
                    "The network connection to the desk fails. Perhaps a "
                    "cable was knocked out or an office switch restarted. "
                    "The screen freezes on the last picture it received, "
                    "and mouse movements go nowhere. For ninety seconds, "
                    "in this example, the person cannot see their work or "
                    "do anything to it, and the desk has no programs or "
                    "files of its own to fall back on. That is the price "
                    "of this design, and it is counted. Now look at the "
                    "rack. The workstation has not noticed anything that "
                    "matters to it. The graphics card is still at full "
                    "power, the fans are still at full speed, and the job "
                    "has moved from 40 to 55 percent while nobody was "
                    "watching. The workstation has simply marked its user "
                    "as disconnected and kept their place. A network "
                    "fault at the desk costs the person their view. It "
                    "does not cost them their work."
                ),
                plain=(
                    "The desk's link drops. No pixels arrive and no input "
                    "leaves, so the screen freezes on the last frame and "
                    "the user can neither see nor steer the workstation: "
                    "90 seconds in this trace (illustrative). There is no "
                    "local fallback at the desk. In the rack, the session "
                    "is marked disconnected and kept, and the job carries "
                    "on at full power, from 40% to 55%. The rack still "
                    "draws about 500 W. This is the cost of the design "
                    "and its limit in one step: interaction is lost, "
                    "work is not."
                ),
                standard=(
                    "The link between the desk and the rack drops. Pixels "
                    "down and input up fall to zero, the monitor holds "
                    "the last frame the client decoded, and the user is "
                    "blind and hands-off. This trace counts 90 seconds of "
                    "it (illustrative), and it is the only step that adds "
                    "to interaction paused. That is the honest cost: the "
                    "desk has nothing of its own to work with, so without "
                    "the network there is no workstation. The other half "
                    "is the difference from the DellThinClient twin, "
                    "where a drop pauses the work. Here the work is a "
                    "job on a GPU in a rack, and it does not need the "
                    "desk. The session goes to disconnected and stays "
                    "reserved for its one user; the GPU stays at 100% and "
                    "the chassis at about 500 W; and job progress goes "
                    "from 40% to 55% across the outage. Whether a "
                    "disconnected session is kept, and for how long, is a "
                    "setting of the remote-display product."
                ),
                technical=(
                    "Desk link down: 0 Mbit/s both ways, last frame "
                    "frozen in client RAM, 90 s of interaction lost "
                    "(illustrative), no local fallback. Session "
                    "disconnected, still reserved (usersOnHost 1). "
                    "Workload unaffected: GPU 100%, ~504 W, "
                    "jobProgressPercent 40 to 55. Session retention is "
                    "protocol policy."
                ),
                expert=(
                    "Link down 90 s (illustr.): user blind, session "
                    "held, job 40 to 55% regardless."
                ),
            ),
            active_regions=["monitor", "desk-client", "gpu", "cpu", "memory", "flexbays", "psus", "fans"],
            powered=True, link=False, status="disconnected", users=1,
            placements=[("frame", _FRAME_GB)],
            loads=_loads(**_RENDER_LOADS),
            gpu_load=100, fan=95, job=55,
            pixels=0.0, input=0.0, rtt=0.0, paused=90, cost=3,
        ),
        dict(
            phase="resume",
            label="Link back — the same session, further along",
            description=L(
                novice=(
                    "The network comes back. The desk's box reconnects to "
                    "the workstation, which recognises its user and lets "
                    "them straight back in. A fresh full picture comes "
                    "down, and it is not the picture the screen froze on. "
                    "The progress bar has jumped ahead, to 60 percent, "
                    "because the job kept running through the gap. The "
                    "project is open exactly as it was left. Nothing had "
                    "to be recovered, because nothing was ever at the "
                    "desk to lose. The person lost ninety seconds of "
                    "watching and nothing else. If the fault had been in "
                    "the desk's box and not the network, they could have "
                    "walked to a different desk and reconnected from "
                    "there."
                ),
                plain=(
                    "The link returns and the desk client reconnects. The "
                    "remote-display host reattaches the disconnected "
                    "session to its user and sends a full frame, about 50 "
                    "Mbit/s for a moment. The job is at 60%, further on "
                    "than when the picture froze. The project is open as "
                    "it was left. Nothing was recovered because nothing "
                    "left the rack. The cost was 90 seconds of "
                    "interaction, and the same reconnect would work from "
                    "any other desk."
                ),
                standard=(
                    "The link returns and the desk client reconnects. The "
                    "remote-display host reattaches the disconnected "
                    "session to the user it was reserved for and repaints "
                    "the screen, a burst of around 50 Mbit/s. The frame "
                    "that arrives is ahead of the one that froze: the job "
                    "reads 60%. No recovery step ran and none was needed, "
                    "because neither the project nor the job ever "
                    "depended on the link; both were in the rack "
                    "throughout. Interaction paused stays at 90 seconds. "
                    "Because the desk holds nothing, the same reconnect "
                    "works from a different desk or from home, which is "
                    "the practical meaning of the workstation having left "
                    "the desk."
                ),
                technical=(
                    "Reconnect; host reattaches the reserved session and "
                    "repaints (~50 Mbit/s burst). Job 60%, ahead of the "
                    "frozen frame. No recovery path exercised. "
                    "interactivePausedSeconds = 90. Reattach is "
                    "desk-independent."
                ),
                expert=(
                    "Session reattached, full repaint, job 60%. Works "
                    "from any desk."
                ),
            ),
            active_regions=["monitor", "keyboard-mouse", "desk-client", "link", "nic", "remote-host", "gpu", "cpu", "memory", "flexbays", "psus", "fans"],
            powered=True, link=True, status="active", users=1,
            placements=[("frame", _FRAME_GB)],
            loads=_loads(**_RENDER_LOADS),
            gpu_load=100, fan=95, job=60,
            pixels=50.0, input=4.0, rtt=22.0, paused=0, cost=2,
        ),
        dict(
            phase="finish",
            label="Finish — the output is written where the project is",
            description=L(
                novice=(
                    "The job finishes. The graphics card drops back to "
                    "light work, the tray's power draw falls to about a "
                    "third of what it was, and the fans slow down. The "
                    "result, 38 gigabytes of finished frames or a trained "
                    "model, is written to the drives in the tray's front "
                    "bays, next to the project it came from. Those bays "
                    "lock with a key, and they are in a room with a "
                    "locked door. The person looks through the result on "
                    "their screen, which again means looking at pictures "
                    "of it. Read the counters. The rack has handled 176 "
                    "gigabytes of project data since the session began. "
                    "The desk has handled none. Nobody has copied "
                    "anything to a laptop, and nothing valuable is "
                    "sitting in an office overnight."
                ),
                plain=(
                    "The job reaches 100% and writes its output, 38 GB "
                    "(illustrative), to the drives in the front bays. GPU "
                    "load falls to about 20%, the chassis to about 165 W, "
                    "and the fans to 35%. The user reviews the result "
                    "over the link at about 30 Mbit/s. Project data in "
                    "the rack totals 176 GB for the session; project "
                    "data at the desk is still zero. The output sits in "
                    "lockable bays in the machine room, where it can be "
                    "backed up and access to it controlled."
                ),
                standard=(
                    "The job completes and writes its output to the "
                    "bays: 38 GB here (illustrative). GPU load falls to "
                    "about 20%, the chassis to about 165 W, the fans to "
                    "35%, and the user reviews the result as a 30 Mbit/s "
                    "stream. The data ledger now reads 176 GB placed in "
                    "the rack over the session, 112 loaded, 26 of "
                    "scratch and 38 of output, and 0 at the desk. The "
                    "result is on storage that Dell describes as "
                    "front-accessible and lockable, in a room whose "
                    "access the organisation controls, which is the "
                    "security half of Dell's 'secure, remote 1:1' "
                    "description: the valuable thing is not in an office. "
                    "Getting the output to a colleague or an archive is "
                    "a transfer between machines in the machine room, "
                    "over the 10 GbE port, and still not a trip to the "
                    "desk."
                ),
                technical=(
                    "Job 100%; output 38 GB (illustrative) written to "
                    "the FlexBays. GPU ~20%, ~165 W, fans 35%; review "
                    "stream ~30 Mbit/s. projectDataInRackGb = 176 (112 "
                    "scene + 26 scratch + 38 output); "
                    "projectDataAtDeskGb = 0. Onward transfer is "
                    "rack-side over 10 GbE."
                ),
                expert=(
                    "Job done; 38 GB output to the bays. Rack 176 GB, "
                    "desk 0."
                ),
            ),
            active_regions=["monitor", "keyboard-mouse", "desk-client", "link", "nic", "remote-host", "gpu", "cpu", "memory", "flexbays", "psus", "fans"],
            powered=True, link=True, status="active", users=1,
            placements=[("output", 38.0), ("frame", _FRAME_GB)],
            loads=_loads(cpu=50.0, gpu=55.0, memory=14.0, bays=21.0, fans=16.0, nic=6.0),
            gpu_load=20, fan=35, job=100,
            pixels=30.0, input=20.0, rtt=22.0, paused=0, cost=2,
        ),
        dict(
            phase="signout",
            label="Sign-out — the desk holds nothing, the rack holds the work",
            description=L(
                novice=(
                    "The person signs out and goes home. Look at the desk "
                    "one more time. The monitor is dark, the small box "
                    "has let go of the last picture, and the space under "
                    "the desk is as empty as it was at the start. A "
                    "session loaded a 112-gigabyte project, ran a "
                    "graphics card at 300 watts and produced 38 gigabytes "
                    "of results, and the desk has no trace of any of it. "
                    "If the office were broken into tonight, the thief "
                    "would find a screen and a keyboard. Everything that "
                    "mattered is in the rack, which is still switched on "
                    "and ready, because a workstation in a machine room "
                    "can be left running day and night. The price was "
                    "paid earlier: a small delay on every movement of "
                    "the mouse, a fast network that has to keep working, "
                    "and ninety seconds when it did not."
                ),
                plain=(
                    "The user signs out. The desk client drops the last "
                    "frame and holds no project data; the place under "
                    "the desk is still empty. The workstation stays on "
                    "in the rack, idling at about 85 W, with the project "
                    "and its 38 GB of output on the front bays, and "
                    "users on host back at zero, ready for the same "
                    "user tomorrow. The session's costs were the "
                    "round-trip delay on every interaction, the "
                    "bandwidth of a 4K stream, and 90 seconds of lost "
                    "interaction when the link dropped."
                ),
                standard=(
                    "The user signs out. The desk client releases the "
                    "frame, so desk frame reads zero, and project data "
                    "at desk and workstation watts at desk have read "
                    "zero on every step. The tower-shaped space under "
                    "the desk was never lit. The session's whole product "
                    "is on the right of the map: the project and 38 GB "
                    "of output on the bays, in a chassis that stays "
                    "powered at about 85 W idle because Dell builds it, "
                    "with the redundant supply option, to run "
                    "continuously. Users on host returns to 0. The bill "
                    "was itemised on the way: latency on every "
                    "interaction, tens of megabits of pixels, and 90 "
                    "seconds of interaction lost when the link went "
                    "away. This is the opposite choice from this repo's "
                    "DellProMaxTowerT2 twin, where the supply, the GPU "
                    "and the noise are all under the desk, and it is the "
                    "other end of the DellThinClient twin's session."
                ),
                technical=(
                    "End state. Desk: no frame, projectDataAtDeskGb = 0 "
                    "and workstationWattsAtDesk = 0 on every step; ghost "
                    "region never lit. Rack: project + 38 GB output on "
                    "the bays, host idle ~85 W, usersOnHost 0. Costs "
                    "paid: per-interaction latency, 4K stream bandwidth, "
                    "90 s of interaction lost."
                ),
                expert=(
                    "Desk empty (0 GB, 0 W throughout). Rack holds "
                    "everything, idle ~85 W. Cost: latency, bandwidth, "
                    "90 s."
                ),
            ),
            active_regions=["flexbays", "psus", "fans"],
            powered=True, link=False, status="none", users=0,
            placements=[],
            loads=_loads(cpu=30.0, gpu=25.0, memory=8.0, bays=7.0, fans=8.0, nic=4.0),
            gpu_load=0, fan=30, job=100,
            pixels=0.0, input=0.0, rtt=0.0, paused=0, cost=2,
        ),
    ]


def simulate() -> list[SessionState]:
    """The session as pure data, with both ledgers run over it."""
    states: list[SessionState] = []
    at_desk_gb = 0.0
    in_rack_gb = 0.0
    paused = 0
    for i, s in enumerate(_steps()):
        data = data_ledger(s["placements"])
        power = power_ledger(s["loads"])
        at_desk_gb += data["desk"]
        in_rack_gb += data["rack"]
        paused += s["paused"]
        states.append(
            SessionState(
                step=i,
                phase=s["phase"],
                label=s["label"],
                description=s["description"],
                active_regions=s["active_regions"],
                host_powered=s["powered"],
                link_up=s["link"],
                session_status=s["status"],
                users_on_host=s["users"],
                project_data_at_desk_gb=round(at_desk_gb, 3),
                project_data_in_rack_gb=round(in_rack_gb, 3),
                workstation_watts_at_desk=round(power["desk"], 1),
                rack_watts=round(power["rack"], 1),
                gpu_load_percent=s["gpu_load"],
                fan_percent=s["fan"],
                job_progress_percent=s["job"],
                # Volatile memory holds this step's frame and nothing older.
                desk_frame_mb=round(data["volatile"] * 1000, 1),
                pixels_down_mbps=s["pixels"],
                input_up_kbps=s["input"],
                round_trip_ms=s["rtt"],
                interactive_paused_seconds=paused,
                cycle_cost=s["cost"],
            )
        )
    return states
