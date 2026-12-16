"""Two repairs of the R770: the processor board dies, or the management card.

Pure, like ``engine.py``: plain data in, plain data out, no FastAPI, IO,
timers or randomness.

The default trace shows that the management card is a separate part. These two
show why an operator cares. A failed host processor module (HPM) and a failed
DC-SCM are different repairs that lose different things, and each step carries
a ``carried`` list saying where each thing ends up, with the page it was read
from, or ``unknown`` where no page read says.

What was read (see README, "What is sourced and what is not"): Dell's R770
manual pages for removing the HPM board, installing the DC-SCM board, Easy
Restore and the TPM; the iDRAC10 User's Guide (1.10.xx, through a reseller's
copy) for Easy Restore; and support article 000348267. Watts, durations and
what a failed board does before anyone touches it are illustrative.
"""

from __future__ import annotations

from .engine import CPUS, DIMMS, FANS, MODULES, MODULE_COUNT, PSUS, RISERS, SCM, unverified_host_watts
from .leveling import L
from .models import Carried, RepairState, ScenarioInfo

DEFAULT_SCENARIO = "power-on"
HPM_REPLACED = "hpm-replaced"
SCM_REPLACED = "scm-replaced"

ARTICLE_URL = "https://www.dell.com/support/kbdoc/en-us/000348267"
EASY_RESTORE_URL = "https://www.dell.com/support/manuals/en-us/poweredge-r770/r770_ism_pub/restoring-the-system-using-easy-restore?guid=guid-c6e83a20-ba2a-4f72-b8d8-c84bc6f43cc3&lang=en-us"
HPM_REMOVE_URL = "https://www.dell.com/support/manuals/en-us/poweredge-r770/r770_ism_pub/removing-the-system-board?guid=guid-8823da2f-466f-4368-aa75-44b66909d93a&lang=en-us"
SCM_INSTALL_URL = "https://www.dell.com/support/manuals/en-us/poweredge-r770/r770_ism_pub/replace-the-attic-board?guid=guid-ca452dee-504a-4826-b8f3-b22e5aaa09a3"
TPM_URL = "https://www.dell.com/support/manuals/en-lk/poweredge-r770/r770_ism_pub/trusted-platform-module?guid=guid-6b908e2f-61de-4b37-a0fd-bf0ea4002a62&lang=en-us"
IDRAC10_GUIDE_URL = "https://gfx3.senetic.com/akeneo-catalog/a/0/a/4/a0a4fb8b89d3a439098668807de47bb8a3354d8a_1785305_4D9JK_icecat_multimedia_other_digital_assets_8_en_GB.pdf"

SOURCE_NAMES = {
    ARTICLE_URL: "Dell article 000348267",
    EASY_RESTORE_URL: "R770 manual: Easy Restore",
    HPM_REMOVE_URL: "R770 manual: removing the HPM board",
    SCM_INSTALL_URL: "R770 manual: installing the DC-SCM board",
    TPM_URL: "R770 manual: Trusted Platform Module",
    IDRAC10_GUIDE_URL: "iDRAC10 User's Guide (reseller copy)",
}

_HPM = MODULES["hpm"]
#: What Dell's HPM removal page has the technician take out first, as drawn:
#: everything but the drive bay. The DC-SCI is on the HPM and leaves with it.
_HPM_PULLED = [*_HPM, "dc-sci", "dc-scm", *PSUS, *RISERS, "ocp-nic", "boss", *FANS]
#: The DC-SCM and the rear risers over it (the install page refits a riser).
_SCM_PULLED = ["dc-scm", *RISERS]
_IDENTIFIED = [*SCM, *PSUS, "hpm-stem", "ocp-nic", "boss", *RISERS, "drive-bay", *FANS]
_EVERYTHING = ["drive-bay", *FANS, *CPUS, *DIMMS, "hpm-stem", *PSUS, *RISERS, "ocp-nic", "boss", *SCM]


def _unknown(item: str, note: str) -> Carried:
    return Carried(item=item, stays_with="unknown", basis="unknown", note=note)


def _sourced(item: str, stays: str, source: str, note: str) -> Carried:
    return Carried(item=item, stays_with=stays, basis="sourced", note=note,
                   source=source, source_label=SOURCE_NAMES[source])


# ---------------------------------------------------------------- carried

_HPM_NOT_SAID = L(
    novice=(
        "Dell's guide says that changing the big board does not start the "
        "restore tool. None of the pages read says where this is kept, so the "
        "twin will not guess."
    ),
    standard=(
        "The iDRAC10 guide says replacing the HPM does not initiate Easy "
        "Restore; no page read says where this is stored. Check it after the "
        "repair."
    ),
    expert="HPM swap: no Easy Restore; storage location not stated.",
)

CARRIED_HPM = [
    _sourced("Management firmware (iDRAC10)", "server", ARTICLE_URL, L(
        novice="It lives on the small management card, which is moved across to the new big board.",
        standard="On the DC-SCM, which is refitted to the new HPM.",
        expert="On the DC-SCM; refitted.",
    )),
    _sourced("BIOS image", "server", ARTICLE_URL, L(
        novice="The startup software for the big board is stored on the management card, so it stays.",
        standard="Dell puts BIOS and compute FPGA logic on the DC-SCM, so the image stays.",
        expert="BIOS resides on the DC-SCM.",
    )),
    _sourced("Root of trust", "server", ARTICLE_URL, L(
        novice="The part that checks signatures is in the management card's chip, so it stays.",
        standard="Part of iDRAC10 on the DC-SCM.",
        expert="iDRAC10 RoT, on the DC-SCM.",
    )),
    _sourced("TPM and its keys", "server", TPM_URL, L(
        novice=(
            "The security chip that holds keys is soldered to the management "
            "card. Dell's page for changing the big board still says to have "
            "your drive recovery key ready."
        ),
        standard=(
            "The TPM is soldered to the DC-SCM. Dell's HPM removal page still "
            "warns that with a TPM encryption key you must supply the recovery "
            "key at restart."
        ),
        expert="TPM soldered to DC-SCM; HPM page still asks for the recovery key.",
    )),
    _unknown("Service Tag", _HPM_NOT_SAID),
    _unknown("iDRAC licence", _HPM_NOT_SAID),
    _unknown("BIOS and iDRAC settings", _HPM_NOT_SAID),
]

CARRIED_SCM = [
    _sourced("Management firmware (iDRAC10)", "old-board", IDRAC10_GUIDE_URL, L(
        novice=(
            "The replacement card brings its own copy. The restore tool does "
            "not copy software across, so you update it afterwards."
        ),
        standard="Easy Restore does not back up firmware images; install iDRAC updates afterwards.",
        expert="Firmware not in Easy Restore; update.",
    )),
    _sourced("BIOS image", "old-board", IDRAC10_GUIDE_URL, L(
        novice=(
            "The startup software was on the card that came out. The new card "
            "has its own, which may be a different version."
        ),
        standard="The image leaves with the DC-SCM and is not backed up; install the BIOS update afterwards.",
        expert="BIOS image leaves with the SCM; reflash to level.",
    )),
    _sourced("Root of trust", "old-board", ARTICLE_URL, L(
        novice="It is built into the management card's chip. The new card has its own.",
        standard="Part of iDRAC10 on the DC-SCM; the replacement anchors its own.",
        expert="RoT is per SCM.",
    )),
    _sourced("TPM and its keys", "old-board", TPM_URL, L(
        novice=(
            "The security chip is soldered to the card that came out, so the "
            "keys inside it are gone. Encrypted drives that relied on it need "
            "their recovery key."
        ),
        standard=(
            "The TPM is soldered to the DC-SCM, so its contents leave with the "
            "old card. Dell says to re-enable the TPM; anything sealed to the "
            "old one needs its recovery key (this twin's inference)."
        ),
        expert="TPM leaves with the SCM; re-enable, recover sealed volumes.",
    )),
    _sourced("Service Tag", "restored", EASY_RESTORE_URL, L(
        novice=(
            "The server keeps a copy in a separate memory chip. When asked, "
            "you press Y to put it back. If the copy lacks it you type it in."
        ),
        standard="Easy Restore from the backup flash; if absent, enter it in System Setup.",
        expert="Easy Restore; else F2.",
    )),
    _sourced("iDRAC licence", "restored", IDRAC10_GUIDE_URL, L(
        novice="The paid feature key comes back with the Service Tag from the same backup copy.",
        standard="Restored on the first Easy Restore screen, with the Service Tag and UEFI diagnostics.",
        expert="First Easy Restore screen.",
    )),
    _sourced("BIOS and iDRAC settings", "restored", IDRAC10_GUIDE_URL, L(
        novice=(
            "Your settings come back from a second question on screen, but "
            "only if the server had been set to take an inventory at each "
            "restart, which is what makes the copy."
        ),
        standard=(
            "Restored on the second screen, backed up only while Collect "
            "System Inventory On Reboot (CSIOR) is enabled."
        ),
        expert="Second screen; requires CSIOR.",
    )),
]


# ------------------------------------------------------------------ steps

def _builder(carried: list[Carried]):
    states: list[RepairState] = []
    clock = [0]

    def add(phase: str, label: str, description: str, *, seconds: int, ac: bool,
            scm: int = 0, host: int = 0, peripheral: int = 0, verified: bool = False,
            modules: int = 0, fans: int = 0, active=(), failed=(), removed=(),
            fitted=(), cost: int = 1) -> None:
        clock[0] += seconds
        states.append(RepairState(
            step=len(states), phase=phase, label=label, description=description,
            active_regions=list(active), scm_watts=scm, host_watts=host,
            peripheral_watts=peripheral, power_watts=scm + host + peripheral,
            firmware_verified=verified,
            unverified_host_watts=unverified_host_watts(host, verified),
            modules_identified=modules, fan_percent=fans,
            elapsed_seconds=clock[0], cycle_cost=cost, ac_present=ac,
            failed_regions=list(failed), removed_regions=list(removed),
            fitted_regions=list(fitted), carried=carried,
        ))

    return states, add


def simulate_hpm_replaced() -> list[RepairState]:
    """The processor board fails and is replaced; the DC-SCM moves across."""
    states, add = _builder(CARRIED_HPM)
    add("fault", "The processor board fails", L(
        novice=(
            "The big board with the processors and memory has stopped "
            "working, so the server is down. The small management card is a "
            "separate part, and in this story it still has its trickle of "
            "power and is still running. The twin assumes the failure leaves "
            "that trickle intact."
        ),
        plain=(
            "The HPM fails and the host stops. Standby power still reaches the "
            "DC-SCM (assumed: the fault leaves that path intact), so iDRAC10 "
            "stays up."
        ),
        standard=(
            "The host processor module fails and the host drops. The DC-SCM "
            "keeps its standby power through the dead board, which this twin "
            "assumes: a fault that took the standby rail with it would silence "
            "iDRAC10 too."
        ),
        technical="HPM fault, host rails down. Standby path to the DC-SCM assumed intact; iDRAC10 up.",
        expert="HPM dead; SCM on standby (assumed intact).",
    ), seconds=0, ac=True, scm=20, verified=True, modules=MODULE_COUNT,
        active=[*PSUS, *SCM], failed=_HPM)
    add("standby-only", "iDRAC10 records the fault while the host is down", L(
        novice=(
            "An administrator can still reach the server over the network, "
            "because the card that answers is not on the broken board. The "
            "fault is noted in its log before anyone opens the case."
        ),
        plain=(
            "iDRAC10 answers on its own network port and can log the fault. "
            "Do this now: once AC is pulled and the card comes out, it cannot."
        ),
        standard=(
            "With the host down, iDRAC10 still serves its port and can log the "
            "fault. This lasts only while the DC-SCM is plugged into a powered "
            "HPM. It gets its power through that board, so there is no "
            "management once the board is out."
        ),
        technical="iDRAC10 reachable, fault logged. SCM is powered via the HPM; no logging once it is pulled.",
        expert="Log now; SCM has no power without the HPM.",
    ), seconds=60, ac=True, scm=20, verified=True, modules=MODULE_COUNT,
        active=[*PSUS, *SCM], failed=_HPM)
    add("pull", "Power off; nearly everything comes off the old board", L(
        novice=(
            "The power cords come out, and then the parts come off the broken "
            "board: the supplies, the fans, the memory, the processors, the "
            "cards, and the management card too. The management card is dark "
            "now, like everything else. It is set aside to go onto the new "
            "board."
        ),
        plain=(
            "Dell's removal page takes off memory, processors, risers, the OCP "
            "and BOSS cards, the DC-SCM and the power supplies before the "
            "board lifts out. Nothing is powered."
        ),
        standard=(
            "AC is removed. Dell's HPM removal page takes out the fan cage, "
            "memory, risers, processors and heat sinks, OCP and BOSS cards, "
            "the DC-SCM and the power supplies, then slides the board out. An "
            "HPM swap is the large repair: nearly every module moves."
        ),
        technical="AC off. Strip per removal procedure (incl. DC-SCM, PSUs, CPUs, DIMMs), extract HPM.",
        expert="AC off; strip; HPM out.",
    ), seconds=1500, ac=False, removed=_HPM_PULLED, cost=4)
    add("fit", "New processor board in; the old management card goes back on", L(
        novice=(
            "The new board is fitted. The processors, memory and cards go back, "
            "and the same management card that was there before is plugged "
            "into it, bringing its software with it."
        ),
        plain=(
            "The new HPM goes in, the parts are moved across and the original "
            "DC-SCM is plugged back in. Still no power."
        ),
        standard=(
            "The replacement HPM is fitted and repopulated, and the original "
            "DC-SCM rejoins it at the DC-SCI, carrying iDRAC10, the BIOS and "
            "the TPM with it. Nothing is powered."
        ),
        technical="New HPM, modules moved across, original DC-SCM reseated on DC-SCI. Unpowered.",
        expert="New HPM, original SCM. Unpowered.",
    ), seconds=1800, ac=False, fitted=_HPM, cost=4)
    add("scm", "AC back: iDRAC10 boots on the same card", L(
        novice=(
            "The cords go back in. The management card wakes first, as it "
            "always does, while the new board draws nothing."
        ),
        plain="Standby power wakes the DC-SCM alone and iDRAC10 boots. The new HPM is dark.",
        standard=(
            "Standby power reaches the DC-SCM and iDRAC10 boots from its root "
            "of trust, as on any power-on. The new board has drawn nothing on "
            "its main rails."
        ),
        technical="Standby up, iDRAC10 boots from RoT. New HPM main rails off.",
        expert="iDRAC10 boots. HPM dark.",
    ), seconds=60, ac=True, scm=15, active=[*PSUS, *SCM], cost=3)
    add("verify", "Firmware verified before the new board gets power", L(
        novice=(
            "Before the new board gets any real power, the management card "
            "checks the startup software's signature again. The check is on "
            "the software, which stayed on the card."
        ),
        plain=(
            "The root of trust checks the BIOS image on the DC-SCM again. The "
            "new HPM gets no main power until it passes."
        ),
        standard=(
            "The root of trust verifies the host firmware again before the new "
            "HPM sees a main rail. What is checked is the image held on the "
            "DC-SCM, not the board's hardware."
        ),
        technical="RoT verifies host BIOS on the DC-SCM; main rails still off. Image check, not a board test.",
        expert="RoT verify; host 0 W.",
    ), seconds=12, ac=True, scm=18, verified=True, active=[*PSUS, *SCM])
    add("inventory", "iDRAC10 identifies the modules on the new board", L(
        novice=(
            "The management card asks each part what it is, and finds a board "
            "with a serial number it has not seen before."
        ),
        plain="iDRAC10 reads each module's identity on standby power; the HPM is new to it.",
        standard=(
            "iDRAC10 reads the FRU records and finds fifteen modules, one of "
            "them a board it has not seen. Easy Restore is not offered: the "
            "iDRAC10 guide says replacing the HPM does not initiate it."
        ),
        technical="FRU inventory, 15 modules, new HPM FRU. No Easy Restore on HPM replacement.",
        expert="Inventory 15; no Easy Restore.",
    ), seconds=20, ac=True, scm=20, verified=True, modules=MODULE_COUNT, active=_IDENTIFIED)
    add("os", "Server back; have the drive recovery key ready", L(
        novice=(
            "The operating system starts. The management card, its software "
            "and the security chip never left the repair, because they are on "
            "one card. Dell still says to have the recovery key for encrypted "
            "drives at hand, and some other details are not stated, so check "
            "them."
        ),
        plain=(
            "The server boots. BIOS and management software came across on the "
            "DC-SCM. Have the recovery key ready, and check the Service Tag, "
            "licence and settings: the pages read do not say where they are "
            "kept."
        ),
        standard=(
            "The host boots. iDRAC10, the BIOS, the root of trust and the TPM "
            "came across on the DC-SCM. That is not the same as nothing to "
            "enter: Dell's HPM page says a TPM encryption key needs its "
            "recovery key after the swap, and the Service Tag, licence and "
            "settings are marked unknown because no page read places them."
        ),
        technical=(
            "Host up. iDRAC10, BIOS, RoT, TPM carried on the SCM. Recovery key "
            "per HPM page; Service Tag, licence, settings unknown, verify."
        ),
        expert="Up. SCM carried firmware and TPM; recovery key; tag/licence/settings unverified.",
    ), seconds=300, ac=True, scm=20, host=340, peripheral=160, verified=True,
        modules=MODULE_COUNT, fans=35, active=_EVERYTHING, cost=3)
    return states


def simulate_scm_replaced() -> list[RepairState]:
    """The management card fails and is replaced; the HPM is healthy."""
    states, add = _builder(CARRIED_SCM)
    add("fault", "The management card fails", L(
        novice=(
            "The small management card stops working. The big board with the "
            "processors is fine. This story shows the case where the server is "
            "down; whether a running server would carry on without the card is "
            "not something the pages read say."
        ),
        plain=(
            "The DC-SCM fails. The HPM is healthy. This trace draws the case "
            "where the server is down (not stated by any page read)."
        ),
        standard=(
            "The DC-SCM fails; the HPM, processors and memory are healthy. The "
            "trace draws the server down. No page read says what a running "
            "host does when its DC-SCM dies, so that is illustrative."
        ),
        technical="DC-SCM fault, HPM healthy. Host-down behaviour illustrative.",
        expert="SCM dead, HPM fine, host down (illustrative).",
    ), seconds=0, ac=True, active=[*PSUS, "dc-sci"], failed=["dc-scm"])
    add("standby-only", "Standby power is there and nothing answers", L(
        novice=(
            "The cords are in, but the part that answers the power button and "
            "the network is the one that failed. A healthy pair of processors "
            "sits waiting. There is no log to read over the network."
        ),
        plain=(
            "Standby power reaches the board, but iDRAC10 is gone: no remote "
            "console, and nothing to authorise a start."
        ),
        standard=(
            "Standby power is present and nothing answers it: no iDRAC10 port, "
            "no log, and in this twin's design no one to verify the firmware "
            "or raise the main rails."
        ),
        technical="Standby present, no BMC: no OOB access, no verify, no power enable.",
        expert="No BMC, no power enable.",
    ), seconds=60, ac=True, active=[*PSUS, "dc-sci"], failed=["dc-scm"])
    add("pull", "Power off; the risers and the old management card come out", L(
        novice=(
            "The cords come out, the card holders above come off, and the "
            "failed management card slides out. The processors and memory are "
            "not touched."
        ),
        plain="AC is removed, the rear risers lift off and the DC-SCM comes out. The HPM stays.",
        standard=(
            "AC is removed, the rear risers come off and the DC-SCM is pulled. "
            "Processors, memory and the HPM stay where they are. The BIOS "
            "image and the TPM leave with the card."
        ),
        technical="AC off, rear risers off, DC-SCM out (BIOS image and soldered TPM with it). HPM stays.",
        expert="AC off; risers; SCM out.",
    ), seconds=600, ac=False, removed=_SCM_PULLED, failed=["dc-scm"], cost=3)
    add("fit", "Replacement management card in", L(
        novice=(
            "A new card goes in and the holders go back. It arrives with its "
            "own software and an empty security chip, and it does not yet know "
            "which server it is in."
        ),
        plain=(
            "The new DC-SCM and risers go in. The card does not yet hold this "
            "server's Service Tag, licence or settings."
        ),
        standard=(
            "The replacement DC-SCM seats on the DC-SCI and the risers go "
            "back. It has its own firmware and TPM and none of this server's "
            "Service Tag, licence or settings yet."
        ),
        technical="New DC-SCM seated, risers refitted. No tag, licence or config on it yet.",
        expert="New SCM in; unprovisioned.",
    ), seconds=300, ac=False, fitted=["dc-scm"], cost=2)
    add("scm", "AC back: the new card boots iDRAC10", L(
        novice=(
            "Power returns and the new card starts. The big board stays dark, "
            "even though there is nothing wrong with it."
        ),
        plain="The new DC-SCM boots on standby power. The healthy HPM is still dark.",
        standard=(
            "Standby power wakes the replacement and iDRAC10 boots from its "
            "own root of trust. The HPM is healthy and still gets no main "
            "rail: nothing has vouched for the firmware yet."
        ),
        technical="Replacement SCM boots from RoT. HPM main rails held off.",
        expert="New iDRAC10 boots; HPM held.",
    ), seconds=60, ac=True, scm=15, active=[*PSUS, *SCM], cost=3)
    add("verify", "The new card verifies the firmware it brought", L(
        novice=(
            "The new card checks the signature of the startup software it "
            "carries. Only after this may the big board have power."
        ),
        plain="The new root of trust checks the new card's BIOS image. Then the HPM may be powered.",
        standard=(
            "The replacement's root of trust verifies the BIOS image the "
            "replacement carries. A healthy HPM waits on this: the trust sits "
            "with the card, not with the board."
        ),
        technical="RoT on the new SCM verifies its BIOS image; host 0 W until done.",
        expert="New RoT verifies; host 0 W.",
    ), seconds=12, ac=True, scm=18, verified=True, active=[*PSUS, *SCM])
    add("inventory", "iDRAC10 identifies the modules it has landed in", L(
        novice=(
            "The new card asks each part what it is, learning the server it "
            "has just been plugged into."
        ),
        plain="The new iDRAC10 reads all fifteen modules on standby power.",
        standard=(
            "The replacement iDRAC10 reads the FRU records and learns the "
            "build: fifteen modules, all but itself unchanged."
        ),
        technical="FRU inventory by the new SCM: 15 modules.",
        expert="Inventory 15.",
    ), seconds=20, ac=True, scm=20, verified=True, modules=MODULE_COUNT, active=_IDENTIFIED)
    add("restore", "First Easy Restore prompt: Service Tag and licences", L(
        novice=(
            "The server starts its board, notices the management card is new "
            "and asks whether to copy the server's identity back. Press Y. It "
            "comes from a separate backup chip inside the server: the serial "
            "label, the paid feature key and a test program."
        ),
        plain=(
            "The BIOS notices the new DC-SCM and offers to restore from the "
            "backup flash: Service Tag, licences and the UEFI diagnostics."
        ),
        standard=(
            "Main rails come up and the BIOS, detecting a new DC-SCM, prompts "
            "to restore from the backup flash: the first screen covers the "
            "Service Tag, licences and UEFI diagnostics. The manual does not "
            "say where in the server that flash sits."
        ),
        technical="Easy Restore screen 1 (Y/N/F2): Service Tag, licences, UEFI diagnostics.",
        expert="ER1: tag, licence, diags.",
    ), seconds=120, ac=True, scm=20, host=250, peripheral=110, verified=True,
        modules=MODULE_COUNT, fans=50, active=_EVERYTHING, cost=3)
    add("restore", "Second prompt: BIOS and iDRAC settings", L(
        novice=(
            "A second question offers the settings. Saying yes can take around "
            "ten minutes with nothing on screen, and the server may restart "
            "more than once. The technician must also tell it whether this "
            "server is cooled by liquid or by air."
        ),
        plain=(
            "Settings come back next, if inventory-on-reboot had been on. It "
            "can take about ten minutes with no progress bar. Select liquid or "
            "air cooling by hand."
        ),
        standard=(
            "The second screen restores BIOS and iDRAC settings, which were "
            "backed up only if CSIOR was enabled. Dell's guide allows around "
            "ten minutes, with no progress bar and possible reboots, and says "
            "liquid or air cooling must be selected by hand, or thermal "
            "trouble follows."
        ),
        technical="ER2: BIOS/iDRAC config (CSIOR), ~10 min, reboots. Set cooling type manually.",
        expert="ER2: config; set liquid/air.",
    ), seconds=600, ac=True, scm=20, host=250, peripheral=110, verified=True,
        modules=MODULE_COUNT, fans=50, active=_EVERYTHING, cost=6)
    add("os", "Server back; update firmware and re-enable the TPM", L(
        novice=(
            "The server runs again, but the job is not finished. The "
            "technician updates the management and startup software, switches "
            "the security chip back on, and may need the recovery key for "
            "encrypted drives, because the old chip left with the old card."
        ),
        plain=(
            "Then by hand: install BIOS and iDRAC updates, re-enable the TPM, "
            "and recover any encrypted volume that was tied to the old one."
        ),
        standard=(
            "The host runs. Dell's steps after the swap remain: update BIOS "
            "and iDRAC, install diagnostics and the driver pack, and re-enable "
            "the TPM. The old TPM left with the old card, so volumes sealed to "
            "it need their recovery key."
        ),
        technical="Post: BIOS/iDRAC updates, diagnostics, driver pack, TPM re-enable, recover sealed volumes.",
        expert="Reflash, TPM on, recovery keys.",
    ), seconds=900, ac=True, scm=20, host=340, peripheral=160, verified=True,
        modules=MODULE_COUNT, fans=35, active=_EVERYTHING, cost=3)
    return states


SIMULATE = {HPM_REPLACED: simulate_hpm_replaced, SCM_REPLACED: simulate_scm_replaced}

INTRO_TITLES = {
    HPM_REPLACED: "The processor board is replaced",
    SCM_REPLACED: "The management card is replaced",
}

INTROS = {
    HPM_REPLACED: L(
        novice=(
            "The big board with the processors and memory has failed. It is a "
            "long repair, because nearly every part has to come off it. The "
            "management card is moved to the new board, so what it holds comes "
            "with it. The table shows what is kept, and says unknown where no "
            "page read gives an answer."
        ),
        standard=(
            "A failed HPM strips the chassis, but the DC-SCM moves to the new "
            "board and takes iDRAC10, the BIOS, the root of trust and the TPM "
            "with it. It does not follow that nothing is re-entered. Watts and "
            "times are illustrative."
        ),
        expert="HPM swap: large strip-down, SCM carries firmware and TPM.",
    ),
    SCM_REPLACED: L(
        novice=(
            "The small management card has failed. Swapping it is quicker than "
            "changing the big board, but the card holds more: the startup "
            "software, the management software and the security chip. Some "
            "things are copied back from a backup, and some have to be done by "
            "hand."
        ),
        standard=(
            "A failed DC-SCM is a small swap that loses more. The BIOS image "
            "and the TPM leave with the card; Easy Restore brings back the "
            "Service Tag, licences and settings. In the R760 the management "
            "controller was on the motherboard, so this repair did not exist "
            "by itself. Watts and times are illustrative."
        ),
        expert="SCM swap: ER restores identity and config; firmware and TPM do not travel.",
    ),
}

SCENARIOS = [
    ScenarioInfo(id=DEFAULT_SCENARIO, name="Power-on", summary=L(
        novice="The normal start, from plugging in to a running operating system.",
        standard="The normal power-on, AC to operating system.",
        expert="Normal power-on.",
    )),
    ScenarioInfo(id=HPM_REPLACED, name="Replace the processor board", summary=L(
        novice="The big board fails. The management card moves to the new one.",
        standard="HPM failure: the DC-SCM and what it holds move to the new board.",
        expert="HPM swap; SCM carried over.",
    )),
    ScenarioInfo(id=SCM_REPLACED, name="Replace the management card", summary=L(
        novice="The management card fails. The big board stays where it is.",
        standard="DC-SCM failure: what leaves with the card and what Easy Restore brings back.",
        expert="SCM swap; Easy Restore.",
    )),
]
