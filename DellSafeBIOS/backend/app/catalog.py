"""Capability catalog for the SafeBIOS twin: backend data, not frontend code.
SafeBIOS is a set of capabilities, not a bill of materials, so the categories
are things the product does (as in the CloudIQ and iDRAC twins). Each maps
onto the map's regions via ``region_ids`` so the UI can light up where it
happens. Copy is written for a technically skilled reader new to the product:
vocabulary (BIOS, UEFI, hash, ME, SIEM, SOC, EDR, TLS) is spelled out on first
use. Facts are from the Dell sources in anatomy.py; where Dell publishes no
detail, the text says so."""

from __future__ import annotations

from twinkit.glossary import term

from .leveling import L
from .models import CatalogCategory, CatalogOption

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="bios-verification",
        name="Off-host BIOS verification",
        blurb=(
            L(
                standard=(
                    "The device measures its BIOS; Dell's cloud, holding the "
                    "known-good measurement, decides whether it is sound."
                ),
                novice=(
                    "The BIOS is the built-in software that starts the "
                    "PC. The PC takes a measurement of its BIOS, a kind "
                    "of digital fingerprint. Dell's cloud holds the "
                    "fingerprint the BIOS ought to have. The cloud "
                    "compares the two and decides whether the BIOS is "
                    "sound. The PC does not get to decide."
                ),
                expert=(
                    "Device measures, Dell's cloud holds the reference "
                    "and decides."
                ),
            )
        ),
        limits="Needs the Trusted Device app and an HTTPS path to Dell; a point-in-time check on a schedule",
        region_ids=["bios-image", "dtd-agent", "device-edge", "known-good", "verifier"],
        options=[
            CatalogOption(
                id="scheduled-check",
                name="Scheduled verification",
                summary="The agent verifies the BIOS every 24 hours by default.",
                details=(
                    L(
                        standard=(
                            "Dell's administrator guide gives 24 hours as the "
                            "default interval, and a support article says a "
                            "security assessment runs 15 minutes after Windows "
                            "starts. Each run measures the BIOS image, sends the "
                            "measurement to Dell's cloud, and records pass or fail "
                            "in the registry, the Windows event log, and the "
                            "application's logs and dashboard. The schedule is "
                            "the feature's honest limit: an alteration made just "
                            "after one check is not seen until the next. That gap "
                            "is the longest stage in this twin's trace."
                        ),
                        novice=(
                            "Dell's administrator guide says the check "
                            "runs every 24 hours unless the setting is "
                            "changed. A support article adds that a "
                            "security assessment runs 15 minutes after "
                            "Windows starts. Each time, the application "
                            "takes a fingerprint of the BIOS, sends it to "
                            "Dell's cloud, and writes down whether it "
                            "passed or failed. It writes that in the "
                            "Windows registry, in the Windows event log, "
                            "and in its own log files and dashboard. The "
                            "timetable is also where the feature is "
                            "honestly limited. If someone alters the BIOS "
                            "just after a check, nobody will know until "
                            "the next check comes round. That wait is the "
                            "longest stage in this twin's trace."
                        ),
                        expert=(
                            "Default interval 24 hours (administrator "
                            "guide); a security assessment runs 15 "
                            "minutes after Windows starts (support "
                            "article). Each run measures, sends, and "
                            "records pass or fail in the registry, event "
                            "log, application logs and dashboard. The "
                            "honest limit: an alteration just after a "
                            "check is unseen until the next. That gap is "
                            "the trace's longest stage."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="on-demand-check",
                name="On-demand verification",
                summary="An administrator runs the check now, from the app or a script.",
                details=(
                    "Through version 6.0 Dell documents a command-line "
                    "executable with a headless mode that sets a return "
                    "code scripts can read: 0 for a passed image, 1 for a "
                    "failed one, 13 for a network error, and others for "
                    "missing privileges or unsupported platforms. From "
                    "version 6.1 Dell says that executable is deprecated "
                    "and verification is part of the Security Score. "
                    "Either way the use is the same: check a machine at "
                    "a moment that matters, such as when it comes back "
                    "from repair or travel, without waiting for the "
                    "schedule."
                ),
            ),
            CatalogOption(
                id="sha512-hash",
                name="SHA-512 measurement",
                summary="Since Trusted Device 7.2 the measurement uses SHA-512 on supported platforms.",
                details=(
                    L(
                        standard=(
                            (
                                "A hash function "
                                + term(
                                    "hash function",
                                    "turns the BIOS image into a "
                                    "fixed-length digest that changes "
                                    "completely if any byte changes",
                                )
                                + ". Dell says Trusted Device 7.2 and "
                                "later use SHA-512 on supported "
                                "platforms and describes it as "
                                "quantum-resistant, meaning a longer "
                                "digest that known quantum algorithms "
                                "weaken less. Dell's brief notes a "
                                "compatible BIOS version is required. "
                                "The twin computes a real SHA-512 over "
                                "its small modelled image, so the "
                                "digests in the trace are not typed in."
                            )
                        ),
                        novice=(
                            "A hash function is a piece of arithmetic "
                            "that turns any file into a short "
                            "fixed-length code, called a digest. Change "
                            "even one byte of the file and the digest "
                            "comes out completely different. That is what "
                            "makes it work as a fingerprint for the BIOS. "
                            "Dell says that from version 7.2, Trusted "
                            "Device uses a hash function called SHA-512 "
                            "on PCs that support it. Dell describes it as "
                            "quantum-resistant. By that it means the "
                            "digest is longer, and the methods known for "
                            "future quantum computers weaken a longer "
                            "digest less. Dell's brief notes that the PC "
                            "needs a BIOS version that works with it. In "
                            "this twin the SHA-512 is really computed "
                            "over the small made-up BIOS. So the digests "
                            "shown in the trace were calculated and not "
                            "typed in by hand."
                        ),
                        expert=(
                            "From Trusted Device 7.2, SHA-512 on "
                            "supported platforms, which Dell calls "
                            "quantum-resistant: a longer digest that "
                            "known quantum algorithms weaken less. A "
                            "compatible BIOS version is required. The "
                            "twin computes real SHA-512 over its modelled "
                            "image; the trace's digests are not typed in."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="firmware-verification",
        name="Off-host firmware verification",
        blurb=(
            L(
                standard=(
                    "The same method applied to the other highly privileged "
                    "firmware in the machine."
                ),
                novice=(
                    "The BIOS is not the only deeply trusted software "
                    "built into a PC. The same method is used to check "
                    "the other pieces of firmware that have that much "
                    "power over the machine."
                ),
                expert=(
                    "The same off-host method for the other highly "
                    "privileged firmware."
                ),
            )
        ),
        limits="Intel ME verification is described for vPro PCs; AMD Security Processor verification for AMD PCs",
        region_ids=["me-firmware", "dtd-agent", "known-good", "verifier"],
        options=[
            CatalogOption(
                id="intel-me",
                name="Intel ME verification",
                summary="ME firmware on the platform is compared with hashes stored off-host.",
                details=(
                    "The Intel Management Engine (ME) is a separate "
                    "microcontroller in the chipset that runs in every "
                    "power state, including when the PC appears off, with "
                    "broad access to the system. Dell's brief says "
                    "Trusted Device verifies it 'by comparing ME firmware "
                    "found on the platform with previously measured "
                    "hashes (stored off-host)'. The guide says the check "
                    "runs after installation, at startup and every 24 "
                    "hours. Without a network path it reports an error."
                ),
            ),
            CatalogOption(
                id="amd-asp",
                name="AMD Security Processor verification",
                summary="On AMD PCs the AMD Security Processor firmware is verified the same way.",
                details=(
                    "The AMD Security Processor (ASP) is AMD's "
                    "counterpart: a dedicated processor inside the chip "
                    "that anchors the platform's boot. Dell's brief says "
                    "Trusted Device provides off-host verification of the "
                    "ASP firmware 'using the same methodology'. Dell "
                    "publishes no more detail than that."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="image-capture",
        name="Image capture for forensics",
        blurb=(
            L(
                standard=(
                    "A failed check keeps a copy of the bad image, so there is "
                    "something to examine."
                ),
                novice=(
                    "When a check fails, a copy of the bad BIOS is saved. "
                    "Experts then have something they can study to find "
                    "out what was done to it."
                ),
                expert=(
                    "A fail preserves the bad image for analysis."
                ),
            )
        ),
        limits="Files are signed and kept 200 days; the capture is taken on the affected device",
        region_ids=["image-capture", "bios-image", "dtd-agent"],
        options=[
            CatalogOption(
                id="capture-on-fail",
                name="Capture when verification fails",
                summary="The tampered image is copied from memory to a signed .bv file.",
                details=(
                    L(
                        standard=(
                            "Dell's guide says that if off-host verification "
                            "fails, the agent copies the corrupt or tampered "
                            "image from memory into a file named for the capture "
                            "time, with the extension .bv, in a folder under "
                            "ProgramData. Dell's support article adds that "
                            "without a response from Dell's cloud the capture is "
                            "not triggered. This is the capture the trace shows. "
                            "Its limit: the copy is made by software on the "
                            "compromised machine."
                        ),
                        novice=(
                            "Dell's guide says what happens when the "
                            "check in the cloud fails. The application "
                            "copies the damaged or altered BIOS out of "
                            "the PC's memory into a file. The file is "
                            "named after the time of the capture, its "
                            "name ends in .bv, and it goes in a folder "
                            "under ProgramData. Dell's support article "
                            "adds a condition: if no answer comes back "
                            "from Dell's cloud, no copy is made. This is "
                            "the capture shown in the trace. It has a "
                            "limit that is worth understanding. The copy "
                            "is made by software running on the very PC "
                            "that has been attacked."
                        ),
                        expert=(
                            "On an off-host fail the agent copies the "
                            "image from memory to a timestamped .bv file "
                            "under ProgramData (Dell's guide). No cloud "
                            "response, no capture (support article). The "
                            "capture in the trace. Limit: the copy is "
                            "made by software on the compromised machine."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="capture-after-recovery",
                name="Capture after BIOS recovery",
                summary="An image the BIOS itself rejected is collected from the EFI partition as a .rcv file.",
                details=(
                    (
                        "Dell PCs can recover a corrupt BIOS from a "
                        "stored copy. When that has happened, the "
                        "guide says the agent looks on the EFI "
                        "partition ("
                        + term(
                            "EFI partition",
                            "the small disk partition firmware boots "
                            "from",
                        )
                        + ") for the corrupt or tampered image and "
                        "copies it out as a file ending .rcv. Recovery "
                        "on its own would repair the machine and "
                        "discard what was wrong with it."
                    )
                ),
            ),
            CatalogOption(
                id="capture-export",
                name="Export for analysis",
                summary="An administrator exports the latest captured image, or all of them.",
                details=(
                    "The guide says administrators can invoke a capture, "
                    "choose where images are stored, and export the most "
                    "recent image or all images. The file then goes to "
                    "whoever does firmware analysis, in-house or at a "
                    "response firm, to be compared with Dell's release. "
                    "Dell's brief describes the purpose as letting a "
                    "security operations centre (SOC) 'inspect what "
                    "changed and why'."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="indicators-of-attack",
        name="BIOS Events and Indicators of Attack",
        blurb=(
            L(
                standard=(
                    "Watching BIOS settings for the changes an attacker makes on "
                    "the way in."
                ),
                novice=(
                    "An attacker who is working toward the firmware often "
                    "changes BIOS settings first. This feature watches "
                    "the settings and flags the kinds of change such an "
                    "attacker makes."
                ),
                expert=(
                    "BIOS settings watched for an attacker's preparatory "
                    "changes."
                ),
            )
        ),
        limits="Settings collected every 12 hours by default; data kept 200 days; review is through the event log",
        region_ids=["event-log", "bios-image", "dtd-agent"],
        options=[
            CatalogOption(
                id="attribute-monitoring",
                name="BIOS attribute monitoring",
                summary="The agent collects BIOS settings and records changes as Windows events.",
                details=(
                    L(
                        standard=(
                            "An attacker preparing a firmware attack often "
                            "changes settings first: turning off a protection, "
                            "enabling a boot source, downgrading the BIOS. Dell's "
                            "guide says the agent collects BIOS attributes after "
                            "installation and every 12 hours by default and "
                            "surfaces them in the Windows Event Viewer. Dell's "
                            "blog calls this an early alert for behaviour-based "
                            "threats and gives a BIOS downgrade as the example. "
                            "It is a different signal from verification: "
                            "verification asks whether the image is intact, this "
                            "asks whether someone has been adjusting the locks."
                        ),
                        novice=(
                            "Before attacking the firmware itself, an "
                            "attacker often changes some BIOS settings to "
                            "prepare the ground. They might switch off a "
                            "protection, allow the PC to start from a "
                            "different device, or put back an older "
                            "version of the BIOS that has known "
                            "weaknesses. Dell's guide says the "
                            "application reads the BIOS settings when it "
                            "is installed and every 12 hours after that "
                            "unless the setting is changed. It shows them "
                            "in the Windows Event Viewer. Dell's blog "
                            "calls this an early warning for threats that "
                            "give themselves away by behaviour, and uses "
                            "a move back to an older BIOS as its example. "
                            "This is a different kind of signal from the "
                            "BIOS check. The BIOS check asks whether the "
                            "BIOS is still in one piece. This asks "
                            "whether somebody has been fiddling with the "
                            "locks."
                        ),
                        expert=(
                            "Attackers often change settings first: "
                            "disabling a protection, enabling a boot "
                            "source, downgrading the BIOS. The agent "
                            "collects BIOS attributes after install and "
                            "every 12 hours by default and surfaces them "
                            "in Event Viewer (Dell's guide); Dell's blog "
                            "calls it an early alert for behaviour-based "
                            "threats. Distinct from verification: not "
                            "whether the image is intact, but whether "
                            "someone has been adjusting the locks."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="siem-review",
                name="Review through a SIEM",
                summary="Dell's recommended workflow is to pull the events into a SIEM for the SOC.",
                details=(
                    "A SIEM (security information and event management "
                    "system) gathers logs from many machines so analysts "
                    "can search and correlate them. Dell's guide "
                    "recommends retrieving the BIOS events with one and "
                    "sharing the results with the security operations "
                    "team to decide on remediation. Dell does not publish "
                    "a scoring model for which changes count as an "
                    "indicator, so judging them is the customer's work."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="on-host-protections",
        name="On-device protections",
        blurb=(
            L(
                standard=(
                    "The defences built into the machine. They prevent most "
                    "attacks, and they report through the firmware they protect."
                ),
                novice=(
                    "These are the defences built into the PC itself. "
                    "They stop most attacks before they succeed. But they "
                    "send their reports through the same firmware they "
                    "are protecting, so firmware that has been taken over "
                    "could alter the report."
                ),
                expert=(
                    "Built-in defences: they prevent most attacks and "
                    "report through the firmware they protect."
                ),
            )
        ),
        limits="Included with Dell commercial PCs; Dell notes feature names vary by silicon partner",
        region_ids=["self-check", "bios-image"],
        options=[
            CatalogOption(
                id="verified-boot",
                name="Verified and measured boot",
                summary="Each stage of firmware is checked before it runs, and measured into the TPM.",
                details=(
                    L(
                        standard=(
                            "Dell's datasheet lists UEFI Secure Boot, "
                            "cryptographically verified boot and TCG measured "
                            "boot. On Intel PCs Dell's blog names Boot Guard: a "
                            "hardware root of trust that verifies the first BIOS "
                            "code the processor runs. Measured boot records a "
                            "hash of each stage in the TPM (Trusted Platform "
                            "Module, a security chip). These catch a great deal. "
                            "They are still checks made inside the machine, and "
                            "their results are read out through software running "
                            "on it. The DellSafeID twin covers a related use of a "
                            "separate chip, for credentials."
                        ),
                        novice=(
                            "Dell's datasheet lists three related "
                            "protections: UEFI Secure Boot, "
                            "cryptographically verified boot, and TCG "
                            "measured boot. The idea they share is a "
                            "chain. Each piece of software that runs "
                            "while the PC starts is checked before it is "
                            "allowed to run. For PCs with Intel "
                            "processors, Dell's blog names Boot Guard, a "
                            "check built into the hardware that verifies "
                            "the very first BIOS code the processor runs. "
                            "Measured boot also keeps a record. It stores "
                            "a fingerprint of each stage in the TPM, the "
                            "Trusted Platform Module, a small security "
                            "chip. These protections catch a great deal. "
                            "But they are still checks made inside the "
                            "PC, and their results are read out by "
                            "software that runs on the PC. The DellSafeID "
                            "twin covers a related idea, a separate chip "
                            "used to keep sign-in details safe."
                        ),
                        expert=(
                            "UEFI Secure Boot, cryptographically verified "
                            "boot and TCG measured boot (datasheet); on "
                            "Intel, Boot Guard as hardware root of trust "
                            "for the first BIOS code (blog). Measured "
                            "boot extends each stage's hash into the TPM. "
                            "They catch a great deal, but they are "
                            "in-machine checks read out by software on "
                            "the machine. See the DellSafeID twin for a "
                            "separate chip used for credentials."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="authenticated-updates",
                name="Authenticated updates",
                summary="The BIOS accepts only updates signed by Dell.",
                details=(
                    "A BIOS update is checked against Dell's signature "
                    "before it is written, so an unsigned or altered "
                    "image is refused. On Intel PCs Dell's blog also "
                    "names BIOS Guard, which narrows what software can "
                    "write or erase the flash chip at all. This is the "
                    "front door, and it is locked. Off-host verification "
                    "exists for the case where someone got in another way."
                ),
            ),
            CatalogOption(
                id="bios-recovery",
                name="BIOS recovery and passwords",
                summary="A corrupt BIOS can be restored from a stored copy; settings can be password-protected.",
                details=(
                    "Dell's datasheet lists Dell BIOS Recovery and BIOS "
                    "passwords. Recovery restores a working image when "
                    "the main one is corrupt, and Dell's support pages "
                    "point to it as the remedy after a failed "
                    "verification. A BIOS administrator password stops "
                    "settings being changed by someone at the keyboard. "
                    "Recovery repairs; it does not explain, which is why "
                    "image capture runs alongside it."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="posture",
        name="Security score and vulnerability detection",
        blurb=(
            L(
                standard=(
                    "The agent's other readings of the machine, rolled into one "
                    "number an administrator can sort by."
                ),
                novice=(
                    "The application also checks other things about how "
                    "well the PC is protected. It adds them up into a "
                    "single number. An administrator can sort PCs by that "
                    "number to see which need attention first."
                ),
                expert=(
                    "The agent's other readings, rolled into one sortable "
                    "score."
                ),
            )
        ),
        limits="CVE scanning needs a network path to Dell; the scoring formula is not published",
        region_ids=["dtd-agent", "windows", "event-log"],
        options=[
            CatalogOption(
                id="security-score",
                name="Security Risk Protection Score",
                summary="A single score from the security tools and settings found on the device.",
                details=(
                    "Dell's guide says the agent scans for security "
                    "solutions and configurations on the device and "
                    "assigns a score for overall risk, so administrators "
                    "can decide which machines to deal with first. From "
                    "version 6.1 BIOS verification reports as part of it. "
                    "Dell does not publish the weighting. A score "
                    "computed on the device is a convenience for "
                    "prioritising, not a second verifier."
                ),
            ),
            CatalogOption(
                id="cve-detection",
                name="CVE detection for BIOS and firmware",
                summary="Flags publicly reported vulnerabilities in the installed BIOS and firmware.",
                details=(
                    L(
                        standard=(
                            (
                                "A CVE (Common Vulnerabilities and "
                                "Exposures entry) is "
                                + term(
                                    "CVE",
                                    "a publicly catalogued security flaw",
                                )
                                + ". Dell's brief says the application "
                                "scans for those affecting the device's "
                                "BIOS and firmware and recommends fixes, "
                                "and describes automatic remediation. "
                                "This answers a different question from "
                                "verification. Verification asks whether "
                                "the BIOS is the one Dell released; CVE "
                                "detection asks whether the one Dell "
                                "released has known holes."
                            )
                        ),
                        novice=(
                            "A CVE is an entry in a public list of known "
                            "security flaws. The letters stand for Common "
                            "Vulnerabilities and Exposures. Dell's brief "
                            "says the application looks for listed flaws "
                            "that affect this PC's BIOS and firmware and "
                            "recommends fixes, and it describes fixing "
                            "them automatically. This answers a different "
                            "question from the BIOS check. The BIOS check "
                            "asks: is this the BIOS that Dell released? "
                            "CVE detection asks: does the BIOS that Dell "
                            "released have known holes in it?"
                        ),
                        expert=(
                            "Scans for CVEs affecting the device's BIOS "
                            "and firmware, recommends fixes, with "
                            "automatic remediation described (Dell's "
                            "brief). A different question from "
                            "verification: not whether this is Dell's "
                            "release, but whether Dell's release has "
                            "known holes."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="consoles",
        name="Fleet consoles and telemetry",
        blurb=L(
            standard=(
                "Where a result has to arrive for anyone to act on it."
            ),
            novice=(
                "A result does no good sitting on the PC. These are the "
                "places it has to reach before a person can do anything "
                "about it."
            ),
            expert=(
                "Where a result must land to be acted on."
            ),
        ),
        limits="Dell notes some integrations apply to selected products and may need a separate purchase",
        region_ids=["fleet-console", "event-log", "device-edge"],
        options=[
            CatalogOption(
                id="intune",
                name="Microsoft Intune",
                summary="Trusted Device results feed Intune device compliance.",
                details=(
                    "Dell publishes a quick-start guide for Intune. Its "
                    "support article describes PowerShell scripts and "
                    "agent configuration that report endpoint compliance, "
                    "and Dell's blog says administrators can see BIOS "
                    "verification, Intel ME verification and component "
                    "verification results there. Tied to conditional "
                    "access, a failed verification can stop a device "
                    "reaching company resources, which is the device "
                    "signal a zero-trust policy wants (see the "
                    "DellFortZero twin)."
                ),
            ),
            CatalogOption(
                id="edr",
                name="CrowdStrike Falcon and Carbon Black",
                summary="Endpoint detection products take Trusted Device telemetry.",
                details=(
                    "EDR (endpoint detection and response) products "
                    "watch behaviour in the operating system and are "
                    "blind beneath it. Dell's support article says "
                    "CrowdStrike uses Trusted Device telemetry to verify "
                    "BIOS image integrity on Dell hosts, and its blog "
                    "lists VMware Carbon Black too. The EDR console "
                    "gains a below-the-OS reading it could not take "
                    "itself."
                ),
            ),
            CatalogOption(
                id="siem",
                name="SIEM by way of Windows events",
                summary="Results are Windows events, so any SIEM that collects those can read them.",
                details=(
                    "Because results are written to the Windows event "
                    "log under a Dell source, a SIEM that already "
                    "collects Windows events needs no special connector. "
                    "Dell's blog names Splunk. Dell documents the event "
                    "identifiers in its support articles; they have "
                    "changed between versions, so check the ones for the "
                    "version deployed."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="connectivity",
        name="Connectivity to Dell's cloud",
        blurb=(
            L(
                standard=(
                    "Off-host means a network path is part of the security "
                    "design, with its own failure mode."
                ),
                novice=(
                    "Off-host means the decision is made somewhere other "
                    "than on the PC. So the network connection between "
                    "the PC and Dell becomes part of the security design. "
                    "Like any connection it can fail, and the design has "
                    "to say what happens then."
                ),
                expert=(
                    "Off-host makes the network path part of the design, "
                    "with its own failure mode."
                ),
            )
        ),
        limits="HTTPS on port 443 to hosts Dell lists; certificate pinned; no offline verdict",
        region_ids=["device-edge", "dtd-agent"],
        options=[
            CatalogOption(
                id="pinned-https",
                name="Pinned HTTPS on port 443",
                summary="The agent talks to a short list of Dell hosts and accepts only a certificate it already knows.",
                details=(
                    L(
                        standard=(
                            (
                                "Dell's guide lists the hosts, among "
                                "them api.delltrusteddevicesecurity.com "
                                "and "
                                "service.delltrusteddevicesecurity.com, "
                                "all on port 443. Certificate pinning "
                                "means "
                                + term(
                                    "certificate pinning",
                                    "the agent compares the server's "
                                    "certificate with one built into the "
                                    "application",
                                )
                                + ", so a machine in the middle cannot "
                                "answer for Dell even with a certificate "
                                "the PC would otherwise trust. The cost "
                                "is that TLS (transport layer security) "
                                "inspection proxies and traffic shapers "
                                "break the connection until the agent's "
                                "service is exempted."
                            )
                        ),
                        novice=(
                            "Dell's guide lists the addresses the "
                            "application talks to. Among them are "
                            "api.delltrusteddevicesecurity.com and "
                            "service.delltrusteddevicesecurity.com, all "
                            "on port 443, the usual port for secure web "
                            "traffic. Certificate pinning works like "
                            "this. A server proves who it is with a "
                            "certificate, a digital identity card. The "
                            "application carries its own copy of Dell's "
                            "certificate and compares the server's "
                            "against it. So a machine that gets in "
                            "between cannot pretend to be Dell. That "
                            "holds even if it shows a certificate the PC "
                            "would normally trust. There is a cost. Some "
                            "company networks use proxies that open "
                            "secure traffic to inspect it, or devices "
                            "that manage traffic flow. TLS, transport "
                            "layer security, is the name of the "
                            "protection they open. These break the "
                            "connection until the application's service "
                            "is made an exception."
                        ),
                        expert=(
                            "Listed hosts (api. and "
                            "service.delltrusteddevicesecurity.com among "
                            "them), all on 443. The agent pins a built-in "
                            "certificate, so a man in the middle cannot "
                            "answer for Dell even with an otherwise "
                            "trusted certificate. Cost: TLS inspection "
                            "proxies and traffic shapers break it until "
                            "the service is exempted."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="offline-behaviour",
                name="Behaviour without a connection",
                summary="No connection means a network error, not a pass.",
                details=(
                    L(
                        standard=(
                            "Dell's support article says that without sufficient "
                            "connectivity BIOS verification reports error 13, "
                            "image capture is not triggered, and the ME and CVE "
                            "scans report an error. The twin's comparison "
                            "function does the same: offline, it returns no "
                            "verdict. A design that fell back to a local pass "
                            "would hand the decision to the device, which is the "
                            "one thing off-host verification refuses to do. An "
                            "administrator should treat a machine that stops "
                            "reporting as a finding in its own right."
                        ),
                        novice=(
                            "Dell's support article says what happens "
                            "when the PC cannot reach Dell well enough. "
                            "The BIOS check reports error 13. No copy of "
                            "the BIOS is captured. The ME check and the "
                            "CVE scan report an error. The comparison "
                            "function in this twin behaves the same way: "
                            "with no connection it gives no verdict at "
                            "all. Think about the other choice. If the "
                            "design gave up and passed the PC locally "
                            "whenever the network was down, the decision "
                            "would be back in the hands of the PC. That "
                            "is the one thing checking from outside "
                            "refuses to allow. So an administrator should "
                            "treat a PC that stops reporting as something "
                            "to investigate in its own right."
                        ),
                        expert=(
                            "Without connectivity: BIOS verification "
                            "error 13, no image capture, ME and CVE scans "
                            "error (support article). The twin's "
                            "comparison likewise returns no verdict "
                            "offline. A local-pass fallback would hand "
                            "the decision to the device, the one thing "
                            "off-host verification refuses. Treat a "
                            "machine that stops reporting as a finding."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="supply-chain",
        name="SafeSupply Chain: component verification",
        blurb=(
            L(
                standard=(
                    "The same off-host idea applied to hardware: is this still "
                    "the machine that left the factory?"
                ),
                novice=(
                    "The same idea of checking from outside is applied "
                    "here to the physical parts. The question is whether "
                    "this is still the same PC, with the same parts, that "
                    "left the factory."
                ),
                expert=(
                    "The off-host idea applied to hardware: is it still "
                    "the machine that left the factory?"
                ),
            )
        ),
        limits="A separate Dell offering; availability and purchase terms vary",
        region_ids=["known-good", "verifier", "dtd-agent"],
        options=[
            CatalogOption(
                id="scv-on-cloud",
                name="Secured Component Verification (on cloud)",
                summary="The components found in the PC are checked against a record Dell signed at the factory.",
                details=(
                    L(
                        standard=(
                            "Dell's guide describes Secured Component "
                            "Verification on Cloud as verifying that the "
                            "components installed in a Dell computer match the "
                            "original factory configuration. Dell's technical "
                            "advisories describe an off-host certificate of "
                            "component identifiers signed by Dell at assembly. "
                            "The pattern is the one this twin draws: the "
                            "reference is made at the source and held where the "
                            "device cannot rewrite it. Dell's SafeSupply Chain "
                            "name also covers physical measures such as "
                            "tamper-evident packaging, which this twin did not "
                            "verify in detail and does not model."
                        ),
                        novice=(
                            "Dell's guide describes Secured Component "
                            "Verification on Cloud as checking that the "
                            "parts fitted in a Dell computer match what "
                            "the factory put in. Dell's technical "
                            "advisories explain the means. When the PC is "
                            "put together, Dell signs a certificate "
                            "listing the identity of each part, and that "
                            "certificate is kept away from the PC. The "
                            "pattern is the same one this twin draws for "
                            "the BIOS. The reference is made at the "
                            "source, and it is kept where the device "
                            "cannot rewrite it. Dell's SafeSupply Chain "
                            "name also covers physical measures, such as "
                            "packaging that shows if it has been opened. "
                            "This twin did not check those in detail and "
                            "does not model them."
                        ),
                        expert=(
                            "Verifies installed components against the "
                            "factory configuration (Dell's guide) using "
                            "an off-host certificate of component "
                            "identifiers signed by Dell at assembly "
                            "(technical advisories). The twin's pattern: "
                            "reference made at source, held where the "
                            "device cannot rewrite it. SafeSupply Chain's "
                            "physical measures, such as tamper-evident "
                            "packaging, are not verified or modelled "
                            "here."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="deployment",
        name="Deployment and scope",
        blurb=L(
            standard=(
                "What it runs on, what it costs, and who has to install it."
            ),
            novice=(
                "Practical matters: which PCs it works on, what it costs, "
                "and who has to install it."
            ),
            expert=(
                "Platforms, cost, installation."
            ),
        ),
        limits="Dell commercial PCs with Intel or AMD processors; Windows 11; local administrator rights",
        region_ids=["dtd-agent", "windows"],
        options=[
            CatalogOption(
                id="free-download",
                name="Trusted Device as a free download",
                summary="SafeBIOS is included with the PC; the app that surfaces it is free and may need installing.",
                details=(
                    "Dell's datasheet says SafeBIOS is included in the "
                    "cost of all Dell commercial PCs and that the "
                    "Trusted Device application must be enabled to get "
                    "the telemetry. The application is a free download "
                    "from Dell's support site. An organisation that "
                    "deploys its own Windows image has to add it to that "
                    "image or push it afterwards; until it is installed "
                    "there is no off-host verification, only the "
                    "on-device protections."
                ),
            ),
            CatalogOption(
                id="supported-platforms",
                name="Supported platforms",
                summary="Latitude, OptiPlex, Precision, Dell Pro and Dell Pro Max, on Windows 11.",
                details=(
                    "Dell's support article lists Dell Pro and Dell Pro "
                    "Max desktops and laptops, Latitude, OptiPlex, "
                    "Precision and XPS as affected platforms, describes "
                    "support as all Dell commercial computers with Intel "
                    "or AMD processors, and gives Windows 11 as the "
                    "operating system. Individual features depend on "
                    "the platform and BIOS version; Dell's datasheet "
                    "says not all features are available on all PCs. A "
                    "thin client that keeps nothing local, as in the "
                    "DellThinClient twin, still has firmware worth "
                    "checking."
                ),
            ),
        ],
    ),
]
