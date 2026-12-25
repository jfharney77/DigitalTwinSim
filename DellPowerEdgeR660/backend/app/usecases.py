"""One build that needs the watts and one that does not. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.poweredge import case, item

USE_CASES = [
    case("simulation-node", "A simulation cluster that never idles", "An engineering firm runs crash simulations day and night.",
         ["Every server in the cluster is at full load all the time, so the right-hand end of this twin's trace is its normal day. In 1U that means over a kilowatt "
          "in every rack unit it fills, and a rack's power and cooling run out long before its height does.",
          "Before ordering a rack of these, ask the building. Forty of them at full load need about 50 kW."],
         [item("processors", "platinum-350", 2, "The work is all processor."), item("memory", "rdimm-32", 16, "One per channel keeps full speed."),
          item("front-storage", "e3s", 1, "Scratch space with better airflow."), item("raid", "no-raid", 1, "Scratch data is not kept."),
          item("boot", "boss-n1", 1, "Apart from the scratch drives."), item("network", "ocp-100", 1, "Simulations talk to each other."),
          item("cooling", "fans-hpr", 4, "Required at 350 W."), item("power", "psu-1400", 2, "One must carry it all."), item("management", "idrac-datacenter", 1, "Streams temperatures.")],
         [("Heat from the processors", "700 W in 1U"), ("Forty servers at full load", "about 50 kW")]),
    case("virtual-host", "A virtual machine host that breathes easily", "A council runs a hundred small virtual machines on a handful of servers.",
         ["These servers sit at a quarter of full load most of the day. With moderate processors the fans stay slow, and their line in the ledger stays small.",
          "The same chassis, two very different neighbours in a rack."],
         [item("processors", "gold-general", 2, "Plenty of cores, half the heat."), item("memory", "rdimm-64", 32, "Memory is what virtual machines run out of."),
          item("front-storage", "nvme-10", 1, "Shared storage across the cluster."), item("raid", "no-raid", 1, "The cluster keeps the copies."),
          item("boot", "boss-n1", 1, "Hot-plug at the rear."), item("network", "ocp-25", 1, "Two switches."), item("cooling", "fans-std", 4, "Enough, and quieter."),
          item("power", "psu-1100", 2, "Either carries this build."), item("management", "idrac-enterprise", 1, "Small team.")],
         [("Fans", "slow most of the day"), ("Memory slots filled", "32")]),
]
