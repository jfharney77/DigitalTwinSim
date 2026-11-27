"""Capability catalog for the SafeBIOS twin: backend data, not frontend code.
SafeBIOS is a set of capabilities, not a bill of materials, so the categories
are things the product does (as in the CloudIQ and iDRAC twins). Each maps
onto the map's regions via ``region_ids`` so the UI can light up where it
happens. Copy is written for a technically skilled reader new to the product:
vocabulary (BIOS, UEFI, hash, ME, SIEM, SOC, EDR, TLS) is spelled out on first
use. Facts are from the Dell sources in anatomy.py; where Dell publishes no
detail, the text says so."""

from __future__ import annotations

from .models import CatalogCategory, CatalogOption

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="bios-verification",
        name="Off-host BIOS verification",
        blurb=(
            "The device measures its BIOS; Dell's cloud, holding the "
            "known-good measurement, decides whether it is sound."
        ),
        limits="Needs the Trusted Device app and an HTTPS path to Dell; a point-in-time check on a schedule",
        region_ids=["bios-image", "dtd-agent", "device-edge", "known-good", "verifier"],
        options=[
            CatalogOption(
                id="scheduled-check",
                name="Scheduled verification",
                summary="The agent verifies the BIOS every 24 hours by default.",
                details=(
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
                    "A hash function turns the BIOS image into a "
                    "fixed-length digest that changes completely if any "
                    "byte changes. Dell says Trusted Device 7.2 and later "
                    "use SHA-512 on supported platforms and describes it "
                    "as quantum-resistant, meaning a longer digest that "
                    "known quantum algorithms weaken less. Dell's brief "
                    "notes a compatible BIOS version is required. The "
                    "twin computes a real SHA-512 over its small modelled "
                    "image, so the digests in the trace are not typed in."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="firmware-verification",
        name="Off-host firmware verification",
        blurb=(
            "The same method applied to the other highly privileged "
            "firmware in the machine."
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
            "A failed check keeps a copy of the bad image, so there is "
            "something to examine."
        ),
        limits="Files are signed and kept 200 days; the capture is taken on the affected device",
        region_ids=["image-capture", "bios-image", "dtd-agent"],
        options=[
            CatalogOption(
                id="capture-on-fail",
                name="Capture when verification fails",
                summary="The tampered image is copied from memory to a signed .bv file.",
                details=(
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
            ),
            CatalogOption(
                id="capture-after-recovery",
                name="Capture after BIOS recovery",
                summary="An image the BIOS itself rejected is collected from the EFI partition as a .rcv file.",
                details=(
                    "Dell PCs can recover a corrupt BIOS from a stored "
                    "copy. When that has happened, the guide says the "
                    "agent looks on the EFI partition (the small disk "
                    "partition firmware boots from) for the corrupt or "
                    "tampered image and copies it out as a file ending "
                    ".rcv. Recovery on its own would repair the machine "
                    "and discard what was wrong with it."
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
            "Watching BIOS settings for the changes an attacker makes on "
            "the way in."
        ),
        limits="Settings collected every 12 hours by default; data kept 200 days; review is through the event log",
        region_ids=["event-log", "bios-image", "dtd-agent"],
        options=[
            CatalogOption(
                id="attribute-monitoring",
                name="BIOS attribute monitoring",
                summary="The agent collects BIOS settings and records changes as Windows events.",
                details=(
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
            "The defences built into the machine. They prevent most "
            "attacks, and they report through the firmware they protect."
        ),
        limits="Included with Dell commercial PCs; Dell notes feature names vary by silicon partner",
        region_ids=["self-check", "bios-image"],
        options=[
            CatalogOption(
                id="verified-boot",
                name="Verified and measured boot",
                summary="Each stage of firmware is checked before it runs, and measured into the TPM.",
                details=(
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
            "The agent's other readings of the machine, rolled into one "
            "number an administrator can sort by."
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
                    "A CVE (Common Vulnerabilities and Exposures entry) "
                    "is a publicly catalogued security flaw. Dell's brief "
                    "says the application scans for those affecting the "
                    "device's BIOS and firmware and recommends fixes, "
                    "and describes automatic remediation. This answers a "
                    "different question from verification. Verification "
                    "asks whether the BIOS is the one Dell released; CVE "
                    "detection asks whether the one Dell released has "
                    "known holes."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="consoles",
        name="Fleet consoles and telemetry",
        blurb="Where a result has to arrive for anyone to act on it.",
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
            "Off-host means a network path is part of the security "
            "design, with its own failure mode."
        ),
        limits="HTTPS on port 443 to hosts Dell lists; certificate pinned; no offline verdict",
        region_ids=["device-edge", "dtd-agent"],
        options=[
            CatalogOption(
                id="pinned-https",
                name="Pinned HTTPS on port 443",
                summary="The agent talks to a short list of Dell hosts and accepts only a certificate it already knows.",
                details=(
                    "Dell's guide lists the hosts, among them "
                    "api.delltrusteddevicesecurity.com and "
                    "service.delltrusteddevicesecurity.com, all on port "
                    "443. Certificate pinning means the agent compares "
                    "the server's certificate with one built into the "
                    "application, so a machine in the middle cannot "
                    "answer for Dell even with a certificate the PC "
                    "would otherwise trust. The cost is that TLS "
                    "(transport layer security) inspection proxies and "
                    "traffic shapers break the connection until the "
                    "agent's service is exempted."
                ),
            ),
            CatalogOption(
                id="offline-behaviour",
                name="Behaviour without a connection",
                summary="No connection means a network error, not a pass.",
                details=(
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
            ),
        ],
    ),
    CatalogCategory(
        id="supply-chain",
        name="SafeSupply Chain: component verification",
        blurb=(
            "The same off-host idea applied to hardware: is this still "
            "the machine that left the factory?"
        ),
        limits="A separate Dell offering; availability and purchase terms vary",
        region_ids=["known-good", "verifier", "dtd-agent"],
        options=[
            CatalogOption(
                id="scv-on-cloud",
                name="Secured Component Verification (on cloud)",
                summary="The components found in the PC are checked against a record Dell signed at the factory.",
                details=(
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
            ),
        ],
    ),
    CatalogCategory(
        id="deployment",
        name="Deployment and scope",
        blurb="What it runs on, what it costs, and who has to install it.",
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
