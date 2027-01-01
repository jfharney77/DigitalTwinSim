"""What there is to choose around packing on a PowerMax, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("group-setting", "Packing for a group of volumes", "On or off, group by group.", "A change doesn't touch what is already stored", ["data", "once"],
             option("packing-on", "On", "The usual setting.", "The array decides what stays open."),
             option("packing-off", "Off", "Everything takes its full room.", "For data that can't be made smaller. What was packed before stays packed.")),
    category("busy-part", "The busiest data", "Left open, up to a fifth.", "The array picks it, and nobody can name it by hand", ["open", "asked"],
             option("steady-work", "The same data is busy every day", "The array learns it once.", "The room for the open fifth is well spent."),
             option("shifting-work", "Something else is busy each month", "The array learns it late.", "On the first days the wrong part is open.")),
    category("quiet-part", "Data that nobody touches", "Packed again after 30 days.", "Happens in the background", ["twice", "untouched"],
             option("much-quiet", "A lot of old data", "Pays for the open fifth and more.", "Two quiet terabytes make up for one open one, with this story's figures."),
             option("little-quiet", "Hardly any", "Everything is in use.", "The open fifth costs its full price in room.")),
    category("data-kind", "Kind of data", "Decides how small it gets.", "Dell's guarantee leaves out what can't be reduced", ["drives", "room"],
             option("databases", "Databases and office files", "Shrink well.", "Try it with your own data. Figures from a brochure are an average."),
             option("encrypted-data", "Already encrypted or packed by the server", "Doesn't shrink at all.", "Let the array do the encryption, after the packing.")),
    category("equal-blocks", "Equal blocks", "Kept only once.", "Left out of this page's figures", ["drives"],
             option("many-alike", "Many copies of the same thing", "Such as a hundred desktops from one template.", "Saves far more than packing does."),
             option("all-different", "Every block is different", "Such as pictures from a camera.", "Only the packing is left to help.")),
    category("model", "The array", "Two sizes are sold.", "The second packing is described for both", ["data"],
             option("pm-2500", "PowerMax 2500", "The smaller one.", "The same rules for packing."),
             option("pm-8500", "PowerMax 8500", "The larger one.", "The same rules for packing.")),
]
