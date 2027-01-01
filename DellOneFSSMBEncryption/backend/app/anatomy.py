"""100 computers on the left, two kinds of line in the middle, the box with its shares on the right, and two settings above."""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS, SHARES, SIDE_SHARES
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


REGIONS = [
    _r("computers", "desks", "100 computers, one square each", (2, 2, 29, 37), dict(
        novice="Every computer that uses the storage box. Green is sealed. Orange sends and receives in the open. Blue has been turned away. The last eight squares are the old machines.",
        standard="The 100 clients, one square each. Green: encrypted. Orange: in the open. Blue: refused. The last eight squares are the old ones.",
        expert="SMB clients: encrypted, clear text, rejected."), grid=[10, 10]),
    _r("scanner", "machine", "Scanner in the hall, one of the eight", (2, 42, 29, 12), dict(
        novice="An old scanner that everybody uses. It stores its pictures on the box. It knows only the old language, so nothing it sends can be sealed.",
        standard="A scanner that stores its pictures on a share. It speaks only SMB1 or SMB2, like the seven other old machines, and can't encrypt.",
        expert="Legacy SMB client, no SMB3.")),
    _r("encrypt", "rule", "First setting: encrypt with everyone who can", (37, 2, 28, 11), dict(
        novice="When this is on, the box seals everything it exchanges with computers that know how. The others come in as before. As delivered it is off.",
        standard="Dell calls it \"Enable encryption on encryption-capable SMB clients\". Off as delivered. Clients that can't encrypt are still let in.",
        expert="support-smb3-encryption. Default off. Opportunistic.")),
    _r("reject", "rule", "Second setting: turn away whoever can't", (70, 2, 28, 11), dict(
        novice="When this is on as well, nobody gets in without a seal. On its own it does nothing. Dell's article says that it is on as delivered, and an owner found it off, so look.",
        standard="Reject Unencrypted Access. It works only together with the first setting. The access zone's value outranks the one for the whole box. Dell's article and an owner disagree on the value as delivered.",
        expert="reject-unencrypted-access. Zone value overrides global. Needs encryption on.")),
    _r("sealed-line", "wire", "Sealed lines", (37, 17, 22, 15), dict(
        novice="What travels here looks like noise to anybody who listens.",
        standard="Connections encrypted with SMB3. A listener sees that something travels, and not what.",
        expert="SMB3-encrypted sessions.")),
    _r("open-line", "wire", "Lines that anyone can read", (37, 39, 22, 15), dict(
        novice="What travels here can be read by anybody on the way, like a postcard.",
        standard="Connections without encryption. Whoever listens on the network can read the files that pass.",
        expert="Clear-text SMB sessions.")),
    _r("main-zone", "zone", "The box: twelve shared folders", (65, 17, 33, 24), dict(
        novice="The storage box with its twelve shared folders. A folder is orange when somebody can fetch it over a line that can be read, and green when nobody can.",
        standard="The main access zone with its twelve shares. Orange: a client can read it over an open line. Green: only sealed lines reach it.",
        expert="System zone, 12 shares, shaded by clear-text exposure."), grid=[SHARES // 2, 2]),
    _r("side-zone", "zone", "A zone of its own: one folder", (65, 45, 33, 9), dict(
        novice="A side door to the same box, with its own settings and one single folder behind it. The old machines may come in here unsealed, and get no further.",
        standard="A second access zone on the same box, with unencrypted access allowed and one share in it, for machines that can't encrypt.",
        expert="Dedicated access zone, reject off, one share."), grid=[SIDE_SHARES, 1]),
]

ANATOMY = IdeaAnatomy(
    id="onefs-smb-encryption", name="OneFS SMB encryption", tagline="Two settings of a PowerScale storage box that decide who may read along on the network",
    height=56, left_caption="Who wants files", right_caption="Where the files are",
    kind_labels={"desks": "computers", "machine": "an old machine", "rule": "settings", "wire": "lines on the network", "zone": "the storage box"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="A storage box keeps a company's files, and the computers fetch them over the network. Without protection anybody who listens there can read them. One setting seals the lines, but only to machines that know how, and a few old ones in every house "
               "don't. With the first setting they go on as before, in the open, and the settings page says that encryption is on. A second setting turns them away, and then the old scanner stops working. So before you believe that everything is sealed, "
               "look at what each connected machine really speaks.",
        plain="One setting seals the files that travel between a storage box and its computers. Old machines can't be sealed and go on in the open, unless a second setting turns them away. Then they stop working.",
        standard="With SMB encryption a PowerScale box seals its traffic with every client that speaks SMB3. Older ones are let in unencrypted, and the setting still reads \"on\". In this story that is eight of 100 computers, with access to every share. Reject "
                 "Unencrypted Access turns them away. Where that isn't possible, an access zone of their own limits what can be read along.",
        technical="Encryption is off by default and negotiated where the client supports SMB3. Clear-text clients are still admitted unless Reject Unencrypted Access is on, and there the zone value outranks the global one. Verify with isi smb sessions list, which "
                  "shows each client's dialect.",
        expert="support-smb3-encryption is opportunistic. Without reject-unencrypted-access in the zone, legacy clients stay in clear text on every share."),
    stats=[Stat(label="As delivered", value="encryption is off"), Stat(label="Needs", value="SMB3: Windows 8, Windows Server 2012 or later"), Stat(label="First setting", value="seals those who can, admits the rest"),
           Stat(label="Second setting", value="turns the rest away"), Stat(label="Which value counts", value="the zone's, before the box's"), Stat(label="To check", value="isi smb sessions list")],
)
