"""Pure trace engine for the PowerEdge MX7000 narrative twin.

``simulate()`` returns the deterministic story of one sled being replaced in
a running chassis: four slots with profiles attached, the sled in slot 3
failing, being pulled, a different sled being seated, the slot's profile
being deployed to it, and the new sled logging in to the fabrics with the
addresses the old one used. Same purity rule as every other twin in this
repo: no FastAPI, no IO, no timers, no randomness. The frontend owns the
playback clock; each ``ReplaceState`` is plain data. ``cycle_cost`` marks the
long stage (the profile deployment) so the UI dwells on it.

Each step is authored as four slot states plus which hardware sits in slot 3
and whether the slot's profile has been written to it. Everything else is
computed:

* ``slot_identities`` come from ``presented_identities``: a slot whose sled
  has the profile deployed presents the pool identities the slot reserved;
  a sled without it would present its own factory addresses.
* ``identities_changed`` (``count_identities_changed``) compares what each
  slot presents now with what the same slot presented on step 0.
* ``settings_re_entered`` (``count_settings_re_entered``) walks the list of
  settings a replacement needs and counts the ones nothing supplies.
* ``neighbours_disturbed`` (``count_disturbed``) compares every other slot's
  state and identities across each transition.

All three exist to be zero, and the tests hand each one a doctored input to
show it would count if there were anything to count.

The behaviour is Dell's (slot profiles own the identities; insertion
triggers deployment). The service tags, the addresses, the timings and the
boot-from-SAN build are illustrative.
"""

from __future__ import annotations

from .anatomy import ANATOMY
from .leveling import L
from .models import ReplaceState

SLOTS = [1, 2, 3, 4]
#: The slot whose sled the story fails, pulls and replaces.
REPLACED_SLOT = 3

#: Illustrative service tags of the hardware. The replacement's differs.
ORIGINAL_TAGS = {1: "MXA1001", 2: "MXA1002", 3: "MXA1003", 4: "MXA1004"}
REPLACEMENT_TAG = "MXB2077"

#: Each slot's profile reserves this many of each identity from the pool:
#: one per Fabric A port and one per Fabric C port.
MACS_PER_SLOT = 2
WWPNS_PER_SLOT = 2

#: States in which a sled's mezzanine cards are logged in to the fabrics.
LINKED_STATES = ("running", "post", "booting")
#: States in which the sled's host is powered (its iDRAC alone is not enough).
SEATED_STATES = ("running", "standby", "deploying", "post", "booting")

#: What a replacement sled needs before it can do the old sled's job, and
#: what supplies each item. Anything supplied by nobody is typed in by hand.
REQUIRED_SETTINGS = (
    "idrac-address",
    "bios-settings",
    "boot-order",
    "nic-settings",
    "ethernet-addresses",
    "fibre-channel-names",
    "san-boot-target",
    "vlans-on-server-ports",
)

#: Supplied by the chassis. The profile carries most of it; Quick Deploy
#: (OME-Modular's per-slot iDRAC network settings) carries the iDRAC address.
SUPPLIED_BY = {
    "idrac-address": "quick-deploy",
    "bios-settings": "slot-profile",
    "boot-order": "slot-profile",
    "nic-settings": "slot-profile",
    "ethernet-addresses": "slot-profile",
    "fibre-channel-names": "slot-profile",
    "san-boot-target": "slot-profile",
    "vlans-on-server-ports": "slot-profile",
}


def pool_identities(slot: int) -> list[str]:
    """The identities slot ``slot``'s profile reserved from the pool: virtual
    MACs first, then virtual WWPNs. Locally administered, illustrative."""
    macs = [
        f"02:4d:58:00:{slot:02x}:{port:02x}" for port in range(1, MACS_PER_SLOT + 1)
    ]
    wwpns = [
        f"20:00:02:4d:58:00:{slot:02x}:{port:02x}"
        for port in range(1, WWPNS_PER_SLOT + 1)
    ]
    return macs + wwpns


def factory_identities(tag: str) -> list[str]:
    """The addresses burned into a sled's own cards, derived from its tag so
    that two different sleds never share one. Illustrative."""
    n = sum(ord(c) * (i + 1) for i, c in enumerate(tag)) % 0xFFFF
    hi, lo = n >> 8, n & 0xFF
    macs = [f"f4:02:70:{hi:02x}:{lo:02x}:{p:02x}" for p in range(1, MACS_PER_SLOT + 1)]
    wwpns = [
        f"20:01:f4:02:70:{hi:02x}:{lo:02x}:{p:02x}"
        for p in range(1, WWPNS_PER_SLOT + 1)
    ]
    return macs + wwpns


def reserved_identities(attached_slots) -> set[str]:
    """Every identity held by a profile attached to a slot. A pulled sled
    does not appear in the argument list, so it cannot change the answer."""
    held: set[str] = set()
    for slot in attached_slots:
        held |= set(pool_identities(slot))
    return held


def presented_identities(
    slot: int, state: str, tag: str | None, profile_deployed: bool
) -> list[str]:
    """What the fabrics see on this slot's ports. Nothing while the links
    are down; the slot's pool identities if the profile is on the sled; the
    sled's own factory addresses if it is not."""
    if tag is None or state not in LINKED_STATES:
        return []
    return pool_identities(slot) if profile_deployed else factory_identities(tag)


def count_identities_changed(
    baseline: list[list[str]], now: list[list[str]]
) -> int:
    """Identities on the wire now that the same slot did not present at the
    baseline. A slot with its links down presents nothing and counts nothing."""
    return sum(
        1
        for before, after in zip(baseline, now)
        for identity in after
        if identity not in before
    )


def count_settings_re_entered(required=REQUIRED_SETTINGS, supplied=None) -> int:
    """Settings the replacement needs that neither the slot's profile nor
    Quick Deploy supplies."""
    supplied = SUPPLIED_BY if supplied is None else supplied
    return sum(1 for setting in required if not supplied.get(setting))


def count_disturbed(
    before_states: list[str], before_ids: list[list[str]],
    after_states: list[str], after_ids: list[list[str]],
    slot: int = REPLACED_SLOT,
) -> int:
    """Slots other than ``slot`` whose state or presented identities moved
    across one transition."""
    return sum(
        1
        for s in SLOTS
        if s != slot
        and (
            before_states[s - 1] != after_states[s - 1]
            or before_ids[s - 1] != after_ids[s - 1]
        )
    )


# --- what a moved sled does to the counts -----------------------------------
#
# Slot ``n``'s profile masks SAN volume ``n`` to slot ``n``'s WWPNs, so which
# volume a sled boots follows from the addresses it presents, not from which
# sled it is.


def identity_owner(identities: list[str]) -> int | None:
    """The slot whose profile these addresses came from, or None for a slot
    with its links down and for a sled's own factory addresses."""
    for slot in SLOTS:
        if identities and identities == pool_identities(slot):
            return slot
    return None


def volumes_served(states: list[str], identities: list[list[str]]) -> list[int]:
    """The boot volumes (numbered by slot) with a booted sled on them, each
    counted once. A sled still in self-test has not booted anything."""
    served = {
        identity_owner(ids)
        for state, ids in zip(states, identities)
        if state == "running"
    }
    return sorted(v for v in served if v is not None)


def count_wearing_another_identity(
    tags: list[str | None], identities: list[list[str]], home: dict[str, int],
) -> int:
    """Sleds presenting the addresses of a slot other than the one they
    started in. ``home`` maps a service tag to that slot; a sled that was not
    in the chassis at the start has no home and is not counted."""
    return sum(
        1
        for tag, ids in zip(tags, identities)
        if tag in home
        and identity_owner(ids) is not None
        and identity_owner(ids) != home[tag]
    )


#: The one scenario besides the replacement (``GET /api/scenarios``).
TEST_BY_SWAPPING = "test-by-swapping"


def regions_for(phase: str, states: list[str]) -> list[str]:
    """The regions a step lights. The chassis is powered throughout, so the
    management module, fans and supplies are always lit; every attached
    profile is always lit, because the slot holds it whether or not a sled
    is seated; the fabrics light while any sled is logged in. A slot's sled
    and mezzanine cards light only by that slot's own state."""
    lit = ["mm-1", "mm-2", "fans", "psus"]
    if phase in ("attached", "inventory", "deploy"):
        lit.append("identity-pool")
    lit += [f"profile-s{s}" for s in SLOTS]
    for slot, state in zip(SLOTS, states):
        if state in SEATED_STATES:
            lit.append(f"sled-s{slot}")
        if state in LINKED_STATES:
            lit.append(f"mezz-s{slot}")
    if any(state in LINKED_STATES for state in states):
        lit += ["iom-a1", "iom-a2", "main-db", "iom-c1", "iom-c2", "san"]
    return lit


#: The authored part of the trace: phase, slot 3's state, the hardware in
#: slot 3, whether the profile is on it, the clock, the dwell, and the prose.
def _script() -> list[dict]:
    return [
        dict(
            phase="attached",
            slot3="running", tag=ORIGINAL_TAGS[3], deployed=True,
            elapsed=0,
            label="Four sleds running, a profile attached to every slot",
            description=L(
                novice=(
                    "Four server computers, called sleds, are working in "
                    "four numbered slots of the chassis. Look at the left "
                    "of each row on the map. That block is the slot's "
                    "profile: a saved record of the settings and the "
                    "network addresses for whatever sled sits in that "
                    "slot. An address here works like a phone number. The "
                    "network and the storage system reach a server by it, "
                    "and they have been told which numbers to trust. The "
                    "important detail is who owns the number. In this "
                    "chassis it is the slot, not the sled. Three counters "
                    "at the side read zero: addresses changed, settings "
                    "typed in again, and neighbours bothered. The rest of "
                    "the simulation tries to move them."
                ),
                plain=(
                    "Four sleds are running in slots 1 to 4. Each slot has "
                    "a profile attached in OpenManage Enterprise Modular, "
                    "the chassis's management software. A profile holds "
                    "the server's settings and four addresses taken from "
                    "an identity pool: two virtual MAC addresses for "
                    "Ethernet and two virtual WWPNs for Fibre Channel "
                    "storage. Sixteen addresses are reserved in all. Each "
                    "sled boots from a volume on an external storage "
                    "array, which admits it by its WWPN. The three "
                    "counters read zero."
                ),
                standard=(
                    "Four compute sleds run in slots 1 to 4 of an MX7000. "
                    "In OpenManage Enterprise Modular (OME-Modular) each "
                    "slot has a profile attached. A profile is made from a "
                    "template, a captured server configuration, and holds "
                    "identities reserved from a pool: here two virtual MAC "
                    "addresses for the Fabric A Ethernet ports and two "
                    "virtual WWPNs (World Wide Port Names, a Fibre Channel "
                    "port's address) for Fabric C, sixteen across the four "
                    "slots. The sleds present those addresses, not the "
                    "ones their cards were made with. Each boots from a "
                    "volume on an external array that admits it by WWPN, "
                    "and the Fabric A switches carry its VLANs on the "
                    "ports facing its slot. Read the map left to right: "
                    "profile, sled, mezzanine cards, then the I/O modules "
                    "the cards plug straight into. The three counters "
                    "start at zero and are computed, not typed in."
                ),
                technical=(
                    "Slots 1 to 4: sleds in OS, slot profiles attached. "
                    "Per slot 2 vMAC (Fabric A) and 2 vWWPN (Fabric C FC) "
                    "reserved from the identity pool, 16 total. Boot from "
                    "SAN, LUN masked by vWWPN; VLANs on the slot's "
                    "server-facing ports. identitiesChanged, "
                    "settingsReEntered, neighboursDisturbed all computed, "
                    "all 0."
                ),
                expert=(
                    "Four slots, four slot profiles, 16 pool identities "
                    "reserved, SAN boot by vWWPN. Counters at 0."
                ),
            ),
        ),
        dict(
            phase="fault",
            slot3="failed", tag=ORIGINAL_TAGS[3], deployed=True,
            elapsed=60,
            label="The sled in slot 3 halts on a hardware fault",
            description=L(
                novice=(
                    "The sled in slot 3 breaks. A part on its main circuit "
                    "board has failed, and the sled stops. Its row on the "
                    "map is outlined in red. Its connection to the network "
                    "switches goes quiet, so for now nobody is using slot "
                    "3's addresses. Look at the other three rows. They are "
                    "lit exactly as before. The management computer in the "
                    "chassis records the failure and sends an alert. The "
                    "work that was running on the broken sled has stopped, "
                    "and this chassis will not move it elsewhere by "
                    "itself. What it will do is make the repair short."
                ),
                plain=(
                    "The sled in slot 3 halts on a system board fault. Its "
                    "Ethernet and Fibre Channel links drop, so slot 3 "
                    "presents no addresses. OME-Modular raises an alert. "
                    "Sleds 1, 2 and 4 keep running with their links up. "
                    "The slot's profile is unaffected: it is stored on the "
                    "management modules, not on the sled that failed. The "
                    "workload on slot 3 is down until the sled is "
                    "replaced; the chassis does not fail it over."
                ),
                standard=(
                    "The sled in slot 3 halts on a system board fault. Its "
                    "links to the Fabric A and Fabric C modules drop, the "
                    "storage array sees its two WWPNs log out, and "
                    "OME-Modular raises an alert. Nothing else moves: "
                    "slots 1, 2 and 4 keep their state and their logins, "
                    "and the neighbours-disturbed counter stays at zero. "
                    "The profile is unharmed, because it never lived on "
                    "the sled. It is a record on the management modules, "
                    "and the sixteen identities are still reserved. Be "
                    "clear about what this is not. The chassis has not "
                    "restarted the workload somewhere else; that is the "
                    "job of a cluster or a hypervisor running on the "
                    "sleds. What the chassis offers is that the repair "
                    "will be one part and no reconfiguration."
                ),
                technical=(
                    "Slot 3 sled: fatal system board fault. Fabric A and C "
                    "links down, both vWWPNs log out of the array, alert "
                    "raised. Slots 1, 2, 4 unchanged. Profile and "
                    "reservations intact on the management modules. No "
                    "failover: that belongs to software on the sleds."
                ),
                expert=(
                    "Slot 3 down, links dropped, WWPNs logged out. "
                    "Neighbours unchanged; profile intact."
                ),
            ),
        ),
        dict(
            phase="pulled",
            slot3="empty", tag=None, deployed=False,
            elapsed=900,
            label="The dead sled is pulled; the slot keeps its profile",
            description=L(
                novice=(
                    "A technician arrives, releases the handle on the "
                    "broken sled and slides it out of the front of the "
                    "chassis. The chassis stays switched on while this "
                    "happens. Slot 3's row is now empty. Look at the left "
                    "end of that row: the profile block is still lit. The "
                    "saved settings and the four addresses did not leave "
                    "with the sled, because they were never the sled's. "
                    "They are kept by the chassis and they are waiting. "
                    "The counter of hands-on actions goes to one. The "
                    "fans keep turning and the other three sleds keep "
                    "working."
                ),
                plain=(
                    "The failed sled is pulled from the front of the "
                    "powered chassis. Slot 3 is empty, but its profile is "
                    "still attached and its four addresses are still "
                    "reserved in the identity pool: the total stays at "
                    "sixteen. Nothing was returned to the pool when the "
                    "sled left. The service tag that sat in slot 3 is "
                    "gone. Hands-on actions: one. The other three sleds "
                    "are unchanged."
                ),
                standard=(
                    "The failed sled is pulled from the front of the "
                    "running chassis. This is the step that shows where "
                    "the identity lives. The sled's service tag leaves "
                    "the inventory. The profile does not: it is attached "
                    "to slot 3, and the identity pool still shows sixteen "
                    "addresses reserved, four of them for a slot with "
                    "nothing in it. Dell's guide says identities are "
                    "reclaimed when a profile is detached, and nobody has "
                    "detached anything. On the map the profile block in "
                    "lane 3 stays lit beside an empty bay. Compare the "
                    "C6600 twin, where a pulled sled takes its addresses, "
                    "its settings and its management controller with it "
                    "and leaves a blanked hole."
                ),
                technical=(
                    "Slot 3 sled removed hot; service tag leaves "
                    "inventory. Slot profile stays attached; pool still "
                    "shows 16 reserved (reclaim happens on detach only). "
                    "handsOnActions = 1. Slots 1, 2, 4 unchanged."
                ),
                expert=(
                    "Sled out, slot 3 empty. Profile attached, 16 "
                    "identities still reserved."
                ),
            ),
        ),
        dict(
            phase="inserted",
            slot3="standby", tag=REPLACEMENT_TAG, deployed=False,
            elapsed=960,
            label="A replacement sled is seated in slot 3",
            description=L(
                novice=(
                    "The technician slides a new sled into slot 3 and "
                    "closes the handle. That is the second and last thing "
                    "a person does in this story. The new sled is a "
                    "different machine with a different serial number. "
                    "Left to itself it would come up with its own factory "
                    "addresses, which the network and the storage system "
                    "have never heard of. For the moment only its small "
                    "management computer is awake, taking a few minutes "
                    "to start. Its main processors are off, and its "
                    "connections to the switches are still quiet."
                ),
                plain=(
                    "A replacement sled is seated in slot 3. It has a "
                    "different service tag and its own factory MAC "
                    "addresses and WWPNs. Standby power reaches it and "
                    "its iDRAC, the sled's management controller, starts "
                    "to boot. The host is off and its fabric links are "
                    "down, so slot 3 still presents no addresses. "
                    "Hands-on actions: two, and the count stops there."
                ),
                standard=(
                    "A replacement sled is seated in slot 3 and its "
                    "handle closed: the second hands-on action and the "
                    "last. The sled is different hardware, with a new "
                    "service tag and factory addresses the network has "
                    "never seen. Standby power from the main distribution "
                    "board wakes its iDRAC (integrated Dell Remote Access "
                    "Controller; the DellIDRAC twin follows that bring-up "
                    "in detail). The host is off, the mezzanine cards are "
                    "not logged in, and the slot presents nothing yet. "
                    "The twin assumes a like-for-like sled with the same "
                    "mezzanine cards; Dell's guide does not promise that "
                    "a profile fits unlike hardware, and this twin does "
                    "not either."
                ),
                technical=(
                    "Replacement seated in slot 3: new service tag, "
                    "factory MACs and WWPNs. Standby rail up, iDRAC "
                    "booting, host off, no fabric login. handsOnActions "
                    "= 2 (final). Like-for-like hardware assumed."
                ),
                expert=(
                    "New sled in slot 3, new tag, iDRAC booting, host "
                    "off. Two hands-on actions, no more."
                ),
            ),
        ),
        dict(
            phase="inventory",
            slot3="standby", tag=REPLACEMENT_TAG, deployed=False,
            elapsed=1140,
            cycle=2,
            label="The management module finds a sled the profile has not met",
            description=L(
                novice=(
                    "The new sled's management computer finishes starting "
                    "and reports to the chassis. The chassis gives it a "
                    "management address that belongs to slot 3, so "
                    "administrators find it where the old one was. (That "
                    "the address is handed out at this point, by a "
                    "chassis feature called Quick Deploy, is how this "
                    "simulation reads Dell's documentation; Dell does "
                    "not spell out the order.) Then "
                    "the chassis compares notes. Slot 3 has a profile "
                    "attached. The sled now in slot 3 has a serial number "
                    "the profile has never been copied to. That mismatch "
                    "is the signal. Without anyone asking, the chassis "
                    "decides to copy the slot's profile into the new "
                    "sled. If the technician had only pulled the old sled "
                    "out and pushed the same one back, nothing would be "
                    "copied, because it would already be there."
                ),
                plain=(
                    "The replacement's iDRAC comes up and the management "
                    "module takes inventory. Quick Deploy, the chassis's "
                    "per-slot setting for iDRAC network addresses, gives "
                    "the iDRAC slot 3's management address; placing it "
                    "at this point in the sequence is this twin's "
                    "reading of the documentation. OME-Modular "
                    "sees a profile attached to slot 3 and a sled it has "
                    "not deployed that profile to, and starts a "
                    "deployment job without being asked. Reinserting the "
                    "same sled would not trigger one."
                ),
                standard=(
                    "The replacement's iDRAC finishes booting and the "
                    "active management module inventories the sled. "
                    "Quick Deploy, OME-Modular's per-slot iDRAC network "
                    "settings, gives the iDRAC the management address "
                    "that goes with slot 3. That Quick Deploy is what "
                    "acts here, at this moment, is this twin's reading "
                    "of the documentation, not a sentence from a Dell "
                    "source it opened. Then the rule this twin "
                    "exists for fires. Dell's guide: inserting a server "
                    "will automatically deploy the profile attached to "
                    "the slot, including the MACs and WWNs. The guide "
                    "also gives the condition. Reinserting the same "
                    "server, which already has the slot's profile, does "
                    "not trigger deployment again. So the trigger is a "
                    "sled the profile has not met, and this one "
                    "qualifies by its service tag. No person has opened "
                    "the console. The settings-re-entered counter is "
                    "counted from a list of what the sled needs and what "
                    "supplies each item, and nothing on the list is left "
                    "to a human."
                ),
                technical=(
                    "iDRAC up; management module inventories slot 3. "
                    "Quick Deploy assigns the slot's iDRAC address "
                    "(twin's reading). "
                    "Attached slot profile plus an undeployed service tag "
                    "triggers an automatic deployment job (same-sled "
                    "reinsertion would not). settingsReEntered = 0 by "
                    "enumeration of required settings against suppliers."
                ),
                expert=(
                    "Inventory: new tag in a profiled slot. Quick Deploy "
                    "sets the iDRAC address (twin's reading); deployment job queued "
                    "automatically."
                ),
            ),
        ),
        dict(
            phase="deploy",
            slot3="deploying", tag=REPLACEMENT_TAG, deployed=False,
            elapsed=1740,
            cycle=6,
            label="The slot's profile is deployed to the new sled",
            description=L(
                novice=(
                    "This is the slow part, and the simulation waits here "
                    "on purpose. The chassis sends the slot's profile to "
                    "the new sled's management computer, which switches "
                    "the sled on, lets it start in a special setup mode, "
                    "and writes the settings in one group at a time: how "
                    "the processor and memory behave, which device to "
                    "start from, how the network cards are set, and the "
                    "four addresses. The sled restarts so the settings "
                    "take hold. Dell documents that the profile is "
                    "copied in automatically; the switching on and the "
                    "restart are how this simulation reads the "
                    "documentation, not steps Dell lists. "
                    "It takes several minutes, and nobody has "
                    "to do anything during them. Doing this by hand would "
                    "mean a person reading the old sled's settings from "
                    "notes and typing them in, then asking the network "
                    "and storage teams to accept new addresses. Here the "
                    "addresses are the old ones, so there is nothing to "
                    "ask."
                ),
                plain=(
                    "OME-Modular deploys slot 3's profile to the "
                    "replacement through its iDRAC. The sled powers on, "
                    "applies BIOS settings, boot order and network card "
                    "settings, has the slot's two virtual MACs and two "
                    "virtual WWPNs written over its factory addresses, "
                    "and reboots to make them effective. The power-on "
                    "and the reboot through the iDRAC are this twin's "
                    "reading of how the deployment runs; Dell's guide "
                    "states only that it happens automatically. This is the "
                    "longest stage: about ten minutes here, an "
                    "illustrative figure. The fabric links are still "
                    "down. No one is at the console, and the other three "
                    "sleds are unaffected."
                ),
                standard=(
                    "OME-Modular deploys slot 3's profile to the "
                    "replacement through the sled's iDRAC. The host "
                    "powers on into its configuration environment and "
                    "the profile's contents are applied: BIOS attributes, "
                    "boot order with the SAN target first, network card "
                    "settings, and the slot's virtual identities, two "
                    "MACs and two WWPNs, written in place of the "
                    "addresses the cards were made with. A reboot makes "
                    "them effective. The mechanics in that sentence, a "
                    "host power-on and a reboot driven through the "
                    "iDRAC, are this twin's reading of the "
                    "documentation; the Dell text it could read says "
                    "that the profile is deployed automatically and not "
                    "how. This is the trace's long stage, and "
                    "it is where the honest cost sits: rip and replace "
                    "removes the typing and the change tickets, not the "
                    "wait. Ten minutes is this twin's illustrative "
                    "figure; Dell publishes no duration. Two things the "
                    "profile does not do are worth stating. It does not "
                    "bring the sled's firmware to the chassis's baseline; "
                    "the DellOpenManageEnterprise twin is about that. "
                    "And it does not move data on the old sled's local "
                    "drives, which is why this build boots from the SAN."
                ),
                technical=(
                    "Deployment job runs via iDRAC: host on, BIOS "
                    "attributes, boot order (FC target first), NIC "
                    "settings, 2 vMAC and 2 vWWPN programmed over factory "
                    "addresses, reboot to apply (power-on and reboot "
                    "via iDRAC: twin's reading). Unique max cycleCost; "
                    "about 10 min, illustrative, unpublished. Links "
                    "still down. Firmware baseline and local-drive data "
                    "are outside the profile."
                ),
                expert=(
                    "Profile applied via iDRAC: BIOS, boot, NIC, vMAC "
                    "and vWWPN; reboot (mechanics: twin's reading). "
                    "Longest stage, about 10 min "
                    "(illustrative)."
                ),
            ),
        ),
        dict(
            phase="fabric",
            slot3="post", tag=REPLACEMENT_TAG, deployed=True,
            elapsed=1800,
            label="The new sled logs in with the slot's addresses",
            description=L(
                novice=(
                    "The new sled restarts with its settings in place, "
                    "and its connector cards wake up and introduce "
                    "themselves to the switches at the back of the "
                    "chassis. This is the moment the simulation was built "
                    "for. The addresses the new sled announces are the "
                    "same four the old sled used. The network switch sees "
                    "a familiar address on the same port and carries on. "
                    "(That the switch's own settings for that port were "
                    "left exactly as they were is this simulation's "
                    "reading; Dell does not say when it sets them.) "
                    "The storage system sees a name it already trusts and "
                    "offers the same disk volume as before. Neither has "
                    "any way to tell that the machine behind the "
                    "addresses is a different one. The serial number "
                    "changed; the identity did not. The addresses-changed "
                    "counter is worked out by comparing every address "
                    "now with what the same slot showed at the start, "
                    "and it reads zero."
                ),
                plain=(
                    "The replacement reboots and runs its power-on "
                    "self-test. Its mezzanine cards link up with the "
                    "Fabric A and Fabric C modules and present slot 3's "
                    "two virtual MACs and two virtual WWPNs: the same "
                    "four addresses the failed sled presented. The "
                    "Fabric A switches already carry the right VLANs on "
                    "slot 3's ports; that they were left unchanged "
                    "through the swap is this twin's reading, not a "
                    "documented step. The storage array sees the WWPNs it "
                    "was told to admit and presents the same boot "
                    "volume. Identities changed: zero. Four slots are "
                    "logged in again."
                ),
                standard=(
                    "The replacement reboots into POST (power-on "
                    "self-test) and its mezzanine cards log in to the "
                    "fabrics. On Fabric A the two ports come up with "
                    "slot 3's virtual MACs, on the same server-facing "
                    "switch ports, which still carry the VLANs the "
                    "template named. That the VLANs stay in place "
                    "through the swap is this twin's reading: Dell "
                    "documents that SmartFabric takes VLANs from the "
                    "server template, not when the ports are programmed "
                    "during a redeployment. On Fabric C the two ports perform "
                    "their Fibre Channel login with slot 3's virtual "
                    "WWPNs, and the array's access list, written once "
                    "for those names, matches. The service tag in slot 3 "
                    "is new and every address it presents is old. The "
                    "identities-changed counter compares each slot's "
                    "addresses with step 0 and finds no difference; the "
                    "tests also show that a sled coming up without the "
                    "profile would have scored four. Note the path the "
                    "Ethernet login took: mezzanine card to I/O module, "
                    "with no board between. Fabric C's went across the "
                    "main distribution board."
                ),
                technical=(
                    "Host in POST. Fabric A: 2 ports up with slot 3's "
                    "vMACs on the same server-facing ports, VLANs "
                    "unchanged (twin's reading; timing of port "
                    "programming unpublished). Fabric C: FLOGI with slot 3's vWWPNs; "
                    "zoning and LUN masking match as written. New "
                    "service tag, identical identities; "
                    "identitiesChanged = 0 by comparison with step 0 "
                    "(4 without the profile). fabricLogins = 4."
                ),
                expert=(
                    "POST; FLOGI and link-up with slot 3's vWWPNs and "
                    "vMACs. Zoning and masking match untouched; VLANs "
                    "unchanged (twin's reading). "
                    "identitiesChanged = 0."
                ),
            ),
        ),
        dict(
            phase="boot",
            slot3="booting", tag=REPLACEMENT_TAG, deployed=True,
            elapsed=2040,
            cycle=3,
            label="It boots the same operating system from the same volume",
            description=L(
                novice=(
                    "The new sled now starts its operating system. It "
                    "has none on its own drives. It asks the storage "
                    "system, across the chassis's storage switches, for "
                    "the disk volume that goes with its name, and the "
                    "storage system hands over the very volume the old "
                    "sled was using. So the new sled starts the old "
                    "sled's software, with the old sled's files, under "
                    "the old sled's network addresses. If the servers "
                    "kept their software on drives inside the sled, the "
                    "technician would have had to move those drives "
                    "across by hand. This chassis was set up to avoid "
                    "that."
                ),
                plain=(
                    "The replacement boots from the SAN. Its boot order, "
                    "set by the profile, points at the array, and the "
                    "array presents slot 3's volume because the WWPNs "
                    "match. The operating system that was running on the "
                    "failed sled starts on the new one. Booting from the "
                    "SAN is this build's choice. With local boot drives, "
                    "the drives would have to be moved to the new sled, "
                    "and the profile would restore everything but the "
                    "data."
                ),
                standard=(
                    "The replacement boots from the SAN volume. The "
                    "profile set the boot order and the target; the "
                    "array presents slot 3's LUN (logical unit number, a "
                    "volume on the array) because the WWPNs are the ones "
                    "it was told to admit. The operating system finds "
                    "the network cards at the addresses it was "
                    "configured for and brings its interfaces up "
                    "unchanged. Boot from SAN is what makes the sled "
                    "stateless in this build, and it is this twin's "
                    "choice, not a requirement of the chassis. A sled "
                    "that boots from its own drives still gets its "
                    "settings and addresses back from the slot; someone "
                    "then moves the drives, or reinstalls."
                ),
                technical=(
                    "Boot from SAN: FC boot target from the profile, LUN "
                    "presented on the matching vWWPNs, OS starts with "
                    "its NICs at the expected MACs. Stateless by build "
                    "choice; with local boot the profile restores "
                    "configuration and identity but not disk contents."
                ),
                expert=(
                    "SAN boot from slot 3's LUN; OS finds its NICs by "
                    "the same MACs. Statelessness is the build's, not "
                    "the chassis's."
                ),
            ),
        ),
        dict(
            phase="steady",
            slot3="running", tag=REPLACEMENT_TAG, deployed=True,
            elapsed=2100,
            label="Four sleds running again; one service tag changed",
            description=L(
                novice=(
                    "Four sleds are working again. Compare this picture "
                    "with the first one. One thing is different: the "
                    "serial number of the machine in slot 3. Everything "
                    "the outside world uses to recognise that server is "
                    "the same. Read the counters a last time. Addresses "
                    "changed: zero. Settings typed in again: zero. "
                    "Neighbours bothered: zero. A person touched the "
                    "chassis twice, once to pull and once to push. That "
                    "is what it means for the identity to belong to the "
                    "slot. The chassis did not keep the work running "
                    "while the sled was broken; it made the repair a "
                    "matter of swapping one part."
                ),
                plain=(
                    "The replacement reaches its operating system and "
                    "the workload resumes. Four sleds run, four slots "
                    "are logged in, and sixteen addresses are reserved, "
                    "as at the start. The only difference from step one "
                    "is the service tag in slot 3. Identities changed, "
                    "settings re-entered and neighbours disturbed are "
                    "all zero; hands-on actions are two. The outage "
                    "lasted about 34 minutes here (illustrative), most "
                    "of it waiting for a person and for the deployment."
                ),
                standard=(
                    "The replacement is in its operating system and the "
                    "workload is back. The state matches step 0 in every "
                    "field but one: the service tag in slot 3. Sixteen "
                    "identities are reserved, four slots are logged in, "
                    "and the three counters are at zero, each by "
                    "counting. Hands-on actions stand at two. The "
                    "elapsed time, about 34 minutes from fault to "
                    "service, is illustrative and is mostly a person "
                    "walking to the rack and the deployment job. The "
                    "claim is narrower than high availability and worth "
                    "more than it sounds: no change ticket to the "
                    "network team, none to the storage team, no "
                    "settings sheet. The PhysicsMX7000 app shows what "
                    "these sleds share in watts and airflow. This trace "
                    "shows what a slot keeps when its sled is gone."
                ),
                technical=(
                    "Steady: 4 sleds in OS, 4 fabric logins, 16 "
                    "identities reserved. Differs from step 0 only in "
                    "slot 3's service tag. identitiesChanged = "
                    "settingsReEntered = neighboursDisturbed = 0; "
                    "handsOnActions = 2. Fault to service about 34 min "
                    "(illustrative)."
                ),
                expert=(
                    "Back to four. One service tag changed; identities, "
                    "settings and neighbours did not."
                ),
            ),
        ),
    ]


def simulate(scenario: str | None = None) -> list[ReplaceState]:
    """The sled replacement; or, with ``scenario``, the troubleshooting move
    in ``swap.py``. ``None`` is the replacement, unchanged."""
    if scenario == TEST_BY_SWAPPING:
        from .swap import simulate_swap  # swap.py imports this module

        return simulate_swap()
    if scenario is not None:
        raise ValueError(f"unknown scenario {scenario!r}")
    known = {r.id for r in ANATOMY.regions}
    trace: list[ReplaceState] = []
    baseline: list[list[str]] | None = None
    prev_states: list[str] | None = None
    prev_ids: list[list[str]] | None = None
    hands_on = 0

    for i, beat in enumerate(_script()):
        states = ["running"] * len(SLOTS)
        states[REPLACED_SLOT - 1] = beat["slot3"]
        tags: list[str | None] = [ORIGINAL_TAGS[s] for s in SLOTS]
        tags[REPLACED_SLOT - 1] = beat["tag"]
        deployed = [True] * len(SLOTS)
        deployed[REPLACED_SLOT - 1] = beat["deployed"]

        identities = [
            presented_identities(s, states[s - 1], tags[s - 1], deployed[s - 1])
            for s in SLOTS
        ]
        if baseline is None:
            baseline = identities

        disturbed = 0
        if prev_states is not None and prev_ids is not None:
            disturbed = count_disturbed(prev_states, prev_ids, states, identities)
            # One pull and one insert: each time the slot empties or fills.
            was_empty = prev_states[REPLACED_SLOT - 1] == "empty"
            is_empty = states[REPLACED_SLOT - 1] == "empty"
            if was_empty != is_empty:
                hands_on += 1

        active = regions_for(beat["phase"], states)
        assert set(active) <= known, set(active) - known

        trace.append(
            ReplaceState(
                step=i,
                phase=beat["phase"],
                label=beat["label"],
                description=beat["description"],
                active_regions=active,
                slot_states=states,
                sled_tags=tags,
                slot_identities=identities,
                profiles_attached=len(SLOTS),
                identities_reserved=len(reserved_identities(SLOTS)),
                identities_changed=count_identities_changed(baseline, identities),
                settings_re_entered=count_settings_re_entered(),
                neighbours_disturbed=disturbed,
                hands_on_actions=hands_on,
                sleds_running=sum(1 for s in states if s == "running"),
                fabric_logins=sum(1 for s in states if s in LINKED_STATES),
                elapsed_seconds=beat["elapsed"],
                cycle_cost=beat.get("cycle", 1),
            )
        )
        prev_states, prev_ids = states, identities
    return trace
