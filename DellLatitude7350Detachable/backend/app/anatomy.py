"""One tablet drawn in two places, with its job and its speed below."""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


REGIONS = [
    _r("table-tablet", "tablet", "On the table, standing on its leg", (2, 2, 32, 26), dict(
        novice="The tablet as it stands on a table. A flat metal leg folds out of its back and holds it up, so there is air in front and behind.",
        standard="The tablet propped up on its fold-out leg. Dell calls this laptop mode, with or without the keyboard.", expert="Kickstand posture, Dell's 'laptop mode'.")),
    _r("table-fans", "blower", "Two fans", (4, 6, 12, 8), dict(
        novice="Two small, thin fans that push warm air out. On the table they may turn as fast as they need.", standard="Two thin fans behind the screen. On the table noise matters less, so they may turn fast.", expert="Dual fans, higher curve."), parent="table-tablet"),
    _r("table-chip", "chip", "Processor", (20, 6, 12, 8), dict(
        novice="The part that does the work and makes nearly all of the heat. On the table it may work at full speed for hours.",
        standard="An Intel Core Ultra 5 or 7. In a review it took 30 W for a minute and then settled at 17 W in the fast setting.", expert="Core Ultra 134U/164U, 31 W PL2, 16 W PL1; 17 W sustained in a review."), parent="table-tablet"),
    _r("table-back", "rear", "The back, untouched", (4, 18.5, 28, 7.5), dict(
        novice="The metal back of the tablet. When nobody has a hand on it, it doesn't matter if it gets quite warm, and a warm back gets rid of more heat.", standard="The magnesium back. With no hand on it, it may run warmer, and that lets the processor do more.", expert="Rear skin, relaxed limit."), parent="table-tablet"),
    _r("open-air", "around", "Air behind it, under the leg", (2, 32, 32, 8), dict(
        novice="The free space behind the tablet. The leg uncovers extra openings, so more cool air can get in.", standard="The open space behind the leg. Extra intakes sit under it and are free when it is out.", expert="Kickstand intakes, open.")),
    _r("mode", "choice", "Mode the tablet is in", (39, 2, 22, 12), dict(
        novice="Think of a knob with two positions, one for the table and one for the hands. Nobody has to turn it. Dell says that the tablet has these modes, and doesn't say how it knows which one is needed.",
        standard="Drawn as a block, although it is only software. Dell calls it intelligent thermal modes and doesn't publish how the tablet picks one.", expert="Thermal mode, laptop or tablet. Trigger undocumented.")),
    _r("noise", "effect", "How loud it is", (39, 18, 22, 10), dict(
        novice="A bar, not a part. The fuller it is, the more you hear. In the hands the tablet is more than a third quieter, by Dell's figure.", standard="A gauge drawn here. Full is the table, and Dell calls the tablet mode 37% quieter. The unit behind that isn't given.", expert="Relative fan noise. Dell: 37% quieter in tablet mode."), gauge="right"),
    _r("keyboard", "extra", "Keyboard cover", (39, 32, 22, 8), dict(
        novice="A thin keyboard that sticks on with magnets. You buy it separately. Putting it on or taking it off doesn't change the speed on this page.", standard="An optional cover with keys. In this story it changes nothing, because what counts is what touches the back.", expert="Optional folio keyboard. No thermal role assumed.")),
    _r("hands-tablet", "tablet", "On the sofa, in two hands", (66, 2, 32, 26), dict(
        novice="The same tablet, held by a person. It is drawn a second time only so that you can compare.", standard="The same tablet with its leg folded in. Dell calls this tablet mode.", expert="Handheld posture, 'tablet mode'.")),
    _r("hands-chip", "chip", "Processor", (68, 6, 12, 8), dict(
        novice="The same processor as on the left. In the hands it is held back a little, so that it makes less heat.", standard="Nothing about it is different from the left side but how much heat it may make.", expert="Same SoC, lower sustained power."), parent="hands-tablet"),
    _r("hands-fans", "blower", "Two fans", (84, 6, 12, 8), dict(
        novice="The same two fans, turning more slowly, because the tablet is close to your ears now.", standard="They turn more slowly in the hands, where noise is close to the ear.", expert="Lower fan curve."), parent="hands-tablet"),
    _r("hands-back", "rear", "The back, on two palms", (68, 18.5, 28, 7.5), dict(
        novice="The same back, with warm skin against it. Dell keeps it up to five degrees cooler in this mode, so that it stays pleasant to hold.", standard="The same back with hands on it. Dell says it is up to 5 °C cooler in tablet mode.", expert="Rear skin, up to 5 K lower."), parent="hands-tablet"),
    _r("two-hands", "around", "Two hands", (66, 32, 32, 8), dict(
        novice="The hands of the person who holds it. They are the only thing that is new on this side.", standard="Two palms on the place where the heat leaves. They are all that changed.", expert="Skin contact at the exhaust side.")),
    _r("speed", "record", "How fast it went, ten minutes to a column", (2, 44, 46, 14.5), dict(
        novice="A chart of the job. Each column is ten minutes, and a taller column means more photos. Yellow was on the table and blue was in the hands.",
        standard="A chart, not a part. A column is ten minutes, and three squares high means 150 photos an hour. Yellow is the table and blue the hands.", expert="Throughput by 10-minute bins: yellow docked, blue handheld."), grid=[18, 3]),
    _r("photos", "record", "The job: 300 photos", (52, 44, 46, 14.5), dict(
        novice="One small square for every photo. A square gets a colour when its photo is finished: yellow on the table, blue in the hands.", standard="300 photos, one square each. Yellow ones were finished on the table and blue ones in the hands.", expert="Batch progress, coloured by posture."), grid=[30, 10]),
]

ANATOMY = IdeaAnatomy(
    id="lat7350det", name="Latitude 7350 Detachable", tagline="A tablet with a laptop's processor behind the glass",
    height=60.5, left_caption="On the table", right_caption="In your hands",
    kind_labels={"tablet": "the tablet, drawn twice", "chip": "processor", "blower": "fans", "rear": "the back", "around": "what is behind it", "choice": "the mode", "effect": "noise", "extra": "sold separately", "record": "the job, not a part"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="This is a tablet with the insides of a laptop. Everything that gets warm sits behind the glass, and the heat leaves through the back. When the tablet stands on a table, the back may get warm, because nobody is touching it. When you hold it, the back lies against your hands. So the tablet "
               "has two ways of working: quicker and louder on the table, slower, cooler and quieter in your hands. You notice it only in a job that takes a long time.",
        plain="A tablet with a laptop's processor. Its heat leaves through the back. On a table the back may get warm, so the processor may work hard. In your hands it has to stay cooler, so the processor does less. Dell says that the table is up to 51% faster.",
        standard="The Latitude 7350 Detachable keeps processor, fans and battery behind its 13-inch screen. Dell gives it two thermal modes, up to 51% faster in laptop mode and 37% quieter and up to 5 °C cooler in tablet mode. In the example a job of 300 photos runs at 150 an hour on the table and at 100 in the "
                 "hands. One hour on the sofa costs 20 minutes.",
        technical="Core Ultra 134U or 164U, 46.5 Wh, dual fans, extra intakes under the kickstand. Posture-dependent thermal modes; Dell's figures are 'up to' and the baseline is not published. Example ratio 1.5: 2:00 docked, 3:00 handheld, 2:20 mixed.",
        expert="Handheld skin limit caps sustained power. Up to 51% throughput gap, 37% noise, 5 K skin, all Dell internal, baseline unstated."),
    stats=[Stat(label="Weight", value="From 0.79 kg, without the keyboard"), Stat(label="Battery", value="46.5 Wh"), Stat(label="On the table", value="Up to 51% faster (Dell)"), Stat(label="In the hands", value="37% quieter, up to 5 °C cooler (Dell)"),
           Stat(label="In the example", value="300 photos in 2:20, with an hour on the sofa"), Stat(label="Price", value="$2,833 in the US, December 2026")],
)
