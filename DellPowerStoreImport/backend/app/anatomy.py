"""Two storage systems with the servers above them, and between them a copy, a way back and a button."""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


REGIONS = [
    _r("servers", "people", "The servers, and everybody who works with them", (2, 2, 96, 9), dict(
        novice="The computers that run the company's programs. They need the data at every moment. The yellow line shows which of the two systems they talk to.",
        standard="The servers that use the volume. Their path to the storage is turned once, at the start, by a helper program on each of them.",
        expert="Hosts with multipathing and the import plug-in.")),
    _r("old", "house", "The old storage system", (2, 18, 27, 36), dict(
        novice="The box that is to go. Each cell is half a terabyte. Blue is only here, green is the same here and in the new one, and an empty cell is out of date.",
        standard="The source. One cell stands for 0.5 TB. Blue: only here. Green: the same on both. Empty: out of date, because the newest version is elsewhere.",
        expert="Source array and volume."), grid=[4, 5]),
    _r("new", "house", "The new PowerStore", (71, 18, 27, 36), dict(
        novice="The new box. It fills up from the top. Green is the same on both systems. Yellow is here and nowhere else.",
        standard="The PowerStore. Green cells are the same on both systems. Yellow ones have their newest version only here.",
        expert="PowerStore target volume."), grid=[4, 5]),
    _r("copy", "mover", "Copied in the background", (37, 18, 26, 9), dict(
        novice="The removal van. It carries everything from the old system to the new one, a piece at a time, while people work. The bar shows how much has arrived.",
        standard="The background copy from the old system to the new one. The bar shows its progress.",
        expert="Background copy session."), gauge="right"),
    _r("back", "mover", "New writes carried back", (37, 31.5, 26, 9), dict(
        novice="The same van on its way home. Everything that is written anew is carried back to the old system too, so that it stays as good as the new one.",
        standard="Each new write goes to the PowerStore and is passed on to the old system. This keeps the way back open, and ends with the last button.",
        expert="Write forwarding to the source, active until cutover or cancel.")),
    _r("button", "switch-off", "The last button", (37, 45, 12, 9), dict(
        novice="A button that lights up only when both systems hold the same. Whoever presses it ends the move and closes the way back.",
        standard="The cutover. It can be pressed only when nothing is on the old system alone. It ends the forwarding and can't be undone.",
        expert="Cutover, enabled in Ready For Cutover.")),
    _r("way", "exit", "Way back", (51, 45, 12, 9), dict(
        novice="Says whether one can still return to the old system without losing anything. It is a sign we drew here, not a part.",
        standard="Drawn here, not a part: whether canceling is still possible.",
        expert="Rollback available or not.")),
]

ANATOMY = IdeaAnatomy(
    id="powerstore-import", name="PowerStore import", tagline="A way to move data to a new storage system while it is being used",
    height=56, left_caption="Where the data was", right_caption="Where it goes",
    kind_labels={"people": "servers", "house": "storage systems", "mover": "what runs between them", "switch-off": "a button", "exit": "a sign, not a part"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="Sooner or later every company buys a new storage system and has to bring its data over. That takes days, and nobody wants to stop work for it. Dell's PowerStore can fetch the data itself. First the servers are sent to "
               "the new system. Then everything is copied behind the scenes. And whatever people write in the meantime is stored on both systems. So one can work on the new one for days, and if something is wrong, one goes back to the "
               "old one and nothing is missing. Only when somebody presses the last button is the old system left behind for good.",
        plain="PowerStore copies the data from an old storage system while people go on working. New writes go to both systems, so one can turn back without losing anything until the last button is pressed.",
        standard="The import is a function of Dell's PowerStore storage systems. It turns the servers to the new system first, copies the old volume in the background and passes every new write back. As long as it does so, the old "
                 "system stays complete. When both are equal, somebody can end the import. After that there is no way back. Without an interruption it works only with a helper program on every server.",
        technical="Nondisruptive block import with a host plug-in, or agentless with a short outage for the path flip. Background copy plus write forwarding to the source. Cancel rolls back to the source until cutover, which needs the "
                  "Ready For Cutover state and is final.",
        expert="Path flip first, sync behind, forward writes for rollback, cut over once. Divergence starts at cutover."),
    stats=[Stat(label="Moves first", value="the servers, then the data"), Stat(label="New writes", value="go to both systems until the last step"), Stat(label="Way back", value="until cutover"),
           Stat(label="No interruption", value="with a helper program on each server"), Stat(label="Takes volumes from", value="seven Dell families and NetApp AFF, others since PowerStoreOS 4.0"), Stat(label="In this story", value="10 TB")],
)
