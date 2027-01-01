"""What there is to choose around a Data Domain Virtual Edition in a cloud."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("quick-disks", "Quick disks for the list", "The choice this twin is about.", "Dell plans a tenth of the licence and gives no rule beyond ten to one", ["cabinet"],
             option("planned", "A tenth, as planned", "10 TB for a licence of 100.", "Right for data that squeezes ten to one or worse."),
             option("ahead", "More from the start", "1 TB of list for each 100 TB you expect to save.", "No alarm in month eight. The dear kind is on the bill from the first day."),
             option("when-it-rings", "Added when the alarm goes off", "One disk of 1 TB at a time, while it runs.", "Cheapest, if somebody reads the alarm.")),
    category("squeeze", "How well the data squeezes", "A property of the data and not of the product.", "Nobody knows it before a trial with the real data", ["software", "cabinet", "warehouse"],
             option("alike", "Many servers that are alike", "Twenty or thirty to one.", "The list is full first."),
             option("office", "Mixed office data", "About ten to one.", "Both fill together, as the plan has it."),
             option("media", "Film, music, encrypted files", "Hardly at all.", "The warehouse is full first.")),
    category("keeping", "How long copies are kept", "The other way to make the list shorter.", "The law or a contract may set the shortest time", ["old-backups", "cleaning"],
             option("weeks", "A few weeks", "Fewer copies, fewer cards.", "Costs nothing, except that older states are gone."),
             option("years", "Months or years", "Many copies of nearly the same data.", "Squeezes very well, and that is what fills the list.")),
    category("cleaning-day", "Cleaning", "Removes what no backup needs any more.", "Dell advises once a week", ["cleaning"],
             option("weekly", "Once a week", "The advised rhythm.", "The disks are to be sized for a week between two cleanings."),
             option("rarely", "Less often", "Leaves the machine free for other work.", "Dropped backups go on taking room in both places.")),
    category("cloud", "Which cloud", "The same software runs in several.", "Only some of them let you enlarge a disk; all let you add one", ["machine", "warehouse"],
             option("aws-azure", "AWS or Azure", "Disks can be added or enlarged.", "Dell names these two for making an existing disk larger."),
             option("other-cloud", "Google Cloud or Alibaba Cloud", "Disks can be added.", "Dell warns against enlarging an existing disk here.")),
    category("licence", "Licence", "How many TB of pieces the store may hold.", "Up to 256 TB in a cloud, in steps of 1 TB", ["warehouse"],
             option("small-licence", "Start small", "Grow in steps of 1 TB.", "The disks for the list have to grow along."),
             option("full-licence", "All at once", "Up to 256 TB for one store.", "Pays for shelves that a full list may keep you from using.")),
    category("getting-back", "Getting data back", "What the store is for.", "The cloud company may charge for data that leaves it", ["servers", "software"],
             option("inside", "Back into the same cloud", "Short way, small bill.", "The usual case for servers that run there."),
             option("outside", "Back to your own building", "Everything goes over the line.", "Ask for the price of data that leaves the cloud before you need it.")),
]
