"""What the PowerStore Write Protect Mode twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, illustrative, worked_out

#: Terabytes of the appliance in the story, and the level Dell advises not to pass.
CAPACITY = 100
ADVISED = 85
#: What has to be free again before volumes can be written to: 16 GB.
NEEDED_TO_LEAVE = 0.016
#: Percent full at which the appliance raises an alert.
ALERTS = (70, 80, 90, 95, 96, 97, 98, 99)
#: The story: 25 servers with one volume each, and the size of a volume that can go.
SERVERS = 25
OLD_VOLUME = 5

_FULL = ("Dell, PowerStore Alerts: Full System Capacity Alerts",
         "https://www.dell.com/support/kbdoc/en-pr/000193645/powerstore-alerts-full-system-capacity-alerts")
_LEVELS = ("Dell, PowerStore Alerts: Capacity Utilization", "https://www.dell.com/support/kbdoc/en-pr/000123351/powerstore-alerts-capacity-utilization")

FACTS = [
    from_dell("\"When an appliance reaches its full capacity, it enters a condition that is known as Write Protect Mode (WPM).\" All volumes become read-only, and any write fails. Snapshots and "
              "replication may stop as well.", *_FULL, "2027-01-01"),
    from_dell("\"To get out of WPM condition, the appliance must reclaim at minimum 16 GB of space.\" Then the volumes can be written to again, and one should go on until the appliance is at 85%.",
              *_FULL, "2027-01-01"),
    from_dell("The space of a deleted volume shows quickly on the screen, but collecting it runs in the background: \"It is recommended to wait several hours\".", *_FULL, "2027-01-01"),
    from_dell("Adding drives is the way out that Dell recommends. If volumes or snapshots are deleted, then one at a time, with all input and output stopped first. A volume helps only by the data that "
              "it shares with no other.", *_FULL, "2027-01-01"),
    from_dell("\"Reclaiming space by deleting snapshots or volumes initially requires additional space for System Data.\" If the space for system data has run out too, nothing should be deleted. "
              "Add drives, or call Dell.", *_FULL, "2027-01-01"),
    from_dell("Alerts come at 70, 80 and 90 percent and then at each percent from 95 to 99. \"Maintain less than 85% utilization rate per appliance.\"", *_LEVELS, "2027-01-01"),
    worked_out("85 TB used of 100 leaves 15 TB free. A volume of 5 TB is more than 300 times the 16 GB that are needed to get out. To be back at 85% from a full 100, three such volumes have to go."),
    illustrative("An appliance that holds exactly 100 TB, 25 servers with one volume each, one server that stores far more than the rest, and old volumes of 5 TB that share no data with others. The two "
                 "customers on the use-case page are made up."),
]

#: What was built differently from product_specs/DellPowerStoreWriteProtect.md, and why.
CHANGES = [
    "A sixth step was added: two more old volumes go, and the appliance is back at 85%. The spec worked this out but didn't show it, and Dell asks for it.",
    "The spec speaks of a hundred servers. The map shows 25, one square each, so that the one that fills the appliance can be seen among them.",
    "Dell's articles speak of one appliance and don't say what the others in a cluster do. The twin shows a single appliance and leaves the question open.",
    "How long collecting takes isn't given beyond \"several hours\". The twin says hours and no number.",
]
