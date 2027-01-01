"""What decides how long a server stays dark, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("contract", "Level of the contract", "What Dell promises.", "Every level starts counting after the search for the fault, except when the van is sent early", ["van", "contract-strip", "early-road"],
             option("next-day", "ProSupport, next business day", "A technician on the next working day.", "The cheaper one. A failure on Friday night can mean Monday."),
             option("four-hour", "ProSupport, four hours", "Day and night, holidays included.", "Sold only near a Dell location."),
             option("plus", "ProSupport Plus", "The van can leave during the call.", "Only for the most serious failures, and Dell decides.")),
    category("noticing-way", "How a failure is noticed", "The first part of the night.", "No contract shortens it", ["noticing", "gateway"],
             option("gateway-on", "Dell's gateway is running", "The machine reports itself.", "Somebody has to set it up, allow it through the firewall and keep it up to date."),
             option("person-notices", "A person notices", "Costs nothing to set up.", "At night this can take until morning.")),
    category("call-ready", "How well the call is prepared", "The second part of the night.", "This is work for a quiet afternoon, before anything breaks", ["telephone"],
             option("logs-sent", "Logs already at Dell", "The gateway sends them along.", "The search starts with facts."),
             option("start-from-zero", "Start from zero", "Find the number, export the logs, send them.", "The longest part of the first night.")),
    category("distance", "How far Dell is", "Decides what can be bought.", "160 km by road and the same country, or 150 km in Europe, the Middle East and Africa", ["limit", "van"],
             option("near", "Near a Dell location", "All levels are on sale.", "Ask Dell for your address. Being near a city isn't proof."),
             option("far", "Further away", "Next business day only.", "Put the money into spare parts or a second server.")),
    category("spares", "Parts of your own", "What waits in the cupboard.", "Helps only for parts that you may change yourself", ["part", "fitting"],
             option("own-spares", "Drives and power supplies in the cupboard", "Changed in minutes by your own people.", "Costs money and space, and has to fit the machine."),
             option("no-spares", "None", "Dell brings everything.", "If the depot doesn't have it, you wait.")),
    category("second", "A second machine", "The other way to sleep at night.", "Not part of any contract", ["server"],
             option("one-server", "One server", "Every minute of the night counts.", "The contract is all you have."),
             option("two-servers", "Two that cover for each other", "The night doesn't matter much.", "Next business day is then often enough.")),
]
