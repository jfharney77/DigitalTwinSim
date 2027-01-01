"""A buyer who should tick the box, and one who shouldn't. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("five-year-office", "Forty laptops for five years", "A surveying firm buys forty of these laptops and always keeps them for five years.",
         ["The surveyors keep maps, drawings and mail open side by side. Today that takes about 12 GB. How much it will take in five years nobody knows.",
          "With 32 GB each laptop costs $540 more, $21,600 for the forty. With 16 GB the firm saves that now. If ten or more of the forty have to be replaced early at $2,301, the saving is gone.",
          "The firm looks at how its present laptops have fared. A third of them became too slow before their time, and memory was the reason. It takes the 32 GB."],
         [item("memory-size", "gb-32", 40, "To last five years."), item("years-kept", "five-years", 40, "The firm's habit."), item("drive-size", "small-drive", 40, "Can be changed later."),
          item("ports", "spare-port", 2, "Forty laptops wear out some ports."), item("processor-kind", "ultra-5", 40, "Enough for maps."), item("other-laptop", "this-one", 40, "Light, and used as a tablet on site.")],
         [("Extra on the first day", "$21,600"), ("Pays for itself at", "10 early replacements"), ("Missing in year 5", "nothing, in the story")]),
    case("mail-and-browser", "Twelve laptops for mail and a browser", "A property manager needs light laptops for viewings and hands them back after three years.",
         ["Mail, a calendar, a browser and a form to sign: 8 GB would do, and Microsoft said as much in November 2026. The laptop comes with 16.",
          "After three years they go back. In the story the need has only just reached 16 GB by then. The extra $540 each, $6,480 in all, would most likely buy nothing. This buyer should leave the box empty.",
          "The risk is a change of plan. If the laptops are kept for five years after all, nothing can be added."],
         [item("memory-size", "gb-16", 12, "More than is needed."), item("years-kept", "three-years", 12, "Leased."), item("drive-size", "small-drive", 12, "Files are in the cloud."),
          item("ports", "change-port", 1, "When one wears out."), item("processor-kind", "ultra-5", 12, "Enough."), item("other-laptop", "this-one", 12, "Folds round for signing.")],
         [("Extra on the first day", "nothing"), ("Not spent", "$6,480")]),
]
