"""Use-case build sheets for the thin-client twin — backend data. Every
``category_id``/``option_id`` must resolve against catalog.py (enforced in
tests/test_catalog.py). The three organisations are representative, not
named customers, and the seat counts, timings and rates in the outcomes are
illustrative unless labelled as Dell's claim."""

from __future__ import annotations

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
            (
                "A ward has more desks than staff, and nobody owns one. A "
                "nurse starts a note at the station, is called away, and "
                "finishes it at a bedside terminal. That is this twin's "
                "resume step used on purpose: walking away is a "
                "disconnect, and signing in elsewhere is the broker "
                "handing the same session to a different device. The "
                "half-written note was in the datacentre the whole time."
            ),
            (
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
            (
                "Every agent's desk does the same job, and the "
                "organisation wants to manage two thousand of them as one "
                "thing. Wyse Management Suite is how: devices are placed "
                "in groups, each group has a policy, and a new ThinOS "
                "build or a security fix is published to the repository "
                "and rolled out group by group. In the trace this is the "
                "check-in step. It is short on an ordinary day and it is "
                "where an update would arrive."
            ),
            (
                "Because no device holds anything of an agent's, a broken "
                "one is unplugged and replaced from a shelf. The "
                "replacement finds WMS through DHCP or DNS, joins its "
                "group and takes the policy; the agent signs in and their "
                "desktop is as they left it. The honest accounting is "
                "that the computers have not gone away. Two thousand "
                "desktops still need processors, memory and storage, now "
                "bought as servers or as a cloud subscription."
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
            (
                "A branch's desks are thin clients and its desktops run "
                "eighty milliseconds away. Nothing about the trace "
                "changes except two numbers, and both get worse. The "
                "round trip from key press to changed pixel is now long "
                "enough for a fast typist to notice, on every keystroke, "
                "all day. And when the single broadband line fails, all "
                "forty people stop at once, because none of the devices "
                "can do anything without it."
            ),
            (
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
