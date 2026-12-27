"""Use-case build sheets for the Pro Precision 7 R1 twin — backend data.
Every ``category_id``/``option_id`` must resolve against catalog.py
(enforced in tests/test_catalog.py). The three organisations are
representative, not named customers, and the seat counts, timings and rates
in the outcomes are illustrative unless labelled as Dell's claim."""

from __future__ import annotations

from .leveling import L
from .models import Stat, UseCase, UseCaseItem

USE_CASES: list[UseCase] = [
    UseCase(
        id="engineering-office-without-towers",
        title="An engineering office with no towers in it",
        summary=L(
            standard=(
                "Twelve design engineers in an open-plan office, each with a "
                "workstation of their own that is forty metres away in a "
                "machine room."
            ),
            novice=(
                "Twelve design engineers work in an open-plan office. Each "
                "has a whole workstation to themselves, but the machines "
                "are not under their desks. They are forty metres away in "
                "a machine room."
            ),
            expert=(
                "Twelve engineers, twelve 1:1 workstations, forty metres "
                "away in a machine room."
            ),
        ),
        narrative=[
            L(
                standard=(
                    "Twelve towers under twelve desks are several kilowatts of "
                    "heat and twelve sets of fans in a room built for people. "
                    "Moved into a rack, the same twelve workstations occupy "
                    "12U, about half a metre of rack height, in a room built "
                    "for heat and noise. Each engineer keeps a whole machine: "
                    "this is Dell's 1:1 arrangement, not a shared server, so "
                    "one person's simulation never slows another's viewport."
                ),
                novice=(
                    "Twelve tower workstations under twelve desks give off "
                    "several kilowatts of heat and add twelve sets of fans "
                    "to a room that was built for people. Put the same "
                    "twelve workstations in a rack and they take up twelve "
                    "rack units, about half a metre of height, in a room "
                    "that was built to cope with heat and noise. Each "
                    "engineer still has a whole machine to themselves. "
                    "Dell calls this a 1:1 arrangement. It is not one big "
                    "server that everyone shares, so when one person runs "
                    "a heavy simulation, nobody else's screen slows down."
                ),
                expert=(
                    "Twelve towers are several kilowatts and twelve sets "
                    "of fans in a room built for people. Racked, they are "
                    "12U, about half a metre, in a room built for heat and "
                    "noise. Dell's 1:1 arrangement, not a shared server: "
                    "one user's simulation never slows another's viewport."
                ),
            ),
            L(
                standard=(
                    "What the engineers gave up is in the trace's interact "
                    "step. Every rotation of a model pays a round trip to the "
                    "machine room and back, and the office network now "
                    "carries twelve 4K video streams. Over forty metres of "
                    "building Ethernet that delay is small. The assemblies "
                    "themselves stay on drives in a locked room and are not "
                    "on anything that leaves the office in a bag."
                ),
                novice=(
                    "What the engineers gave up shows in the step of the "
                    "twin's story where the user works with the model. "
                    "Each time someone turns a model on screen, the "
                    "instruction travels to the machine room and the new "
                    "picture travels back. The office network also now "
                    "carries twelve streams of 4K video. Over forty metres "
                    "of the building's own cabling, the delay is small. "
                    "The designs themselves stay on drives in a locked "
                    "room. They are not on any device that leaves the "
                    "office in someone's bag."
                ),
                expert=(
                    "The cost is in the interact step: every rotation pays "
                    "a round trip, and the office network carries twelve "
                    "4K streams. Over forty metres of building Ethernet "
                    "the delay is small. The assemblies stay on drives in "
                    "a locked room, on nothing that leaves in a bag."
                ),
            ),
        ],
        config=[
            UseCaseItem(category_id="processor", option_id="core-ultra-9-285k", qty=12,
                        rationale="CAD rebuilds and meshing are processor-bound; the 125 W part is worth its heat in a rack."),
            UseCaseItem(category_id="graphics", option_id="rtx-pro-5000", qty=12,
                        rationale="Assemblies fit in 48 GB; the 6000 is not needed at every seat."),
            UseCaseItem(category_id="memory", option_id="128gb-ecc", qty=12,
                        rationale="Solver runs go unattended overnight, where a memory error should be corrected, not discovered."),
            UseCaseItem(category_id="storage", option_id="flexbay-nvme", qty=12,
                        rationale="The active project on fast local drives; the archive lives on shared storage over 10 GbE."),
            UseCaseItem(category_id="network", option_id="desk-link", qty=1,
                        rationale="Wired, same building: the link is the monitor cable now, so it is not left to Wi-Fi."),
            UseCaseItem(category_id="power", option_id="dual-800w-redundant", qty=12,
                        rationale="Nobody is beside the machine to notice a failed supply."),
            UseCaseItem(category_id="management", option_id="vpro-enterprise", qty=12,
                        rationale="Power-on and recovery without a walk to the machine room."),
            UseCaseItem(category_id="remote-access", option_id="one-to-one-remote", qty=12,
                        rationale="One engineer per machine; no shared graphics card."),
            UseCaseItem(category_id="desk", option_id="thin-client", qty=12,
                        rationale="Silent, cool, and holds none of the design data."),
        ],
        outcomes=[
            Stat(label="Workstation heat and fan noise in the office", value="None; all of it is in the machine room"),
            Stat(label="Rack space for twelve seats", value="12U"),
            Stat(label="What each interaction now pays", value="A network round trip (about 22 ms in this twin, illustrative)"),
        ],
    ),
    UseCase(
        id="grading-suite-quiet-room",
        title="A colour-grading suite that has to be silent",
        summary=L(
            standard=(
                "A finishing room where the picture and the sound are judged, "
                "and where a workstation's fans and a client's footage are "
                "both unwelcome."
            ),
            novice=(
                "A room where the final picture and sound of a film are "
                "judged. The noise of a workstation's fans does not belong "
                "there, and neither do copies of a customer's film."
            ),
            expert=(
                "A finishing room where fan noise and client footage are "
                "both unwelcome."
            ),
        ),
        narrative=[
            L(
                standard=(
                    "A grading suite is a room built to be dark and quiet so "
                    "that a colourist can judge a picture and hear a mix. A "
                    "workstation rendering at 300 W makes noise and heat that "
                    "the room's design is trying to keep out. With the R1 in "
                    "a machine room down the corridor, the suite holds a "
                    "reference monitor, a control surface and a small "
                    "client; the render in the trace's longest step happens "
                    "at full fan speed where nobody is listening."
                ),
                novice=(
                    "A grading suite is a room where a specialist called a "
                    "colourist adjusts the colours of a film. It is built "
                    "to be dark and quiet, so that they can judge the "
                    "picture and hear the sound properly. A workstation "
                    "working hard at 300 watts makes exactly the noise and "
                    "heat the room was designed to keep out. With the R1 "
                    "in a machine room down the corridor, the suite holds "
                    "only a high-quality screen, a control desk and a "
                    "small device to show the picture. The long step in "
                    "the twin's story, where the workstation produces the "
                    "finished images, runs with the fans at full speed in "
                    "a place where nobody is listening."
                ),
                expert=(
                    "A grading suite is dark and quiet by design; a "
                    "workstation rendering at 300 W brings the noise and "
                    "heat it excludes. With the R1 down the corridor the "
                    "suite holds a reference monitor, a control surface "
                    "and a small client, and the trace's longest step "
                    "renders at full fan speed where nobody listens."
                ),
            ),
            L(
                standard=(
                    "The footage is the client's unreleased film, and "
                    "contracts often say where it may be stored. Here it is "
                    "on hard drives in lockable bays in a locked room, and "
                    "the suite has none of it. The limit to be honest about "
                    "is the picture itself: a compressed stream is not the "
                    "signal a reference monitor is calibrated for, so whether "
                    "a given remote-display product carries colour accurately "
                    "enough for final grading has to be tested, and Dell "
                    "names no product to test."
                ),
                novice=(
                    "The footage is a customer's film that has not been "
                    "released, and contracts often say exactly where it "
                    "may be stored. Here it sits on hard drives in "
                    "lockable bays, in a locked room, and the suite holds "
                    "none of it. There is one limit to be honest about, "
                    "and it is the picture. Video squeezed to travel over "
                    "a network is not the same signal that a colourist's "
                    "screen is set up to show. So whether a particular "
                    "remote-display program carries colour accurately "
                    "enough for final grading has to be tested. Dell does "
                    "not name a program to test."
                ),
                expert=(
                    "The footage is unreleased client film under storage "
                    "clauses: it sits on HDDs in lockable bays in a locked "
                    "room, none in the suite. The honest limit is the "
                    "picture: a compressed stream is not the signal a "
                    "reference monitor is calibrated for, so colour "
                    "fidelity for final grading has to be tested, and Dell "
                    "names no product."
                ),
            ),
        ],
        config=[
            UseCaseItem(category_id="graphics", option_id="rtx-pro-6000-max-q", qty=1,
                        rationale="96 GB of memory for high-resolution timelines and effects."),
            UseCaseItem(category_id="processor", option_id="core-ultra-9-285k", qty=1,
                        rationale="Decode and encode of camera formats lean on the processor."),
            UseCaseItem(category_id="memory", option_id="128gb-ecc", qty=1,
                        rationale="The platform maximum."),
            UseCaseItem(category_id="storage", option_id="flexbay-hdd", qty=2,
                        rationale="Two large drives hold the project's footage inside the chassis."),
            UseCaseItem(category_id="storage", option_id="raid", qty=1,
                        rationale="Mirrored, so one drive failure does not stop the session."),
            UseCaseItem(category_id="cooling", option_id="thermal-performance", qty=1,
                        rationale="The noise is in the machine room, so there is no reason to trade speed for quiet."),
            UseCaseItem(category_id="remote-access", option_id="one-to-one-remote", qty=1,
                        rationale="One colourist, one machine."),
            UseCaseItem(category_id="network", option_id="desk-link", qty=1,
                        rationale="A short wired run from suite to machine room."),
        ],
        outcomes=[
            Stat(label="Footage stored in the suite", value="0 GB"),
            Stat(label="Fan noise added to the suite by the workstation", value="None; Dell publishes no figure for the chassis itself"),
            Stat(label="To verify before relying on it", value="Colour accuracy of the chosen remote-display product"),
        ],
    ),
    UseCase(
        id="model-developers-rack-or-desk",
        title="AI developers choosing between the rack and the desk",
        summary=L(
            standard=(
                "A small team fine-tuning models on data that must not leave "
                "the building, deciding where the GPUs should physically be."
            ),
            novice=(
                "A small team is adjusting artificial intelligence models "
                "using data that is not allowed to leave the building. "
                "They have to decide where the graphics cards that do the "
                "work should physically sit."
            ),
            expert=(
                "A small fine-tuning team with building-bound data, "
                "choosing where the GPUs sit."
            ),
        ),
        narrative=[
            L(
                standard=(
                    "This repo already has two answers to private AI work "
                    "that sit at the desk: the DellProMaxGB300 twin, a "
                    "deskside machine with 748 GB of coherent memory, and the "
                    "DellDesksideAgenticAI twin, where an agent's work stays "
                    "on the desk and inside a policy. Both keep the data "
                    "local by keeping the computer local. The R1 keeps the "
                    "data in the building by a different route: it is in a "
                    "rack, and what reaches the developer is a picture. A "
                    "fine-tuning run is the trace's long job, and the drop "
                    "step is the property developers value most: a laptop "
                    "closing or a link failing does not stop the run."
                ),
                novice=(
                    "This repo already has two twins about private "
                    "artificial intelligence work done at the desk. "
                    "DellProMaxGB300 is a machine that stands beside the "
                    "desk and has 748 GB of memory shared between its "
                    "processor and its graphics chip. "
                    "DellDesksideAgenticAI shows software agents whose "
                    "work stays on the desk and inside a set of rules. "
                    "Both keep the data close by keeping the computer "
                    "close. The R1 keeps the data in the building another "
                    "way. The computer is in a rack, and all that reaches "
                    "the developer is a picture. Adjusting a model on your "
                    "own data, called fine-tuning, is the long job in this "
                    "twin's story. The step where the connection drops "
                    "shows what developers value most. Closing a laptop, "
                    "or losing the network, does not stop the job."
                ),
                expert=(
                    "Two twins already answer private AI at the desk: "
                    "DellProMaxGB300 (748 GB coherent memory) and "
                    "DellDesksideAgenticAI (agent work under policy). Both "
                    "keep data local by keeping the computer local. The R1 "
                    "keeps it in the building from a rack, sending only a "
                    "picture. A fine-tuning run is the trace's long job, "
                    "and the drop step is the valued property: a closed "
                    "laptop or failed link does not stop it."
                ),
            ),
            L(
                standard=(
                    "The R1 is the smaller machine. Its one card has 96 GB "
                    "of memory, against 252 GB of HBM in the GB300, so the "
                    "models it can hold are smaller, and 128 GB of system "
                    "memory is a desktop ceiling. What it offers instead is "
                    "an x86 workstation with standard NVIDIA drivers, in a "
                    "rack beside the team's storage, at a fraction of the "
                    "power. The choice is about model size and where the "
                    "noise can go, not about which is more private."
                ),
                novice=(
                    "The R1 is the smaller of the machines. Its single "
                    "graphics card has 96 GB of memory, where the GB300 "
                    "has 252 GB of its fastest kind, so the models it can "
                    "hold are smaller. Its 128 GB of ordinary memory is "
                    "the most a desktop processor allows. What it offers "
                    "in exchange is a workstation with the common x86 kind "
                    "of processor and NVIDIA's standard software for the "
                    "card, sitting in a rack next to the team's storage, "
                    "and using a fraction of the electricity. The choice "
                    "between them comes down to how big the models are and "
                    "where the noise can go. Neither one is more private "
                    "than the other."
                ),
                expert=(
                    "The R1 is the smaller machine: 96 GB on one card "
                    "against the GB300's 252 GB of HBM, and a 128 GB "
                    "desktop memory ceiling. In return: x86, standard "
                    "NVIDIA drivers, racked beside the team's storage at a "
                    "fraction of the power. The choice is model size and "
                    "where the noise goes, not privacy."
                ),
            ),
        ],
        config=[
            UseCaseItem(category_id="graphics", option_id="rtx-pro-6000-max-q", qty=4,
                        rationale="96 GB per developer; the card's memory sets which models fit."),
            UseCaseItem(category_id="processor", option_id="core-ultra-7-265", qty=4,
                        rationale="The work is on the card; a 65 W processor leaves the chassis's cooling to it."),
            UseCaseItem(category_id="memory", option_id="128gb-ecc", qty=4,
                        rationale="Data loading and preprocessing happen in system memory."),
            UseCaseItem(category_id="storage", option_id="flexbay-nvme", qty=4,
                        rationale="Datasets and checkpoints on local NVMe, in the rack."),
            UseCaseItem(category_id="network", option_id="25gbe-card", qty=4,
                        rationale="Fast links to the shared dataset store in the same room."),
            UseCaseItem(category_id="power", option_id="dual-800w-redundant", qty=4,
                        rationale="Runs last for days."),
            UseCaseItem(category_id="management", option_id="vpro-enterprise", qty=4,
                        rationale="Reset a hung machine without interrupting anyone."),
            UseCaseItem(category_id="desk", option_id="laptop", qty=4,
                        rationale="Developers connect from wherever they are; the run does not care."),
        ],
        outcomes=[
            Stat(label="Training data on a developer's laptop", value="0 GB"),
            Stat(label="A dropped connection during a run", value="Costs the view, not the run"),
            Stat(label="GPU memory per seat", value="96 GB, against 252 GB of HBM in the deskside GB300 twin"),
        ],
    ),
]
