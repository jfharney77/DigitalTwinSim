"""Use cases for the PowerEdge T560 twin: build sheets whose category and
option ids must resolve against the catalog (enforced in
``tests/test_catalog.py``). Product facts come from the sources in
``anatomy.py``; the sites, quantities and outcomes are representative, not
reported customer deployments. Outcome figures that are not Dell's are the
twin's arithmetic and are labelled."""

from __future__ import annotations

from .leveling import L
from .models import Stat, UseCase, UseCaseItem

USE_CASES: list[UseCase] = [
    UseCase(
        id="practice-with-no-server-room",
        title="A twelve-person practice with no server room",
        summary=(
            "The build the trace follows: one server, under the front "
            "desk, on the socket that was already there."
        ),
        narrative=[
            (
                "A dental practice keeps its patient records, imaging and "
                "booking system on site. It has a reception area, four "
                "treatment rooms and a kitchen. It does not have a server "
                "room, a spare 240 V circuit or anyone whose job is IT. The "
                "server will stand on the floor behind the reception desk, "
                "a metre from the person who answers the phone."
            ),
            L(
                standard=(
                    "That placement is the specification. Dell's acoustical "
                    "category for a machine beside a seated person allows 5.1 "
                    "bels at idle, and the quietest T560 build Dell tested "
                    "measures 4.3. So the practice buys that build and resists "
                    "the upgrades that would move it along the table: two "
                    "125 W processors, eight memory modules, a handful of SAS "
                    "drives on an entry RAID controller, no cards in the slots, "
                    "and two 600 W supplies, which give full output from a "
                    "120 V socket."
                ),
                novice=(
                    "Where the server stands decides what it can be. Dell "
                    "publishes noise limits for different places. For a "
                    "machine beside a seated person the limit at idle is 5.1 "
                    "bels, bels being a measure of sound in which a lower "
                    "number is quieter. The quietest T560 build Dell tested "
                    "measures 4.3. So the practice buys that build. It also "
                    "turns down every upgrade that would make the server "
                    "louder. The build has two of the lowest-power processors, "
                    "half the memory slots filled, a few drives on a basic "
                    "controller, no expansion cards, and two small 600 watt "
                    "power supplies, which give their full output from an "
                    "ordinary 120 volt socket."
                ),
                expert=(
                    "The placement is the specification: category limit 5.1 "
                    "bels idle beside a seated person, Dell's quietest tested "
                    "build 4.3. So: 2 x 125 W, eight DIMMs, a few SAS drives "
                    "on an entry PERC, empty slots, 2 x 600 W, full output at "
                    "120 V."
                ),
            ),
            L(
                standard=(
                    "The trace plays this site's day. The server never draws "
                    "more than a fifth of what the circuit carries, so the "
                    "socket can be shared with the reception PC and a printer. "
                    "The moment to plan for is the evening the trace shows: "
                    "when the building's air conditioning stops, the server is "
                    "louder idle than it was at work all day. An outside IT "
                    "firm looks after it through iDRAC9 and never needs to "
                    "visit to press a button."
                ),
                novice=(
                    "The trace follows one day at this site. The server never "
                    "uses more than a fifth of the electricity the circuit can "
                    "carry, so the reception computer and a printer can share "
                    "its socket. The moment to plan for comes in the evening. "
                    "When the building's air conditioning switches off, the "
                    "room warms and the fans speed up. The server doing "
                    "nothing is then louder than it was while working all day. "
                    "An outside IT company looks after the server through "
                    "iDRAC9, its built-in management computer, and never has "
                    "to come in to press a button."
                ),
                expert=(
                    "The trace is this site's day. Draw stays under a fifth of "
                    "the circuit, so the socket is shared. The case to plan "
                    "for is the evening: with the air conditioning off, idle "
                    "is louder than the working day. Managed remotely through "
                    "iDRAC9."
                ),
            ),
        ],
        config=[
            UseCaseItem(
                category_id="placement", option_id="beside-a-desk", qty=1,
                rationale="Behind reception. The sound limit is set by the person sitting there.",
            ),
            UseCaseItem(
                category_id="circuit", option_id="office-120v-15a", qty=1,
                rationale="The existing socket. Nothing is rewired.",
            ),
            UseCaseItem(
                category_id="power-supplies", option_id="psu-600-800", qty=2,
                rationale="Two 600 W units: full output at low line, and either carries the build alone.",
            ),
            UseCaseItem(
                category_id="processors", option_id="xeon-125w", qty=2,
                rationale="Dell's quietest test build uses 125 W parts; the workload does not need more.",
            ),
            UseCaseItem(
                category_id="memory", option_id="rdimm-up-to-64", qty=8,
                rationale="Eight modules, as in the Near Desk configuration.",
            ),
            UseCaseItem(
                category_id="fans", option_id="std-8", qty=1,
                rationale="Standard fans, the full set, so one can fail without a visit that day.",
            ),
            UseCaseItem(
                category_id="drives", option_id="sff-sas-sata", qty=4,
                rationale="Four SAS drives in the 16-bay chassis, with room to add.",
            ),
            UseCaseItem(
                category_id="storage-controller", option_id="fperc-h345", qty=1,
                rationale="An entry controller is enough to protect four drives.",
            ),
            UseCaseItem(
                category_id="expansion", option_id="slots-empty", qty=1,
                rationale="Empty slots are the quiet option.",
            ),
            UseCaseItem(
                category_id="networking", option_id="ocp-10g", qty=1,
                rationale="10 GbE to the office switch for imaging files.",
            ),
            UseCaseItem(
                category_id="management", option_id="idrac9-remote", qty=1,
                rationale="The IT firm is across town.",
            ),
            UseCaseItem(
                category_id="boot", option_id="boss-n1", qty=1,
                rationale="The operating system on its own mirror.",
            ),
        ],
        outcomes=[
            Stat(label="Sound at work", value="4.4 bels, 36 dB(A) (Dell, quietest tested column)"),
            Stat(label="Dell category", value="1 at 23 °C, 2 idle at 28 °C (the twin's arithmetic)"),
            Stat(label="Wall current", value="About 2.4 A of 12 A continuous (illustrative watts)"),
            Stat(label="Data-hall requirements", value="0"),
        ],
    ),
    UseCase(
        id="branch-comms-closet",
        title="Forty branch offices, each with a closet",
        summary=(
            "A louder, larger build that is fine as long as nobody sits "
            "next to it and the closet can breathe."
        ),
        narrative=[
            (
                "A regional retailer runs point-of-sale, stock and video "
                "systems in each of forty branches. Each branch has a "
                "communications closet: a small room with the network "
                "switch, a patch panel and a door. The server goes in "
                "there, and it is a bigger machine than the practice's: "
                "185 W processors, sixteen memory modules, twelve large "
                "drives for video, and 25 GbE cards."
            ),
            L(
                standard=(
                    "Dell's figures for builds of this kind run from 4.7 to "
                    "5.3 bels operating. That is past the table-top limit but "
                    "inside category 3, general use space, which Dell defines "
                    "to include small ventilated closets. The word ventilated "
                    "does the work. The server turns every watt it draws into "
                    "heat, and a closed closet has nowhere to send it. As the "
                    "air warms the fans speed up, and Dell's maximum-loading "
                    "figures at 35 °C are 6.1 to 7.4 bels, which is no longer "
                    "something to have behind a shop counter's wall."
                ),
                novice=(
                    "Dell's noise figures for builds like this are too loud "
                    "for a machine on a table. They do fit category 3, the "
                    "category for spaces where people are nearby but nobody "
                    "sits beside the machine, and Dell counts small ventilated "
                    "closets in it. Everything depends on the word ventilated. "
                    "A server turns all the electricity it uses into heat, and "
                    "a closed closet has nowhere to send that heat. As the air "
                    "warms, the fans speed up. At the top of the temperature "
                    "range, 35 °C, Dell's figures for these builds working at "
                    "their hardest are loud enough that you would not want one "
                    "behind the wall of a shop counter."
                ),
                expert=(
                    "These builds run 4.7 to 5.3 bels operating: past "
                    "table-top, inside category 3, which includes small "
                    "ventilated closets. Unventilated, the inlet warms and the "
                    "fans follow; Dell's maximum-loading figures at 35 °C are "
                    "6.1 to 7.4 bels."
                ),
            ),
            L(
                standard=(
                    "The supplies are 1,400 W units. On a 120 V branch circuit "
                    "each gives 1,050 W and can draw up to 12 A, so the "
                    "closet's circuit should feed the server and little else. "
                    "Forty sites with no technician is the problem the "
                    "NativeEdge twin in this repo is about; here the "
                    "per-server half of the answer is iDRAC9 and a default "
                    "thermal profile that nobody on site needs to touch."
                ),
                novice=(
                    "The power supplies are the 1,400 watt kind. On the "
                    "branch's ordinary 120 volt circuit each one gives 1,050 "
                    "watts and can draw up to 12 amps, which is all such a "
                    "circuit should carry for hours. So the closet's circuit "
                    "should feed the server and very little else. Forty sites "
                    "with no technician is the problem that the NativeEdge "
                    "twin in this project is about. For each single server, "
                    "the answer here is the built-in management computer, "
                    "iDRAC9, and a fan setting that nobody on site ever has to "
                    "touch."
                ),
                expert=(
                    "2 x 1,400 W: 1,050 W each at 120 V, up to 12 A, so the "
                    "circuit is kept for the server. Forty unstaffed sites is "
                    "the NativeEdge twin's subject; per server the answer is "
                    "iDRAC9 and the default thermal profile."
                ),
            ),
        ],
        config=[
            UseCaseItem(
                category_id="placement", option_id="closet-or-shared-space", qty=40,
                rationale="One closet per branch; category 3 limits apply, and the door needs a vent.",
            ),
            UseCaseItem(
                category_id="circuit", option_id="office-120v-15a", qty=40,
                rationale="An ordinary circuit, kept for the server.",
            ),
            UseCaseItem(
                category_id="power-supplies", option_id="psu-1100-1400", qty=80,
                rationale="Two per server; 1,050 W each at low line covers the build with one failed.",
            ),
            UseCaseItem(
                category_id="processors", option_id="xeon-185w", qty=80,
                rationale="Two per server, as in Dell's Typical test builds.",
            ),
            UseCaseItem(
                category_id="memory", option_id="rdimm-up-to-64", qty=640,
                rationale="Sixteen per server, every channel filled.",
            ),
            UseCaseItem(
                category_id="fans", option_id="std-8", qty=40,
                rationale="Fan redundancy matters more when the nearest technician is hours away.",
            ),
            UseCaseItem(
                category_id="drives", option_id="lff-sas-sata", qty=480,
                rationale="Twelve large drives per branch for video retention.",
            ),
            UseCaseItem(
                category_id="storage-controller", option_id="fperc-h755", qty=40,
                rationale="A cached controller for a twelve-drive RAID set.",
            ),
            UseCaseItem(
                category_id="expansion", option_id="nic-25g", qty=80,
                rationale="Two cards per server; Dell notes they raise the sound, which a closet tolerates.",
            ),
            UseCaseItem(
                category_id="management", option_id="idrac9-remote", qty=40,
                rationale="Nobody on site manages a server.",
            ),
            UseCaseItem(
                category_id="management", option_id="thermal-default", qty=40,
                rationale="The quietest profile, and the one Dell's figures assume.",
            ),
            UseCaseItem(
                category_id="boot", option_id="boss-n1", qty=40,
                rationale="A failed boot drive should not mean a site visit that week.",
            ),
        ],
        outcomes=[
            Stat(label="Sound at work", value="4.7 to 5.3 bels (Dell, middle columns; mapping to builds not stated)"),
            Stat(label="Dell category", value="3 or better at 23 °C (the twin's arithmetic)"),
            Stat(label="Supply output at 120 V", value="1,050 W each, up to 12 A (Dell)"),
            Stat(label="Data-hall requirements", value="0, while the closet stays ventilated"),
        ],
    ),
    UseCase(
        id="gpu-tower-needs-a-room",
        title="A design office that wants two GPUs in it",
        summary=(
            "The counter-case: the same chassis, configured out of the "
            "office and into a room of its own."
        ),
        narrative=[
            (
                "An engineering consultancy wants to run AI inference and "
                "rendering on its own premises. The T560 takes two "
                "double-wide 300 W GPUs, which is why they chose it, and "
                "the plan was to stand it in the corner of the open-plan "
                "office like the file server it replaces."
            ),
            L(
                standard=(
                    "Dell's tables say otherwise, twice. The GPU test build "
                    "uses two 2,400 W supplies, and at 100-120 V each is "
                    "derated to 1,400 W and draws up to 16 A. A build whose "
                    "GPUs and 225 W processors can ask for more than 1,400 W "
                    "is not redundant on that, and 16 A does not come out of a "
                    "15 A socket. Then the sound: the loudest column of the "
                    "acoustics table is 8.6 bels and 72 dB(A) operating. "
                    "Dell's limit for an unattended data center, where "
                    "hearing protection may be expected, is 7.7. Run through "
                    "the same four tests the trace applies, this build needs "
                    "three things an office does not have."
                ),
                novice=(
                    "Dell's tables rule the plan out twice. First, power. The "
                    "test build with graphics cards uses two 2,400 watt power "
                    "supplies. On an ordinary 120 volt circuit each gives only "
                    "1,400 watts and draws up to 16 amps to do it. This build "
                    "can ask for more than 1,400 watts, so one supply could "
                    "not carry it if the other failed. And 16 amps does not "
                    "come out of a socket on a 15 amp breaker. Second, noise. "
                    "The loudest build in Dell's table is louder than Dell's "
                    "limit for a data centre with nobody in it, a place where "
                    "people may be expected to wear hearing protection. Put "
                    "through the same four tests the trace uses, this build "
                    "needs three things an office does not have."
                ),
                expert=(
                    "Ruled out twice. Power: 2 x 2,400 W derate to 1,400 W at "
                    "100-120 V and draw up to 16 A, so no redundancy above "
                    "1,400 W and no fit on a 15 A socket. Sound: 8.6 bels and "
                    "72 dB(A) operating against 7.7 for category 5. By the "
                    "trace's four tests it needs three things an office lacks."
                ),
            ),
            L(
                standard=(
                    "So the consultancy has an electrician run a 208 V circuit "
                    "to a store room with a vented door, and the server goes "
                    "there. That is a small data hall, built because the "
                    "configuration asked for one. The Pro Max Tower T2 twin "
                    "tells the workstation version of the same story, where "
                    "the supply chosen at purchase decides which GPUs can "
                    "ever be fitted, and the R760 Thermal twin shows what "
                    "fans and heat look like once a machine is in a room "
                    "designed for them."
                ),
                novice=(
                    "So the firm has an electrician run a higher-voltage "
                    "circuit to a store room that has a vent in its door, and "
                    "the server goes there. That room is a small data centre. "
                    "It was built because the choice of parts demanded one. "
                    "Two other twins in this project continue the story. The "
                    "Pro Max Tower T2 twin is about a workstation whose power "
                    "supply, chosen when it is bought, decides which graphics "
                    "cards it can ever take. The R760 Thermal twin shows fans "
                    "and heat in a machine that lives in a room designed for "
                    "it."
                ),
                expert=(
                    "A 208 V circuit to a vented store room: a small data "
                    "hall, built because the configuration asked for one. See "
                    "the Pro Max Tower T2 twin for the workstation version and "
                    "the R760 Thermal twin for a machine in a room designed "
                    "for it."
                ),
            ),
        ],
        config=[
            UseCaseItem(
                category_id="placement", option_id="equipment-room", qty=1,
                rationale="8.6 bels operating is above every category Dell defines for occupied space.",
            ),
            UseCaseItem(
                category_id="circuit", option_id="dedicated-high-line", qty=1,
                rationale="The 2,400 W supplies give their rating only at 200-240 V.",
            ),
            UseCaseItem(
                category_id="power-supplies", option_id="psu-2400", qty=2,
                rationale="As in Dell's GPU test configuration.",
            ),
            UseCaseItem(
                category_id="processors", option_id="xeon-225-250w", qty=2,
                rationale="Two 225 W parts, as tested.",
            ),
            UseCaseItem(
                category_id="memory", option_id="rdimm-up-to-64", qty=16,
                rationale="Sixteen 64 GB modules.",
            ),
            UseCaseItem(
                category_id="fans", option_id="hpr", qty=1,
                rationale="The thermal matrix requires eight high-performance fans for GPUs above 75 W.",
            ),
            UseCaseItem(
                category_id="drives", option_id="sff-sas-sata", qty=8,
                rationale="Eight SAS drives in the 24-bay chassis.",
            ),
            UseCaseItem(
                category_id="expansion", option_id="gpu-double-wide", qty=2,
                rationale="The reason for the build.",
            ),
            UseCaseItem(
                category_id="management", option_id="idrac9-remote", qty=1,
                rationale="The room has no desk in it, by design.",
            ),
            UseCaseItem(
                category_id="boot", option_id="boss-n1", qty=1,
                rationale="Operating system apart from the data drives.",
            ),
        ],
        outcomes=[
            Stat(label="Sound at work", value="8.6 bels, 72 dB(A) (Dell, loudest tested column)"),
            Stat(label="Dell category", value="Beyond 5: louder than the unattended-data-center limit of 7.7 bels"),
            Stat(label="Supply at 120 V", value="1,400 W of 2,400 W, at up to 16 A (Dell)"),
            Stat(label="Data-hall requirements", value="3: a 200-240 V circuit, a larger circuit, a room nobody sits in"),
        ],
    ),
]
