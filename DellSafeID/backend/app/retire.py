"""Retiring the laptop: what each handover action takes off it.

The secrets the trace keeps away from the host also sit out of reach of the
things that clean the host. This module applies the usual retirement actions
to the holdings left at the last step of the trace and reports what remains.
Pure, like ``engine.py``: an action is a set of (holding, region) pairs it
removes, and the bytes that remain are counted by the engine's own functions.

The rule for every pair: a removal is counted only where something supports
it. Where nothing read for this twin says an action reaches a piece of data,
the data is counted as still there. Each removal carries a ``SourceState``.

Two places where the sources decided against the obvious row:

* The chip's device keys are in one-time-programmable memory (Cisco Talos), so
  no action here removes them.
* A firmware update is not counted as removing an implant. Talos writes that
  an implant could ignore new firmware updates.
"""

from __future__ import annotations

from .engine import (
    FIXED_CV3,
    FIXED_CV3_PLUS,
    ZONES,
    bytes_in,
    credential_bytes_on_host,
    credential_bytes_readable_from,
    simulate,
)
from .leveling import L
from .models import (
    Holding,
    RetireAction,
    RetireEffect,
    RetireImplant,
    RetireKept,
    RetireOrderStep,
    RetireResponse,
    SourceLink,
)

#: The chip's own keys, made with the chip: a device identity, not the user's.
FACTORY_HOLDING = "device-keys"

SOURCES: tuple[SourceLink, ...] = (
    SourceLink(
        label="Troubleshoot the TPM: what clearing removes (Microsoft Learn)",
        url="https://learn.microsoft.com/en-us/windows/security/hardware-security/tpm/initialize-and-configure-ownership-of-the-tpm",
    ),
    SourceLink(
        label="Reset your PC (Microsoft Support)",
        url="https://support.microsoft.com/en-us/windows/reset-your-pc-0ef73740-b927-549b-b7c9-e6f2b48d275e",
    ),
    SourceLink(
        label="Fingerprint enrollment types on Dell laptops (Dell article 000370873)",
        url="https://www.dell.com/support/kbdoc/en-us/000370873/how-to-identify-fingerprint-enrollment-types-and-numbers-on-dell-laptops",
    ),
    SourceLink(
        label="How to reset fingerprint reader credentials (Dell article SLN286324; search excerpt only, page not opened)",
        url="https://www.dell.com/support/article/de-de/sln286324/how-to-reset-fingerprint-reader-credentials",
    ),
    SourceLink(
        label="ReVault: when your SoC turns against you (Cisco Talos, 5 August 2025)",
        url="https://blog.talosintelligence.com/revault-when-your-soc-turns-against-you/",
    ),
    SourceLink(
        label="ReVault, the second Cisco Talos post: firmware and exploitation detail (9 August 2025)",
        url="https://blog.talosintelligence.com/revault-when-your-soc-turns-against-you-2",
    ),
)

# --- the actions -----------------------------------------------------------

_TOKEN_RESTART = L(
    standard=(
        "The action restarts the machine, and what was in memory goes. That "
        "does not revoke the session: the identity provider has to do that."
    ),
    novice=(
        "This job restarts the laptop, and a restart empties its working "
        "memory, including the temporary sign-in pass. The pass is not thereby "
        "cancelled. Only the service that issued it can cancel it."
    ),
    expert="Restart drops the in-memory token; revocation is still at the IdP.",
)

_HANDLE_GONE = L(
    standard=(
        "The handle is a few bytes on the system drive. It goes with the files; "
        "it was only ever a reference to an object in the chip."
    ),
    novice=(
        "The handle is like a cloakroom ticket kept on the drive. It goes when "
        "the drive's contents go. The coat, the stored fingerprint, is not on "
        "the drive."
    ),
    expert="Handle is a drive-resident reference; goes with the files.",
)

_NOT_THE_CHIPS = L(
    standard=(
        "Not the template or either key. Dell says ControlVault is isolated "
        "from Windows and the storage drive, and Talos says altered firmware "
        "can survive a Windows reinstall. That a reinstall leaves the stored "
        "template is the twin's reading of those two statements."
    ),
    novice=(
        "It does not remove the stored fingerprint or the secret keys. Dell "
        "says the security chip is kept apart from Windows and from the drive. "
        "The security firm Cisco Talos says tampered chip software can stay "
        "after Windows is installed again. From these two the twin concludes "
        "that a reinstall leaves the stored fingerprint where it was."
    ),
    expert=(
        "Template and keys untouched: inferred from Dell's isolation statement "
        "and Talos's reinstall persistence."
    ),
)

_ACTIONS: tuple[RetireAction, ...] = (
    RetireAction(
        id="firmware",
        label="Update ControlVault firmware",
        summary=L(
            standard=(
                "Install Dell's fixed package. It repairs the ReVault flaws; "
                "it is not a way of erasing what the chip stores."
            ),
            novice=(
                "Put the newest built-in software on the security chip. It "
                "closes the holes found in 2025. It does not wipe what the chip "
                "has stored."
            ),
            expert="Fixed ControlVault package; patches, does not erase.",
        ),
        removes=[
            RetireEffect(holding_id="session-token", state="reading", basis=_TOKEN_RESTART),
        ],
        leaves=L(
            standard=(
                "Not the template: nothing read says an update erases stored "
                "objects, so the twin counts it as kept. Not an implant either: "
                "Talos writes that an implant could ignore new firmware updates."
            ),
            novice=(
                "It does not remove the stored fingerprint: nothing the twin "
                "read says it does, so the twin assumes it stays. It cannot be "
                "trusted to remove tampered software either. Cisco Talos warns "
                "that such software could simply ignore the update."
            ),
            expert="Template kept (no erase documented); an implant could ignore it (Talos).",
        ),
        leaves_state="reading",
    ),
    RetireAction(
        id="cv-clear",
        label="Clear ControlVault",
        summary=L(
            standard=(
                "Erase the objects the chip stores for users. An assumption: "
                "Dell's article on it was seen only as a search excerpt and "
                "describes tools for older systems."
            ),
            novice=(
                "Tell the security chip to forget what it stored for its users. "
                "The twin is not certain how this is done on a current laptop. "
                "It saw Dell's instructions only as a short extract in a search "
                "result, and they describe tools for older machines."
            ),
            expert="Clear vault objects. Assumed from an unopened Dell article; older tooling.",
        ),
        removes=[
            RetireEffect(
                holding_id="template", state="excerpt",
                basis=L(
                    standard=(
                        "Dell's article SLN286324, as excerpted by a search, "
                        "lists a re-imaged system as a reason to clear the "
                        "credential vault and gives a way to do it. Check that "
                        "your model has such a tool, and that the finger is "
                        "gone afterwards. If you cannot, count the template as "
                        "still there."
                    ),
                    novice=(
                        "A short extract of a Dell help article says that after "
                        "Windows has been reinstalled, the chip's store should "
                        "be cleared, and names a way to do it. The twin could "
                        "not open the page. Check that your laptop has such a "
                        "tool and that the old fingerprint no longer works. If "
                        "you cannot check, assume the fingerprint is still there."
                    ),
                    expert=(
                        "SLN286324 excerpt only: clear after re-image. Verify "
                        "per model, else count the template as present."
                    ),
                ),
            ),
        ],
        leaves=L(
            standard=(
                "Not the chip's device keys, which are in one-time-programmable "
                "memory, and nothing in the TPM, which is a different chip."
            ),
            novice=(
                "It does not remove the keys the chip was made with, which are "
                "written into memory that can only be written once. It does "
                "nothing to the TPM, the other security chip."
            ),
            expert="OTP device keys and the TPM are out of its reach.",
        ),
        leaves_state="reading",
    ),
    RetireAction(
        id="tpm-clear",
        label="Clear the TPM",
        summary=L(
            standard=(
                "Return the TPM to an unowned state. Microsoft says to do it "
                "from Windows, not from the firmware setup screen."
            ),
            novice=(
                "Reset the laptop's other security chip, the TPM, to as if "
                "nobody had used it. Microsoft says to do this from inside "
                "Windows, not from the screen you reach before Windows starts."
            ),
            expert="TPM to unowned, from the OS (tpm.msc), per Microsoft.",
        ),
        removes=[
            RetireEffect(
                holding_id="hello-private-key", state="read",
                basis=L(
                    standard=(
                        "Microsoft: clearing the TPM loses all created keys "
                        "associated with it, and data protected by those keys, "
                        "such as a sign-in PIN."
                    ),
                    novice=(
                        "Microsoft says that clearing the TPM loses every key "
                        "that was made with it, and everything those keys "
                        "protected, such as a sign-in PIN."
                    ),
                    expert="Microsoft: all TPM-associated keys are lost.",
                ),
            ),
            RetireEffect(holding_id="session-token", state="reading", basis=_TOKEN_RESTART),
        ],
        leaves=L(
            standard=(
                "Not the fingerprint template: it is stored in ControlVault, "
                "which is not the TPM."
            ),
            novice=(
                "It does not remove the stored fingerprint. That is kept in the "
                "other chip, ControlVault."
            ),
            expert="Template is in ControlVault, not the TPM.",
        ),
        leaves_state="reading",
    ),
    RetireAction(
        id="erase",
        label="Erase the drive",
        summary=L(
            standard=(
                "Sanitize the system drive, for example with Windows' Clean "
                "data option, which Microsoft suggests before selling a PC."
            ),
            novice=(
                "Wipe the laptop's drive so that old files are hard to recover. "
                "Windows has a Clean data option for this, and Microsoft "
                "suggests it before a PC is sold or given away."
            ),
            expert="Drive sanitize (e.g. Reset with Clean data).",
        ),
        removes=[
            RetireEffect(holding_id="object-handle", state="reading", basis=_HANDLE_GONE),
            RetireEffect(holding_id="session-token", state="reading", basis=_TOKEN_RESTART),
        ],
        leaves=_NOT_THE_CHIPS,
        leaves_state="reading",
    ),
    RetireAction(
        id="reimage",
        label="Reinstall Windows",
        summary=L(
            standard=(
                "Put a fresh operating system on the laptop. It replaces what "
                "the host runs and nothing in either security chip."
            ),
            novice=(
                "Install a fresh copy of Windows. This changes what the main "
                "computer runs. It changes nothing inside the two security chips."
            ),
            expert="Fresh OS image; host only.",
        ),
        removes=[
            RetireEffect(holding_id="object-handle", state="reading", basis=_HANDLE_GONE),
            RetireEffect(holding_id="session-token", state="reading", basis=_TOKEN_RESTART),
        ],
        leaves=_NOT_THE_CHIPS,
        leaves_state="reading",
    ),
)

ACTIONS: dict[str, RetireAction] = {a.id: a for a in _ACTIONS}

#: Where each removable thing sits. An action removes (holding, region) pairs.
_REGION_OF = {
    "template": "secure-store",
    "hello-private-key": "tpm",
    "object-handle": "host-drive",
    "session-token": "host-memory",
}


def removes(action_id: str) -> frozenset[tuple[str, str]]:
    """The (holding, region) pairs one action removes."""
    return frozenset(
        (e.holding_id, _REGION_OF[e.holding_id]) for e in ACTIONS[action_id].removes
    )


class UnknownAction(ValueError):
    pass


def parse_actions(text: str) -> list[str]:
    """``"erase,reimage"`` as ids in the planner's order, duplicates dropped."""
    wanted = {part.strip() for part in text.split(",") if part.strip()}
    unknown = sorted(wanted - set(ACTIONS))
    if unknown:
        raise UnknownAction(", ".join(unknown))
    return [a for a in ACTIONS if a in wanted]


def final_holdings() -> list[Holding]:
    """The trace's ledger at its last step: what the laptop holds at handover."""
    return simulate()[-1].holdings


# --- why something is still there ------------------------------------------

_FACTORY_REASON = L(
    standard=(
        "No listed action removes these. Talos places the chip's AES and HMAC "
        "keys in one-time-programmable memory, which cannot be rewritten. They "
        "identify the device, not the user."
    ),
    novice=(
        "None of these jobs can remove them. The chip was made with them, "
        "written into memory that can be written only once. They belong to this "
        "piece of hardware, not to the person who used it."
    ),
    expert="OTP device keys (Talos): not removable; device identity, not user credential.",
)

_KEPT_REASON: dict[str, str] = {
    "template": L(
        standard=(
            "Stored in ControlVault, which a reinstall, a drive erase and a TPM "
            "clear do not reach."
        ),
        novice=(
            "The stored fingerprint is inside the security chip. Reinstalling "
            "Windows, wiping the drive and clearing the TPM do not get there."
        ),
        expert="In ControlVault; host-side actions and TPM clear miss it.",
    ),
    "hello-private-key": L(
        standard=(
            "Held by the TPM until the TPM is cleared. A TPM key can also be "
            "stored wrapped on the drive; the twin does not model that and "
            "counts the key as present."
        ),
        novice=(
            "The TPM keeps this key until the TPM is cleared. Some keys of this "
            "kind are really saved on the drive in a locked form. The twin does "
            "not check which, and takes the cautious view that it is still there."
        ),
        expert="TPM-bound until clear; wrapped-blob storage not modelled.",
    ),
    "object-handle": L(
        standard="Still on the drive until it is erased or reinstalled.",
        novice="The ticket number is still written on the drive.",
        expert="Drive-resident.",
    ),
    "session-token": L(
        standard=(
            "Still in memory if the laptop has not restarted since the trace "
            "ended. Revoke it at the identity provider in any case."
        ),
        novice=(
            "The temporary pass is still in working memory if the laptop has "
            "not restarted. Ask the service that issued it to cancel it anyway."
        ),
        expert="In RAM until restart; revoke regardless.",
    ),
}

_IMPLANT = RetireImplant(
    label="ReVault implant (supposed)",
    region_id="cv-firmware",
    removable_by=[],
    note=L(
        standard=(
            "Suppose the chip ran unpatched firmware and was altered. No listed "
            "action is counted as removing that. A reinstall does not (Talos), "
            "and Talos writes that an implant could ignore new firmware updates; "
            "it suggests checking that an update installs and then reports the "
            "expected version. If you cannot rule an implant out, the twin's "
            "advice is not to hand the chip on."
        ),
        novice=(
            "Imagine someone had tampered with the software inside the security "
            "chip. The twin does not count any of these jobs as removing it. "
            "Reinstalling Windows leaves it. Cisco Talos warns it could even "
            "ignore a software update, and suggests checking that an update "
            "really installs and then shows the right version number. If you "
            "cannot be sure, do not pass this chip on to someone else."
        ),
        expert=(
            "Not counted removable: survives reinstall, may ignore updates "
            "(Talos). Verify update and version; if in doubt, do not reissue."
        ),
    ),
    state="read",
    fixed_versions=f"ControlVault3 {FIXED_CV3} or later; 3 Plus {FIXED_CV3_PLUS} or later",
)

_ORDER: tuple[RetireOrderStep, ...] = (
    RetireOrderStep(
        action_id=None,
        title="Revoke the user's sessions and this device's sign-in registration",
        why=L(
            standard=(
                "Done at the identity provider, not on the laptop, so it holds "
                "even if a later step fails."
            ),
            novice=(
                "This is done at the company's sign-in service rather than on "
                "the laptop, so it still counts if a later job goes wrong."
            ),
            expert="Server side; independent of the device.",
        ),
        state="reading",
    ),
    RetireOrderStep(
        action_id="firmware",
        title="Update ControlVault firmware and check the version",
        why=L(
            standard=(
                "So the later steps run on fixed firmware. Talos suggests the "
                "version check as a first test for an implant."
            ),
            novice=(
                "Then the later jobs run on repaired chip software. Checking the "
                "version number afterwards is Talos's first test for tampering."
            ),
            expert="Fixed firmware first; version check per Talos.",
        ),
        state="reading",
    ),
    RetireOrderStep(
        action_id="cv-clear",
        title="Clear ControlVault",
        why=L(
            standard=(
                "While the machine and its tools still work, and so you can "
                "check that the enrolled finger is gone."
            ),
            novice=(
                "Do it while Windows and its tools still work, so you can check "
                "that the old fingerprint has really gone."
            ),
            expert="Needs tooling and verification; before the drive goes.",
        ),
        state="reading",
    ),
    RetireOrderStep(
        action_id="tpm-clear",
        title="Clear the TPM",
        why=L(
            standard=(
                "Before the drive is erased: Microsoft says to clear it from the "
                "operating system, not from the firmware setup."
            ),
            novice=(
                "Do this before wiping the drive, because Microsoft says to do "
                "it from inside Windows."
            ),
            expert="From the OS per Microsoft, hence before erase.",
        ),
        state="read",
    ),
    RetireOrderStep(
        action_id="erase",
        title="Erase the drive",
        why=L(
            standard="After the steps that needed the old installation.",
            novice="Only now, because the earlier jobs needed the old Windows.",
            expert="After OS-dependent steps.",
        ),
        state="reading",
    ),
    RetireOrderStep(
        action_id="reimage",
        title="Reinstall Windows",
        why=L(
            standard="Last, so the next owner gets a clean system.",
            novice="Last, so that the next person starts with a clean computer.",
            expert="Final image.",
        ),
        state="reading",
    ),
)

_INTRO = L(
    standard=(
        "The laptop is about to change hands. Tick what you would do to it and "
        "see what it still carries from the end of the trace. A removal is "
        "counted only where something supports it, and each one says how well. "
        "Byte counts are illustrative."
    ),
    novice=(
        "Someone else is about to get this laptop. Tick the clean-up jobs you "
        "would do, and see which secrets are still on it afterwards. The twin "
        "only says something has gone when it has a reason to, and tells you "
        "how good the reason is. The sizes in bytes are made up for the example."
    ),
    expert="Final ledger minus the ticked actions. Removals need support; sizes illustrative.",
)

_ORDER_NOTE = L(
    standard=(
        "This order is the twin's suggestion. It is not Dell guidance and not a "
        "sanitization standard."
    ),
    novice=(
        "This order is only the twin's own suggestion. Dell did not write it, "
        "and it is not an official rule for wiping computers."
    ),
    expert="Twin's suggestion, not Dell guidance.",
)


def apply(actions: list[str]) -> RetireResponse:
    """The ledger after ``actions``; the order they are given in does not
    matter."""
    applied = [a for a in ACTIONS if a in set(actions)]
    start = final_holdings()
    gone = frozenset().union(*(removes(a) for a in applied))
    remaining = [h for h in start if (h.id, h.region_id) not in gone]

    kept = [
        RetireKept(
            holding_id=h.id,
            removable_by=[a for a in ACTIONS if (h.id, h.region_id) in removes(a)],
            reason=_FACTORY_REASON if h.id == FACTORY_HOLDING else _KEPT_REASON[h.id],
            state="reading",
        )
        for h in remaining
    ]

    everywhere = frozenset(ZONES)
    user = [h for h in remaining if h.id != FACTORY_HOLDING]
    total = credential_bytes_readable_from(remaining, everywhere)
    user_bytes = credential_bytes_readable_from(user, everywhere)
    return RetireResponse(
        actions=list(_ACTIONS),
        applied=applied,
        start=start,
        remaining=remaining,
        kept=kept,
        credential_bytes_remaining=total,
        user_credential_bytes=user_bytes,
        factory_key_bytes=total - user_bytes,
        session_bytes_remaining=sum(
            bytes_in(remaining, zone, "session") for zone in set(ZONES.values())
        ),
        credential_bytes_on_host=credential_bytes_on_host(remaining),
        implant=_IMPLANT,
        order=list(_ORDER),
        intro=_INTRO,
        order_note=_ORDER_NOTE,
        sources=list(SOURCES),
    )
