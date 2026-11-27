"""Configuration catalog for the SafeID twin — backend data, not frontend
code. Categories map onto the credential map via ``region_ids`` so the UI can
light up where an option lives. SafeID is not a slot build: the purchase
decision is one line (ControlVault or not), and most of the rest is what the
chip is, what hangs off it, and how it is kept honest. Copy is written for a
technically skilled reader new to the product; vocabulary (TPM, template,
handle, FIPS 140-3, USH, OTP) is spelled out on first use. Figures and claims
are labelled as Dell's, Cisco Talos's or Microsoft's; byte counts anywhere in
this twin are illustrative."""

from __future__ import annotations

from .models import CatalogCategory, CatalogOption

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="safeid-option",
        name="SafeID option",
        blurb=(
            "Dell's datasheet offers SafeID in two forms. They are not "
            "alternatives in practice: every commercial PC has the TPM, and "
            "ControlVault is added on top of it."
        ),
        limits="ControlVault is a paid add-on on selected commercial models, chosen at purchase (Dell)",
        region_ids=["secure-processor", "secure-store", "tpm"],
        options=[
            CatalogOption(
                id="safeid-controlvault",
                name="SafeID with ControlVault",
                summary="A dedicated security chip that stores and processes credentials off the host.",
                details=(
                    "Dell's description: ControlVault stores user credentials "
                    "in dedicated hardware, isolating identity-related "
                    "operations and data from the OS and memory, and provides "
                    "a secure bank for passwords, biometric templates and "
                    "security codes within firmware. Dell says it is a paid "
                    "add-on available for selected commercial PC models, "
                    "added at point of purchase and available globally. This "
                    "is the option the trace plays."
                ),
            ),
            CatalogOption(
                id="safeid-dtpm",
                name="SafeID with discrete TPM",
                summary="Keys in a standard chip; the operating system processes the handshake.",
                details=(
                    "A Trusted Platform Module (TPM) stores encryption and "
                    "signing keys for features such as BitLocker and Windows "
                    "Hello. Dell says a TPM comes standard on all its "
                    "commercial PCs at no additional cost and that it "
                    "provides its vendors with requirements for a custom "
                    "part. In Dell's words this approach relies on the OS to "
                    "access and process the credential handshake. The TPM "
                    "protects keys well. It does not store or match "
                    "fingerprint templates, so on a TPM-only machine with an "
                    "OS-matched reader the template is the operating "
                    "system's to keep."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="security-chip",
        name="The ControlVault chip",
        blurb=(
            "A separate small computer: its own processor, its own firmware, "
            "its own storage. Dell calls the board it sits on the Unified "
            "Security Hub (USH)."
        ),
        limits="One per system; processor speed, memory and storage capacity are not published",
        region_ids=["secure-processor", "cv-firmware", "secure-store"],
        options=[
            CatalogOption(
                id="controlvault-3",
                name="ControlVault 3",
                summary="One of the two current lines named in Dell's advisory.",
                details=(
                    "Cisco Talos identifies the chip as Broadcom's BCM5820X "
                    "series, running ARM firmware on a small real-time "
                    "operating system, on a daughter board that connects the "
                    "fingerprint, smart-card and NFC readers. Dell's "
                    "advisory DSA-2025-053 gives 5.15.10.14 as the first "
                    "fixed package version for this line."
                ),
            ),
            CatalogOption(
                id="controlvault-3-plus",
                name="ControlVault 3 Plus",
                summary="The newer line, and the one Dell's FIPS 140-3 Level 3 claim names.",
                details=(
                    "The other current line; which models carry which is in "
                    "Dell's advisory. A Dell blog of July 2026 describes "
                    "ControlVault 3+ as a dedicated security chip physically "
                    "isolated from the OS and main memory and as validated "
                    "by NIST to FIPS 140-3 Level 3. Dell's advisory gives "
                    "6.2.26.36 as the first fixed package version for this "
                    "line, with one model (Dell Pro 14 PC14250) fixed in "
                    "6.2.31.41."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="fingerprint",
        name="Fingerprint sign-in",
        blurb=(
            "Where the template is kept and where the comparison is made are "
            "the two questions that matter, and they have the same answer."
        ),
        limits="Templates enrolled per chip, and template size, are not published",
        region_ids=["fingerprint-reader", "secure-processor", "secure-store"],
        options=[
            CatalogOption(
                id="fingerprint-on-controlvault",
                name="Reader on ControlVault",
                summary="Captured, templated, stored and matched inside the chip.",
                details=(
                    "The reader is a peripheral of the ControlVault board. "
                    "At sign-in the host passes a list of object handles to "
                    "the firmware's fingerprint identify command and the "
                    "firmware checks whether a stored template matches the "
                    "finger on the reader (Cisco Talos, which calls it a "
                    "pseudo matching-in-sensor design). The host receives "
                    "the outcome. Whether the outcome is cryptographically "
                    "signed is not stated in the sources read for this twin."
                ),
            ),
            CatalogOption(
                id="fingerprint-host-matched",
                name="Reader matched by the operating system",
                summary="The ordinary design, for contrast: the template is a file on the drive.",
                details=(
                    "Microsoft documents the Windows default: each sensor "
                    "has a biometric database file on the system drive, "
                    "encrypted with a per-database key. Microsoft also notes "
                    "the exception that ControlVault belongs to, sensors "
                    "that complete matching on the fingerprint module and "
                    "store biometric data there. This option is not "
                    "something you order with SafeID; it is the row in the "
                    "comparison table that gives a non-zero count."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="smart-card",
        name="Smart-card reader",
        blurb=(
            "A contacted smart card is itself a secure chip. Reading it "
            "through ControlVault keeps the conversation between two secure "
            "chips."
        ),
        limits="Fitted per model; not every ControlVault system has the slot",
        region_ids=["smartcard-reader", "secure-processor"],
        options=[
            CatalogOption(
                id="contacted-smart-card",
                name="Contacted smart-card reader",
                summary="For badge-based sign-in in government and regulated organizations.",
                details=(
                    "Cisco Talos lists the smart-card reader among the "
                    "peripherals connected to the ControlVault board, and "
                    "Dell's July 2026 blog says smartcard data on its Pro 5 "
                    "and Pro 7 systems sits in ControlVault 3+. The card "
                    "keeps its own private key. Which card standards a given "
                    "model supports is a per-model specification the twin "
                    "does not list."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="contactless",
        name="Contactless (NFC) reader",
        blurb="The tap-to-read counterpart of the smart-card slot, on the same chip.",
        limits="Fitted per model",
        region_ids=["nfc-reader", "secure-processor"],
        options=[
            CatalogOption(
                id="nfc-reader-option",
                name="NFC / contactless smart-card reader",
                summary="Badges and cards read by proximity.",
                details=(
                    "NFC is near-field communication. Talos names the NFC "
                    "reader as the third ControlVault peripheral. Talos also "
                    "recommends disabling the ControlVault services or "
                    "device on machines where none of the three readers is "
                    "used, since an unused reader is attack surface with no "
                    "benefit."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="credential-store",
        name="What the chip stores",
        blurb=(
            "Objects, each with a handle. The host is given the handle and "
            "never the object."
        ),
        limits="Capacity not published",
        region_ids=["secure-store"],
        options=[
            CatalogOption(
                id="biometric-templates",
                name="Biometric templates",
                summary="The enrolled fingerprints.",
                details=(
                    "A template is a compact description of a fingerprint's "
                    "features, built from several captures at enrolment. "
                    "Dell names biometric templates among the credentials "
                    "ControlVault stores within firmware. The trace uses "
                    "1,024 bytes for one, an illustrative figure."
                ),
            ),
            CatalogOption(
                id="passwords-and-codes",
                name="Passwords and security codes",
                summary="The other credentials Dell lists.",
                details=(
                    "Dell's datasheet says ControlVault provides a secure "
                    "bank for user credentials such as passwords, biometric "
                    "templates and security codes. The trace does not "
                    "exercise these; which Windows features place a password "
                    "in ControlVault is not described in the datasheet."
                ),
            ),
            CatalogOption(
                id="device-keys",
                name="The chip's own keys",
                summary="Keys in one-time-programmable memory that protect everything else.",
                details=(
                    "Talos describes AES and HMAC keys held in "
                    "one-time-programmable (OTP) memory, used in the chip's "
                    "secure boot chain. They were the prize in the ReVault "
                    "research: with code running in the firmware, Talos "
                    "read them out and could then build firmware the chip "
                    "would accept."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="host-interface",
        name="How the host talks to the chip",
        blurb=(
            "A USB device, a driver, a command library. It is the only path "
            "across the boundary, in both the design and the attacks."
        ),
        limits="Any host process can reach the command interface; rights are enforced by the firmware",
        region_ids=["usb-link", "host-os"],
        options=[
            CatalogOption(
                id="cv-command-interface",
                name="ControlVault command interface over USB",
                summary="More than 160 cv_ commands, serialised and sent to the firmware.",
                details=(
                    "Per Talos: the board enumerates as a USB device; a "
                    "kernel driver (cvusbdrv.sys) exposes it; a user-mode "
                    "library (bcmbipdll.dll) offers the commands, which are "
                    "serialised, sent, dispatched by the firmware and "
                    "answered. Talos notes that a non-administrative Windows "
                    "user can interact with the firmware through these "
                    "interfaces, which is what made the firmware flaws "
                    "reachable."
                ),
            ),
            CatalogOption(
                id="windows-biometric-framework",
                name="Windows Biometric Framework and Windows Hello",
                summary="The Windows side that turns a match into a sign-in.",
                details=(
                    "The Windows Biometric Service calls into the "
                    "ControlVault stack. Dell publishes a support article on "
                    "how to tell whether Windows Hello is using ControlVault "
                    "for the fingerprint reader on a given machine."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="sign-in-key",
        name="The key the fingerprint unlocks",
        blurb=(
            "A fingerprint never signs anything. It releases a private key, "
            "and that key lives in the TPM."
        ),
        limits="One Windows Hello container per user per device (Microsoft)",
        region_ids=["sign-in", "tpm", "host-memory"],
        options=[
            CatalogOption(
                id="hello-key-in-tpm",
                name="Windows Hello key pair in the TPM",
                summary="Generated at enrolment, bound to the TPM, not exportable.",
                details=(
                    "Microsoft: the key pair is bound to the Trusted "
                    "Platform Module if one is available; the private key "
                    "cannot be exported; a PIN or biometric gesture triggers "
                    "Windows to use it to sign data sent to the identity "
                    "provider."
                ),
            ),
            CatalogOption(
                id="session-token",
                name="The session token that follows",
                summary="A Kerberos ticket or primary refresh token, held by the host.",
                details=(
                    "After sign-in Windows holds a token for single sign-on. "
                    "It has to be on the host to be used. Malware with full "
                    "host privileges can use it while it is valid. No SafeID "
                    "option changes that, and the trace counts it "
                    "separately from credentials for that reason."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="firmware-state",
        name="ControlVault firmware state",
        blurb=(
            "The chip is only as trustworthy as the firmware it is running. "
            "This is the setting that decides whether the boundary holds."
        ),
        limits="Updated through Windows Update or Dell's driver packages; Talos notes Dell's site often has new firmware first",
        region_ids=["cv-firmware"],
        options=[
            CatalogOption(
                id="firmware-fixed",
                name="At or above Dell's fixed versions",
                summary="ControlVault3 5.15.10.14, ControlVault3 Plus 6.2.26.36, or later.",
                details=(
                    "The remediated package versions from Dell's advisory "
                    "DSA-2025-053, first published 13 June 2025 and revised "
                    "through September 2025. Per-model release dates in the "
                    "advisory run from March to June 2025. The trace assumes "
                    "this state."
                ),
            ),
            CatalogOption(
                id="firmware-unpatched",
                name="Before the fixes (ReVault)",
                summary="Five vulnerabilities; code execution inside the chip from an unprivileged user.",
                details=(
                    "Cisco Talos's ReVault disclosure of August 2025: "
                    "CVE-2025-24311 and CVE-2025-25050 (out-of-bounds), "
                    "CVE-2025-25215 (arbitrary free) and CVE-2025-24922 "
                    "(stack overflow) in the firmware, and CVE-2025-24919 "
                    "(unsafe deserialization) in the Windows interface. "
                    "Consequences Talos demonstrated: key material read from "
                    "the chip, modified firmware installed and kept across a "
                    "Windows reinstall, a path from tampered firmware back "
                    "to SYSTEM on the host, and a fingerprint reader that "
                    "accepts any finger."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="certification",
        name="Independent validation",
        blurb=(
            "What a third party has tested, stated as Dell states it, and "
            "what that does and does not establish."
        ),
        limits="A certificate covers a specific module and version",
        region_ids=["secure-processor", "tpm"],
        options=[
            CatalogOption(
                id="fips-140-3-level-3",
                name="ControlVault: FIPS 140-3 Level 3 (Dell)",
                summary="The US government standard for cryptographic modules, at a level that requires physical tamper-resistance.",
                details=(
                    "Dell's datasheet says ControlVault is FIPS 140-3 Level "
                    "3 certified, 'which means it provides physical security "
                    "and is tamper-proof', and that no other embedded PC "
                    "biometric solution has this level of validation from "
                    "NIST. Those are Dell's statements; the certificate "
                    "number is not given in the documents read for this "
                    "twin. ReVault is the necessary footnote: a validated "
                    "module can still contain exploitable firmware flaws, "
                    "and this one did."
                ),
            ),
            CatalogOption(
                id="fips-140-3-level-1",
                name="Discrete TPM: FIPS 140-3 Level 1 (Dell)",
                summary="The baseline level, for the standard chip.",
                details=(
                    "Dell's datasheet: Dell TPMs are FIPS 140-3 Level 1 "
                    "certified. Level 1 does not include the physical "
                    "tamper-resistance requirements of Level 3."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="hardening",
        name="Hardening and detection",
        blurb=(
            "The measures Cisco Talos recommended alongside the firmware "
            "updates. None of them is a SafeID feature; all of them are "
            "about the paths ReVault used."
        ),
        limits="Availability varies by model and Windows edition",
        region_ids=["usb-link", "cv-firmware", "host-os", "fingerprint-reader"],
        options=[
            CatalogOption(
                id="chassis-intrusion",
                name="Chassis intrusion detection",
                summary="A BIOS setting that flags the case having been opened.",
                details=(
                    "Talos's physical attack needs the laptop opened to "
                    "reach the board's USB connection. Chassis intrusion "
                    "detection can flag that, on models that have it, but "
                    "only if it was enabled beforehand."
                ),
            ),
            CatalogOption(
                id="enhanced-sign-in-security",
                name="Windows Enhanced Sign-in Security",
                summary="Windows's own hardening of the biometric path.",
                details=(
                    "Talos says Enhanced Sign-in Security (ESS) may help "
                    "against some physical attacks and can detect "
                    "inappropriate ControlVault firmware."
                ),
            ),
            CatalogOption(
                id="disable-when-unused",
                name="Disable ControlVault where no reader is used",
                summary="Turn off the services and the device.",
                details=(
                    "Talos: if the fingerprint, smart-card and NFC readers "
                    "are not in use, the ControlVault services and device "
                    "can be disabled. Talos also suggests not relying on "
                    "fingerprint login when the risk of physical access is "
                    "high, such as a laptop left in a hotel room. Dell's "
                    "advisory links a support article on disabling "
                    "ControlVault."
                ),
            ),
        ],
    ),
]
