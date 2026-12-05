"""Use-case build sheets for the thin-client twin — backend data. Every
``category_id``/``option_id`` must resolve against catalog.py (enforced in
tests/test_catalog.py). The three organisations are representative, not
named customers, and the seat counts, timings and rates in the outcomes are
illustrative unless labelled as Dell's claim."""

from __future__ import annotations

from .leveling import L
from .models import Stat, UseCase, UseCaseItem

USE_CASES: list[UseCase] = [
    UseCase(
        id="hospital-ward-roaming",
        title="A hospital ward where the desktop follows the nurse",
        summary=(
            "Shared devices at every bedside and station. A nurse signs in "
            "wherever they are standing and gets the session they left, "
            "and no patient record is ever stored on a device in a corridor."
        ),
        narrative=[
            L(
                standard=(
                    "A ward has more desks than staff, and nobody owns one. A "
                    "nurse starts a note at the station, is called away, and "
                    "finishes it at a bedside terminal. That is this twin's "
                    "resume step used on purpose: walking away is a "
                    "disconnect, and signing in elsewhere is the broker "
                    "handing the same session to a different device. The "
                    "half-written note was in the datacentre the whole time."
                ),
                novice=(
                    "A hospital ward has more desks than staff, and nobody has "
                    "a desk of their own. A nurse starts writing a note at the "
                    "nurses' station, is called away, and finishes it on a "
                    "screen at a patient's bedside. This is the resume step of "
                    "this twin's trace, used on purpose. Walking away from one "
                    "screen disconnects the session. Signing in at another "
                    "makes the broker, the service that hands out desktops, "
                    "give the same session to the new device. The half-written "
                    "note was in the data centre the whole time."
                ),
                expert=(
                    "More desks than staff, none owned. A note started at the "
                    "station is finished at a bedside: the trace's resume step "
                    "used deliberately. Walking away is a disconnect; signing "
                    "in elsewhere is the broker reattaching the same session."
                ),
            ),
            L(
                standard=(
                    "The reason a hospital accepts the dependency on the "
                    "network is the last step of the trace. A device in a "
                    "public corridor can be stolen, and what it holds is an "
                    "operating system and a policy. The patient records are "
                    "on storage that sits behind the hospital's access "
                    "controls and backups. The cost is real and has to be "
                    "designed for: the ward network is now clinical "
                    "equipment, and a link drop pauses charting until it "
                    "returns."
                ),
                novice=(
                    "A hospital puts up with depending on the network because "
                    "of the last step of the trace. A device in a public "
                    "corridor can be stolen. All a thief gets is an operating "
                    "system and some settings. The patient records are on "
                    "storage in the data centre, behind the hospital's access "
                    "controls and included in its backups. There is a real "
                    "cost, and it has to be planned for. The ward's network is "
                    "now as important as its clinical equipment. If the "
                    "connection drops, nobody can update a patient's chart "
                    "until it comes back."
                ),
                expert=(
                    "The justification is the trace's last step: a stolen "
                    "corridor device holds an OS and a policy, and the records "
                    "sit behind the hospital's access controls and backups. "
                    "The cost: the ward network is now clinical equipment, and "
                    "a link drop pauses charting."
                ),
            ),
        ],
        config=[
            UseCaseItem(category_id="endpoint", option_id="pro-micro-thin-client", qty=120,
                        rationale="Passively cooled, so no fan drawing ward air through it; small enough to mount behind a monitor."),
            UseCaseItem(category_id="endpoint-os", option_id="thinos-10", qty=120,
                        rationale="Designed without local files or user data (Dell), which is the property the corridor devices need."),
            UseCaseItem(category_id="identity", option_id="mfa", qty=1,
                        rationale="A badge or security key plus a PIN makes signing in at a new device a few seconds."),
            UseCaseItem(category_id="broker", option_id="citrix", qty=1,
                        rationale="The broker keeps the disconnected session and reattaches it at the next device."),
            UseCaseItem(category_id="user-data", option_id="session-retention", qty=1,
                        rationale="Sessions kept for the length of a shift, so an interrupted note is still open."),
            UseCaseItem(category_id="desktop-platform", option_id="hci-vdi", qty=1,
                        rationale="Desktops on a cluster in the hospital's own datacentre, close to the records system."),
            UseCaseItem(category_id="link", option_id="wired-office", qty=1,
                        rationale="Wired to every station: the link is the dependency, so it is not left to Wi-Fi."),
            UseCaseItem(category_id="management", option_id="wms-pro-private", qty=1,
                        rationale="Managed on premises, inside the clinical network."),
        ],
        outcomes=[
            Stat(label="Patient data on a ward device", value="0 MB, by design (Dell's claim for ThinOS)"),
            Stat(label="Moving desks", value="Sign in; the same session, unsaved note included"),
            Stat(label="What the ward now depends on", value="The network, for every keystroke"),
        ],
    ),
    UseCase(
        id="contact-centre-two-thousand-seats",
        title="Two thousand contact-centre seats and three administrators",
        summary=(
            "Identical desks at scale. The devices are interchangeable, so "
            "the estate is managed as groups and policies, and a failed "
            "unit is a swap, not a repair."
        ),
        narrative=[
            L(
                standard=(
                    "Every agent's desk does the same job, and the "
                    "organisation wants to manage two thousand of them as one "
                    "thing. Wyse Management Suite is how: devices are placed "
                    "in groups, each group has a policy, and a new ThinOS "
                    "build or a security fix is published to the repository "
                    "and rolled out group by group. In the trace this is the "
                    "check-in step. It is short on an ordinary day and it is "
                    "where an update would arrive."
                ),
                novice=(
                    "Every desk in a contact centre does the same job, and the "
                    "organisation wants to look after two thousand of them as "
                    "if they were one. Wyse Management Suite, the central "
                    "console, makes that possible. Devices are sorted into "
                    "groups, and each group has its own settings. A new "
                    "version of the operating system, or a security fix, is "
                    "placed in the console's store and sent out one group at a "
                    "time. In the trace this is the check-in step. On an "
                    "ordinary day it is brief. It is also the moment an update "
                    "would arrive."
                ),
                expert=(
                    "Two thousand identical seats managed as one object "
                    "through WMS: groups, a policy per group, builds and fixes "
                    "published to the repository and rolled out group by "
                    "group. The trace's check-in step is where an update would "
                    "arrive."
                ),
            ),
            L(
                standard=(
                    "Because no device holds anything of an agent's, a broken "
                    "one is unplugged and replaced from a shelf. The "
                    "replacement finds WMS through DHCP or DNS, joins its "
                    "group and takes the policy; the agent signs in and their "
                    "desktop is as they left it. The honest accounting is "
                    "that the computers have not gone away. Two thousand "
                    "desktops still need processors, memory and storage, now "
                    "bought as servers or as a cloud subscription."
                ),
                novice=(
                    "No device holds anything that belongs to the person using "
                    "it. So a broken one is simply unplugged and replaced with "
                    "a spare from the shelf. The spare finds the management "
                    "console by itself, joins its group and takes the group's "
                    "settings. The agent signs in and finds the desktop "
                    "exactly as it was left. To be honest about the cost, the "
                    "computers have not disappeared. Two thousand desktops "
                    "still need processors, memory and storage. They are now "
                    "bought as servers, or rented from a cloud provider."
                ),
                expert=(
                    "Nothing on a device is agent-specific, so a failed unit "
                    "is a swap: the replacement finds WMS by DHCP or DNS, "
                    "joins its group, takes policy. The honest accounting: "
                    "2,000 desktops still need CPU, memory and storage, now as "
                    "servers or a cloud subscription."
                ),
            ),
        ],
        config=[
            UseCaseItem(category_id="endpoint", option_id="pro-micro-thin-client", qty=2000,
                        rationale="One model across the floor, so one policy and one firmware image."),
            UseCaseItem(category_id="endpoint-os", option_id="thinos-10", qty=2000,
                        rationale="Nothing agent-specific on any device: any unit can sit on any desk."),
            UseCaseItem(category_id="management", option_id="wms-pro-cloud", qty=1,
                        rationale="One console for several sites, with no management server to run."),
            UseCaseItem(category_id="management", option_id="auto-discovery", qty=1,
                        rationale="A replacement device registers itself: power and a network cable."),
            UseCaseItem(category_id="boot-trust", option_id="validated-images", qty=1,
                        rationale="A firmware rollout to 2,000 devices is only safe if each device checks what it is sent."),
            UseCaseItem(category_id="broker", option_id="microsoft-avd-w365", qty=1,
                        rationale="Cloud desktops sized to the shift pattern; none owned outright."),
            UseCaseItem(category_id="desktop-platform", option_id="cloud-daas", qty=1,
                        rationale="Seats scale up for a seasonal peak and back down after it."),
            UseCaseItem(category_id="peripherals", option_id="usb-policy", qty=1,
                        rationale="Headsets redirected; storage sticks not."),
        ],
        outcomes=[
            Stat(label="Replacing a failed device", value="Swap the unit; WMS configures it; the agent signs in"),
            Stat(label="Deploy and auto-configure (Dell's claim)", value="About 1 minute and about 10 minutes with WMS"),
            Stat(label="Where the computing cost went", value="Into desktop hosts or a DaaS subscription"),
        ],
    ),
    UseCase(
        id="branch-on-a-weak-link",
        title="A branch office on a link that is not good enough",
        summary=(
            "The case that shows the price. Forty desks, one broadband "
            "line, a datacentre in another country: what the design costs "
            "when the strip in the middle of the map is the weak part."
        ),
        narrative=[
            L(
                standard=(
                    "A branch's desks are thin clients and its desktops run "
                    "eighty milliseconds away. Nothing about the trace "
                    "changes except two numbers, and both get worse. The "
                    "round trip from key press to changed pixel is now long "
                    "enough for a fast typist to notice, on every keystroke, "
                    "all day. And when the single broadband line fails, all "
                    "forty people stop at once, because none of the devices "
                    "can do anything without it."
                ),
                novice=(
                    "A branch office has thin clients on its desks, and the "
                    "computers they connect to are far away. The signal takes "
                    "eighty thousandths of a second to get there. The trace "
                    "would play just as before with two numbers changed, both "
                    "for the worse. The gap between pressing a key and seeing "
                    "the screen change is now long enough for a fast typist to "
                    "notice. It is there on every key, all day. And the branch "
                    "has a single internet line. When it fails, all forty "
                    "people stop work at the same moment, because none of "
                    "their devices can do anything without it."
                ),
                expert=(
                    "Thin clients with desktops 80 ms away. Two numbers "
                    "change, both for the worse: per-keystroke round trip "
                    "becomes noticeable to a fast typist, and a failure of the "
                    "single broadband line stops all forty desks at once."
                ),
            ),
            L(
                standard=(
                    "What the branch still gets is the other half of the "
                    "drop step. When the line comes back, forty sessions are "
                    "exactly where they were, unsaved work included, and "
                    "nobody restores anything. The remedies are all on the "
                    "link, which is where this twin says the cost is: a "
                    "second line from a different carrier, desktops hosted "
                    "in a nearer cloud region, or a decision that some roles "
                    "at this branch should keep a laptop. It is the same "
                    "judgement the DellProMaxPlus twin makes from the "
                    "opposite side, where the work is kept on the device "
                    "because the network cannot be assumed."
                ),
                novice=(
                    "The branch still gets the other half of what the trace "
                    "shows when the connection drops. When the line comes "
                    "back, all forty sessions are exactly where they were, "
                    "unsaved work included, and nobody has to restore "
                    "anything. Every cure is to do with the network "
                    "connection, which is where this twin says the cost lies. "
                    "The branch can add a second line from a different "
                    "supplier. It can have its desktops run in a cloud region "
                    "nearer by. Or it can decide that some jobs at this branch "
                    "should keep a laptop. The ProMaxPlus twin makes the same "
                    "judgement from the opposite side. There the work is kept "
                    "on the device because a network cannot be relied on."
                ),
                expert=(
                    "When the line returns, forty sessions are where they "
                    "were, unsaved work included. The remedies are all on the "
                    "link: a second carrier, a nearer cloud region, or laptops "
                    "for some roles. The DellProMaxPlus twin makes the same "
                    "judgement from the other side."
                ),
            ),
        ],
        config=[
            UseCaseItem(category_id="endpoint", option_id="pro-micro-thin-client", qty=40,
                        rationale="The same device as head office; only the link differs."),
            UseCaseItem(category_id="endpoint-os", option_id="thinos-10", qty=40,
                        rationale="A branch has no IT staff and no locked room, so nothing is kept there."),
            UseCaseItem(category_id="link", option_id="wan-or-wifi", qty=2,
                        rationale="Two lines from different carriers: the link is the single point of failure, so it is the thing duplicated."),
            UseCaseItem(category_id="link", option_id="display-protocol", qty=1,
                        rationale="The protocol adapts image quality to the bandwidth, trading sharpness for responsiveness."),
            UseCaseItem(category_id="desktop-platform", option_id="cloud-daas", qty=1,
                        rationale="Desktops in the nearest cloud region cut the round trip more than any endpoint change can."),
            UseCaseItem(category_id="management", option_id="wms-pro-cloud", qty=1,
                        rationale="Devices check in over the internet; no VPN to a management server."),
            UseCaseItem(category_id="user-data", option_id="session-retention", qty=1,
                        rationale="Sessions kept through an outage, so a line failure costs time and not work."),
        ],
        outcomes=[
            Stat(label="Cost on every keystroke", value="The link's round trip (illustrative: 80 ms here, 28 ms in the trace)"),
            Stat(label="Cost of a line failure", value="All desks paused until it returns"),
            Stat(label="Work lost in a line failure", value="None: sessions stay in the datacentre"),
        ],
    ),
]
