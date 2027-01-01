"""A key keeper's lodge, a fence and the machines that call, drawn as blocks. It is software, so there is no machine to picture."""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


REGIONS = [
    _r("fence", "boundary", "Approved network", (2, 2, 34, 35), dict(
        novice="A fence that isn't made of wood. It is a list of addresses from which the company's machines are allowed to call. Inside it, keys are handed out without a question.",
        standard="The networks an administrator has approved for this group of machines. A call from an address in here is answered at once.",
        expert="Approved networks of the machine group.")),
    _r("machines", "vm", "Virtual machines", (4, 6, 30, 29), dict(
        novice="A hundred computers that exist as files, one to a square. Green ones have their key and run. An orange square is a copy that shouldn't be there.",
        standard="One square is one virtual machine with encrypted disks. Green runs, orange is held back or stopped, black isn't here.",
        expert="Encrypted VMs with the CloudLink agent, one a cell."), parent="fence", grid=[10, 10]),
    _r("cellar", "external", "A cellar", (2, 42, 13, 12), dict(
        novice="A place far away where somebody has started a stolen copy. It has no way to the lodge, so nothing leads out of this block.",
        standard="Drawn here for the thief. A copy of a machine, started where CloudLink can't be reached.",
        expert="Exfiltrated copy, off-net."), grid=[1, 1]),
    _r("moved", "vm", "A new network", (20, 42, 16, 12), dict(
        novice="Another network of the same company. Five machines have moved here. It is a perfectly good place, only nobody has put it on the list yet.",
        standard="A range of addresses that the company has begun to use. Until an administrator approves it, a call from here has to wait.",
        expert="Unapproved subnet with re-addressed VMs."), grid=[5, 1]),
    _r("center", "keymanager", "CloudLink Center", (47, 2, 30, 35), dict(
        novice="The lodge. A program on a machine of its own that keeps all the keys and decides who gets one.",
        standard="The key server. It runs as a virtual machine too, which is why it matters so much where it lies.",
        expert="CloudLink Center, a virtual appliance.")),
    _r("check", "policy", "Where is the call from?", (49, 6, 12, 29), dict(
        novice="The porter's one question. If the address is on the list and the caller isn't a copy, the key goes out at once. If not, the caller waits.",
        standard="The rule for releasing keys. It looks at the address, at the place where the machine runs, and at whether it is a copy.",
        expert="Key release policy: network, location, clone status."), parent="center"),
    _r("keys", "vault", "Keys", (65, 6, 10, 12), dict(
        novice="The board with all the keys, one for each machine. The number says how many were handed out.",
        standard="The keys of all the machines. They are never stored in a machine's own file.",
        expert="Volume encryption keys, wrapped."), parent="center"),
    _r("waiting", "queue", "Waiting", (65, 23, 10, 12), dict(
        novice="The bench by the door. A machine that sits here is half awake: it has called, and it goes on only when a person says yes.",
        standard="Dell calls it the pending state. The start is held until an administrator accepts the machine.",
        expert="Pending state."), parent="center"),
    _r("spare", "keymanager", "Second CloudLink", (83, 6, 15, 12), dict(
        novice="A second lodge in another building, with the same keys. If the first one can't get up, this one can.",
        standard="Another CloudLink server in another place, on disks that are not encrypted. Dell advises at least one like that.",
        expert="External cluster peer on unencrypted disks.")),
    _r("person", "operator", "Administrator", (83, 23, 15, 12), dict(
        novice="The one person who can let a waiting machine in, or add a network to the list.",
        standard="Accepts machines that wait and keeps the list of approved networks.",
        expert="Accepts pending machines, maintains approved networks.")),
    _r("storage", "storage", "Encrypted storage", (47, 42, 51, 12), dict(
        novice="The disks on which the files of all these machines lie, scrambled. Without a key it is a great heap of noise.",
        standard="The storage that holds the machines. CloudLink can keep the keys for whole storage systems as well, for PowerFlex for example.",
        expert="Encrypted datastore, keys held by CloudLink.")),
]

ANATOMY = IdeaAnatomy(
    id="cloudlink", name="Dell CloudLink", tagline="A keeper of keys for encrypted virtual machines",
    height=56, left_caption="The machines that call", right_caption="The lodge, and who looks after it",
    kind_labels={"boundary": "the fence", "vm": "machines", "external": "somebody else's place", "keymanager": "CloudLink", "policy": "the rule", "vault": "the keys", "queue": "the bench",
                 "operator": "a person", "storage": "the disks"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="Many company computers are only files that run on a bigger machine. A thief doesn't have to carry anything away, a copy is enough. So the files are scrambled, and the key is kept by "
               "another program, CloudLink. Each time a computer starts, it calls and asks for its key. CloudLink looks at where the call comes from. From an approved place the key comes at once. From "
               "anywhere else a person has to say yes. That stops thieves, and it stops you too if you move your own computers and forget to say so.",
        plain="CloudLink keeps the keys of encrypted virtual machines and gives them out at each start, if the call comes from an approved network. Other callers wait for a person.",
        standard="CloudLink holds the keys of encrypted virtual machines and releases them at each start. It checks the network the call comes from, the place the machine runs in and whether it is a "
                 "copy. A stolen file that can't call stays noise. A machine that calls from the wrong network waits until an administrator accepts it, even if it is your own.",
        technical="Key release on boot by policy per machine group: approved networks, approved locations, clones pending by default. Boot-volume checks need the Enterprise or Azure edition. Keep one "
                  "key server external, on unencrypted disks.",
        expert="KMS and pre-boot authorization for VMs. Source network gates key release. Never host it only on what it unlocks."),
    stats=[Stat(label="What it is", value="Software, a virtual machine itself"), Stat(label="Keeps keys for", value="Virtual machines, PowerFlex, VMware"), Stat(label="Asks for", value="network, place, and not a copy"),
           Stat(label="Any other caller", value="waits for a person"), Stat(label="Editions with the check at start", value="Enterprise, Azure"), Stat(label="Newest version listed", value="8.3")],
)
