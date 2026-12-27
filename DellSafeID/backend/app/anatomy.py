"""Credential map for Dell SafeID with ControlVault, annotated.

Like the other twins, the layout is *data*, not code: regions placed in a
normalized 100 x 56 coordinate space that the frontend renders as SVG. It is a
functional block diagram, a mental model of where a credential is allowed to
be, not a board layout (project scope guardrail).

The drawing makes the twin's argument in space, around one boundary. On the
left is the host: the sign-in screen, the operating system, host memory and
the host drive, which is everything software running on the laptop can read.
On the right is ControlVault, a separate security chip with its own processor,
firmware and storage. Between them is one thin strip, the internal USB link.
The three readers (fingerprint, smart card, NFC) are drawn on the far right,
behind the chip's processor: they are wired to ControlVault, not to the host,
so nothing a reader captures has a path to the host that does not go through
the chip. ``tests/test_anatomy.py`` pins all of that.

The discrete TPM, Dell's other SafeID option, sits on the host's side of the
link but outside the host outline: it is a second chip that holds keys, and
the operating system drives it.
"""

from __future__ import annotations

from twinkit.glossary import term

from .leveling import L
from .models import SafeIdAnatomy, SourceLink, Stat, VaultRegion

ANATOMY = SafeIdAnatomy(
    id="safeid-controlvault",
    name="Dell SafeID with ControlVault",
    vendor="Dell Technologies",
    form_factor=(
        "A security chip on a small daughter board inside selected Dell "
        "commercial laptops and desktops, with the readers wired to it"
    ),
    generation="ControlVault 3 and ControlVault 3 Plus (Broadcom BCM5820X series, per Cisco Talos)",
    year=2026,
    width=100,
    height=56,
    overview=L(
        novice=(
            "When you unlock a laptop with a fingerprint, the laptop has to "
            "keep a record of your finger to compare against. That record is "
            "called a template, and where it is kept matters, because a "
            "stolen password can be changed and a stolen fingerprint cannot. "
            "On most laptops the template is kept, encrypted, by the "
            "operating system. Dell SafeID with ControlVault keeps it "
            "somewhere else: in a separate small computer inside the laptop, "
            "a security chip with its own processor, its own memory and its "
            "own storage. The fingerprint reader is wired to that chip and "
            "not to the main computer. So the finger is read, compared and "
            "judged inside the chip, and the main computer only receives the "
            "answer. This twin follows one enrolment and one sign-in, then "
            "lets a malicious program with complete control of the main "
            "computer search all of its memory and its whole drive. It finds "
            "no fingerprint record, and the counter to watch, credential "
            "bytes on the host, reads zero throughout. The twin is also "
            "honest about the limit. In 2025 researchers at Cisco Talos "
            "found flaws, which they named ReVault, in the chip's own "
            "software, and Dell issued fixes. A separate chip is a strong "
            "wall, not a perfect one, and it needs updates like any "
            "computer."
        ),
        plain=(
            "Dell SafeID is Dell's name for keeping sign-in credentials in "
            "hardware. It has two forms. The discrete TPM (Trusted Platform "
            "Module) is standard on Dell commercial PCs and holds keys. "
            "ControlVault is a paid add-on on selected models: a separate "
            "security chip with its own processor, firmware and storage, to "
            "which the fingerprint, smart-card and NFC readers are connected. "
            "With ControlVault a fingerprint template is created, stored and "
            "matched inside the chip. The operating system sends a request "
            "and gets back a result; it never holds the template. The twin "
            "follows an enrolment and a sign-in and then a fully compromised "
            "host, and counts the credential bytes in host memory or on the "
            "host drive: zero at every step. Two things are not hidden by "
            "this design and the twin shows both. After sign-in the host "
            "holds a session token, which malware can steal. And the chip "
            "runs firmware, in which Cisco Talos found five vulnerabilities "
            "in 2025 (ReVault); Dell's advisory DSA-2025-053 lists the fixed "
            "versions."
        ),
        standard=(
            "Dell SafeID is the credential-protection part of Dell Trusted "
            "Workspace, and Dell's datasheet describes two options. SafeID "
            "with a discrete TPM (Trusted Platform Module) stores encryption "
            "and signing keys in a chip that comes standard on Dell "
            "commercial PCs, with the operating system processing the "
            "credential handshake. SafeID with ControlVault, a paid add-on "
            "on selected models, goes further: Dell says it isolates "
            "identity-related operations and data from the OS and memory in "
            "a dedicated security chip, and that it is FIPS 140-3 Level 3 "
            "certified. Cisco Talos describes the hardware as a Broadcom "
            "BCM5820X-series chip on a daughter board Dell calls the Unified "
            "Security Hub (USH), which appears to the host as a USB device "
            "and to which the fingerprint, smart-card and NFC readers "
            "connect. The twin's one idea is that the operating system never "
            "holds the secret. A fingerprint goes from the sensor to the "
            "chip, a template is built and stored there, and at sign-in the "
            "host hands the chip a list of object handles and receives a "
            "result. The hero counter, credential bytes on the host, is "
            "computed from where each piece of data sits on the map and is "
            "zero on every step, including the step where malware with full "
            "host privileges reads all of memory and the drive. The copy "
            "does not claim the chip cannot be broken. Talos's 2025 ReVault "
            "research found five vulnerabilities in ControlVault3 firmware "
            "and its Windows interface, fixed by Dell in DSA-2025-053, and "
            "the trace has a step for what they mean. Byte counts and "
            "timings are illustrative."
        ),
        technical=(
            "SafeID options per Dell: dTPM (standard, FIPS 140-3 Level 1, OS "
            "processes the handshake) and ControlVault (paid add-on, FIPS "
            "140-3 Level 3 per Dell). Hardware per Talos: BCM5820X-series "
            "SoC on the USH daughter board, ARM firmware, enumerates over "
            "USB; host stack is cvusbdrv.sys plus bcmbipdll.dll (160+ cv_ "
            "commands) under the Windows Biometric Framework. Fingerprint "
            "flow: host passes object handles to cv_fingerprint_identify; "
            "firmware matches against stored templates and returns the "
            "outcome. Asserted: credentialBytesOnHost == 0 and "
            "credentialBytesCrossedToHost == 0 on every step, both computed "
            "from holdings and zones; a counterfactual host-matched design "
            "gives a non-zero count. Not hidden: the post-sign-in session "
            "token (sessionBytesOnHost > 0) and firmware flaws. ReVault: "
            "CVE-2025-24311, -25050, -25215, -24922 (firmware), -24919 "
            "(Windows API deserialization); fixed in ControlVault3 "
            "5.15.10.14 and ControlVault3 Plus 6.2.26.36 (DSA-2025-053)."
        ),
        expert=(
            "USH: BCM5820X SoC, USB to host, readers behind it. Template "
            "stored and matched on-chip; host holds handles. "
            "credentialBytesOnHost = 0, computed. Session token still on "
            "host. ReVault (5 CVEs) fixed per DSA-2025-053."
        ),
    ),
    regions=[
        VaultRegion(
            id="sign-in", kind="application", label="Windows sign-in", zone="host",
            x=4, y=6, w=36, h=7,
            description=L(
                standard=(
                    "The lock screen and Windows Hello, the part of Windows that "
                    "asks who is at the keyboard. It does not check a fingerprint "
                    "itself. It asks the biometric service below it, and when the "
                    "answer is yes it asks for the user's sign-in key to be used. "
                    "Microsoft's documentation describes the gesture, a "
                    "fingerprint or a PIN, as releasing a key that the TPM "
                    "protects; the private key is what actually signs the user in."
                ),
                novice=(
                    "The lock screen, and Windows Hello, the part of Windows that "
                    "asks who is at the keyboard. It does not check the "
                    "fingerprint itself. It passes the question to the biometric "
                    "service below it. When the answer comes back yes, it asks for "
                    "the user's sign-in key to be used. Microsoft's documentation "
                    "explains the idea. The gesture, a fingerprint or a PIN, "
                    "releases a key that the TPM security chip protects. That "
                    "private key, a secret number, is what really signs the user "
                    "in."
                ),
                expert=(
                    "Lock screen and Windows Hello. It does not match; it asks the "
                    "biometric service and, on a yes, asks for the user's sign-in "
                    "key to be used. Per Microsoft, the gesture releases a "
                    "TPM-protected key, and the private key does the signing in."
                ),
            ),
        ),
        VaultRegion(
            id="host-os", kind="os", label="OS: biometric service + ControlVault driver", zone="host",
            x=4, y=15, w=36, h=9,
            description=L(
                standard=(
                    "The operating system's side of the conversation. Cisco Talos "
                    "describes the Windows stack: the Windows Biometric Service, "
                    "ControlVault services, a library (bcmbipdll.dll) that offers "
                    "more than 160 commands whose names begin cv_, and a USB "
                    "driver (cvusbdrv.sys) that carries them to the chip. "
                    "Everything here runs on the host processor, in host memory, "
                    "and is exactly what malware with full privileges can read "
                    "and impersonate. It can ask the chip questions. It cannot "
                    "read the chip's storage."
                ),
                novice=(
                    "The Windows software that talks to the chip. Cisco Talos "
                    "describes its layers: the Windows Biometric Service, the "
                    "ControlVault services, a library (bcmbipdll.dll) that offers "
                    "more than 160 commands whose names begin cv_, and a USB "
                    "driver (cvusbdrv.sys) that carries those commands to the "
                    "chip. All of it runs on the PC's main processor and in its "
                    "main memory, which together are called the host. That makes "
                    "it exactly the part that malware with full control of the PC "
                    "can read and can pretend to be. Such malware can ask the chip "
                    "questions. It cannot read what the chip has stored."
                ),
                expert=(
                    "The host stack per Cisco Talos: Windows Biometric Service, "
                    "ControlVault services, bcmbipdll.dll (more than 160 cv_ "
                    "commands), cvusbdrv.sys. All on the host processor and in "
                    "host memory, so fully privileged malware can read and "
                    "impersonate it. It can query the chip; it cannot read the "
                    "chip's storage."
                ),
            ),
        ),
        VaultRegion(
            id="host-memory", kind="hostmemory", label="Host memory", zone="host",
            x=4, y=26, w=12, h=12,
            description=L(
                standard=(
                    "The laptop's main memory, 32 GB in the trace (an "
                    "illustrative configuration). Any program with full host "
                    "privileges can read all of it. On a design where the "
                    "operating system does the matching, the template is "
                    "decrypted here at each sign-in. With ControlVault what "
                    "passes through is a request, an object handle and an "
                    "answer, and after a successful sign-in a session token, "
                    "which is the one thing here worth stealing."
                ),
                novice=(
                    "The laptop's main memory, where running programs keep what "
                    "they are working on. It is 32 GB in the trace, an "
                    "illustrative configuration. Any program that has full control "
                    "of the PC can read all of it. In a design where the operating "
                    "system compares fingerprints, the stored template is "
                    "decrypted here every time someone signs in. With "
                    "ControlVault, what passes through memory is a request, a "
                    "handle (a reference number for a stored item) and an answer. "
                    "After a successful sign-in there is also a session token, the "
                    "data that keeps the user signed in. That token is the one "
                    "thing here worth stealing."
                ),
                expert=(
                    "Host RAM, 32 GB in the trace (illustrative), fully readable "
                    "by privileged code. With OS matching the template is "
                    "decrypted here at each sign-in. With ControlVault only a "
                    "request, an object handle and an answer pass through, plus, "
                    "after sign-in, the session token: the one thing here worth "
                    "stealing."
                ),
            ),
        ),
        VaultRegion(
            id="host-drive", kind="hostdrive", label="Host drive", zone="host",
            x=18, y=26, w=12, h=12,
            description=L(
                standard=(
                    "The laptop's drive, 512 GB in the trace (illustrative). "
                    "Microsoft documents that Windows normally keeps fingerprint "
                    "templates here, in an encrypted database file per sensor, "
                    "and notes the exception: sensors that match on the "
                    "fingerprint module store the biometric data on the module "
                    "and not in that file. ControlVault is that kind of design. "
                    "The twin draws the object handle here, since the host has to "
                    "remember it between sign-ins; where exactly Windows keeps it "
                    "is not spelled out in the sources read for this twin."
                ),
                novice=(
                    "The laptop's drive, 512 GB in the trace, which is "
                    "illustrative. Microsoft documents that Windows normally keeps "
                    "fingerprint templates here, in an encrypted database file for "
                    "each sensor. Microsoft also notes an exception. Sensors that "
                    "do the matching on the fingerprint module itself store the "
                    "biometric data on the module and not in that file. "
                    "ControlVault is a design of that kind. The twin draws the "
                    "handle, the reference number for the stored template, on this "
                    "drive, because the PC has to remember it from one sign-in to "
                    "the next. Exactly where Windows keeps it is not spelled out "
                    "in the sources read for this twin."
                ),
                expert=(
                    "Host drive, 512 GB in the trace (illustrative). Windows "
                    "normally keeps templates here in an encrypted per-sensor "
                    "database file; match-on-module sensors store them on the "
                    "module, and ControlVault is one. The object handle is drawn "
                    "here since the host must persist it; its exact location is "
                    "not spelled out in the sources read."
                ),
            ),
        ),
        VaultRegion(
            id="tpm", kind="tpm", label="Discrete TPM", zone="tpm",
            x=30, y=44, w=10, h=8,
            description=L(
                standard=(
                    "The Trusted Platform Module, Dell's other SafeID option and "
                    "standard on its commercial PCs: "
                    + term("TPM", "a separate chip that generates and holds keys and will use them but not export them")
                    + ". Dell states its TPMs are FIPS 140-3 Level 1 certified. "
                    "In Dell's own description the TPM approach relies on the "
                    "operating system to access and process the credential "
                    "handshake, which is the difference from ControlVault. The "
                    "two work together in the trace: ControlVault decides "
                    "whether the finger is the right one, and the TPM protects "
                    "the Windows Hello private key that the answer releases. It "
                    "is drawn outside the host outline because host software "
                    "cannot read the key out of it."
                ),
                novice=(
                    "The Trusted Platform Module, or TPM. It is Dell's other "
                    "SafeID option, and it comes as standard on Dell's commercial "
                    "PCs. It is a separate chip that makes secret keys and holds "
                    "them. It will use a key when asked, and it will not hand one "
                    "over. Dell states that its TPMs are certified to FIPS 140-3 "
                    "Level 1, a US government security standard. Dell's own "
                    "description says the TPM approach relies on the operating "
                    "system to access and process the credential handshake. That "
                    "is how it differs from ControlVault. In the trace the two "
                    "chips work together. ControlVault decides whether the finger "
                    "is the right one. The TPM protects the Windows Hello private "
                    "key that a yes from ControlVault releases. The TPM is drawn "
                    "outside the outline of the host because software on the PC "
                    "cannot read the key out of it."
                ),
                expert=(
                    "Discrete TPM, Dell's other SafeID option and standard on "
                    "commercial PCs: generates and holds keys, uses but does not "
                    "export them. FIPS 140-3 Level 1 per Dell. By Dell's "
                    "description it relies on the OS for the credential handshake, "
                    "unlike ControlVault. In the trace ControlVault decides the "
                    "match and the TPM protects the Windows Hello private key the "
                    "answer releases. Drawn outside the host: the key cannot be "
                    "read out."
                ),
            ),
        ),
        VaultRegion(
            id="usb-link", kind="link", label="USB link", zone="boundary",
            x=46, y=4, w=3, h=48,
            description=L(
                standard=(
                    "The boundary, and the only way across it. Cisco Talos "
                    "reports that the ControlVault board appears to the host as "
                    "a USB device. Commands go one way and results come back. "
                    "The twin lists every message that crosses and what class of "
                    "data it carries, and adds up the credential bytes sent "
                    "towards the host: zero. The strip is drawn thin and the "
                    "full height of the map so that nothing on either side has a "
                    "way round it. Talos's physical attack used this same "
                    "connection: with the laptop open, an attacker can plug into "
                    "the board directly, with no Windows login at all."
                ),
                novice=(
                    "The boundary between the PC and the security chip, and the "
                    "only way across it. Cisco Talos reports that the ControlVault "
                    "board appears to the PC as a USB device. Commands go one way "
                    "and results come back the other. The twin lists every message "
                    "that crosses and says what kind of data each one carries. "
                    "Then it adds up the bytes of credentials sent towards the PC. "
                    "The total is zero. The strip is drawn thin and as tall as the "
                    "whole map, so that nothing on either side has a way around "
                    "it. The physical attack Talos showed used this same "
                    "connection. With the laptop opened up, an attacker can plug "
                    "straight into the board, without signing in to Windows at all."
                ),
                expert=(
                    "The boundary and its only crossing: the board enumerates as a "
                    "USB device (Cisco Talos), commands in and results out. The "
                    "twin lists every crossing message and its data class, and "
                    "sums credential bytes towards the host: zero. Drawn thin and "
                    "full height so nothing routes around it. Talos's physical "
                    "attack plugs into this connection with the laptop open and no "
                    "Windows login."
                ),
            ),
        ),
        VaultRegion(
            id="secure-processor", kind="processor", label="Secure processor", zone="vault",
            x=54, y=6, w=20, h=16,
            description=L(
                standard=(
                    "ControlVault's own processor. Dell's datasheet says SafeID "
                    "stores and executes code using a secure processor, inside a "
                    "boundary that keeps host applications out. Talos identifies "
                    "the part as Broadcom's BCM5820X series and its firmware as "
                    "ARM code; clock speed and memory size are not published. "
                    "This is where a fingerprint image becomes a template and "
                    "where a fresh touch is compared with the stored one. It is "
                    "drawn between the link and every reader, so that whatever a "
                    "reader captures reaches the chip before it could reach "
                    "anything else."
                ),
                novice=(
                    "The processor inside ControlVault. Dell's datasheet says "
                    "SafeID stores and executes code using a secure processor, "
                    "inside a boundary that keeps the PC's applications out. Talos "
                    "identifies the part as one of Broadcom's BCM5820X series, and "
                    "its firmware as code for ARM processors. Its clock speed and "
                    "memory size are not published. Two things happen here. The "
                    "image of a fingerprint is turned into a template, a compact "
                    "description of it. And a fresh touch is compared with the "
                    "stored template. On the map the processor is drawn between "
                    "the link and every reader. Whatever a reader captures reaches "
                    "the chip before it could reach anything else."
                ),
                expert=(
                    "ControlVault's secure processor: per Dell's datasheet, SafeID "
                    "stores and executes code here, inside a boundary that "
                    "excludes host applications. Broadcom BCM5820X, ARM firmware "
                    "(Talos); clock speed and memory unpublished. Templating and "
                    "matching happen here. Drawn between the link and every "
                    "reader, so captures reach the chip first."
                ),
            ),
        ),
        VaultRegion(
            id="cv-firmware", kind="firmware", label="ControlVault firmware", zone="vault",
            x=54, y=24, w=20, h=9,
            description=L(
                standard=(
                    "The software the chip runs. Dell describes ControlVault as "
                    "performing its functions within firmware; Talos reports a "
                    "small real-time operating system and a command dispatcher "
                    "that serves the host's cv_ commands. This is the part that "
                    "has to be right for the boundary to mean anything. In 2025 "
                    "Talos reported four vulnerabilities in it (two "
                    "out-of-bounds flaws, an arbitrary free and a stack "
                    "overflow) plus one in the Windows interface, together named "
                    "ReVault. Dell's advisory DSA-2025-053 lists fixed packages: "
                    "ControlVault3 5.15.10.14 and ControlVault3 Plus 6.2.26.36, "
                    "or later. The trace assumes patched firmware and says what "
                    "changes if it is not."
                ),
                novice=(
                    "The firmware, the software that the chip itself runs. Dell "
                    "describes ControlVault as performing its functions within "
                    "firmware. Talos reports a small real-time operating system, "
                    "and a dispatcher that receives the cv_ commands from the PC "
                    "and hands each to the right routine. This is the part that "
                    "has to be right, or the boundary means nothing. In 2025 Talos "
                    "reported four flaws in it: two that read or write outside the "
                    "memory they should, one that frees memory it should not, and "
                    "a stack overflow. With one more flaw in the Windows "
                    "interface, the set was named ReVault. Dell's advisory "
                    "DSA-2025-053 lists the packages that fix them: ControlVault3 "
                    "5.15.10.14 and ControlVault3 Plus 6.2.26.36, or later. The "
                    "trace assumes the firmware has been patched, and says what "
                    "changes if it has not."
                ),
                expert=(
                    "The chip's firmware: a small RTOS and a dispatcher for the "
                    "host's cv_ commands (Talos). The part that must be right for "
                    "the boundary to mean anything. ReVault (Talos, 2025): two "
                    "out-of-bounds flaws, an arbitrary free and a stack overflow "
                    "here, plus one in the Windows interface. Fixed per "
                    "DSA-2025-053 in ControlVault3 5.15.10.14 and ControlVault3 "
                    "Plus 6.2.26.36, or later. The trace assumes patched firmware "
                    "and says what changes otherwise."
                ),
            ),
        ),
        VaultRegion(
            id="secure-store", kind="securestore", label="Credential store", zone="vault",
            x=54, y=35, w=20, h=17,
            description=L(
                standard=(
                    "ControlVault's own storage. Dell calls it a secure bank for "
                    "user credentials such as passwords, biometric templates and "
                    "security codes. Each stored item is an object, and the host "
                    "is given a handle to it; Talos notes the handles are "
                    "random numbers and not addresses. The chip's device keys "
                    "are held in one-time-programmable memory. Capacity and "
                    "template size are not published, so the byte counts in the "
                    "trace are illustrative. It is the largest block on the "
                    "chip's side because it is where the secrets are."
                ),
                novice=(
                    "The storage inside ControlVault. Dell calls it a secure bank "
                    "for user credentials such as passwords, biometric templates "
                    "and security codes. Each item kept here is called an object. "
                    "The PC is given a handle to the object, a number that refers "
                    "to it, and not the object. Talos notes that the handles are "
                    "random numbers and not addresses, so a handle says nothing "
                    "about where the object is. The chip's own device keys are "
                    "kept in one-time-programmable memory, which can be written "
                    "only once. How much the store holds and how big a template is "
                    "are not published, so the byte counts in the trace are "
                    "illustrative. This is the largest block on the chip's side of "
                    "the map because it is where the secrets are."
                ),
                expert=(
                    "ControlVault's store: Dell's secure bank for passwords, "
                    "biometric templates and security codes. Items are objects "
                    "addressed by handle; handles are random numbers, not "
                    "addresses (Talos). Device keys sit in OTP memory. Capacity "
                    "and template size are unpublished, so the trace's byte counts "
                    "are illustrative. The largest block on the chip's side: it is "
                    "where the secrets are."
                ),
            ),
        ),
        VaultRegion(
            id="fingerprint-reader", kind="fingerprint", label="Fingerprint reader", zone="vault",
            x=80, y=6, w=16, h=13,
            description=L(
                standard=(
                    "The fingerprint sensor, usually in the power button or the "
                    "palm rest. On a ControlVault system it is connected to the "
                    "ControlVault board and not to the host. The image it "
                    "captures goes to the secure processor. Talos calls the "
                    "arrangement a pseudo matching-in-sensor design, done to "
                    "avoid storing fingerprint templates on the host. Dell "
                    "documents a way to check whether Windows Hello is using "
                    "ControlVault for the reader on a given machine."
                ),
                novice=(
                    "The fingerprint sensor, usually built into the power button "
                    "or the palm rest. On a system with ControlVault it is "
                    "connected to the ControlVault board and not to the PC's main "
                    "system. The image it captures goes to the chip's secure "
                    "processor. Talos calls this arrangement a pseudo "
                    "matching-in-sensor design, and says it is done to avoid "
                    "storing fingerprint templates on the PC. Dell documents a way "
                    "to check whether Windows Hello is using ControlVault for the "
                    "reader on a particular machine."
                ),
                expert=(
                    "Fingerprint sensor, usually in the power button or palm rest, "
                    "wired to the ControlVault board, not the host; captures go to "
                    "the secure processor. A pseudo matching-in-sensor design "
                    "(Talos) that keeps templates off the host. Dell documents how "
                    "to check that Windows Hello is using ControlVault for the "
                    "reader."
                ),
            ),
        ),
        VaultRegion(
            id="smartcard-reader", kind="smartcard", label="Smart-card reader", zone="vault",
            x=80, y=21.5, w=16, h=13,
            description=L(
                standard=(
                    "The slot for a contacted smart card, the kind of badge with "
                    "a gold contact pad that government and regulated "
                    "organizations use for sign-in. Talos lists it among the "
                    "peripherals the ControlVault board connects. A smart card "
                    "holds its own private key and never gives it up, so the "
                    "card and ControlVault are two secure chips talking to each "
                    "other with the host outside. It is not used in this trace."
                ),
                novice=(
                    "The slot for a smart card that works by contact: the kind of "
                    "badge with a gold contact pad that government and regulated "
                    "organizations use for signing in. Talos lists it among the "
                    "devices the ControlVault board connects. A smart card holds a "
                    "private key of its own, a secret that proves who it is, and "
                    "never gives it up. So the card and ControlVault are two "
                    "secure chips talking to each other, with the PC's main system "
                    "left outside the conversation. This reader is not used in the "
                    "trace."
                ),
                expert=(
                    "Contacted smart-card slot, a ControlVault peripheral per "
                    "Talos. The card holds its own private key and never releases "
                    "it, so card and ControlVault are two secure chips talking "
                    "with the host outside. Not used in this trace."
                ),
            ),
        ),
        VaultRegion(
            id="nfc-reader", kind="nfc", label="NFC reader", zone="vault",
            x=80, y=37, w=16, h=13,
            description=L(
                standard=(
                    "The contactless reader, for badges and cards that are "
                    "tapped and not inserted. NFC stands for near-field "
                    "communication. It is the third peripheral Talos lists on "
                    "the ControlVault board. Like the other two readers it is "
                    "drawn behind the secure processor, on the far side of the "
                    "link from the host. It is not used in this trace."
                ),
                novice=(
                    "The contactless reader, for badges and cards that are tapped "
                    "against the laptop and not inserted. NFC stands for "
                    "near-field communication, a radio link that works over a very "
                    "short distance. It is the third device Talos lists on the "
                    "ControlVault board. Like the other two readers, it is drawn "
                    "behind the secure processor, on the far side of the link from "
                    "the PC's main system. This reader is not used in the trace."
                ),
                expert=(
                    "NFC reader for tapped badges and cards, the third "
                    "ControlVault peripheral per Talos. Drawn behind the secure "
                    "processor, across the link from the host. Not used in this "
                    "trace."
                ),
            ),
        ),
    ],
    stats=[
        Stat(label="SafeID options (Dell)", value="ControlVault, or discrete TPM"),
        Stat(label="ControlVault availability (Dell)", value="Paid add-on, selected commercial models"),
        Stat(label="ControlVault certification (Dell)", value="FIPS 140-3 Level 3"),
        Stat(label="TPM certification (Dell)", value="FIPS 140-3 Level 1"),
        Stat(label="Chip (Cisco Talos)", value="Broadcom BCM5820X series on the USH board"),
        Stat(label="Host connection (Cisco Talos)", value="USB"),
        Stat(label="Readers on the chip", value="Fingerprint, smart card, NFC"),
        Stat(label="ReVault fixes (Dell DSA-2025-053)", value="CV3 5.15.10.14, CV3 Plus 6.2.26.36, or later"),
        Stat(label="Template size, storage capacity", value="Not published; illustrative here"),
    ],
    sources=[
        SourceLink(
            label="Dell SafeID datasheet (Dell, 2026)",
            url="https://www.delltechnologies.com/asset/en-hk/solutions/business-solutions/technical-support/dell-safeid-datasheet.pdf",
        ),
        SourceLink(
            label="ReVault: when your SoC turns against you (Cisco Talos, 5 August 2025)",
            url="https://blog.talosintelligence.com/revault-when-your-soc-turns-against-you/",
        ),
        SourceLink(
            label="ReVault, the second Cisco Talos post: firmware and exploitation detail (9 August 2025)",
            url="https://blog.talosintelligence.com/revault-when-your-soc-turns-against-you-2",
        ),
        SourceLink(
            label="DSA-2025-053: ControlVault3 driver and firmware vulnerabilities (Dell)",
            url="https://www.dell.com/support/kbdoc/en-us/000276106/dsa-2025-053",
        ),
        SourceLink(
            label="How Windows Hello for Business works (Microsoft Learn)",
            url="https://learn.microsoft.com/en-us/windows/security/identity-protection/hello-for-business/how-it-works",
        ),
        SourceLink(
            label="Dell vs HP PC security, beyond the spec sheet (Dell blog, July 2026)",
            url="https://www.dell.com/en-us/blog/dell-vs-hp-pc-security-beyond-the-spec-sheet/",
        ),
    ],
)

SAFEID_INTRO_TITLE = "One fingerprint, and where it is allowed to be"

SAFEID_INTRO = L(
    novice=(
        "Follow one finger from the first time it is registered to the "
        "moment it unlocks the laptop. The left side of the map is the main "
        "computer: Windows, its memory and its drive. The right side is "
        "ControlVault, a separate security chip, with the fingerprint reader "
        "attached to it. The thin strip between them is the only connection. "
        "Watch what crosses it. Requests go to the chip and answers come "
        "back, and the record of the finger stays on the right. Near the end "
        "a malicious program takes over the main computer and searches all "
        "of it. The counter called credential bytes on the host stays at "
        "zero. Then the trace says plainly what that does not protect: the "
        "session the user has already opened, and the chip's own software, "
        "which was found to have flaws in 2025 and was fixed."
    ),
    plain=(
        "Follow an enrolment and a sign-in. The host is on the left, the "
        "ControlVault chip and its readers on the right, the USB link "
        "between them. The fingerprint image and the template stay on the "
        "chip's side; the host gets an object handle and, later, a match "
        "result. Windows Hello's private key sits in the TPM. Then malware "
        "with full host privileges reads host memory and the drive and "
        "finds no credential, only a session token. The last steps cover "
        "the ReVault firmware flaws of 2025 and Dell's fixes. Byte counts "
        "and timings are illustrative."
    ),
    standard=(
        "Follow one enrolment and one sign-in across a drawn boundary. The "
        "host opens a session to ControlVault over the USB link; the finger "
        "is read by a sensor wired to the chip; the template is built and "
        "stored there and the host receives an object handle. Windows Hello "
        "makes its key pair in the TPM. At sign-in the host offers its "
        "handle, the chip matches a fresh touch against the stored "
        "template, and a result comes back that releases the TPM-held key. "
        "Then malware with full host privileges reads all of host memory "
        "and the drive. Two counters are computed from where each piece of "
        "data sits: credential bytes on the host, which is zero on every "
        "step, and session bytes on the host, which is not. The trace ends "
        "on the ReVault vulnerabilities Cisco Talos disclosed in 2025 and "
        "the firmware versions Dell fixed them in. Byte counts and timings "
        "are illustrative; who says what is labelled."
    ),
    technical=(
        "Trace: cv session open, capture on the USH-attached sensor, "
        "on-chip template creation and storage, handle to host, Hello key "
        "pair in TPM; sign-in via handle list to cv_fingerprint_identify, "
        "on-chip match, result, TPM signs; then full host compromise; then "
        "ReVault. Computed per step: credentialBytesOnHost and "
        "credentialBytesCrossedToHost (both 0), sessionBytesOnHost (non-zero "
        "after sign-in). Sizes and timings illustrative."
    ),
    expert=(
        "Enrol, store, match on-chip; host gets handle and result. "
        "Credential bytes on host: 0, computed. Session token: on host. "
        "ReVault and fixes at the end."
    ),
)
