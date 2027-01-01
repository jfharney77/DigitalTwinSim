"""One server from the inside, a rack to put it in, and the power beside it."""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


_PLACE = dict(novice="Space for one of these servers, ten units tall. The rack is filled from the bottom, because the heavy things belong there.",
              standard="Ten of the rack's 42 units, the height of one XE9785.",
              expert="A 10U slot.")

REGIONS = [
    _r("server", "server", "One server, from the inside", (2, 2, 42, 33), dict(
        novice="A computer for training and running large AI models. It is 44 centimetres tall, and most of that height is there for the air. The drawing "
               "shows what is in it, not where each part sits.",
        standard="The PowerEdge XE9785, ten units tall. Drawn to show what is in it, not the true layout.",
        expert="XE9785, 10U. Schematic, not a layout.")),
    _r("cpus", "chip", "Two processors", (3.5, 6, 11.5, 13), dict(
        novice="Two ordinary processors, very large ones. They keep the eight graphics chips supplied with work.",
        standard="Two AMD EPYC processors of the 9005 series, with up to 192 cores each.",
        expert="2 × EPYC 9005, up to 192 cores.")),
    _r("cpu-fans", "fan", "5 fans", (3.5, 20.5, 11.5, 13), dict(
        novice="Five fans for the two processors. To change one of them, the server has to be switched off.",
        standard="Five fans for the processors. They are changed with the server off.",
        expert="5 × CPU fans, cold-swap."), grid=[5, 1]),
    _r("gpus", "chip", "The 8 chips", (16.5, 6, 13.5, 16), dict(
        novice="The reason for buying this server. Each one is a chip as big as a hand under a tall block of metal fins, and each turns 1,400 watts into heat.",
        standard="The eight graphics chips: AMD MI355X of 1,400 W, or NVIDIA B300 of 1,100 W. Each stands under a tall heat sink.",
        expert="8 × MI355X OAM at 1,400 W, or HGX B300 at 1,100 W."), grid=[4, 2]),
    _r("gpu-fans", "fan", "15 fans", (31.5, 6, 11, 16), dict(
        novice="Fifteen fans for the graphics chips, at the back. One may fail, and it can be changed while the server runs.",
        standard="Fifteen fans for the graphics chips, in a tray at the back. One may fail, and they are changed while the server runs.",
        expert="15 × GPU fans, rear sled, hot-swap, N+1."), grid=[5, 3]),
    _r("psus", "psus", "12 power supplies", (16.5, 23.5, 26, 10), dict(
        novice="Twelve power supplies in two teams of six. Either team can carry the whole server alone, so half of them may lose their power.",
        standard="Twelve supplies of 3,200 W, in two halves of six. One half gives 19,200 W, enough for the whole server.",
        expert="12 × 3,200 W Titanium, 6+6."), grid=[12, 1]),
    _r("low", "liquid", "The version with liquid", (2, 40, 19, 14), dict(
        novice="A sister of this server, with the same eight chips. Liquid flows over them in place of air, so it is only three units tall. It needs pipes in the room and a wider kind "
               "of rack.",
        standard="The XE9785L: the same eight AMD chips in three units, cooled with liquid. It needs a liquid loop and a rack of another width, so it can't go into this one.",
        expert="XE9785L: 3 OU, DLC, ORv3 rack only.")),
    _r("waiting", "server", "The third server", (25, 40, 19, 14), dict(
        novice="A third server, bought and delivered. Whether it gets into the rack is the question of this page.",
        standard="A third XE9785 on its pallet, waiting for a place in the rack.",
        expert="Third node, on the pallet.")),
    _r("rack", "rack", "A rack of 42 units", (50, 2, 28, 52), dict(
        novice="A steel cabinet with rails. Its height is counted in units of 4.4 centimetres each, and this one has 42.",
        standard="An ordinary 19-inch rack with 42 units.",
        expert="19-inch, 42U.")),
    _r("switches", "network", "Units 41, 42: switches", (51.5, 5.2, 25, 3), dict(
        novice="Two network switches, one unit each. They connect the servers to each other and to the rest of the building.",
        standard="Two switches at the top. Their power is left out of the count.",
        expert="2 × 1U switches; draw not counted.")),
    _r("place-4", "place", "Units 31 to 40", (51.5, 9.2, 25, 10.4), _PLACE),
    _r("place-3", "place", "Units 21 to 30", (51.5, 20.4, 25, 10.4), _PLACE),
    _r("place-2", "place", "Units 11 to 20", (51.5, 31.6, 25, 10.4), _PLACE),
    _r("place-1", "place", "Units 1 to 10", (51.5, 42.8, 25, 10.4), _PLACE),
    _r("budget", "budget", "Power for this rack", (85, 2, 13, 52), dict(
        novice="Not a part of the server. It shows what the room can give this rack, as a tank that fills from the bottom. All power turns into heat, so the room must also be able to "
               "carry the same amount away.",
        standard="Drawn here, not a part. The power the room gives the rack, and the heat it can take back, filled from the bottom.",
        expert="Feed and cooling budget for the rack."), gauge="up"),
]
for _region in REGIONS:
    if _region.id in ("cpus", "cpu-fans", "gpus", "gpu-fans", "psus"):
        _region.parent = "server"
    elif _region.id == "switches" or _region.id.startswith("place-"):
        _region.parent = "rack"

ANATOMY = IdeaAnatomy(
    id="xe9785", name="PowerEdge XE9785", tagline="A server with eight large graphics chips that is cooled by air alone and stands ten units tall",
    height=56, left_caption="One server", right_caption="The rack and its power",
    kind_labels={"server": "servers", "chip": "chips", "fan": "fans", "psus": "power supplies", "liquid": "the sister with liquid", "rack": "rack",
                 "network": "switches", "place": "places in the rack", "budget": "power budget, not a part"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="This server holds eight of the largest graphics chips there are, the kind that AI runs on. It is cooled by air, and air needs space: tall metal fins and twenty fans. So "
               "it stands ten units tall, while its sister with liquid needs three. That sounds wasteful, until you fill a rack. Two of these servers use up "
               "nearly all the power that an ordinary room gives a rack, and half of the rack stays empty. The height costs nothing until the room gets more power.",
        plain="A server with eight very large graphics chips, cooled by air. It is ten units tall. In a rack with 40 kilowatts, two of them use nearly all the power and half the space "
              "stays empty, so being tall costs nothing there.",
        standard="The PowerEdge XE9785 cools eight graphics chips of 1,400 W with air and takes ten units of height for it. A rack that gets 40 kW holds two: 34.8 kW, 20 units "
                 "used and 20 empty. A lower server would get no further. With 90 kW four fit, the rack is full, and from then on the version with liquid does better.",
        technical="10U, 8 × MI355X at 1.4 kW, 20 fans, 6+6 supplies of 3.2 kW. Estimated 17.4 kW a node. A 42U rack is power-bound below about 70 kW and height-bound from 87 kW on.",
        expert="Air-cooled 8-way OAM in 10U. Power-bound at two nodes on 40 kW; height binds at four. Above that, buy the 3 OU DLC version."),
    stats=[Stat(label="Height", value="10 units"), Stat(label="Graphics chips", value="8 × AMD MI355X, 1,400 W, or 8 × NVIDIA B300, 1,100 W"),
           Stat(label="Fans", value="15 and 5"), Stat(label="Power supplies", value="12 × 3,200 W, 6 are enough"), Stat(label="Weight", value="172.3 kg"),
           Stat(label="One server draws", value="about 17.4 kW (estimate)"), Stat(label="Room air", value="10 to 35 °C")],
)
