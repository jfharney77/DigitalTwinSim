"""The failure scenario of ``/api/poweron?scenario=port-down`` (TI-124).

Pure data, the same rule as ``engine.py``: each row authors a phase, whether
GPU 5's port is down and how the payload is split; ``engine.simulate`` derives
every number.

What is read and what is assumed (``sources.json`` carries the wording):

* A network error is fatal for an NCCL communicator: the application has to
  abort it and create a new one (NVIDIA's NCCL user guide, "Creating a
  Communicator"). So the running job does not carry on: there is an
  ``aborted`` step.
* NCCL can send through a NIC that is not the GPU's own, over NVLink and an
  intermediate GPU (``NCCL_PXN_DISABLE`` in the guide's environment variables).
* How a new communicator splits the payload over seven ports is in neither.
  The fixed split and the even split are the two arithmetic cases, and the
  trace shows both. Neither is a claim about what a given library version does.
* Dell's XE9780 Installation and Service Manual lists a GPU sled procedure.
  Its table of contents, the only part read, lists none for a SuperNIC.
* No repair duration or failure rate is modelled. The clock is order only.
"""

from __future__ import annotations

from .leveling import L
from .models import RepairRow, ScenarioInfo, SourceLink

PORT_DOWN = "port-down"
#: The GPU whose port fails.
DEAD_GPU = "g5"


SOURCES = [
    SourceLink(
        label="NVIDIA NCCL user guide: Creating a Communicator (fault tolerance)",
        url="https://docs.nvidia.com/deeplearning/nccl/user-guide/docs/usage/communicators.html",
    ),
    SourceLink(
        label="NVIDIA NCCL user guide: environment variables (NCCL_PXN_DISABLE)",
        url="https://docs.nvidia.com/deeplearning/nccl/user-guide/docs/env.html",
    ),
    SourceLink(
        label="Dell PowerEdge XE9780 Installation and Service Manual (table of contents)",
        url="https://www.dell.com/support/manuals/en-us/poweredge-xe9780/xe9780_ism_pub/technical-specifications",
    ),
]


def port_down_rows() -> list[dict]:
    return [
        dict(
            phase="ready", down=False, split=None,
            label=L(
                standard="Eight ports up, the job is exchanging data between servers",
                novice="All eight network ports work, and the AI job is running",
            ),
            description=L(
                novice=(
                    "This story starts where the start-up one ends: the server "
                    "is working. It is one of many servers training one model, "
                    "and every so often they all have to swap results. Each of "
                    "the eight AI chips sends its part out of its own network "
                    "port, all at the same moment, so the swap is over when the "
                    "busiest port has finished. With eight equal parts on eight "
                    "ports, every port finishes together. Call that time one."
                ),
                plain=(
                    "The server is in a multi-server job. In the cross-server "
                    "phase each GPU sends one share of the data out of its own "
                    "port, so all eight finish together. That time is the "
                    "baseline, a factor of 1."
                ),
                standard=(
                    "The last step of the power-on trace, now mid-job. In the "
                    "cross-server phase of a collective each GPU sends one "
                    "share through its own SuperNIC and port. The phase lasts "
                    "as long as the busiest port needs, and with one share on "
                    "each of eight ports that factor is 1."
                ),
                technical=(
                    "Steady state: 1 share per port x 8. crossTimeFactor = max "
                    "port load = 1.0 (bandwidth bound)."
                ),
                expert="8 ports, 1 share each, factor 1.0.",
            ),
        ),
        dict(
            phase="link-lost", down=True, split=None, cost=2,
            label=L(
                standard="GPU 5's port goes down",
                novice="The network port belonging to AI chip number 5 stops working",
            ),
            description=L(
                novice=(
                    "One network port, the one AI chip 5 uses, goes dark. It "
                    "could be the cable, the small light-to-electricity plug "
                    "on its end, or the network chip behind the socket, and "
                    "nobody knows which yet. All eight AI chips are still "
                    "healthy and still joined to each other. But the swap that "
                    "was in progress cannot finish, because chip 5's part has "
                    "no way out."
                ),
                plain=(
                    "GPU 5's port goes down. The GPU and the NVLink domain are "
                    "fine: eight GPUs are still joined. The fault could be the "
                    "cable, the optic or the SuperNIC. The collective in "
                    "flight cannot complete."
                ),
                standard=(
                    "GPU 5's port goes down: cable, optic or SuperNIC, not yet "
                    "known. Seven ports are up. All eight GPUs are healthy and "
                    "the NVLink domain is still eight wide. The collective in "
                    "flight has a sender with no road, so there is no factor "
                    "to state: the phase is not running."
                ),
                technical=(
                    "port-g5 down; gpuFabricPortsUp 7, gpusInDomain 8. "
                    "In-flight collective stalls; factor undefined."
                ),
                expert="port-g5 down. 7 up, domain 8. Collective stalled.",
            ),
        ),
        dict(
            phase="aborted", down=True, split=None, cost=3,
            label=L(
                standard="The job's communicator fails: abort and start again",
                novice="The running job stops and has to be started again",
            ),
            description=L(
                novice=(
                    "The software that moves data between the chips is called "
                    "NCCL. NVIDIA's guide says a network failure like this is "
                    "fatal for the group it had set up: the program has to "
                    "throw that group away and make a new one. So the server "
                    "does not quietly carry on a little slower. The work stops "
                    "first, and whatever was not saved has to be done again."
                ),
                plain=(
                    "NCCL, NVIDIA's collective library, treats a network "
                    "failure as fatal for its communicator, the group of GPUs "
                    "it set up. The application must abort it and create a new "
                    "one, so the running job does not simply slow down."
                ),
                standard=(
                    "NVIDIA's NCCL user guide calls a network failure fatal "
                    "for the communicator: the application has to call "
                    "ncclCommAbort and create it again. The running job does "
                    "not rebalance in place. What it redoes depends on its "
                    "last checkpoint, which this twin does not model."
                ),
                technical=(
                    "Async error, fatal for the communicator: ncclCommAbort, "
                    "re-create (NCCL user guide). No in-place rebalance; "
                    "checkpoint loss not modelled."
                ),
                expert="Fatal async error: CommAbort, re-init.",
            ),
        ),
        dict(
            phase="rerouted", down=True, split="fixed", cost=3,
            label=L(
                standard="Fixed split: GPU 6's port carries two shares, the phase takes twice as long",
                novice="Chip 5 borrows chip 6's port, and every swap now takes twice as long",
            ),
            description=L(
                novice=(
                    "The job starts again with seven ports. Chip 5 passes its "
                    "part across the private link between the chips to chip 6, "
                    "and it leaves through chip 6's port. Now suppose everyone "
                    "keeps the same size of part as before. Chip 6's port has "
                    "two parts to send while the other six ports have one, and "
                    "they finish early and wait. The swap takes twice as long. "
                    "Losing one port of eight did not cost an eighth of the "
                    "speed: it cost half. None of the server's four add-in "
                    "card slots takes over, because none of them is on an AI "
                    "chip's road in this map."
                ),
                plain=(
                    "Restarted on seven ports. GPU 5's share crosses NVLink to "
                    "GPU 6 and leaves through GPU 6's port. If the shares stay "
                    "as they were, that port carries two while the rest carry "
                    "one and wait: the cross-server phase takes 2 times as "
                    "long, not 8/7. No slot card sits on a GPU's road, so none "
                    "stands in."
                ),
                standard=(
                    "A new communicator on seven ports. GPU 5's traffic goes "
                    "over NVLink to GPU 6 and out through GPU 6's SuperNIC. "
                    "Held to the old shares, port 6 carries two while the "
                    "other six carry one and then wait, so the cross-server "
                    "phase takes twice as long: half the speed for one port in "
                    "eight. It is a bandwidth bound that ignores latency and "
                    "the NVLink hop, which is far faster than a port. A "
                    "card-based server would need the same detour, and loses a "
                    "port just the same; here the only difference is that no "
                    "spare slot NIC sits on a GPU's road."
                ),
                technical=(
                    "Fixed split: load(port-g6) = 2, others 1; factor = max = "
                    "2.0. PXN-style hop GPU5 to GPU6 over NVLink. Slots on any "
                    "GPU path: 0. Bandwidth bound only."
                ),
                expert="Fixed split: port-g6 at 2 shares, factor 2.0.",
            ),
        ),
        dict(
            phase="resplit", down=True, split="even", cost=2,
            label=L(
                standard="Even split over seven ports: the best case, 8/7 as long",
                novice="If the work is cut again into seven equal parts, a swap takes only a little longer",
            ),
            description=L(
                novice=(
                    "Now the other case. Suppose the software cuts the data "
                    "again, so that each of the seven working ports gets an "
                    "equal amount. Chip 5 spreads its part across all the "
                    "others over the private link. Every port then has one "
                    "part and one seventh more, and the swap takes about 14 in "
                    "every 100 longer. That is the best possible with seven "
                    "ports. Whether your software does this is something to "
                    "find out: the pages read for this twin do not say."
                ),
                plain=(
                    "The other case: the payload is re-cut evenly over seven "
                    "ports, GPU 5's share spread over NVLink to the other "
                    "seven. Each port carries 8/7 of a share, a factor of "
                    "1.14, the best seven ports can do. The NCCL pages read "
                    "here do not say which split it uses."
                ),
                standard=(
                    "The best case, for comparison: the payload re-cut evenly, "
                    "GPU 5's share spread over NVLink to all seven others, "
                    "each port carrying 8/7 of a share. The factor is 1.14. "
                    "Only a library that splits this way gets it, and the "
                    "NCCL pages read here do not say what a new communicator "
                    "does with seven NICs for eight GPUs. Measure it on the "
                    "cluster rather than assume it."
                ),
                technical=(
                    "Even split: 8/7 = 1.143 per live port. Lower bound for 7 "
                    "ports. NCCL's actual assignment with 7 NICs / 8 GPUs: "
                    "not confirmed."
                ),
                expert="Even split: factor 8/7. NCCL behaviour unconfirmed.",
            ),
        ),
        dict(
            phase="repaired", down=False, split=None,
            label=L(
                standard="Repaired: eight ports, one share each again",
                novice="The broken part is replaced, and all eight ports work again",
            ),
            description=L(
                novice=(
                    "All eight ports work and the swap is back to time one. "
                    "How much trouble that was depends on what broke. A cable "
                    "or its plug is changed from outside the server. A network "
                    "chip is part of the board the AI chips are on, so the "
                    "whole drawer holding all eight has to come out. The job "
                    "has to set its group up once more to use the eighth port."
                ),
                plain=(
                    "Eight ports, factor 1. A cable or optic is changed from "
                    "outside; a SuperNIC is on the GPU tray, so that repair "
                    "takes all eight GPUs out. The job builds a new "
                    "communicator again to use the eighth port."
                ),
                standard=(
                    "Eight ports and one share each. The cost of the repair "
                    "depends on the part, as the two rows below the map say: "
                    "a cable or optic is external, and a SuperNIC is on the "
                    "GPU baseboard. Using the eighth port again means another "
                    "new communicator (this twin's reading)."
                ),
                technical=(
                    "8 ports, factor 1.0. FRU: cable/optic external; SuperNIC "
                    "with the GPU sled. Re-init to pick up the port (twin's "
                    "reading)."
                ),
                expert="8 up, 1.0. Optic external; NIC is GPU sled.",
            ),
        ),
    ]


REPAIRS = [
    RepairRow(
        id="cable-or-optic",
        part=L(standard="A cable or an optic", novice="A cable, or the plug on its end"),
        where=L(
            standard="Outside the chassis, in the OSFP cage",
            novice="Outside the server, in the socket the cable plugs into",
        ),
        work=L(
            standard=(
                "Unplugged and replaced from outside. No part of the server "
                "comes out."
            ),
            novice="Unplug it and plug in a new one. The server stays closed.",
        ),
    ),
    RepairRow(
        id="supernic",
        part=L(standard="The ConnectX-8 SuperNIC", novice="The network chip behind the socket"),
        where=L(
            standard="On the HGX baseboard, in the GPU sled",
            novice="On the same board as the eight AI chips, in their drawer",
        ),
        work=L(
            standard=(
                "A GPU-tray service event: all eight GPUs stop. Dell's manual "
                "lists a GPU sled procedure and, in its table of contents, "
                "none for a SuperNIC."
            ),
            novice=(
                "The drawer with all eight AI chips comes out, so all eight "
                "stop. Dell's manual contents show how to remove that drawer "
                "and nothing for this chip alone."
            ),
        ),
    ),
]

INTROS = {
    PORT_DOWN: (
        L(
            standard="One port of eight goes down",
            novice="What happens when one network port breaks",
        ),
        L(
            standard=(
                "GPU 5's port fails on a working server. The running job has "
                "to abort and start again. Then its traffic crosses NVLink to "
                "GPU 6's port, and how long the cross-server phase takes "
                "depends on how the data is split: twice as long with the old "
                "shares, 8/7 as long if it is re-cut over seven ports. The "
                "steps show order, not duration."
            ),
            novice=(
                "One of the eight network ports stops working. The job that "
                "was running has to start again. After that, one AI chip "
                "borrows its neighbour's port. Depending on how the software "
                "shares out the data, every swap between servers takes twice "
                "as long, or only a little longer."
            ),
        ),
    ),
}


def scenario_infos() -> list[ScenarioInfo]:
    return [
        ScenarioInfo(
            id=PORT_DOWN,
            title=L(standard="One port down", novice="One network port breaks"),
            summary=L(
                standard=(
                    "GPU 5's port fails: a fixed split doubles the "
                    "cross-server time, an even split over seven gives 8/7."
                ),
                novice=(
                    "One of eight network ports breaks. Swaps between servers "
                    "can take twice as long."
                ),
            ),
        ),
    ]
