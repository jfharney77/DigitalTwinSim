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

from twinkit.glossary import term

from .leveling import L
from .models import CatalogCategory, CatalogOption

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="safeid-option",
        name="SafeID option",
        blurb=L(
            standard=(
                "Dell's datasheet offers SafeID in two forms. They are not "
                "alternatives in practice: every commercial PC has the TPM, and "
                "ControlVault is added on top of it."
            ),
            novice=(
                "Dell's datasheet lists SafeID in two forms. In practice a "
                "buyer does not pick one or the other. Every Dell commercial "
                "PC already has the first, a security chip called a TPM. The "
                "second, ControlVault, is an extra chip added on top."
            ),
            expert=(
                "Two SafeID forms, not alternatives: the TPM is standard, "
                "ControlVault is added on top."
            ),
        ),
        limits="ControlVault is a paid add-on on selected commercial models, chosen at purchase (Dell)",
        region_ids=["secure-processor", "secure-store", "tpm"],
        options=[
            CatalogOption(
                id="safeid-controlvault",
                name="SafeID with ControlVault",
                summary="A dedicated security chip that stores and processes credentials off the host.",
                details=L(
                    standard=(
                        "Dell's description: ControlVault stores user credentials "
                        "in dedicated hardware, isolating identity-related "
                        "operations and data from the OS and memory, and provides "
                        "a secure bank for passwords, biometric templates and "
                        "security codes within firmware. Dell says it is a paid "
                        "add-on available for selected commercial PC models, "
                        "added at point of purchase and available globally. This "
                        "is the option the trace plays."
                    ),
                    novice=(
                        "ControlVault is a security chip separate from the PC's main "
                        "processor. In Dell's description it stores user credentials "
                        "in dedicated hardware, and it keeps identity work and "
                        "identity data apart from the operating system and the PC's "
                        "memory. Dell calls it a secure bank, held within firmware, "
                        "for passwords, biometric templates (the stored descriptions "
                        "of fingerprints) and security codes. Dell says it is a paid "
                        "add-on for selected commercial PC models, chosen when the PC "
                        "is bought, and available globally. This is the option the "
                        "trace plays."
                    ),
                    expert=(
                        "Per Dell: credentials in dedicated hardware, identity "
                        "operations and data isolated from OS and memory, a secure "
                        "bank in firmware for passwords, biometric templates and "
                        "security codes. Paid add-on on selected commercial models at "
                        "purchase, available globally. The option the trace plays."
                    ),
                ),
            ),
            CatalogOption(
                id="safeid-dtpm",
                name="SafeID with discrete TPM",
                summary="Keys in a standard chip; the operating system processes the handshake.",
                details=L(
                    standard=(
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
                    novice=(
                        "A Trusted Platform Module, or TPM, is a small chip that "
                        "stores secret keys. Features such as BitLocker, which "
                        "encrypts the drive, and Windows Hello, which handles sign-in, "
                        "use those keys to encrypt and to sign. Dell says a TPM comes "
                        "standard on all its commercial PCs at no additional cost, and "
                        "that it gives its vendors requirements for a custom part. In "
                        "Dell's words, this approach relies on the OS to access and "
                        "process the credential handshake. That is the part to notice. "
                        "The TPM protects keys well. It does not store fingerprint "
                        "templates or compare fingerprints. So on a machine with only "
                        "a TPM, and a reader whose matching is done by the operating "
                        "system, the fingerprint template is kept by the operating "
                        "system."
                    ),
                    expert=(
                        "Stores encryption and signing keys for BitLocker, Windows "
                        "Hello and the like. Standard on all Dell commercial PCs at no "
                        "extra cost, built to Dell's requirements. Per Dell, relies on "
                        "the OS to access and process the credential handshake. "
                        "Protects keys but does not store or match templates, so with "
                        "an OS-matched reader the template is the operating system's "
                        "to keep."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="security-chip",
        name="The ControlVault chip",
        blurb=L(
            standard=(
                "A separate small computer: its own processor, its own firmware, "
                "its own storage. Dell calls the board it sits on the Unified "
                "Security Hub (USH)."
            ),
            novice=(
                "ControlVault is a small computer in its own right, separate "
                "from the PC it sits in. It has its own processor, its own "
                "storage, and its own firmware, the built-in software it runs. "
                "Dell calls the board it sits on the Unified Security Hub, USH."
            ),
            expert=(
                "A separate computer with its own processor, firmware and "
                "storage, on the Unified Security Hub (USH)."
            ),
        ),
        limits="One per system; processor speed, memory and storage capacity are not published",
        region_ids=["secure-processor", "cv-firmware", "secure-store"],
        options=[
            CatalogOption(
                id="controlvault-3",
                name="ControlVault 3",
                summary="One of the two current lines named in Dell's advisory.",
                details=L(
                    standard=(
                        "Cisco Talos identifies the chip as Broadcom's BCM5820X "
                        "series, running ARM firmware on a small real-time "
                        "operating system, on a daughter board that connects the "
                        "fingerprint, smart-card and NFC readers. Dell's "
                        "advisory DSA-2025-053 gives 5.15.10.14 as the first "
                        "fixed package version for this line."
                    ),
                    novice=(
                        "The security researchers at Cisco Talos identify the chip as "
                        "one of Broadcom's BCM5820X series. Its firmware is written "
                        "for ARM processors and runs on a small real-time operating "
                        "system. The chip sits on a small separate board, a daughter "
                        "board, and the fingerprint, smart-card and NFC readers "
                        "connect to that board. Dell's advisory DSA-2025-053 gives "
                        "5.15.10.14 as the first package version for this line in "
                        "which the 2025 security flaws are fixed."
                    ),
                    expert=(
                        "Broadcom BCM5820X series per Cisco Talos: ARM firmware on a "
                        "small RTOS, on a daughter board connecting the fingerprint, "
                        "smart-card and NFC readers. First fixed package for this line "
                        "per DSA-2025-053: 5.15.10.14."
                    ),
                ),
            ),
            CatalogOption(
                id="controlvault-3-plus",
                name="ControlVault 3 Plus",
                summary="The newer line, and the one Dell's FIPS 140-3 Level 3 claim names.",
                details=L(
                    standard=(
                        "The other current line; which models carry which is in "
                        "Dell's advisory. A Dell blog of July 2026 describes "
                        "ControlVault 3+ as a dedicated security chip physically "
                        "isolated from the OS and main memory and as validated "
                        "by NIST to FIPS 140-3 Level 3. Dell's advisory gives "
                        "6.2.26.36 as the first fixed package version for this "
                        "line, with one model (Dell Pro 14 PC14250) fixed in "
                        "6.2.31.41."
                    ),
                    novice=(
                        "The other current line of the chip. Dell's advisory says "
                        "which PC models carry which line. A Dell blog of July 2026 "
                        "describes ControlVault 3+ as a dedicated security chip "
                        "physically isolated from the OS and main memory, and as "
                        "validated by NIST, the US standards agency, to FIPS 140-3 "
                        "Level 3, a government standard for security modules. Dell's "
                        "advisory gives 6.2.26.36 as the first package version for "
                        "this line with the 2025 flaws fixed. One model, the Dell Pro "
                        "14 PC14250, was fixed in 6.2.31.41."
                    ),
                    expert=(
                        "The other current line; model mapping is in Dell's advisory. "
                        "Dell's July 2026 blog: physically isolated from OS and main "
                        "memory, NIST-validated to FIPS 140-3 Level 3. First fixed "
                        "package 6.2.26.36, with the Dell Pro 14 PC14250 fixed in "
                        "6.2.31.41."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="fingerprint",
        name="Fingerprint sign-in",
        blurb=L(
            standard=(
                "Where the template is kept and where the comparison is made are "
                "the two questions that matter, and they have the same answer."
            ),
            novice=(
                "A fingerprint sign-in comes down to two questions. Where is "
                "the stored description of the fingerprint, the template, "
                "kept? And where is a fresh touch compared with it? With "
                "ControlVault both have the same answer: inside the chip."
            ),
            expert=(
                "Template storage and matching are the two questions, with one "
                "answer."
            ),
        ),
        limits="Templates enrolled per chip, and template size, are not published",
        region_ids=["fingerprint-reader", "secure-processor", "secure-store"],
        options=[
            CatalogOption(
                id="fingerprint-on-controlvault",
                name="Reader on ControlVault",
                summary="Captured, templated, stored and matched inside the chip.",
                details=L(
                    standard=(
                        "The reader is a peripheral of the ControlVault board. "
                        "At sign-in the host passes a list of object handles to "
                        "the firmware's fingerprint identify command and the "
                        "firmware checks whether a stored template matches the "
                        "finger on the reader (Cisco Talos, which calls it a "
                        "pseudo matching-in-sensor design). The host receives "
                        "the outcome. Whether the outcome is cryptographically "
                        "signed is not stated in the sources read for this twin."
                    ),
                    novice=(
                        "The fingerprint reader is wired to the ControlVault board, "
                        "not to the PC's main system (the host). At sign-in the host "
                        "does not send a fingerprint. It sends the chip's firmware a "
                        "list of handles, which are reference numbers for stored "
                        "items, with a command that asks it to identify the finger. "
                        "The firmware checks whether any stored template matches the "
                        "finger on the reader. Cisco Talos calls this a pseudo "
                        "matching-in-sensor design. The host is told the outcome and "
                        "nothing more. The sources read for this twin do not say "
                        "whether that outcome is cryptographically signed."
                    ),
                    expert=(
                        "The reader is a ControlVault peripheral. The host passes "
                        "object handles to the firmware's fingerprint identify "
                        "command; the firmware matches against stored templates "
                        "(pseudo matching-in-sensor, per Cisco Talos) and returns the "
                        "outcome. Whether the outcome is signed is not stated in the "
                        "sources read."
                    ),
                ),
            ),
            CatalogOption(
                id="fingerprint-host-matched",
                name="Reader matched by the operating system",
                summary="The ordinary design, for contrast: the template is a file on the drive.",
                details=L(
                    standard=(
                        "Microsoft documents the Windows default: each sensor "
                        "has a biometric database file on the system drive, "
                        "encrypted with a per-database key. Microsoft also notes "
                        "the exception that ControlVault belongs to, sensors "
                        "that complete matching on the fingerprint module and "
                        "store biometric data there. This option is not "
                        "something you order with SafeID; it is the row in the "
                        "comparison table that gives a non-zero count."
                    ),
                    novice=(
                        "This is how fingerprint sign-in ordinarily works on Windows, "
                        "described here for comparison. Microsoft documents that each "
                        "sensor has a biometric database file on the system drive, "
                        "encrypted with a key of its own. Microsoft also notes the "
                        "exception: sensors that complete the matching on the "
                        "fingerprint module itself and store the biometric data there. "
                        "ControlVault belongs to that exception. You do not order this "
                        "option with SafeID. It is here because it is the row in the "
                        "comparison table whose count is not zero."
                    ),
                    expert=(
                        "The Windows default per Microsoft: a per-sensor biometric "
                        "database file on the system drive, encrypted with a "
                        "per-database key, with an exception for match-on-module "
                        "sensors, which is where ControlVault sits. Not a SafeID "
                        "option; it is the comparison row with a non-zero count."
                    ),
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
                details=L(
                    standard=(
                        "Cisco Talos lists the smart-card reader among the "
                        "peripherals connected to the ControlVault board, and "
                        "Dell's July 2026 blog says smartcard data on its Pro 5 "
                        "and Pro 7 systems sits in ControlVault 3+. The card "
                        "keeps its own private key. Which card standards a given "
                        "model supports is a per-model specification the twin "
                        "does not list."
                    ),
                    novice=(
                        "Cisco Talos lists the smart-card reader among the devices "
                        "connected to the ControlVault board. Dell's July 2026 blog "
                        "says that on its Pro 5 and Pro 7 systems smartcard data sits "
                        "in ControlVault 3+. The card has a private key of its own, a "
                        "secret it uses to prove who it is, and it keeps that key to "
                        "itself. Which kinds of card a given PC model supports is a "
                        "per-model specification, and the twin does not list it."
                    ),
                    expert=(
                        "A ControlVault peripheral per Cisco Talos; Dell's July 2026 "
                        "blog puts smartcard data on Pro 5 and Pro 7 in ControlVault "
                        "3+. The card keeps its own private key. Supported card "
                        "standards are per-model and not listed."
                    ),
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
                details=L(
                    standard=(
                        "NFC is near-field communication. Talos names the NFC "
                        "reader as the third ControlVault peripheral. Talos also "
                        "recommends disabling the ControlVault services or "
                        "device on machines where none of the three readers is "
                        "used, since an unused reader is attack surface with no "
                        "benefit."
                    ),
                    novice=(
                        "NFC stands for near-field communication, the short-range "
                        "radio used by tap-to-read cards and badges. Talos names the "
                        "NFC reader as the third device on the ControlVault board. "
                        "Talos also gives a piece of advice. On machines where none of "
                        "the three readers is used, disable the ControlVault services "
                        "or the device. A reader nobody uses gives an attacker "
                        "something to attack and gives the owner nothing."
                    ),
                    expert=(
                        "The third ControlVault peripheral per Talos. Talos recommends "
                        "disabling the ControlVault services or device where no reader "
                        "is used: attack surface with no benefit."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="credential-store",
        name="What the chip stores",
        blurb=L(
            standard=(
                "Objects, each with a handle. The host is given the handle and "
                "never the object."
            ),
            novice=(
                "The chip stores each secret as an object and gives each "
                "object a handle, a reference number. The PC's main system is "
                "given the handle. It is never given the object itself."
            ),
            expert=(
                "Objects addressed by handle; the host holds handles only."
            ),
        ),
        limits="Capacity not published",
        region_ids=["secure-store"],
        options=[
            CatalogOption(
                id="biometric-templates",
                name="Biometric templates",
                summary="The enrolled fingerprints.",
                details=L(
                    standard=(
                        "A template is "
                        + term("biometric template", "a compact description of a fingerprint's features, built from several captures at enrolment")
                        + ". "
                        "Dell names biometric templates among the credentials "
                        "ControlVault stores within firmware. The trace uses "
                        "1,024 bytes for one, an illustrative figure."
                    ),
                    novice=(
                        "A template is not a picture of a fingerprint. It is a compact "
                        "description of the fingerprint's features, built from several "
                        "touches of the reader when the finger is first registered, "
                        "which is called enrolment. Dell names biometric templates "
                        "among the credentials that ControlVault stores within "
                        "firmware. The trace uses 1,024 bytes as the size of one "
                        "template. That figure is illustrative."
                    ),
                    expert=(
                        "A compact feature description built from several captures at "
                        "enrolment; among the credentials Dell says ControlVault "
                        "stores in firmware. The trace's 1,024 bytes is illustrative."
                    ),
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
                details=L(
                    standard=(
                        "Talos describes AES and HMAC keys held in "
                        "one-time-programmable (OTP) memory, used in the chip's "
                        "secure boot chain. They were the prize in the ReVault "
                        "research: with code running in the firmware, Talos "
                        "read them out and could then build firmware the chip "
                        "would accept."
                    ),
                    novice=(
                        "The chip has secret keys of its own. Talos describes them as "
                        "AES and HMAC keys, two standard kinds of cryptographic key, "
                        "held in one-time-programmable (OTP) memory, which can be "
                        "written once and never changed. The chip uses them in its "
                        "secure boot chain, the checks that make sure it starts only "
                        "firmware it trusts. These keys were the prize in the ReVault "
                        "research. Once Talos had its own code running inside the "
                        "firmware, it read the keys out, and could then build firmware "
                        "that the chip would accept as genuine."
                    ),
                    expert=(
                        "AES and HMAC keys in OTP memory, used in the secure boot "
                        "chain (Talos). The ReVault prize: with code execution in "
                        "firmware, Talos read them out and could build firmware the "
                        "chip would accept."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="host-interface",
        name="How the host talks to the chip",
        blurb=L(
            standard=(
                "A USB device, a driver, a command library. It is the only path "
                "across the boundary, in both the design and the attacks."
            ),
            novice=(
                "The PC's main system reaches the chip in one way only: the "
                "chip appears as a USB device, a driver talks to it, and a "
                "library of commands sits on top. Everything that crosses the "
                "boundary uses this path. That is true of the design, and it "
                "was true of the attacks."
            ),
            expert=(
                "USB device, driver, command library: the sole path across the "
                "boundary, for design and attacks alike."
            ),
        ),
        limits="Any host process can reach the command interface; rights are enforced by the firmware",
        region_ids=["usb-link", "host-os"],
        options=[
            CatalogOption(
                id="cv-command-interface",
                name="ControlVault command interface over USB",
                summary="More than 160 cv_ commands, serialised and sent to the firmware.",
                details=L(
                    standard=(
                        "Per Talos: the board enumerates as a USB device; a "
                        "kernel driver (cvusbdrv.sys) exposes it; a user-mode "
                        "library (bcmbipdll.dll) offers the commands, which are "
                        "serialised, sent, dispatched by the firmware and "
                        "answered. Talos notes that a non-administrative Windows "
                        "user can interact with the firmware through these "
                        "interfaces, which is what made the firmware flaws "
                        "reachable."
                    ),
                    novice=(
                        "This is Talos's account. The ControlVault board shows up to "
                        "the PC as a USB device. A driver inside Windows "
                        "(cvusbdrv.sys) makes it reachable. A library that ordinary "
                        "programs can load (bcmbipdll.dll) offers the commands. Each "
                        "command is packed into a message, sent to the chip, handed by "
                        "the firmware to the right routine, and answered. Talos notes "
                        "that a Windows user without administrator rights can talk to "
                        "the firmware through these interfaces. That is why the flaws "
                        "in the firmware could be reached at all."
                    ),
                    expert=(
                        "Per Talos: USB enumeration, kernel driver cvusbdrv.sys, "
                        "user-mode library bcmbipdll.dll; commands are serialised, "
                        "sent, dispatched by firmware and answered. A "
                        "non-administrative user can reach the firmware this way, "
                        "which made the firmware flaws reachable."
                    ),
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
        blurb=L(
            standard=(
                "A fingerprint never signs anything. It releases a private key, "
                "and that key lives in the TPM."
            ),
            novice=(
                "A fingerprint does not sign you in by itself. A correct "
                "fingerprint gives Windows permission to use a private key, a "
                "secret number that proves who you are, and that key is kept "
                "in the TPM chip."
            ),
            expert=(
                "The biometric releases a TPM-held private key; the key does "
                "the signing."
            ),
        ),
        limits="One Windows Hello container per user per device (Microsoft)",
        region_ids=["sign-in", "tpm", "host-memory"],
        options=[
            CatalogOption(
                id="hello-key-in-tpm",
                name="Windows Hello key pair in the TPM",
                summary="Generated at enrolment, bound to the TPM, not exportable.",
                details=L(
                    standard=(
                        "Microsoft: the key pair is bound to the Trusted "
                        "Platform Module if one is available; the private key "
                        "cannot be exported; a PIN or biometric gesture triggers "
                        "Windows to use it to sign data sent to the identity "
                        "provider."
                    ),
                    novice=(
                        "Sign-in with Windows Hello rests on a pair of keys made when "
                        "the user first sets it up: a private key that stays secret "
                        "and a public key that can be shared. According to Microsoft, "
                        "the pair is tied to the Trusted Platform Module if the PC has "
                        "one, and the private key cannot be copied out. A PIN or a "
                        "biometric gesture such as a fingerprint triggers Windows to "
                        "use the private key to sign data sent to the identity "
                        "provider, the service that checks who is signing in."
                    ),
                    expert=(
                        "Per Microsoft: key pair bound to the TPM where available, "
                        "private key non-exportable; a PIN or biometric gesture "
                        "triggers Windows to sign data sent to the identity provider "
                        "with it."
                    ),
                ),
            ),
            CatalogOption(
                id="session-token",
                name="The session token that follows",
                summary="A Kerberos ticket or primary refresh token, held by the host.",
                details=L(
                    standard=(
                        "After sign-in Windows holds a token for single sign-on. "
                        "It has to be on the host to be used. Malware with full "
                        "host privileges can use it while it is valid. No SafeID "
                        "option changes that, and the trace counts it "
                        "separately from credentials for that reason."
                    ),
                    novice=(
                        "After a successful sign-in, Windows holds a token: a piece of "
                        "data that lets the user reach other services without signing "
                        "in again, which is called single sign-on. A token has to be "
                        "on the PC to be used. Malware that has full control of the PC "
                        "can therefore use it for as long as it is valid. No SafeID "
                        "option changes that. This is why the trace counts the token "
                        "separately from credentials."
                    ),
                    expert=(
                        "The SSO token must be on the host to be used, so fully "
                        "privileged malware can use it while valid. No SafeID option "
                        "changes that; the trace counts it separately from credentials."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="firmware-state",
        name="ControlVault firmware state",
        blurb=L(
            standard=(
                "The chip is only as trustworthy as the firmware it is running. "
                "This is the setting that decides whether the boundary holds."
            ),
            novice=(
                "The chip can only be trusted as far as its firmware, the "
                "software it runs, can be trusted. Whether that firmware is up "
                "to date decides whether the wall between the chip and the "
                "rest of the PC holds."
            ),
            expert=(
                "The boundary is only as good as the firmware version."
            ),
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
                details=L(
                    standard=(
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
                    novice=(
                        "ReVault is the name Cisco Talos gave to five security flaws "
                        "it disclosed in August 2025. Four were in the chip's "
                        "firmware: CVE-2025-24311 and CVE-2025-25050, in which the "
                        "firmware reads or writes outside the memory it should, "
                        "CVE-2025-25215, in which it can be made to free memory of an "
                        "attacker's choosing, and CVE-2025-24922, a stack overflow. "
                        "The fifth, CVE-2025-24919, was in the Windows interface, "
                        "which handled incoming data unsafely. Talos demonstrated what "
                        "an attacker could do with them. Key material could be read "
                        "from the chip. Modified firmware could be installed, and it "
                        "stayed in place when Windows was reinstalled. Tampered "
                        "firmware gave a path back to SYSTEM, the highest level of "
                        "control over the PC. And the fingerprint reader could be made "
                        "to accept any finger."
                    ),
                    expert=(
                        "Cisco Talos, August 2025: CVE-2025-24311 and CVE-2025-25050 "
                        "(out-of-bounds), CVE-2025-25215 (arbitrary free), "
                        "CVE-2025-24922 (stack overflow) in firmware, and "
                        "CVE-2025-24919 (unsafe deserialization) in the Windows "
                        "interface. Demonstrated: key extraction, firmware implant "
                        "persisting across a Windows reinstall, firmware-to-SYSTEM on "
                        "the host, and a reader accepting any finger."
                    ),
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
                details=L(
                    standard=(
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
                    novice=(
                        "FIPS 140-3 is the US government's standard for hardware and "
                        "software that do cryptography, and Level 3 is a level that "
                        "requires resistance to physical tampering. Dell's datasheet "
                        "says ControlVault is FIPS 140-3 Level 3 certified, 'which "
                        "means it provides physical security and is tamper-proof', and "
                        "that no other embedded PC biometric solution has this level "
                        "of validation from NIST. Those are Dell's statements. The "
                        "certificate number is not given in the documents read for "
                        "this twin. ReVault has to be mentioned alongside. A module "
                        "that has passed validation can still have firmware flaws that "
                        "attackers can use, and this one did."
                    ),
                    expert=(
                        "Dell's datasheet: FIPS 140-3 Level 3 certified, 'which means "
                        "it provides physical security and is tamper-proof', and "
                        "unique among embedded PC biometric solutions in NIST "
                        "validation. Dell's statements; no certificate number in the "
                        "documents read. ReVault is the footnote: validated modules "
                        "can still carry exploitable firmware flaws, and this one did."
                    ),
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
                summary=term("chassis intrusion detection", "A BIOS setting that flags the case having been opened")
                + ".",
                details=L(
                    standard=(
                        "Talos's physical attack needs the laptop opened to "
                        "reach the board's USB connection. Chassis intrusion "
                        "detection can flag that, on models that have it, but "
                        "only if it was enabled beforehand."
                    ),
                    novice=(
                        "One of the attacks Talos showed is physical. The attacker has "
                        "to open the laptop to reach the USB connection on the "
                        "ControlVault board. Some models can detect that the case has "
                        "been opened and flag it, a feature called chassis intrusion "
                        "detection. It only helps on models that have it, and only if "
                        "it was switched on beforehand."
                    ),
                    expert=(
                        "Talos's physical attack requires opening the laptop to reach "
                        "the board's USB connection. Chassis intrusion detection flags "
                        "that where fitted, and only if enabled beforehand."
                    ),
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
                details=L(
                    standard=(
                        "Talos: if the fingerprint, smart-card and NFC readers "
                        "are not in use, the ControlVault services and device "
                        "can be disabled. Talos also suggests not relying on "
                        "fingerprint login when the risk of physical access is "
                        "high, such as a laptop left in a hotel room. Dell's "
                        "advisory links a support article on disabling "
                        "ControlVault."
                    ),
                    novice=(
                        "This is Talos's advice. If nobody uses the fingerprint, "
                        "smart-card or NFC readers on a machine, the ControlVault "
                        "services and the device can be switched off. Talos also "
                        "suggests not relying on fingerprint login when there is a "
                        "high risk that someone else could get their hands on the "
                        "laptop, for example when it is left in a hotel room. Dell's "
                        "advisory links to a support article on how to disable "
                        "ControlVault."
                    ),
                    expert=(
                        "Talos: disable the ControlVault services and device where no "
                        "reader is used, and avoid fingerprint login when "
                        "physical-access risk is high (a laptop left in a hotel room). "
                        "Dell's advisory links a support article on disabling "
                        "ControlVault."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="management",
        name="Management and handover",
        blurb=L(
            standard=(
                "Keeping a secret off the host also keeps it away from the "
                "things that clean the host. A laptop changing hands needs its "
                "security chips dealt with separately."
            ),
            novice=(
                "The same design that keeps a fingerprint away from Windows "
                "also keeps it away from the usual ways of cleaning Windows. "
                "Before a laptop is passed on, its two security chips have to "
                "be dealt with as separate jobs."
            ),
            expert=(
                "Off-host secrets survive host cleaning; handle both security "
                "chips separately at retirement."
            ),
        ),
        limits="The twin's planner, not a Dell procedure",
        region_ids=["secure-store", "tpm", "host-drive"],
        options=[
            CatalogOption(
                id="retirement-planner",
                name="Retirement planner",
                summary="Tick the actions and see what the laptop still carries.",
                details=L(
                    standard=(
                        "The Retire the laptop page applies a reimage, a drive "
                        "erase, a TPM clear, a ControlVault clear and a firmware "
                        "update to what the trace leaves behind, and marks how "
                        "well each removal is sourced. A reimage and a drive "
                        "erase alone leave the template and the keys."
                    ),
                    novice=(
                        "The page called Retire the laptop lets you tick five "
                        "clean-up jobs and see what is still on the machine "
                        "afterwards. It also says how sure it is about each "
                        "one. Reinstalling Windows and wiping the drive are not "
                        "enough: the stored fingerprint and the secret keys "
                        "are still there."
                    ),
                    expert=(
                        "Five actions over the final ledger, each with its "
                        "source state. Reimage plus erase leaves template and "
                        "keys."
                    ),
                ),
            ),
        ],
    ),
]
