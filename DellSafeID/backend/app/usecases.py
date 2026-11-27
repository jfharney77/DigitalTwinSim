"""Use-case build sheets for the SafeID twin — backend data. Every
``category_id``/``option_id`` must resolve against catalog.py (enforced in
tests/test_catalog.py). The three organizations are representative, not
reported deployments. Byte counts in the outcomes are the twin's illustrative
ledger; vendor statements are labelled with the vendor's name."""

from __future__ import annotations

from .models import Stat, UseCase, UseCaseItem

USE_CASES: list[UseCase] = [
    UseCase(
        id="fingerprint-fleet",
        title="A fleet that signs in by fingerprint and assumes hosts get compromised",
        summary=(
            "A professional-services firm issues laptops with fingerprint "
            "sign-in and plans for the day one of them runs malware. The "
            "trace this twin plays."
        ),
        narrative=[
            (
                "The firm's reasoning starts from an asymmetry. A password "
                "that leaks is changed in a minute. A session that is stolen "
                "is revoked. A fingerprint template that leaks cannot be "
                "reissued, and the person it belongs to has ten fingers for "
                "life. So the firm is willing to pay for the one property "
                "that matters for biometrics: that the template is never in "
                "a place host software can read. On a ControlVault laptop "
                "the reader is wired to the chip, the template is built and "
                "stored there, and Windows holds a handle."
            ),
            (
                "The firm does not treat this as the end of the matter. "
                "When a laptop is compromised the session token on it is "
                "still stolen, so the response plan revokes sessions and "
                "rebuilds the host exactly as it would without SafeID. What "
                "changes is the last line of the plan: nobody is asked to "
                "re-enrol, because nothing was taken that enrolment "
                "created. The firm also tracks ControlVault firmware "
                "versions as it tracks BIOS versions, since the 2025 ReVault "
                "flaws showed that an unpatched chip can be taken over from "
                "an ordinary user account."
            ),
        ],
        config=[
            UseCaseItem(category_id="safeid-option", option_id="safeid-controlvault", qty=1,
                        rationale="The template has to be stored and matched off the host; a TPM alone does not do that."),
            UseCaseItem(category_id="safeid-option", option_id="safeid-dtpm", qty=1,
                        rationale="Standard on the laptop, and where the Windows Hello private key lives."),
            UseCaseItem(category_id="fingerprint", option_id="fingerprint-on-controlvault", qty=1,
                        rationale="The reader the staff actually use, on the chip's side of the link."),
            UseCaseItem(category_id="sign-in-key", option_id="hello-key-in-tpm", qty=1,
                        rationale="The fingerprint releases this key; the key does the signing."),
            UseCaseItem(category_id="sign-in-key", option_id="session-token", qty=1,
                        rationale="Listed because it is what a compromised host does lose."),
            UseCaseItem(category_id="firmware-state", option_id="firmware-fixed", qty=1,
                        rationale="The boundary is only as good as the firmware behind it."),
        ],
        outcomes=[
            Stat(label="Credential bytes on the host, every step", value="0 (computed from the ledger)"),
            Stat(label="Found by malware reading 544 GB of host memory and drive", value="0 credential bytes; a 4-byte handle; a session token (illustrative sizes)"),
            Stat(label="Re-enrolment forced by a host compromise", value="None"),
            Stat(label="Still required after a compromise", value="Revoke sessions, rebuild the host"),
        ],
    ),
    UseCase(
        id="badge-sign-in",
        title="A regulated office that signs in with a badge",
        summary=(
            "An agency whose staff insert a smart card to sign in, and whose "
            "auditors ask which parts of the path have been independently "
            "validated."
        ),
        narrative=[
            (
                "Here the credential is not a finger but a card: a badge "
                "with its own chip and its own private key, inserted into "
                "the laptop's reader, or tapped against it. The card never "
                "gives up its key, so the question is what sits between the "
                "card and the network. On a ControlVault system the "
                "smart-card and NFC readers are peripherals of the "
                "ControlVault board, the same position the fingerprint "
                "reader holds in the trace."
            ),
            (
                "The auditors' question is about evidence. Dell states that "
                "ControlVault is FIPS 140-3 Level 3 certified and its TPMs "
                "Level 1; FIPS 140-3 is the US government standard for "
                "cryptographic modules, and Level 3 adds physical "
                "tamper-resistance and identity-based authentication to the "
                "lower levels. The agency records both claims as Dell's, "
                "asks for the certificate numbers, which the datasheet does "
                "not give, and records one more fact beside them: the "
                "validated chip needed five security fixes in 2025. A "
                "certificate and a patch level are separate columns in "
                "their register."
            ),
        ],
        config=[
            UseCaseItem(category_id="safeid-option", option_id="safeid-controlvault", qty=1,
                        rationale="Puts the card readers behind the chip."),
            UseCaseItem(category_id="smart-card", option_id="contacted-smart-card", qty=1,
                        rationale="The badge slot staff sign in with."),
            UseCaseItem(category_id="contactless", option_id="nfc-reader-option", qty=1,
                        rationale="For contactless badges at shared desks."),
            UseCaseItem(category_id="certification", option_id="fips-140-3-level-3", qty=1,
                        rationale="The claim the auditors asked about, recorded as Dell's."),
            UseCaseItem(category_id="firmware-state", option_id="firmware-fixed", qty=1,
                        rationale="Tracked beside the certificate, not instead of it."),
            UseCaseItem(category_id="hardening", option_id="chassis-intrusion", qty=1,
                        rationale="The physical attack path starts with opening the case."),
        ],
        outcomes=[
            Stat(label="Readers behind the chip", value="Smart card and NFC (Cisco Talos's description of the board)"),
            Stat(label="ControlVault validation", value="FIPS 140-3 Level 3 (Dell's statement)"),
            Stat(label="TPM validation", value="FIPS 140-3 Level 1 (Dell's statement)"),
            Stat(label="Certificate numbers", value="Not in the documents read for this twin"),
        ],
    ),
    UseCase(
        id="after-revault",
        title="An administrator working through the ReVault advisory",
        summary=(
            "Several hundred Latitude and Precision laptops, an advisory "
            "rated critical, and the question of what to do before and "
            "after the firmware update lands."
        ),
        narrative=[
            (
                "The advisory, DSA-2025-053, lists about a hundred models "
                "and two firmware lines. The first job is inventory: which "
                "machines have ControlVault at all, and which package "
                "version each is on. The fix is a driver and firmware "
                "package, 5.15.10.14 or later for ControlVault3 and "
                "6.2.26.36 or later for ControlVault3 Plus, delivered "
                "through Windows Update or from Dell's site."
            ),
            (
                "The second job is deciding what to do about machines that "
                "cannot be updated at once. Cisco Talos's advice is "
                "practical. Where nobody uses the fingerprint, smart-card "
                "or NFC readers, disable the ControlVault services and "
                "device. Where people travel, consider turning off "
                "fingerprint login for the trip, since the physical attack "
                "needs only time alone with the laptop. Enable chassis "
                "intrusion detection where the model has it. And watch for "
                "unexpected crashes of the Windows Biometric Service or the "
                "Credential Vault services, which Talos lists as a possible "
                "sign of an attempt."
            ),
            (
                "The administrator's note to management is two sentences. "
                "The design did what it was bought for: no fingerprint "
                "template was ever on a host drive to be stolen. The chip "
                "that makes that true is a computer with its own firmware, "
                "and it is now on the patch schedule with everything else."
            ),
        ],
        config=[
            UseCaseItem(category_id="security-chip", option_id="controlvault-3", qty=1,
                        rationale="One of the two affected lines to inventory."),
            UseCaseItem(category_id="security-chip", option_id="controlvault-3-plus", qty=1,
                        rationale="The other."),
            UseCaseItem(category_id="firmware-state", option_id="firmware-unpatched", qty=1,
                        rationale="Where the fleet starts."),
            UseCaseItem(category_id="firmware-state", option_id="firmware-fixed", qty=1,
                        rationale="Where it has to end."),
            UseCaseItem(category_id="hardening", option_id="disable-when-unused", qty=1,
                        rationale="For machines with readers nobody uses, and as a stopgap."),
            UseCaseItem(category_id="hardening", option_id="chassis-intrusion", qty=1,
                        rationale="Detects the opened case the physical attack requires."),
            UseCaseItem(category_id="hardening", option_id="enhanced-sign-in-security", qty=1,
                        rationale="Talos says it can detect inappropriate ControlVault firmware."),
            UseCaseItem(category_id="host-interface", option_id="cv-command-interface", qty=1,
                        rationale="The interface the flaws were reached through; worth understanding."),
        ],
        outcomes=[
            Stat(label="Vulnerabilities (Cisco Talos)", value="5: four in firmware, one in the Windows interface"),
            Stat(label="Fixed packages (Dell)", value="ControlVault3 5.15.10.14, ControlVault3 Plus 6.2.26.36, or later"),
            Stat(label="Advisory first published (Dell)", value="13 June 2025"),
            Stat(label="What the host-side counter shows on unpatched firmware", value="Still 0: it cannot see inside the chip"),
        ],
    ),
]
