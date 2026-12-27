"""Map data for the Dell SafeBIOS twin: who takes part in deciding whether a
PC's firmware can be trusted, and where each of them sits.

Like the other twins, the layout is *data*, not code: regions placed in a
normalized coordinate space the frontend renders as SVG. It is not a picture
of a laptop. It is a map of a decision, on a 100 x 60 canvas, read left to
right.

The device is the left half. Its operating-system layer is on top (Windows,
the Dell Trusted Device application, the place results are written, the
folder captured images go to) and its firmware layer is underneath (the BIOS
image, the firmware's own checks, the management-engine firmware). One tall
strip marks the edge of the device. To the right of it, off the device, are
the known-good measurements Dell holds, the comparison Dell's cloud runs, and
the customer's fleet console.

The geometry lessons, all pinned by tests: the firmware sits below the
operating system; the firmware's own check is in the same row as the image it
judges; the reference and the verifier are strictly on the far side of the
device's edge; and nothing crosses from one side to the other except through
that edge.
"""

from __future__ import annotations

from twinkit.glossary import term

from .leveling import L
from .models import Photo, SourceLink, Stat, TrustMap, TrustRegion

# The only shipped visual is a self-contained schematic drawn for this
# project, not a Dell product image, with an honest credit line.
MAP_ILLO = Photo(
    url="/safebios-offhost.svg",
    caption=(
        "Off-host verification, schematically: the device measures its "
        "firmware, and the comparison with the known-good measurement happens "
        "in Dell's cloud."
    ),
    credit="Schematic illustration by this project, not a Dell product image",
)

ANATOMY = TrustMap(
    id="safebios",
    name="Dell SafeBIOS · off-host BIOS verification with Dell Trusted Device",
    vendor="Dell",
    form_factor="Firmware protections built into Dell commercial PCs, plus a Windows application",
    generation="Dell Trusted Device 8.1 (the guide version read for this twin)",
    year=2026,
    width=100,
    height=60,
    overview=L(
        novice=(
            "Every computer has a small program stored on a chip on its main "
            "board that runs before anything else when you press the power "
            "button. It is called the BIOS, or firmware. It wakes the "
            "hardware and then starts Windows. Because it runs first and "
            "sits underneath Windows, antivirus programs cannot see into it, "
            "and software hidden there survives a reinstall of Windows. That "
            "makes it a prize for an attacker. Dell SafeBIOS is the name for "
            "what Dell does about this on its business PCs. Part of it is "
            "built into the machine: the BIOS only accepts updates signed by "
            "Dell, and it checks itself as it starts. But there is a "
            "weakness in any check a program runs on itself. If the program "
            "has been altered, so might the check. So SafeBIOS adds a second "
            "opinion from outside. A free Dell program on the PC, called "
            "Trusted Device, takes a fingerprint of the BIOS and sends it to "
            "Dell over the internet. Dell keeps the correct fingerprint for "
            "every BIOS version it has released, compares the two, and sends "
            "back pass or fail. On this map the PC is on the left, with its "
            "firmware drawn underneath Windows. Dell's records and the "
            "comparison are on the right. The strip between them is the edge "
            "of the PC."
        ),
        plain=(
            "The BIOS is the firmware a PC runs before its operating system. "
            "It sits below Windows, so tools running in Windows have little "
            "view of it, and malicious code placed there survives a reinstall. "
            "Dell SafeBIOS is Dell's set of protections for it on commercial "
            "PCs. Some are on the machine: signed updates, checks during "
            "boot, a recovery copy. The one this twin is about is not. The "
            "Dell Trusted Device application, a free Windows program, "
            "measures the BIOS image by hashing it and sends the result to "
            "Dell's cloud, where it is compared with a known-good "
            "measurement Dell stores for that BIOS. The answer comes back as "
            "pass or fail. Dell calls this off-host verification. The reason "
            "to do it off the machine is that firmware which has been "
            "altered can also alter what it reports about itself. The map "
            "shows the device on the left, firmware below the operating "
            "system, and on the right the reference, the comparison and the "
            "fleet console that hears the result."
        ),
        standard=(
            "Dell SafeBIOS is the name Dell gives to its BIOS and firmware "
            "protections on commercial PCs. Dell's datasheet lists the "
            "on-device ones: UEFI Secure Boot, cryptographically verified "
            "boot, authenticated updates, BIOS passwords, TCG measured boot "
            "and BIOS recovery. Each of those is the firmware, or silicon "
            "beneath it, checking firmware, and each reports through the "
            "machine it protects. The feature Dell describes as unique is "
            "different in kind. The Dell Trusted Device application, a free "
            "Windows agent, measures the BIOS image and sends the "
            "measurement to Dell's cloud over HTTPS, where it is compared "
            "against known-good measurements Dell holds for that BIOS. Dell "
            "calls this off-host verification, and its solution brief gives "
            "the reason: the validation is done outside the device 'instead "
            "of relying only on local copies'. The map draws that split. The "
            "device is on the left, with its firmware (the BIOS image, its "
            "own checks, the Intel ME firmware) below its operating-system "
            "layer (Windows, the agent, the result record, the captured-image "
            "folder). The reference and the comparison are on the right, "
            "past the one strip that marks the device's edge, beside the "
            "customer's fleet console. One limit belongs here and not in a "
            "footnote: the measurement is still taken on the device, by "
            "software running above the firmware it measures. What moves off "
            "the host is the reference and the decision."
        ),
        technical=(
            "SafeBIOS: on-host protections (UEFI Secure Boot, verified boot, "
            "authenticated updates, BIOS passwords, TCG measured boot, BIOS "
            "recovery, per Dell's datasheet) plus off-host verification by "
            "the Dell Trusted Device (DTD) agent. DTD hashes the BIOS image "
            "(SHA-512 on supported platforms since 7.2), sends the "
            "measurement over HTTPS 443 with certificate pinning, and Dell's "
            "cloud compares it with stored known-good measurements. Default "
            "interval 24 h. Results go to the registry, the Windows event "
            "log, DTD logs and its dashboard. Map: device left (OS layer "
            "over firmware layer), device edge, then reference, verifier "
            "and fleet console. The reference and the decision are off-host; "
            "the measurement is taken in-OS on the host."
        ),
        expert=(
            "SafeBIOS = on-host firmware protections + DTD off-host BIOS "
            "verification: in-OS agent hashes the image, Dell cloud compares "
            "against stored known-good, 24 h default. Reference and verdict "
            "off-host; measurement on-host."
        ),
    ),
    regions=[
        TrustRegion(
            id="windows",
            kind="os",
            label="Windows",
            x=2, y=3, w=48, h=7,
            description=(
                L(
                    standard=(
                        "The operating system. Dell's support article lists Windows "
                        "11 for the Trusted Device application. Antivirus and "
                        "endpoint detection tools run here, which is why firmware "
                        "is an attractive place to hide: it runs before Windows "
                        "and underneath it. Dell's datasheet describes BIOS malware "
                        "as able to 'lurk below the OS' and evade those tools. "
                        "Everything in this row and the row beneath it runs on top "
                        "of the firmware drawn at the bottom of the device."
                    ),
                    novice=(
                        "This is the operating system, the software that "
                        "runs the PC and all its programs. Dell's support "
                        "article lists Windows 11 for the Trusted Device "
                        "application. Antivirus programs and other "
                        "security tools run here too. That is exactly why "
                        "an attacker likes to hide in firmware, the "
                        "built-in software that starts the PC. Firmware "
                        "runs before Windows starts and sits underneath "
                        "it, where tools inside Windows cannot look. "
                        "Dell's datasheet says malware in the BIOS can "
                        "'lurk below the OS' and slip past those tools. "
                        "On the map, everything in this row and in the "
                        "row below it runs on top of the firmware drawn "
                        "at the bottom of the device."
                    ),
                    expert=(
                        "The OS; Windows 11 per Dell for the Trusted "
                        "Device application. AV and EDR run here, which "
                        "is why firmware, which runs before and beneath "
                        "Windows, is attractive: BIOS malware can 'lurk "
                        "below the OS' (Dell's datasheet). This row and "
                        "the next both run on the firmware at the bottom."
                    ),
                )
            ),
        ),
        TrustRegion(
            id="dtd-agent",
            kind="agent",
            label="Trusted Device app",
            x=2, y=13, w=17, h=13,
            description=(
                L(
                    standard=(
                        "The Dell Trusted Device application (Dell also writes DTD), "
                        "formerly called Dell BIOS Verification. It is a free "
                        "download, also factory-installed on some machines, for Dell "
                        "commercial PCs with Intel or AMD processors. It runs as a "
                        "Windows service. For BIOS verification it measures the BIOS "
                        "image, sends the measurement to Dell's cloud, and writes "
                        "down the answer; by default it does so every 24 hours. It "
                        "decides nothing. It is the part of the system that an "
                        "attacker with control of the firmware is best placed to "
                        "interfere with, because it runs above that firmware, and "
                        "Dell does not publish how the agent reads the image."
                    ),
                    novice=(
                        "The Dell Trusted Device application, which Dell "
                        "also shortens to DTD, used to be called Dell "
                        "BIOS Verification. It costs nothing to download, "
                        "and some PCs come with it already installed. It "
                        "is for Dell's business PCs with Intel or AMD "
                        "processors. It runs quietly in the background as "
                        "a Windows service. Its part in checking the BIOS "
                        "is small and exact. It takes a measurement of "
                        "the BIOS, which is a kind of digital "
                        "fingerprint. It sends that measurement to Dell's "
                        "cloud. Then it writes down the answer that comes "
                        "back. Unless the setting is changed it does this "
                        "every 24 hours. It makes no decision of its own. "
                        "Keep one weakness in mind. The application runs "
                        "on top of the firmware it is measuring. So an "
                        "attacker who controls the firmware is in the "
                        "best possible position to interfere with it. "
                        "Dell does not publish how the application reads "
                        "the BIOS."
                    ),
                    expert=(
                        "Dell Trusted Device (DTD, formerly Dell BIOS "
                        "Verification): free, sometimes "
                        "factory-installed, for Dell commercial PCs on "
                        "Intel or AMD, running as a Windows service. It "
                        "measures the BIOS image, sends the measurement "
                        "to Dell's cloud and records the answer, every 24 "
                        "hours by default. It decides nothing. It runs "
                        "above the firmware it measures, so it is the "
                        "part best placed for interference, and Dell does "
                        "not publish how it reads the image."
                    ),
                )
            ),
        ),
        TrustRegion(
            id="event-log",
            kind="record",
            label="Result record",
            x=21, y=13, w=13, h=13,
            description=(
                L(
                    standard=(
                        "Where a verification result lands on the device. Dell's "
                        "administrator guide lists the Windows registry, the Windows "
                        "Event Viewer (under Applications and Services Logs, Dell), "
                        "the application's own logs and its dashboard. The same log "
                        "carries BIOS Events and Indicators of Attack: the agent "
                        "collects BIOS settings after installation and every 12 "
                        "hours by default, and a change to a setting an attacker "
                        "would want changed shows up as an event. Fleet tools read "
                        "the result from here."
                    ),
                    novice=(
                        "This is where the result of a check is written "
                        "down on the PC. Dell's administrator guide lists "
                        "four places: the Windows registry, the Windows "
                        "Event Viewer (under Applications and Services "
                        "Logs, then Dell), the application's own log "
                        "files, and its dashboard screen. The same log "
                        "also holds what Dell calls BIOS Events and "
                        "Indicators of Attack. The application reads the "
                        "BIOS settings when it is first installed and "
                        "then every 12 hours unless the setting is "
                        "changed. If a setting changes that an attacker "
                        "would want to change, that shows up as an entry "
                        "in the log. The tools a company uses to watch "
                        "all its PCs read the result from here."
                    ),
                    expert=(
                        "Where a result lands: registry, Windows Event "
                        "Viewer (Applications and Services Logs, Dell), "
                        "the application's logs and dashboard (Dell's "
                        "administrator guide). Also BIOS Events and "
                        "Indicators of Attack: attributes collected after "
                        "install and every 12 hours by default, with "
                        "suspicious changes raised as events. Fleet tools "
                        "read from here."
                    ),
                )
            ),
        ),
        TrustRegion(
            id="image-capture",
            kind="capture",
            label="Captured image",
            x=36, y=13, w=14, h=13,
            description=(
                L(
                    standard=(
                        "The folder a BIOS image is saved to for forensic analysis. "
                        "Dell's guide describes two sources. When off-host "
                        "verification fails, the agent copies the corrupt or "
                        "tampered image from memory to a file ending .bv. When the "
                        "BIOS's own recovery has run, the agent finds the bad image "
                        "on the EFI partition and copies it to a file ending .rcv. "
                        "Each file is signed, kept under ProgramData, and retained "
                        "for 200 days. An administrator can export the latest image "
                        "or all of them. Without this, a failed check would be a "
                        "result with nothing to examine."
                    ),
                    novice=(
                        "When a BIOS turns out to be bad, a copy of it is "
                        "saved in this folder so that experts can study "
                        "it. Dell's guide describes two ways a copy gets "
                        "here. In the first, the check made in Dell's "
                        "cloud fails, and the application copies the "
                        "damaged or altered BIOS out of memory into a "
                        "file whose name ends in .bv. In the second, the "
                        "BIOS has already repaired itself from a spare "
                        "copy. The application then finds the bad BIOS on "
                        "the EFI partition, the small part of the disk "
                        "the firmware starts from, and copies it into a "
                        "file ending in .rcv. Each file is signed so that "
                        "changes to it can be detected, stored under the "
                        "ProgramData folder, and kept for 200 days. An "
                        "administrator can export the newest copy or all "
                        "of them. Without this folder, a failed check "
                        "would be a result with nothing behind it to look "
                        "at."
                    ),
                    expert=(
                        "Forensic image store. On an off-host failure the "
                        "agent copies the image from memory to a .bv "
                        "file; after BIOS recovery it copies the bad "
                        "image from the EFI partition to a .rcv file. "
                        "Signed, under ProgramData, retained 200 days, "
                        "exportable singly or in full. Without it a fail "
                        "has nothing to examine."
                    ),
                )
            ),
        ),
        TrustRegion(
            id="bios-image",
            kind="firmware",
            label="BIOS image",
            x=2, y=34, w=24, h=22,
            description=(
                L(
                    standard=(
                        "The firmware image in the flash chip on the system board: "
                        "the code the processor runs first. Its modern form is UEFI "
                        "(Unified Extensible Firmware Interface); Dell and most "
                        "people still say BIOS. This is the thing being judged. "
                        "Dell signs every release, and an update that is not signed "
                        "by Dell is refused. The twin models the image as a handful "
                        "of named blocks so that it can be hashed, altered and "
                        "hashed again; the block names and sizes are illustrative."
                    ),
                    novice=(
                        "This is the firmware itself, stored in a flash "
                        "memory chip on the PC's main board. It is the "
                        "very first code the processor runs when the PC "
                        "is switched on. Its modern form is called UEFI, "
                        "for Unified Extensible Firmware Interface, but "
                        "Dell and most people still call it the BIOS. "
                        "This is the thing being judged in this twin. "
                        "Dell puts a digital signature on every version "
                        "it releases, and the PC refuses any update that "
                        "does not carry Dell's signature. To make the "
                        "idea visible, the twin treats the BIOS as a "
                        "handful of named blocks. That way it can take a "
                        "fingerprint of them, change one, and take the "
                        "fingerprint again. The names and sizes of the "
                        "blocks are made up for the example."
                    ),
                    expert=(
                        "The firmware image in system-board flash: UEFI, "
                        "still called BIOS. The thing being judged. Every "
                        "release is Dell-signed and unsigned updates are "
                        "refused. Modelled as a few named blocks so it "
                        "can be hashed, altered and rehashed; block names "
                        "and sizes are illustrative."
                    ),
                )
            ),
        ),
        TrustRegion(
            id="self-check",
            kind="selfcheck",
            label="Own checks",
            x=28, y=34, w=10, h=22,
            description=(
                L(
                    standard=(
                        "The protections that run on the device itself, and the "
                        "status they report. Dell's datasheet lists UEFI Secure "
                        "Boot, cryptographically verified boot, authenticated "
                        "updates, BIOS passwords, TCG measured boot and BIOS "
                        "recovery; on Intel machines Dell's blog names Boot Guard, "
                        "a hardware root of trust that verifies the first BIOS code, "
                        "and BIOS Guard, which hardens the flash update path. These "
                        "are real defences and they stop most attacks. They are "
                        "drawn in the same row as the image because that is where "
                        "they live: what they report is produced by, or passes "
                        "through, the firmware being reported on."
                    ),
                    novice=(
                        "These are the protections that run on the PC "
                        "itself, together with the report they give about "
                        "how things stand. Dell's datasheet lists them. "
                        "UEFI Secure Boot and cryptographically verified "
                        "boot check each piece of start-up software "
                        "before letting it run. Authenticated updates "
                        "accept only updates signed by Dell. BIOS "
                        "passwords stop settings being changed. TCG "
                        "measured boot keeps a record of what was "
                        "started. BIOS recovery restores a damaged BIOS. "
                        "For PCs with Intel processors, Dell's blog names "
                        "two more. Boot Guard is a check built into the "
                        "hardware that verifies the first BIOS code to "
                        "run. BIOS Guard makes it harder to write to the "
                        "flash chip. These are real defences, and they "
                        "stop most attacks. They are drawn in the same "
                        "row as the BIOS because that is where they live. "
                        "Whatever they report is either produced by the "
                        "firmware they are reporting on, or has to pass "
                        "through it."
                    ),
                    expert=(
                        "On-device protections and their status: UEFI "
                        "Secure Boot, cryptographically verified boot, "
                        "authenticated updates, BIOS passwords, TCG "
                        "measured boot, BIOS recovery (Dell's datasheet); "
                        "on Intel, Boot Guard and BIOS Guard (Dell's "
                        "blog). Real defences that stop most attacks. "
                        "Same row as the image because their report is "
                        "produced by, or passes through, the firmware "
                        "reported on."
                    ),
                )
            ),
        ),
        TrustRegion(
            id="me-firmware",
            kind="me",
            label="ME firmware",
            x=40, y=34, w=10, h=22,
            description=(
                L(
                    standard=(
                        "The Intel Management Engine (ME) firmware: code for a "
                        "separate microcontroller in the chipset that runs in every "
                        "power state with broad privileges. Trusted Device verifies "
                        "it the same way as the BIOS: Dell's brief says it compares "
                        "'ME firmware found on the platform with previously measured "
                        "hashes (stored off-host)'. The guide says this runs after "
                        "installation, at startup and every 24 hours. On AMD "
                        "machines Dell describes the same off-host check for the "
                        "AMD Security Processor firmware."
                    ),
                    novice=(
                        (
                            "The Intel Management Engine, or ME, is a "
                            "separate small computer inside the PC's "
                            "chipset. It runs whenever the PC has "
                            "power, in every power state, and it has "
                            "wide access to the rest of the machine. "
                            "It has firmware of its own, and that is "
                            "what this block is. Trusted Device checks "
                            "it in the same way it checks the BIOS. "
                            "Dell's brief says it compares 'ME "
                            "firmware found on the platform with "
                            "previously measured hashes (stored "
                            "off-host)'. A hash is a digital "
                            "fingerprint, and off-host means "
                            + term(
                                "off-host",
                                "kept somewhere other than on the PC",
                            )
                            + ". The guide says this check runs after "
                            "the application is installed, each time "
                            "the PC starts, and every 24 hours. On PCs "
                            "with AMD processors, Dell describes the "
                            "same kind of check for the firmware of "
                            "the AMD Security Processor."
                        )
                    ),
                    expert=(
                        "Intel ME firmware: a chipset microcontroller "
                        "running in every power state with broad "
                        "privileges. Verified like the BIOS, 'with "
                        "previously measured hashes (stored off-host)' "
                        "per Dell's brief, after installation, at startup "
                        "and every 24 hours. On AMD the same off-host "
                        "check covers the AMD Security Processor "
                        "firmware."
                    ),
                )
            ),
        ),
        TrustRegion(
            id="device-edge",
            kind="link",
            label="Device edge",
            x=55, y=3, w=5, h=53,
            description=(
                L(
                    standard=(
                        "The edge of the device. Everything that leaves the machine "
                        "crosses it. The agent reaches Dell's cloud over HTTPS on "
                        "port 443, to hosts Dell lists in its guide such as "
                        "api.delltrusteddevicesecurity.com, and it uses certificate "
                        "pinning: it only accepts a certificate it already knows, "
                        "so a proxy that inspects TLS traffic breaks the connection "
                        "unless the agent is exempted. Without a connection there "
                        "is no verdict. Dell documents a network error result "
                        "(code 13) and says image capture is not triggered. The "
                        "result reaches the customer's console across this edge "
                        "too, by whatever channel the fleet's management tool uses."
                    ),
                    novice=(
                        "This line is the edge of the PC. Anything that "
                        "leaves the machine crosses it. The application "
                        "reaches Dell's cloud over HTTPS, the secure "
                        "connection web browsers use, on port 443. It "
                        "talks only to addresses that Dell lists in its "
                        "guide, such as "
                        "api.delltrusteddevicesecurity.com. It also uses "
                        "certificate pinning. That means it will accept "
                        "only the one digital identity card, called a "
                        "certificate, that it already knows to be Dell's. "
                        "Some companies run a proxy that opens up secure "
                        "traffic to inspect it. Such a proxy shows a "
                        "different certificate, so the connection breaks "
                        "unless the application is made an exception. "
                        "With no connection there is no verdict at all. "
                        "Dell documents a network error result, code 13, "
                        "and says that in that case no copy of the BIOS "
                        "is captured. The result also has to cross this "
                        "edge to reach the company's own console, by "
                        "whatever route the company's management tool "
                        "uses."
                    ),
                    expert=(
                        "The device boundary. The agent reaches Dell's "
                        "cloud over HTTPS on 443 to listed hosts such as "
                        "api.delltrusteddevicesecurity.com, with "
                        "certificate pinning, so TLS-inspecting proxies "
                        "break it unless exempted. No connection, no "
                        "verdict: network error (code 13) and no image "
                        "capture. The result also crosses here to the "
                        "customer's console via the fleet tool's own "
                        "channel."
                    ),
                )
            ),
        ),
        TrustRegion(
            id="known-good",
            kind="reference",
            label="Known-good measurements",
            x=65, y=3, w=33, h=15,
            description=(
                L(
                    standard=(
                        "The reference. Dell's solution brief describes the "
                        "application checking a BIOS against known-good "
                        "measurements stored in Dell's cloud. Dell builds "
                        "every BIOS release, so it can measure each one at the "
                        "source. This is the piece that is deliberately not on the "
                        "device: a reference stored on the machine could be "
                        "rewritten by whoever rewrote the firmware. Dell does not "
                        "publish how the store is organised or protected."
                    ),
                    novice=(
                        "This is the reference, the correct answer that "
                        "every PC's measurement is compared with. Dell's "
                        "solution brief says the application checks a "
                        "BIOS against known-good measurements stored in "
                        "Dell's cloud. Dell builds every version of the "
                        "BIOS itself, so it can take the fingerprint of "
                        "each one right where it is made. The important "
                        "thing is where the reference is kept: it is "
                        "deliberately not on the PC. If it were stored on "
                        "the PC, whoever rewrote the firmware could "
                        "rewrite the reference to match. Dell does not "
                        "publish how this store is organised or how it is "
                        "protected."
                    ),
                    expert=(
                        "The reference: known-good measurements in Dell's "
                        "cloud (Dell's solution brief), taken at the "
                        "source since Dell builds every release. "
                        "Deliberately off the device, where whoever "
                        "rewrote the firmware could rewrite a local "
                        "reference. Its organisation and protection are "
                        "unpublished."
                    ),
                )
            ),
        ),
        TrustRegion(
            id="verifier",
            kind="verifier",
            label="Off-host comparison",
            x=65, y=22, w=33, h=13,
            description=(
                L(
                    standard=(
                        "The comparison, run in Dell's cloud: the measurement the "
                        "device sent against the known-good measurement for that "
                        "BIOS. Equal is a pass, different is a fail. The verdict is "
                        "decided here and nowhere else, which is the twin's one "
                        "idea. Dell's documented return codes include one for a "
                        "verification result that has itself been tampered with, "
                        "which implies the result is protected on its way back; "
                        "Dell does not describe the mechanism."
                    ),
                    novice=(
                        "This is where the comparison is made, in Dell's "
                        "cloud. The measurement the PC sent is set beside "
                        "the known-good measurement for that version of "
                        "the BIOS. If the two are equal, the PC passes. "
                        "If they differ, it fails. The verdict is decided "
                        "here and nowhere else. That is the single idea "
                        "this twin exists to show. The list of result "
                        "codes Dell documents includes one meaning that "
                        "the result itself was tampered with. That "
                        "suggests the result is protected in some way on "
                        "its trip back to the PC. Dell does not describe "
                        "how."
                    ),
                    expert=(
                        "The comparison, in Dell's cloud: device "
                        "measurement against known-good for that BIOS. "
                        "Equal passes, different fails. Decided here and "
                        "nowhere else, the twin's one idea. A documented "
                        "return code for a tampered verification result "
                        "implies the result is protected in transit; "
                        "mechanism undescribed."
                    ),
                )
            ),
        ),
        TrustRegion(
            id="fleet-console",
            kind="console",
            label="Fleet console",
            x=65, y=41, w=33, h=15,
            description=(
                L(
                    standard=(
                        "The customer's own tools, where a person finds out. Dell "
                        "names Microsoft Intune, where Trusted Device results feed "
                        "device compliance; CrowdStrike Falcon and Carbon Black, "
                        "which take its telemetry; and SIEM (security information "
                        "and event management) products such as Splunk, which read "
                        "the Windows events. A failed verification is only useful "
                        "if it reaches someone who can isolate the machine and "
                        "ask for the captured image."
                    ),
                    novice=(
                        "These are the customer's own tools, and this is "
                        "where a human being finally finds out. Dell "
                        "names several. In Microsoft Intune, Trusted "
                        "Device results count toward whether a PC is "
                        "judged to meet the company's rules. CrowdStrike "
                        "Falcon and Carbon Black, two security products, "
                        "take in its readings. And SIEM products such as "
                        "Splunk read the entries in the Windows log. SIEM "
                        "stands for security information and event "
                        "management, a system that gathers warnings in "
                        "one place. A failed check is only worth "
                        "something if it reaches a person who can cut the "
                        "PC off from the network and ask for the saved "
                        "copy of the BIOS."
                    ),
                    expert=(
                        "The customer's tooling, where a person finds "
                        "out: Intune (device compliance), CrowdStrike "
                        "Falcon and Carbon Black (telemetry), SIEMs such "
                        "as Splunk (Windows events). A fail matters only "
                        "if it reaches someone who can isolate the "
                        "machine and request the captured image."
                    ),
                )
            ),
        ),
    ],
    stats=[
        Stat(label="What is compared", value="A measurement (hash) of the device's BIOS image against known-good measurements for that BIOS"),
        Stat(label="Where the reference lives", value="Dell's cloud, not the device (Dell)"),
        Stat(label="Who takes the measurement", value="The Trusted Device agent, in Windows, on the device"),
        Stat(label="Hash", value="SHA-512 on supported platforms since Trusted Device 7.2 (Dell)"),
        Stat(label="Default schedule", value="BIOS verification every 24 h; BIOS settings collected every 12 h (Dell guide v8.1)"),
        Stat(label="Network", value="HTTPS 443 to Dell's cloud, certificate pinned; no connection, no verdict"),
        Stat(label="On a failure", value="Tampered image copied from memory to a signed .bv file, kept 200 days"),
        Stat(label="Results", value="Registry, Windows event log, Trusted Device logs and dashboard"),
        Stat(label="Consoles Dell names", value="Microsoft Intune, CrowdStrike Falcon, Carbon Black, Splunk"),
        Stat(label="Cost and scope", value="Included with Dell commercial PCs; the app is a free download (Dell)"),
    ],
    photo=MAP_ILLO,
    sources=[
        SourceLink(
            label="Dell: SafeBIOS data sheet (the on-device feature list; included with commercial PCs; Trusted Device is free)",
            url="https://www.delltechnologies.com/en-us/collaterals/unauth/data-sheets/solutions/dell-safebios-datasheet.pdf",
        ),
        SourceLink(
            label="Dell: Trusted Device Application solution brief (known-good measurements in Dell's cloud, SHA-512, ME and AMD firmware, image capture)",
            url="https://www.delltechnologies.com/asset/en-my/solutions/business-solutions/technical-support/dell-trusted-device-application-datasheet.pdf",
        ),
        SourceLink(
            label="Dell: Trusted Device Installation and Administrator Guide v8.1 (overview of every feature)",
            url="https://www.dell.com/support/manuals/en-cr/trusted-device/trusted_device-ag",
        ),
        SourceLink(
            label="Dell guide v8.1: BIOS Verification (24-hour default, where results are written)",
            url="https://www.dell.com/support/manuals/en-cr/trusted-device/trusted_device-ag/bios-verification?guid=guid-5ee22b5f-f099-4e1a-ac3d-7dcc1d8a1c77&lang=en-us",
        ),
        SourceLink(
            label="Dell guide v8.1: Image Capture (from memory on a failed check, from the EFI partition, signed files, 200 days)",
            url="https://www.dell.com/support/manuals/en-cr/trusted-device/trusted_device-ag/image-capture?guid=guid-e7f985df-2624-41e2-90e0-4c5f11b4df1a&lang=en-us",
        ),
        SourceLink(
            label="Dell guide v8.1: BIOS Events and Indicators of Attack (settings collected every 12 hours, reviewed through a SIEM)",
            url="https://www.dell.com/support/manuals/en-cr/trusted-device/trusted_device-ag/bios-events-indicators-of-attack?guid=guid-8f0b4d74-793e-499f-b41e-46d9445faa9b&lang=en-us",
        ),
        SourceLink(
            label="Dell guide v8.1: Intel ME Verification (after install, at startup, every 24 hours)",
            url="https://www.dell.com/support/manuals/en-cr/trusted-device/trusted_device-ag/intel-me-verification?guid=guid-bac1f4e2-2700-4c45-a5e0-b45aab57401a&lang=en-us",
        ),
        SourceLink(
            label="Dell guide v8.1: Ports (HTTPS 443 hosts, certificate pinning)",
            url="https://www.dell.com/support/manuals/en-cr/trusted-device/trusted_device-ag/ports?guid=guid-099601ec-6e1b-4068-9fba-7c920de5ad3e&lang=en-us",
        ),
        SourceLink(
            label="Dell support: What is Dell Trusted Device (platforms, Windows 11, Intune and CrowdStrike)",
            url="https://www.dell.com/support/kbdoc/en-us/000126098/what-is-dell-trusted-device",
        ),
        SourceLink(
            label="Dell support: How to run BIOS verification (return codes 0 to 13, result locations; versions through 6.0)",
            url="https://www.dell.com/support/kbdoc/en-us/000130811/how-to-run-bios-verification-using-dell-trusted-device",
        ),
        SourceLink(
            label="Dell support: Trusted Device with insufficient or no network (error 13, no image capture, assessment 15 minutes after startup)",
            url="https://www.dell.com/support/kbdoc/en-us/000225839/dell-trusted-device-functionality-impacted-by-insufficient-or-no-network-connectivity",
        ),
        SourceLink(
            label="Dell blog, August 2023: Unpacking BIOS security (why off-host; Boot Guard and BIOS Guard; Indicators of Attack)",
            url="https://www.dell.com/en-us/blog/unpacking-bios-security-built-into-optiplex-latitude-and-precision/",
        ),
        SourceLink(
            label="Dell blog, October 2023: The secret sauce behind Dell Trusted Devices (image capture, ME hashes stored off-host, console integrations)",
            url="https://www.dell.com/en-us/blog/the-secret-sauce-behind-dell-trusted-devices/",
        ),
    ],
)


# The trace page's landing prose, leveled by the same mechanism as
# everything else; the frontend renders whatever it is sent.
VERIFY_INTRO_TITLE = L(
    novice="Why a computer cannot be trusted to check its own startup software",
    plain="How a PC's firmware is checked from outside the PC",
    standard="What happens when a PC's firmware is verified off the host",
    technical="Off-host BIOS verification: a clean check, then a tampered one",
    expert="SafeBIOS off-host verification trace",
)

VERIFY_INTRO = L(
    novice=(
        "The first program a PC runs sits on a chip, underneath Windows. If "
        "someone changes it, they can also change what it says about "
        "itself, so asking it whether it is healthy proves nothing. Dell's "
        "answer is to ask someone else. A program on the PC takes a "
        "fingerprint of that first program and sends it to Dell, and Dell "
        "compares it with the fingerprint it has on record. This timeline "
        "runs that check twice. The first time everything is as it should "
        "be. Then the first program is altered. Watch what the PC says "
        "about itself afterwards, and how long it is before the second "
        "check catches what the PC could not."
    ),
    plain=(
        "A PC's BIOS runs before Windows and beneath it. If it is altered, "
        "it can also alter its own health report. Dell's Trusted Device "
        "application therefore sends a measurement of the BIOS to Dell's "
        "cloud, which compares it with a known-good value and returns pass "
        "or fail. The trace runs one check on clean firmware, alters the "
        "firmware, shows the machine still reporting itself healthy, and "
        "then runs the next scheduled check, which fails off the device. "
        "The altered image is saved and the fleet console is told."
    ),
    standard=(
        "Firmware cannot vouch for itself: code that has been altered can "
        "alter what it reports. Dell's off-host BIOS verification moves the "
        "reference and the decision off the machine. The Trusted Device "
        "agent measures the BIOS image and Dell's cloud compares the "
        "measurement with a known-good one it holds. The trace runs a clean "
        "check, then alters the modelled firmware. For the rest of that day "
        "the machine's own report reads healthy and the last verdict on "
        "record is a pass, both of them wrong. The next scheduled check "
        "fails in Dell's cloud, the altered image is captured for forensics, "
        "and the fleet console is told. Watch the counter for verdicts "
        "decided on the host. It stays at zero."
    ),
    technical=(
        "Two off-host checks around a firmware alteration. Measurement: a "
        "real SHA-512 over a modelled image, taken in-OS. Decision: equality "
        "with a reference held off-host. Between the checks tamperedBytes "
        "is nonzero while localSelfReport is healthy and the last verdict "
        "is a stale pass. Detection waits for the 24 h default schedule. "
        "On a fail the image is captured and the console alerted. "
        "verdictsDecidedOnHost is derived from where each verdict was "
        "decided and is 0 throughout. Timings illustrative."
    ),
    expert=(
        "Clean check, tamper, green self-report with stale pass, scheduled "
        "re-check fails off-host, capture, alert. verdictsDecidedOnHost = 0."
    ),
)
