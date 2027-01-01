"""The register's tour: sixty servers learn eight addresses, and what the register does not do."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "ask-once-get-your-list"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A walk past sixty servers that need to find their disks, and the reception desk that tells them where to go.",
            standard="Six stops: 480 typed entries, one register that replaces them, and the two things it does not do.", expert="SFSS: discovery at scale, soft zoning, CDC outage."),
    beats=[
        beat("disks-elsewhere", "The disks are somewhere else", "The disks are in another machine", ["servers", "storage"], dict(
            novice="On the left are sixty servers. Their data sits in the eight boxes on the right. Everything they read and write goes through the ordinary network at the top.",
            standard="Sixty servers on the left, eight storage systems on the right, ordinary Ethernet between them.",
            expert="60 hosts, 8 subsystems, NVMe/TCP."), ms=18_000),
        beat("nobody-to-ask", "A network that answers no questions", "An ordinary network answers no questions", ["switch", "typed", "guest-list"], dict(
            novice="The network delivers to an address and knows nothing else. So a person types every address into every server. The storage system, for its part, has a guest list "
                   "of the servers it lets in. Remember that list for later.",
            standard="Ethernet keeps no register of storage. Each server is given each address by hand, and each storage system keeps its own list of servers it lets in.",
            expert="No fabric name service. Direct discovery, plus array-side host access."), whole=True, ms=22_000),
        beat("one-more-box", "One new box, sixty entries", "Half of the entries are typed", ["servers", "typed", "one-list"], dict(
            novice="An eighth box has arrived. After a day of typing, thirty servers know it and thirty don't. Tomorrow a register will be switched on, a program that the "
                   "servers can find by themselves.",
            standard="The eighth system costs sixty entries, and half are typed. Tomorrow a register starts that servers and storage in the same network can find by themselves.",
            expert="+1 subsystem = 60 touches, half done. CDC goes live next."), whole=True, ms=26_000,
             question=question(L, dict(novice="Once the register runs, how many storage addresses does somebody still have to type into the sixty servers?",
                                       standard="How many storage addresses are typed into the sixty servers once the register runs?", expert="Manual discovery entries on the hosts with a CDC?"),
                               [(dict(novice="Sixty, because each server has to be told where the register is", standard="60, one for the register on each server", expert="60, the CDC address"), False),
                                (dict(novice="Thirty, the ones that were left over from yesterday", standard="30, the ones left over", expert="30, the remainder"), False),
                                (dict(novice="None, because servers and storage both find the register by themselves", standard="None", expert="None, mDNS finds it"), True)],
                               dict(novice="Servers and storage systems in the same network find the register by themselves, sign in and ask.",
                                    standard="Everyone in the same network finds the register and signs in, so nothing is typed on a server.", expert="CDC is discovered via mDNS in the same segment."))),
        beat(SIGNATURE_STEP_ID, "Ask once, get your list", "Everybody asks one register", ["servers", "register", "storage", "one-list"], dict(
            novice="The thin yellow lines are the questions. Every server and every storage system has signed in at the desk, and each server has asked once. Look at the list at the "
                   "bottom left: eight addresses, and nobody typed them. The thick blue lines are the data. They run through the network as before and never touch the desk.",
            standard="Sixty servers and eight systems have signed in, and each server has fetched its list of eight in one question. No entry was typed on a server. The thick lines "
                     "carry the data and pass the register by.",
            expert="68 registrations, one log page per host, 480 pairs, zero host entries. Data path untouched."), whole=True, ms=36_000),
        beat("hidden-not-locked", "Hidden, and not locked", "Two systems for the databases only", ["groups", "one-list", "guest-list"], dict(
            novice="The two green boxes are for the databases, so the desk stops mentioning them to the others. But a server whose owner knows the address can still knock. The desk "
                   "does not stand at the door. The guest list of the storage system does.",
            standard="Fifty servers are now told of six systems and not eight. If the owner of one types in a missing address, the register does not stop it. The storage system's "
                     "own list has to.",
            expert="Soft zoning filters log pages. A direct connect is stopped only by the array."), whole=True, ms=28_000),
        beat("desk-closed", "The desk is closed", "An hour without the register", ["servers", "register", "second-register"], dict(
            novice="The register is off for an hour. The servers that have their list carry on. The five orange ones have just started and find nobody to ask. The desk of the other "
                   "network can't answer for this one.",
            standard="Running servers carry on without the register. Five that start in that hour get no list. So the register needs as much care as the storage, even though no data "
                     "passes through it.",
            expert="Established sessions survive, new starts do not. Protect the VM with hypervisor HA."), whole=True, ms=26_000),
    ],
)
