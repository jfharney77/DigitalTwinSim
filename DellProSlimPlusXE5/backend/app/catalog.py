"""What there is to choose around a Pro Slim Plus XE5, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("line", "Which kind of PC", "The choice this twin is about.", "Long-lived or newest, not both", ["months", "model-1", "model-2", "model-3", "model-4", "model-5"],
             option("xe5-slim", "Pro Slim Plus XE5", "On sale for up to five years.", "The chip ages while it is sold."),
             option("xe-micro", "Pro Micro Plus XE", "Much smaller, on sale for up to three years.", "Two years fewer, so the next test comes sooner."),
             option("ordinary-slim", "Pro Slim Plus", "The ordinary model.", "A newer one about every year. Right for an office.")),
    category("processor", "Processor", "Fixed for the whole life of the device.", "Choose for the last year, not the first", ["pc-inside", "newer-chips"],
             option("ultra-5", "Core Ultra 5", "14 cores.", "Plenty for a program that shows results and stores them."),
             option("ultra-7", "Core Ultra 7", "20 cores.", "Room for what the program will want in year five."),
             option("ultra-9", "Core Ultra 9", "24 cores.", "For devices that work on pictures.")),
    category("surroundings", "Dust and heat", "Where the device will stand.", "Rooms of 5 to 45 °C", ["pc-inside", "device"],
             option("dust-filter", "With a dust filter", "Keeps the inside clean.", "Somebody has to clean it, so it must be within reach."),
             option("no-filter", "Without", "For clean rooms.", "Air passes more freely.")),
    category("connection", "Connection to the machine", "How the PC talks to the pumps and sensors.", "Must be ordered with the PC", ["pc-inside", "device"],
             option("serial", "A serial port", "An old, slow, simple socket.", "Many machines still use it. It is an option on this PC."),
             option("usb", "USB", "There already.", "Nothing to order.")),
    category("changeover", "Changing to the successor", "The months in which both are sold.", "Dell's sheets for this PC name no months", ["successor", "notice"],
             option("written-dates", "Dates in the contract", "Notice and overlap in writing.", "The only way to know that nine months are nine months."),
             option("last-stock", "A last large order", "Buy spares before the end.", "Money on a shelf, and a warranty that is already running.")),
    category("updates", "Updates", "Its built-in software still gets new versions.", "Dell publishes a schedule", ["pc-inside", "approval"],
             option("on-schedule", "Take them on the schedule", "Security holes are closed.", "Each one needs a short check with the device."),
             option("frozen", "Leave everything as it was", "Exactly as tested.", "Only for a device that is on no network.")),
]
