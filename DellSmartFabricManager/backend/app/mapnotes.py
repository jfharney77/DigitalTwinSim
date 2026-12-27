"""Words for the marks the fabric map draws about the manager's reading (DCI-351).

Pure data, like the anatomy: no IO, no clock. The map (frontend
``FabricView`` with ``linkGlyphs.ts``) decides *where* a mark goes from the
trace's own link table; this module only holds what the mark says, at the five
reading levels, so the wording is leveled the way every other sentence in the
twin is. Nothing here is a number and nothing is a vendor's claim: the marks
restate fields the default trace already carries (``observedSpine`` /
``observedPort`` against ``cabledSpine`` / ``cabledPort``, ``validationStatus``,
``leavesOneFailureFromIsolation``).

Braces are placeholders the map fills in per cable or per switch: ``{leaf}``,
``{leafPort}``, ``{spine}``, ``{port}``, ``{readSpine}``, ``{readPort}``.
``tests/test_mapnotes.py`` checks every level keeps every placeholder and that
the tag drawn inside the validation block stays short enough to fit it.
"""

from __future__ import annotations

from .leveling import L
from .models import MapNotes

# The tag is drawn inside the 30-unit-wide validation block; see the test.
STALE_TAG_MAX_CHARS = 38

MAP_NOTES = MapNotes(
    stale_tag=L(
        novice="checked before the cables were moved",
        plain="check is older than the cable move",
        standard="reading taken before the cables moved",
        technical="reading predates the recable: stale",
        expert="reading older than cabling",
    ),
    stale_detail=L(
        novice=(
            "The program's report on the cables was made before the "
            "technician moved two of them. Nobody has looked since, so the "
            "report describes the old wiring. The program will not send any "
            "settings until it has looked again."
        ),
        plain=(
            "The manager's cabling report is from before the two cables were "
            "moved. It has not read the switches again, so the report is out "
            "of date and the push stays blocked."
        ),
        standard=(
            "The manager's last reading of the cabling was taken before the "
            "two cable ends moved. It is stale, and the deploy gate stays "
            "shut until a new reading agrees with the blueprint."
        ),
        technical=(
            "validationStatus is stale: observed ends were read at the "
            "validate step and the recable step has not refreshed them. "
            "deployAllowed stays false until revalidate."
        ),
        expert="Reading predates the move. Gate shut until re-read.",
    ),
    ghost=L(
        novice=(
            "Faded red line: where the program last saw the cable from "
            "{leaf} socket {leafPort}. It saw it in {readSpine} socket "
            "{readPort}. The cable is not there any more; the program has "
            "not looked since it was moved."
        ),
        plain=(
            "Last reading: {leaf} {leafPort} was plugged into {readSpine} "
            "{readPort}. The cable has been moved since, and the manager has "
            "not read it again."
        ),
        standard=(
            "{leaf} {leafPort}: last read at {readSpine} {readPort}. The "
            "cable has moved since; this is the reading, not the cable."
        ),
        technical=(
            "{leaf} {leafPort}: observed {readSpine} {readPort}, cabled "
            "elsewhere now. Stale observation, drawn where it was read."
        ),
        expert="{leaf} {leafPort}: stale read, {readSpine} {readPort}.",
    ),
    unverified=L(
        novice=(
            "Grey line: where the cable from {leaf} socket {leafPort} really "
            "is now, in {spine} socket {port}. That is the right place, but "
            "the program has not checked it yet, so it is not drawn green."
        ),
        plain=(
            "{leaf} {leafPort} is now plugged into {spine} {port}, where the "
            "blueprint wants it. The manager has not read it there yet, so "
            "it is not confirmed."
        ),
        standard=(
            "{leaf} {leafPort}: cabled to {spine} {port} now, last read at "
            "{readSpine} {readPort}. Unverified until the manager reads it "
            "again."
        ),
        technical=(
            "{leaf} {leafPort}: cabled {spine} {port}, observed {readSpine} "
            "{readPort}. Cabled end unverified; status is from the old "
            "observation."
        ),
        expert="{leaf} {leafPort}: at {spine} {port}, unverified.",
    ),
    notch=L(
        novice=(
            "Mark on {spine} socket {port}: the plan says the cable from "
            "{leaf} belongs in this socket. A cable from any other switch "
            "that ends here is in the wrong place."
        ),
        plain=(
            "{spine} {port}: the blueprint puts the cable from {leaf} here. "
            "A cable from another leaf on this port is miscabled."
        ),
        standard="{spine} {port}: the blueprint expects {leaf} on this port.",
        technical="{spine} {port}: blueprint peer {leaf}.",
        expert="{spine} {port} = {leaf}",
    ),
    halo_known=L(
        novice=(
            "Amber ring: both cables from {leaf} go to the same switch, "
            "{spine}. If {spine} stops working, {leaf} and its rack are cut "
            "off. The program has read the cables and can see this."
        ),
        plain=(
            "Both uplinks of {leaf} land on {spine}. If {spine} fails, "
            "{leaf} loses the fabric. The manager's reading shows it."
        ),
        standard=(
            "{leaf}: both uplinks land on {spine}, so one spine failure "
            "isolates it. The manager's reading shows this."
        ),
        technical=(
            "{leaf}: both cabled uplinks on {spine}. One spine failure from "
            "isolation; visible in the last reading."
        ),
        expert="{leaf}: single-spine ({spine}). Read.",
    ),
    halo_unknown=L(
        novice=(
            "Dashed amber ring: both cables from {leaf} go to the same "
            "switch, {spine}. If {spine} stops working, {leaf} and its rack "
            "are cut off. The program has not read any cable yet, so it "
            "does not know this. The map shows it because the danger is "
            "there whether or not anyone has looked."
        ),
        plain=(
            "Both uplinks of {leaf} land on {spine}. If {spine} fails, "
            "{leaf} loses the fabric. The manager has not read the cabling "
            "yet and does not know; the ring is dashed for that reason."
        ),
        standard=(
            "{leaf}: both uplinks land on {spine}, so one spine failure "
            "isolates it. Not yet known to the manager, which has read no "
            "cable; drawn dashed."
        ),
        technical=(
            "{leaf}: both cabled uplinks on {spine}. One spine failure from "
            "isolation. No reading taken yet: true on the cables, unknown "
            "to the manager."
        ),
        expert="{leaf}: single-spine ({spine}). Unread.",
    ),
    halo_port_down=L(
        novice=(
            "Amber ring: one of the two sockets {leaf} uses to reach the "
            "spine switches has been switched off. Its cable is still "
            "plugged in, but nothing passes. {leaf} now depends on {spine} "
            "alone, and if {spine} stops working, {leaf} and its rack are "
            "cut off."
        ),
        plain=(
            "One uplink port of {leaf} is shut down. Its only working "
            "uplink goes to {spine}; if {spine} fails, {leaf} loses the "
            "fabric."
        ),
        standard=(
            "{leaf}: one uplink port is shut, so its only path is through "
            "{spine}. One spine failure isolates it."
        ),
        technical=(
            "{leaf}: one uplink admin-down, remaining uplink on {spine}. "
            "One spine failure from isolation."
        ),
        expert="{leaf}: one uplink shut; {spine} only.",
    ),
    hint=L(
        novice=(
            "The small marks under each spine switch show the plan: each "
            "socket is labelled with the leaf switch whose cable belongs "
            "there (L3 means leaf 3). An amber ring around a leaf switch "
            "means both of its cables go to one spine switch, so losing "
            "that one switch would cut it off; the ring is dashed while the "
            "program has not read the cables and cannot know. After the "
            "technician moves the two cables, each is drawn grey at its new "
            "socket, because nobody has checked it there, and a faded red "
            "line shows where the program last saw it."
        ),
        plain=(
            "Each spine port carries a small mark naming the leaf the "
            "blueprint expects there. An amber ring marks a leaf whose two "
            "uplinks go to the same spine; it is dashed until the manager "
            "has read the cabling. On the step where the cables are moved, "
            "a moved cable is grey at its new port, since it has not been "
            "read there, and a faded red line shows the old reading."
        ),
        standard=(
            "The ticks on the spine ports are the blueprint: each names the "
            "leaf it expects. An amber ring marks a leaf one spine failure "
            "from isolation, dashed while the manager has read nothing. On "
            "the recable step a moved cable is drawn grey at its real port "
            "(unverified) and its stale reading is a faded red line at the "
            "port it was read on."
        ),
        technical=(
            "Spine-port ticks: blueprint peer per port. Amber ring: both "
            "cabled uplinks on one spine, dashed while validationStatus is "
            "not-run. Where observed differs from cabled, the cabled end is "
            "grey (unverified) and the observed end is a faded red ghost."
        ),
        expert=(
            "Ticks: blueprint. Ring: single-spine leaf, dashed if unread. "
            "Grey: unverified. Faded red: stale reading."
        ),
    ),
)
