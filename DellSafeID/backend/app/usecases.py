"""Use-case build sheets for the SafeID twin — backend data. Every
``category_id``/``option_id`` must resolve against catalog.py (enforced in
tests/test_catalog.py). The three organizations are representative, not
reported deployments. Byte counts in the outcomes are the twin's illustrative
ledger; vendor statements are labelled with the vendor's name."""

from __future__ import annotations

from twinkit.glossary import term

from .leveling import L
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
            L(
                standard=(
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
                novice=(
                    "The firm's thinking begins with a difference between kinds of "
                    "secret. If a password leaks, it can be changed in a minute. "
                    "If a signed-in session is stolen, it can be cancelled. A "
                    "fingerprint template, the stored description of a "
                    "fingerprint, is different. If it leaks, it cannot be "
                    "replaced, and its owner has the same ten fingers for life. So "
                    "the firm is willing to pay for the one property that matters "
                    "for biometrics: the template is never anywhere that software "
                    "on the PC can read it. On a laptop with ControlVault, the "
                    "reader is wired to the security chip. The template is built "
                    "in the chip and stored in the chip. Windows holds only a "
                    "handle, a reference number for it."
                ),
                expert=(
                    "The asymmetry: a leaked password is changed and a stolen "
                    "session revoked, but a leaked template cannot be reissued. So "
                    "the firm pays for the one biometric property that matters, "
                    "that host software can never read the template. With "
                    "ControlVault the reader is wired to the chip, the template is "
                    "built and stored there, and Windows holds a handle."
                ),
            ),
            L(
                standard=(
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
                novice=(
                    "The firm does not stop there. When malware gets onto a "
                    "laptop, the session token on it, the data that keeps the user "
                    "signed in, is still stolen. So the response plan cancels "
                    "sessions and rebuilds the laptop exactly as it would without "
                    "SafeID. The change is in the last line of the plan. Nobody is "
                    "asked to register their fingerprints again, because nothing "
                    "that registration created was taken. The firm also keeps "
                    "track of the ControlVault firmware version on every laptop, "
                    "as it does for BIOS versions. The ReVault flaws of 2025 "
                    "showed that a chip without the fixes can be taken over from "
                    "an ordinary user account."
                ),
                expert=(
                    "Not the end of the matter: a compromised laptop still loses "
                    "its session token, so sessions are revoked and the host "
                    "rebuilt as without SafeID. The difference is that nobody "
                    "re-enrols, since nothing enrolment created was taken. "
                    "ControlVault firmware versions are tracked like BIOS "
                    "versions, because ReVault showed an unpatched chip can be "
                    "taken over from an ordinary user account."
                ),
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
            L(
                standard=(
                    "Here the credential is not a finger but a card: a badge "
                    "with its own chip and its own private key, inserted into "
                    "the laptop's reader, or tapped against it. The card never "
                    "gives up its key, so the question is what sits between the "
                    "card and the network. On a ControlVault system the "
                    "smart-card and NFC readers are peripherals of the "
                    "ControlVault board, the same position the fingerprint "
                    "reader holds in the trace."
                ),
                novice=(
                    "In this office people sign in with a card, not a finger. The "
                    "card is a badge with a chip of its own and a private key of "
                    "its own, a secret it uses to prove who it is. Staff insert it "
                    "into the laptop's reader or tap it against the laptop. The "
                    "card never gives up its key. So the question is what stands "
                    "between the card and the network. On a system with "
                    "ControlVault, the smart-card reader and the NFC (tap) reader "
                    "are connected to the ControlVault board. That is the same "
                    "position the fingerprint reader has in the trace."
                ),
                expert=(
                    "The credential is a badge with its own chip and private key, "
                    "inserted or tapped. The card never gives up its key, so the "
                    "question is what sits between card and network. On "
                    "ControlVault systems the smart-card and NFC readers are "
                    "peripherals of the ControlVault board, where the fingerprint "
                    "reader sits in the trace."
                ),
            ),
            L(
                standard=(
                    "The auditors' question is about evidence. Dell states that "
                    "ControlVault is FIPS 140-3 Level 3 certified and its TPMs "
                    "Level 1; FIPS 140-3 is "
                    + term("FIPS 140-3", "the US government standard for cryptographic modules")
                    + ", and Level 3 adds physical "
                    "tamper-resistance and identity-based authentication to the "
                    "lower levels. The agency records both claims as Dell's, "
                    "asks for the certificate numbers, which the datasheet does "
                    "not give, and records one more fact beside them: the "
                    "validated chip needed five security fixes in 2025. A "
                    "certificate and a patch level are separate columns in "
                    "their register."
                ),
                novice=(
                    "The auditors want evidence. FIPS 140-3 is the US government's "
                    "standard for hardware and software that do cryptography. It "
                    "has levels, and Level 3 adds resistance to physical tampering "
                    "and identity-based authentication to what the lower levels "
                    "require. Dell states that ControlVault is certified at Level "
                    "3 and its TPMs at Level 1. The agency writes both down as "
                    "Dell's claims. It asks for the certificate numbers, which the "
                    "datasheet does not give. And it writes one more fact next to "
                    "them: the validated chip needed five security fixes in 2025. "
                    "In the agency's register, a certificate and a patch level go "
                    "in separate columns."
                ),
                expert=(
                    "Evidence: Dell states ControlVault is FIPS 140-3 Level 3 and "
                    "its TPMs Level 1 (Level 3 adds physical tamper-resistance and "
                    "identity-based authentication). The agency records both as "
                    "Dell's claims, asks for the certificate numbers the datasheet "
                    "omits, and notes that the validated chip needed five security "
                    "fixes in 2025. Certificate and patch level are separate "
                    "columns."
                ),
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
            L(
                standard=(
                    "The advisory, DSA-2025-053, lists about a hundred models "
                    "and two firmware lines. The first job is inventory: which "
                    "machines have ControlVault at all, and which package "
                    "version each is on. The fix is a driver and firmware "
                    "package, 5.15.10.14 or later for ControlVault3 and "
                    "6.2.26.36 or later for ControlVault3 Plus, delivered "
                    "through Windows Update or from Dell's site."
                ),
                novice=(
                    "Dell's advisory, DSA-2025-053, lists about a hundred PC "
                    "models and two lines of ControlVault firmware. The first job "
                    "is to take stock: which machines have ControlVault at all, "
                    "and which version of the package each one is running. The fix "
                    "is a package containing a driver and new firmware. The "
                    "version has to be 5.15.10.14 or later for ControlVault3, and "
                    "6.2.26.36 or later for ControlVault3 Plus. It arrives through "
                    "Windows Update or can be downloaded from Dell's site."
                ),
                expert=(
                    "DSA-2025-053: about a hundred models, two firmware lines. "
                    "First, inventory which machines have ControlVault and at what "
                    "package version. Fix: driver and firmware package 5.15.10.14 "
                    "or later (ControlVault3) or 6.2.26.36 or later (ControlVault3 "
                    "Plus), via Windows Update or Dell's site."
                ),
            ),
            L(
                standard=(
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
                novice=(
                    "The second job is to decide what to do about machines that "
                    "cannot be updated straight away. The advice from Cisco Talos "
                    "is practical, and has four parts. Where nobody uses the "
                    "fingerprint, smart-card or NFC readers, switch off the "
                    "ControlVault services and the device. Where people travel, "
                    "consider turning off fingerprint login for the trip, because "
                    "the physical attack needs nothing more than time alone with "
                    "the laptop. Where a model can detect its case being opened, "
                    "switch that detection on. And watch for unexpected crashes of "
                    "the Windows Biometric Service or the Credential Vault "
                    "services. Talos lists such crashes as a possible sign that "
                    "someone has tried an attack."
                ),
                expert=(
                    "For machines that cannot be updated at once, Talos's advice: "
                    "disable the ControlVault services and device where no reader "
                    "is used; consider disabling fingerprint login when "
                    "travelling, since the physical attack needs only time alone "
                    "with the laptop; enable chassis intrusion detection where "
                    "fitted; and watch for unexpected crashes of the Windows "
                    "Biometric Service or Credential Vault services as a possible "
                    "sign of an attempt."
                ),
            ),
            L(
                standard=(
                    "The administrator's note to management is two sentences. "
                    "The design did what it was bought for: no fingerprint "
                    "template was ever on a host drive to be stolen. The chip "
                    "that makes that true is a computer with its own firmware, "
                    "and it is now on the patch schedule with everything else."
                ),
                novice=(
                    "The administrator's note to management makes two points. "
                    "First, the design did what it was bought for: there was never "
                    "a fingerprint template on a laptop's drive for anyone to "
                    "steal. Second, the chip that makes this true is itself a "
                    "computer with its own firmware, so from now on it is kept up "
                    "to date on the same schedule as everything else."
                ),
                expert=(
                    "The note to management: no template was ever on a host drive "
                    "to steal, and the chip that ensures it is a computer with "
                    "firmware, now on the patch schedule."
                ),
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
