"""Use cases for the SafeBIOS twin: sets of capabilities whose category and
option ids must resolve against the catalog (enforced in
``tests/test_catalog.py``). Product facts come from the Dell sources in
``anatomy.py``; the organisations, fleet sizes and outcomes are
representative, not reported customer deployments."""

from __future__ import annotations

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
                "A professional-services firm runs about 4,000 Dell "
                "laptops, most of them outside any office. Its compliance "
                "policy already checks that disks are encrypted and "
                "antivirus is current before a laptop may reach company "
                "data. Every one of those checks is made by software in "
                "Windows, about Windows. None says anything about the "
                "firmware underneath."
            ),
            (
                "The firm adds the Trusted Device application to its "
                "standard image and feeds the result into Microsoft "
                "Intune. Each laptop now measures its BIOS daily and "
                "Dell's cloud returns pass or fail. A fail marks the "
                "device non-compliant, and conditional access stops it "
                "reaching mail and files. This is the device pillar of a "
                "zero-trust design, the subject of the DellFortZero twin, "
                "given a reading from below the operating system."
            ),
            (
                "Two costs appear in the first month. The firm's web "
                "proxy inspects TLS traffic, and the agent pins Dell's "
                "certificate, so verification fails with a network error "
                "until the agent's service is exempted. And some laptops "
                "simply stop reporting. The policy has to decide what "
                "silence means, because an attacker who cannot forge a "
                "pass may settle for blocking the question. The firm "
                "treats seven days without a verdict as non-compliant."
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
                "A manufacturer's security operations centre sees a "
                "Trusted Device fail arrive in its SIEM from an "
                "engineer's workstation. The trace in this twin ends at "
                "that moment. The use case starts there."
            ),
            (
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
            (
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
                "A research organisation sends staff abroad with laptops, "
                "ships new machines directly to home addresses, and gets "
                "machines back from third-party repair. In each case the "
                "device has been in hands the organisation does not "
                "control, with time for someone to open it or reflash it."
            ),
            (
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
            (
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
