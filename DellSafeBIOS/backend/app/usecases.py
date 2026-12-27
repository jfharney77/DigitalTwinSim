"""Use cases for the SafeBIOS twin: sets of capabilities whose category and
option ids must resolve against the catalog (enforced in
``tests/test_catalog.py``). Product facts come from the Dell sources in
``anatomy.py``; the organisations, fleet sizes and outcomes are
representative, not reported customer deployments."""

from __future__ import annotations

from .leveling import L
from .models import Stat, UseCase, UseCaseItem

USE_CASES: list[UseCase] = [
    UseCase(
        id="fleet-compliance",
        title="Four thousand laptops, and one below-the-OS signal in the compliance policy",
        summary=(
            "Making firmware integrity a condition of access, for a fleet "
            "nobody can inspect by hand."
        ),
        narrative=[
            (
                L(
                    standard=(
                        "A professional-services firm runs about 4,000 Dell "
                        "laptops, most of them outside any office. Its compliance "
                        "policy already checks that disks are encrypted and "
                        "antivirus is current before a laptop may reach company "
                        "data. Every one of those checks is made by software in "
                        "Windows, about Windows. None says anything about the "
                        "firmware underneath."
                    ),
                    novice=(
                        "A professional-services firm has about 4,000 "
                        "Dell laptops, and most of them are used away "
                        "from any office. The firm already has a rule "
                        "about which laptops may reach company data. "
                        "Before a laptop is let in, the rule checks that "
                        "its disk is encrypted and that its antivirus is "
                        "up to date. Every one of those checks is made by "
                        "software running in Windows, and every one is "
                        "about Windows. Not one of them says anything "
                        "about the firmware underneath, the built-in "
                        "software that starts the laptop."
                    ),
                    expert=(
                        "About 4,000 Dell laptops, mostly outside any "
                        "office. Compliance already gates access on disk "
                        "encryption and current antivirus. All of it is "
                        "Windows software reporting on Windows; none of "
                        "it covers the firmware underneath."
                    ),
                )
            ),
            (
                L(
                    standard=(
                        "The firm adds the Trusted Device application to its "
                        "standard image and feeds the result into Microsoft "
                        "Intune. Each laptop now measures its BIOS daily and "
                        "Dell's cloud returns pass or fail. A fail marks the "
                        "device non-compliant, and conditional access stops it "
                        "reaching mail and files. This is the device pillar of a "
                        "zero-trust design, the subject of the DellFortZero twin, "
                        "given a reading from below the operating system."
                    ),
                    novice=(
                        "The firm adds the Trusted Device application to "
                        "the standard set of software it puts on every "
                        "laptop. It sends the results to Microsoft "
                        "Intune, the tool it uses to manage its laptops. "
                        "Now every laptop takes a fingerprint of its BIOS "
                        "once a day, and Dell's cloud answers pass or "
                        "fail. A fail marks the laptop as breaking the "
                        "firm's rules. A feature called conditional "
                        "access then stops that laptop from reaching "
                        "email and files. Security people call this "
                        "approach zero trust: nothing is trusted until it "
                        "has been checked. The DellFortZero twin is about "
                        "it. Here, the check on the device gets a reading "
                        "taken from below the operating system."
                    ),
                    expert=(
                        "Trusted Device goes into the standard image and "
                        "its result into Intune. Each laptop measures its "
                        "BIOS daily; Dell's cloud returns pass or fail. A "
                        "fail marks the device non-compliant and "
                        "conditional access blocks mail and files. The "
                        "device pillar of zero trust (see DellFortZero), "
                        "with a below-the-OS reading."
                    ),
                )
            ),
            (
                L(
                    standard=(
                        "Two costs appear in the first month. The firm's web "
                        "proxy inspects TLS traffic, and the agent pins Dell's "
                        "certificate, so verification fails with a network error "
                        "until the agent's service is exempted. And some laptops "
                        "simply stop reporting. The policy has to decide what "
                        "silence means, because an attacker who cannot forge a "
                        "pass may settle for blocking the question. The firm "
                        "treats seven days without a verdict as non-compliant."
                    ),
                    novice=(
                        "Two costs show up in the first month. The first "
                        "is technical. The firm's web proxy opens secure "
                        "traffic to inspect it. The application will "
                        "accept only Dell's own certificate, so it "
                        "refuses the proxy's, and every check fails with "
                        "a network error. That lasts until the "
                        "application's service is made an exception at "
                        "the proxy. The second cost is a question of "
                        "judgement. Some laptops simply stop reporting. "
                        "The firm's rule has to say what silence means. "
                        "An attacker who cannot fake a pass may be "
                        "content just to stop the question being asked. "
                        "The firm decides that seven days with no verdict "
                        "counts as breaking the rules."
                    ),
                    expert=(
                        "Two first-month costs. The TLS-inspecting proxy "
                        "collides with the agent's certificate pinning, "
                        "so verification returns a network error until "
                        "the service is exempted. And some laptops go "
                        "silent; policy must define silence, since an "
                        "attacker who cannot forge a pass may block the "
                        "question. Seven days without a verdict is "
                        "treated as non-compliant."
                    ),
                )
            ),
        ],
        config=[
            UseCaseItem(
                category_id="deployment", option_id="free-download", qty=4000,
                rationale="Added to the standard Windows image; nothing is verified off-host until it is installed.",
            ),
            UseCaseItem(
                category_id="bios-verification", option_id="scheduled-check", qty=4000,
                rationale="The daily check is the signal the policy consumes.",
            ),
            UseCaseItem(
                category_id="consoles", option_id="intune", qty=1,
                rationale="Turns a fail into a non-compliant device that conditional access blocks.",
            ),
            UseCaseItem(
                category_id="connectivity", option_id="pinned-https", qty=1,
                rationale="One proxy exemption for the agent's service, or every check fails with a network error.",
            ),
            UseCaseItem(
                category_id="connectivity", option_id="offline-behaviour", qty=1,
                rationale="A written rule for devices that stop reporting: no verdict is not a pass.",
            ),
            UseCaseItem(
                category_id="firmware-verification", option_id="intel-me", qty=4000,
                rationale="The same off-host check for the management engine, at no extra effort.",
            ),
        ],
        outcomes=[
            Stat(label="Firmware signal in the policy", value="One per device per day (Dell's default interval)"),
            Stat(label="Worst-case blind window", value="About 24 hours between checks"),
            Stat(label="Verdicts decided by the laptop", value="0"),
            Stat(label="New infrastructure", value="None on site; one proxy exemption"),
        ],
    ),
    UseCase(
        id="incident-evidence",
        title="A failed verification, and something to hand the analysts",
        summary=(
            "What a security team does in the hour after a laptop fails, "
            "and why the captured image matters more than the alert."
        ),
        narrative=[
            (
                L(
                    standard=(
                        "A manufacturer's security operations centre sees a "
                        "Trusted Device fail arrive in its SIEM from an "
                        "engineer's workstation. The trace in this twin ends at "
                        "that moment. The use case starts there."
                    ),
                    novice=(
                        "A manufacturer has a security operations centre, "
                        "a team that watches for attacks. A warning "
                        "arrives in its SIEM, the system that gathers "
                        "warnings from everywhere. It says that an "
                        "engineer's workstation has failed its Trusted "
                        "Device check. The trace in this twin ends at "
                        "that moment. This example begins there."
                    ),
                    expert=(
                        "A manufacturer's SOC sees a Trusted Device fail "
                        "from an engineer's workstation arrive in its "
                        "SIEM. The trace ends there; this use case starts "
                        "there."
                    ),
                )
            ),
            (
                L(
                    standard=(
                        "The instinct with bad firmware is to reflash it. That "
                        "restores the machine and destroys the only copy of what "
                        "the attacker installed. Because the failure triggered "
                        "Image Capture, a signed copy of the altered image is "
                        "already in a folder on the device. The team isolates the "
                        "workstation with its endpoint detection tool, exports "
                        "the image, and only then recovers the BIOS. Analysts "
                        "compare the captured image with Dell's release to see "
                        "what was added, which tells them what the attacker "
                        "wanted and where else to look."
                    ),
                    novice=(
                        "When firmware turns out to be bad, the first "
                        "instinct is to write a good copy over it. That "
                        "does fix the machine. It also destroys the only "
                        "copy of whatever the attacker put there. Here "
                        "that copy has already been saved. The failed "
                        "check set off Image Capture, so a signed copy of "
                        "the altered BIOS is sitting in a folder on the "
                        "workstation. The team works in a careful order. "
                        "First it cuts the workstation off from the "
                        "network with its endpoint detection tool. Next "
                        "it exports the saved copy. Only after that does "
                        "it restore the BIOS. Analysts then compare the "
                        "saved copy with the version Dell released, to "
                        "see what was added. What was added tells them "
                        "what the attacker was after and where else they "
                        "should look."
                    ),
                    expert=(
                        "Reflashing restores the machine and destroys the "
                        "only copy of the implant. Image Capture has "
                        "already left a signed copy on the device. Order: "
                        "isolate with the EDR tool, export the image, "
                        "then recover the BIOS. Diffing the capture "
                        "against Dell's release shows what was added, "
                        "hence intent and where else to look."
                    ),
                )
            ),
            (
                L(
                    standard=(
                        "They also pull the BIOS event history. If a protection "
                        "was switched off or the BIOS downgraded in the days "
                        "before, the Indicators of Attack data shows when, and "
                        "that dates the intrusion. The team is careful about what "
                        "the evidence is worth: the capture was made by an agent "
                        "running on a compromised machine, so it supports the "
                        "investigation without settling it. Finding which data "
                        "copies are clean is a separate question, the one the "
                        "DellCyberDetect twin is about."
                    ),
                    novice=(
                        "The team also pulls out the history of changes "
                        "to the BIOS settings. Suppose a protection was "
                        "switched off, or an older BIOS was put back, in "
                        "the days before the failure. The Indicators of "
                        "Attack records show when that happened, and that "
                        "gives a date for the break-in. The team is "
                        "careful about how much the evidence can bear. "
                        "The copy of the BIOS was made by an application "
                        "running on a machine that had already been taken "
                        "over. So it helps the investigation, but it does "
                        "not settle it. Working out which copies of the "
                        "firm's data are still clean is a separate "
                        "question. The DellCyberDetect twin is about that "
                        "one."
                    ),
                    expert=(
                        "They also pull BIOS event history: a disabled "
                        "protection or a downgrade in the preceding days "
                        "dates the intrusion via Indicators of Attack. "
                        "The capture was made by an agent on a "
                        "compromised machine, so it supports the "
                        "investigation without settling it. Which data "
                        "copies are clean is the DellCyberDetect twin's "
                        "question."
                    ),
                )
            ),
        ],
        config=[
            UseCaseItem(
                category_id="image-capture", option_id="capture-on-fail", qty=1,
                rationale="The copy exists before anyone decides to reflash.",
            ),
            UseCaseItem(
                category_id="image-capture", option_id="capture-export", qty=1,
                rationale="Gets the image off the device and to the people who can read it.",
            ),
            UseCaseItem(
                category_id="consoles", option_id="siem", qty=1,
                rationale="Where the fail arrived, and where the BIOS events are searched.",
            ),
            UseCaseItem(
                category_id="consoles", option_id="edr", qty=1,
                rationale="Isolates the workstation from the network while it is examined.",
            ),
            UseCaseItem(
                category_id="indicators-of-attack", option_id="attribute-monitoring", qty=1,
                rationale="Setting changes before the failure help date the intrusion.",
            ),
            UseCaseItem(
                category_id="on-host-protections", option_id="bios-recovery", qty=1,
                rationale="The repair, done last, after the evidence is safe.",
            ),
        ],
        outcomes=[
            Stat(label="Evidence kept", value="1 signed image, retained 200 days (Dell)"),
            Stat(label="Order of work", value="Isolate, export, then recover"),
            Stat(label="History available", value="BIOS settings every 12 hours, kept 200 days (Dell)"),
            Stat(label="Weight of the capture", value="Supporting evidence; taken on the affected host"),
        ],
    ),
    UseCase(
        id="out-of-sight",
        title="Laptops that were out of sight: repair, travel and delivery",
        summary=(
            "Checking a machine at the moments its owner could not watch "
            "it, without waiting for the schedule."
        ),
        narrative=[
            (
                L(
                    standard=(
                        "A research organisation sends staff abroad with laptops, "
                        "ships new machines directly to home addresses, and gets "
                        "machines back from third-party repair. In each case the "
                        "device has been in hands the organisation does not "
                        "control, with time for someone to open it or reflash it."
                    ),
                    novice=(
                        "A research organisation does three things that "
                        "take a laptop out of its sight. It sends staff "
                        "abroad with laptops. It has new machines "
                        "delivered straight to people's homes. And it "
                        "gets machines back from outside repair shops. In "
                        "each case the laptop has been in the hands of "
                        "people the organisation does not control, for "
                        "long enough that someone could have opened it or "
                        "rewritten its firmware."
                    ),
                    expert=(
                        "Laptops travel abroad, ship direct to homes, and "
                        "return from third-party repair. Each time the "
                        "device has been out of the organisation's "
                        "control long enough to be opened or reflashed."
                    ),
                )
            ),
            (
                L(
                    standard=(
                        "Its help desk runs a short script when such a machine "
                        "first reconnects. The script starts an on-demand BIOS "
                        "verification and an Intel ME verification, so the answer "
                        "arrives in minutes, not at the next daily run. For new "
                        "machines it also runs Secured Component Verification, "
                        "which checks the parts found in the PC against the "
                        "record Dell signed at the factory. Both checks have the "
                        "same shape: the device describes itself, and something "
                        "the device cannot rewrite decides whether the "
                        "description is right."
                    ),
                    novice=(
                        "When one of these machines first connects again, "
                        "the help desk runs a short script. The script "
                        "starts a BIOS check straight away, and a check "
                        "of the Intel ME firmware as well. The answer "
                        "comes back in minutes. Without the script it "
                        "would come at the next daily run. For new "
                        "machines the script also runs Secured Component "
                        "Verification, which compares the parts found in "
                        "the PC with the record Dell signed at the "
                        "factory. Both checks work in the same way. The "
                        "device describes itself. Then something the "
                        "device cannot rewrite decides whether the "
                        "description is right."
                    ),
                    expert=(
                        "On first reconnect the help desk scripts an "
                        "on-demand BIOS verification and Intel ME "
                        "verification: minutes, not the next daily run. "
                        "New machines also get Secured Component "
                        "Verification against Dell's factory-signed "
                        "record. Same shape both times: the device "
                        "describes itself, and something it cannot "
                        "rewrite decides."
                    ),
                )
            ),
            (
                L(
                    standard=(
                        "The organisation knows what this does not cover. The "
                        "agent measures from inside Windows, so it reports on the "
                        "firmware as the agent can read it, and Dell does not "
                        "publish how that read is made. For its most exposed "
                        "staff the checks are one control among several. On its "
                        "servers the same question is answered inside the box by "
                        "a separate management chip, as the DellIDRAC and "
                        "DellPowerEdgeR770 twins show; a laptop has to ask "
                        "outside."
                    ),
                    novice=(
                        "The organisation knows what this does not cover. "
                        "The application takes its measurement from "
                        "inside Windows. So what it reports is the "
                        "firmware as the application is able to read it, "
                        "and Dell does not publish how that reading is "
                        "done. For the staff most likely to be targeted, "
                        "these checks are one safeguard among several. "
                        "Servers handle the same question differently. A "
                        "server has a separate management chip inside it "
                        "that does the checking, as the DellIDRAC and "
                        "DellPowerEdgeR770 twins show. A laptop has no "
                        "such chip, so it has to ask someone outside."
                    ),
                    expert=(
                        "The limit is known: the agent measures from "
                        "inside Windows, reports the firmware as it can "
                        "read it, and Dell does not publish how. For the "
                        "most exposed staff it is one control among "
                        "several. Servers answer the question in-box with "
                        "a separate management chip (DellIDRAC, "
                        "DellPowerEdgeR770); a laptop has to ask outside."
                    ),
                )
            ),
        ],
        config=[
            UseCaseItem(
                category_id="bios-verification", option_id="on-demand-check", qty=1,
                rationale="Run when the machine reconnects, not up to a day later.",
            ),
            UseCaseItem(
                category_id="firmware-verification", option_id="intel-me", qty=1,
                rationale="The management engine is as attractive a target as the BIOS.",
            ),
            UseCaseItem(
                category_id="supply-chain", option_id="scv-on-cloud", qty=1,
                rationale="For new and repaired machines: are these the components Dell fitted?",
            ),
            UseCaseItem(
                category_id="on-host-protections", option_id="authenticated-updates", qty=1,
                rationale="Still the first defence; the off-host check covers the case where it was bypassed.",
            ),
            UseCaseItem(
                category_id="posture", option_id="cve-detection", qty=1,
                rationale="A machine away for weeks may be intact and still out of date.",
            ),
            UseCaseItem(
                category_id="deployment", option_id="supported-platforms", qty=1,
                rationale="Confirms each model and BIOS version supports the checks being relied on.",
            ),
        ],
        outcomes=[
            Stat(label="Time to an answer", value="Minutes after reconnecting (illustrative)"),
            Stat(label="Questions asked", value="Is the firmware Dell's? Are the parts Dell's?"),
            Stat(label="Reference held", value="By Dell, off the device, in both checks"),
            Stat(label="Known limit", value="Measurement is taken on the device, in Windows"),
        ],
    ),
]
