"""What there is to choose around an XE9785, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("chips", "Graphics chips", "The reason for the server.", "Eight of one kind; they can't be mixed", ["gpus"],
             option("mi355x", "Eight AMD MI355X", "288 GB of memory and 1,400 W each.", "11.2 kW for the chips alone."),
             option("b300", "Eight NVIDIA B300", "1,100 W each.", "2.4 kW less for the chips, and a lighter server at 163.7 kg.")),
    category("cooling", "Air or liquid", "The choice this twin is about.", "Liquid needs pipes in the room and another rack", ["gpu-fans", "cpu-fans", "low"],
             option("air", "Air, ten units", "Goes into an ordinary computer room.", "Costs height, and that is free as long as the power runs out first."),
             option("liquid", "Liquid, three units (XE9785L)", "The same AMD chips in less than a third of the height.", "Only in a wider ORv3 rack, with a liquid loop.")),
    category("rack-power", "Power for the rack", "What the room gives and can cool.", "Here 40 kW, later 90", ["budget"],
             option("kw-20", "20 kW", "One server.", "30 units stay empty."),
             option("kw-40", "40 kW", "Two servers.", "20 units stay empty."),
             option("kw-90", "90 kW", "Four servers and a full rack.", "The room has to carry 70 kW of heat out of one rack with air. Check that first.")),
    category("supplies", "How the supplies are fed", "Twelve supplies in two halves.", "Six carry the server", ["psus"],
             option("two-feeds", "Half on each feed", "One feed may fail.", "Each feed must then be able to carry the whole server."),
             option("one-feed", "All on one feed", "Saves a second line.", "When the feed goes, everything stops.")),
    category("floor", "Weight", "172.3 kg for one server.", "Ask who built the floor", ["rack", "place-1"],
             option("two-in-rack", "Two in a rack", "345 kg without the rack.", "The heavy ones go at the bottom."),
             option("four-in-rack", "Four in a rack", "689 kg without the rack.", "Needs a check of the rack and of the floor.")),
    category("rest-of-rack", "The empty half", "20 units that the power can't fill.", "Only things that draw next to nothing", ["place-3", "place-4"],
             option("blank", "Close it with blank panels", "Keeps warm air from flowing back to the front.", "Costs a little and helps the fans."),
             option("spread", "Put switches and patch panels there", "Uses the space.", "Every watt counts against the same 40 kW.")),
]
