"""What the trace says, as data: step descriptions, scenario names and
summaries, each at five reading levels. Pure; the engine imports it.

Every number quoted here is checked against the engine in
``tests/test_engine.py`` (``test_the_prose_quotes_the_engine``)."""

from __future__ import annotations

from .leveling import L

FULL_LABEL = "Every pack is full"

CHARGE_LABELS = {
    "school-day": "The cart charges all 30 on ExpressCharge",
    "year-three": "The cart charges 30 worn packs on ExpressCharge",
    "boost-whole-cart": "The cart charges all 30 on Boost",
    "boost-in-banks": "The cart charges on Boost, 15 at a time",
}

SCENARIO_NAMES = {
    "school-day": L(
        standard="A school day",
        novice="An ordinary school day, new battery",
        plain="A school day, new pack",
        technical="School day, 100% health, ExpressCharge",
        expert="Day, SOH 100, Express x30",
    ),
    "year-three": L(
        standard="Year three",
        novice="The same day after three years of use",
        plain="Year three, worn pack",
        technical="School day, 80% health, ExpressCharge",
        expert="Day, SOH 80, Express x30",
    ),
    "boost-whole-cart": L(
        standard="Boost the whole cart",
        novice="A long day, then the fastest charging on every laptop at once",
        plain="A long day, then Boost on all 30",
        technical="Long day, Boost, 30 units at once",
        expert="Long day, Boost x30",
    ),
    "boost-in-banks": L(
        standard="Boost in two banks",
        novice="A long day, then the fastest charging on half the cart at a time",
        plain="A long day, then Boost on 15 at a time",
        technical="Long day, Boost, banks of 15 in sequence",
        expert="Long day, Boost 2x15",
    ),
}

SCENARIO_SUMMARIES = {
    "school-day": L(
        standard=(
            "A new 45 Wh pack through an estimated day of 27.9 Wh, then 30 "
            "laptops on ExpressCharge on one 15 A circuit: 1,263 W of 1,440 W."
        ),
        novice=(
            "A new laptop is used for a school day and ends with a bit more "
            "than a third of its battery. Then all thirty laptops are charged "
            "together from one wall socket, and the socket can carry them."
        ),
        plain=(
            "A new pack ends the day at 38 percent. All 30 laptops then "
            "charge at once and stay under the circuit's limit."
        ),
        technical=(
            "27.9 Wh of 45 Wh used (estimated loads); 30 x 42.1 W = 1,263 W "
            "against 1,440 W continuous at 120 V, 15 A."
        ),
        expert="27.9/45 Wh; 30 x 42.1 W = 1,263 W < 1,440 W.",
    ),
    "year-three": L(
        standard=(
            "The same day on a pack at 80 percent health: 36 Wh when full, "
            "8.1 Wh left at the end, 22.5 percent. The cart draws the same "
            "1,263 W and finishes sooner."
        ),
        novice=(
            "After three years a battery holds less. Here it holds four "
            "fifths of what it did, so the same school day leaves it with "
            "less than a quarter. Charging the class takes the same power "
            "from the wall and a little less time."
        ),
        plain=(
            "A pack worn to 80 percent ends the same day at 22.5 percent. "
            "The cart's draw does not change."
        ),
        technical=(
            "80% health: 36 Wh usable, 27.9 Wh used, 8.1 Wh (22.5%) left. "
            "Cart power is set by the rated 45 Wh, so 1,263 W again."
        ),
        expert="SOH 80: 8.1 Wh (22.5%) left; cart 1,263 W.",
    ),
    "boost-whole-cart": L(
        standard=(
            "A heavier day of 40.8 Wh brings the packs back at 9.3 percent, "
            "inside Boost's range. All 30 on Boost draw 1,658 W for the first "
            "quarter hour: over the 1,440 W figure, under the breaker's "
            "1,800 W."
        ),
        novice=(
            "A long day leaves the batteries nearly empty, which is when the "
            "fastest charging mode, Boost, can run. With all thirty laptops "
            "on Boost together, the wall socket is asked for more than the "
            "safe steady amount for about fifteen minutes."
        ),
        plain=(
            "After a long day the packs are at 9.3 percent. Boost on all 30 "
            "at once draws 1,658 W for 15 minutes, above the 1,440 W limit."
        ),
        technical=(
            "40.8 Wh day, arrival 9.3%. Boost: 30 x 55.3 W = 1,658 W "
            "(13.8 A) for one step, then 1,263 W. Limit 1,440 W; rating "
            "1,800 W."
        ),
        expert="Arrive 9.3%; Boost x30 = 1,658 W (13.8 A) for 15 min.",
    ),
    "boost-in-banks": L(
        standard=(
            "The same long day and Boost, 15 laptops at a time. The cart "
            "never draws more than 829 W, and the second bank waits, so the "
            "last pack is full after 210 minutes, not 105."
        ),
        novice=(
            "The same long day, but the cart charges half the laptops and "
            "then the other half. The wall socket is never asked for too "
            "much. The price is time: the whole class takes twice as long to "
            "charge."
        ),
        plain=(
            "Boost on 15 laptops, then the other 15. The peak is 829 W. "
            "Charging the class takes 210 minutes in place of 105."
        ),
        technical=(
            "Two banks of 15 in sequence: peak 15 x 55.3 W = 829 W (6.9 A); "
            "all full at 210 min against 105 min."
        ),
        expert="2 x 15: peak 829 W; 210 min vs 105.",
    ),
}

DESCRIPTIONS = {
    "browse": L(
        standard=(
            "Lessons in a browser: pages, documents, a little video. The twin "
            "takes 5.5 W for the whole laptop, an estimate for a machine "
            "with a 6 W processor and a 14-inch panel. Dell publishes no "
            "battery-life figure for this model, so nothing here can be "
            "checked against one."
        ),
        novice=(
            "The class is working in a web browser, reading pages and "
            "writing documents. The laptop is guessed to use 5.5 watts while "
            "it does this. A watt is a rate of using energy, and the battery "
            "holds 45 watt-hours, enough for 45 watts for one hour. Dell "
            "does not say how long the battery lasts, so this figure is the "
            "twin's own."
        ),
        plain=(
            "Browsing and documents. The laptop is estimated to draw 5.5 W. "
            "Dell gives no battery-life hours for this model, so the figure "
            "is the twin's."
        ),
        technical=(
            "Browser workload at an estimated 5.5 W system draw (6 W-class "
            "N150, 14-inch TN panel). No Dell runtime claim exists to "
            "calibrate against."
        ),
        expert="Browse: 5.5 W system, estimated. No Dell runtime claim.",
    ),
    "call": L(
        standard=(
            "A video call: camera, microphones, Wi-Fi and the processor "
            "working together. The twin takes 8 W, the heaviest stretch of "
            "the day and still an estimate."
        ),
        novice=(
            "The class joins a video call. The camera, the microphone, the "
            "wireless link and the processor all work at once, so this is "
            "the hungriest part of the day. The twin guesses 8 watts."
        ),
        plain=(
            "A video call. Camera, Wi-Fi and processor are all busy. The "
            "estimate is 8 W, the most of any part of the day."
        ),
        technical=(
            "Video call at an estimated 8.0 W: encode, decode, camera and "
            "radio together. The day's peak load."
        ),
        expert="Call: 8.0 W estimated; day's peak.",
    ),
    "read": L(
        standard=(
            "Reading with the screen on and little else happening. The twin "
            "takes 4 W, most of it the panel's backlight. The panel's power "
            "is not published either."
        ),
        novice=(
            "Quiet reading. The processor has almost nothing to do, so most "
            "of the power goes to the light behind the screen. The twin "
            "guesses 4 watts in all."
        ),
        plain=(
            "Reading with the screen on. The estimate is 4 W, mostly the "
            "backlight."
        ),
        technical=(
            "Static reading at an estimated 4.0 W, backlight-dominated. "
            "Panel power is unpublished."
        ),
        expert="Read: 4.0 W estimated, mostly backlight.",
    ),
    "sleep": L(
        standard=(
            "Lid closed between lessons, at lunch and in the bag: an "
            "estimated 0.3 W. When this stretch ends the day's ledger is "
            "read: watt-hours drawn plus watt-hours left is what the pack "
            "held when full."
        ),
        novice=(
            "The lid is shut between lessons and at lunch. A sleeping laptop "
            "still uses a trickle of power, guessed here at 0.3 watts. At "
            "the end, the energy used and the energy left add up to what "
            "the battery started with."
        ),
        plain=(
            "Lid closed. The laptop sleeps at an estimated 0.3 W. Energy "
            "used plus energy left equals the full pack."
        ),
        technical=(
            "Suspend at an estimated 0.3 W. Ledger: drawn Wh + remaining Wh "
            "= usable Wh at the pack's health, every step."
        ),
        expert="Sleep 0.3 W estimated. Drawn + left = usable.",
    ),
    "school-day": L(
        standard=(
            "The day used 27.9 Wh and left 17.1 Wh, 38 percent. All 30 "
            "laptops go into the cart and charge at once. ExpressCharge, "
            "Dell's 80 percent in about an hour, is 36 W into each pack; at "
            "an estimated 95 percent charge and 90 percent adapter "
            "efficiency that is 42.1 W at the wall, and 30 of them draw "
            "1,263 W. A 120 V, 15 A circuit held to 80 percent carries "
            "1,440 W, so the cart fits."
        ),
        novice=(
            "The school day used 27.9 watt-hours and left 17.1, which is 38 "
            "percent of the battery. Now all thirty laptops are in the "
            "charging cart, plugged into one wall socket. Dell's fast "
            "charging puts 36 watts into each battery. A little is lost as "
            "heat on the way, so each laptop takes about 42 watts from the "
            "wall, and thirty take 1,263 watts. An ordinary American wall "
            "circuit can safely carry 1,440 watts for a long time, so one "
            "socket is enough."
        ),
        plain=(
            "The day used 27.9 Wh and left 17.1 Wh, 38 percent. All 30 "
            "laptops charge at once. Each takes 42.1 W from the wall, so "
            "the cart draws 1,263 W. The circuit's limit is 1,440 W. It "
            "fits."
        ),
        technical=(
            "End of day 17.1 Wh (38%). ExpressCharge = 0.80 x 45 Wh / 1 h = "
            "36 W per pack; 36 / (0.95 x 0.90) = 42.1 W at the wall "
            "(efficiencies estimated); 30 units = 1,263 W = 10.5 A against "
            "1,440 W (120 V x 15 A x 0.8)."
        ),
        expert="17.1 Wh (38%) left. Express 36 W/pack, 42.1 W wall, x30 = 1,263 W < 1,440 W.",
    ),
    "year-three": L(
        standard=(
            "At 80 percent health the pack holds 36 Wh. The same day leaves "
            "8.1 Wh, 22.5 percent. The twin charges a worn pack at the same "
            "36 W as a new one, so the cart again draws 1,263 W of 1,440 W, "
            "and it puts back the same 27.9 Wh in each laptop. The worn "
            "pack is full sooner because there is less of it."
        ),
        novice=(
            "This battery has aged and now holds 36 watt-hours, not 45. The "
            "same school day leaves it with 8.1 watt-hours, or 22.5 percent. "
            "The laptop still lasts the day, with less to spare. Charging "
            "takes the same power from the wall as before, 1,263 watts for "
            "the class, because the charger does not slow down for an older "
            "battery in this model."
        ),
        plain=(
            "A pack at 80 percent health holds 36 Wh. The day leaves 8.1 "
            "Wh, 22.5 percent. The cart still draws 1,263 W, under the "
            "1,440 W limit."
        ),
        technical=(
            "SOH 80%: 36 Wh usable, 8.1 Wh (22.5%) at end of day. Charge "
            "power is set on the rated 45 Wh (an assumption), so 30 x 42.1 "
            "W = 1,263 W again; energy returned is 27.9 Wh a unit."
        ),
        expert="SOH 80: 8.1 Wh (22.5%) left; 1,263 W; 27.9 Wh returned per unit.",
    ),
    "boost-whole-cart": L(
        standard=(
            "The long day used 40.8 Wh and left 4.2 Wh, 9.3 percent, so "
            "Boost has work to do. Boost, Dell's 35 percent in about 20 "
            "minutes, is 47.25 W into each pack and 55.3 W at the wall. "
            "Thirty at once draw 1,658 W, 13.8 A: over the 1,440 W "
            "continuous figure, under the breaker's 1,800 W rating. It "
            "lasts until the packs pass 35 percent, about a quarter of an "
            "hour, then the cart falls back to 1,263 W. At most 26 laptops "
            "can Boost together inside 1,440 W."
        ),
        novice=(
            "After a long day the batteries are nearly empty, at 9.3 "
            "percent. Dell's fastest charging mode, called Boost, works "
            "only on a battery that is under about a third full. Each "
            "laptop on Boost takes about 55 watts from the wall, and thirty "
            "take 1,658 watts. That is more than the 1,440 watts the wall "
            "circuit should carry steadily, though less than the 1,800 "
            "watts at which its breaker is rated. It lasts about fifteen "
            "minutes, until the batteries are past a third full. Only 26 "
            "laptops could use Boost together and stay inside the limit."
        ),
        plain=(
            "The long day left 4.2 Wh, 9.3 percent. On Boost each laptop "
            "takes 55.3 W from the wall, so 30 draw 1,658 W. The limit is "
            "1,440 W. The cart is over it for about 15 minutes, until the "
            "packs pass 35 percent. Only 26 fit on Boost at once."
        ),
        technical=(
            "Arrival 4.2 Wh (9.3%). Boost = 0.35 x 45 Wh / (1/3 h) = 47.25 "
            "W per pack, 55.3 W at the wall; x30 = 1,658 W = 13.8 A. Limit "
            "1,440 W, rating 1,800 W. Boost ends at 35% (assumed "
            "hand-over to 36 W), so the excess lasts one 15-minute step. "
            "floor(1,440 / 55.3) = 26 units."
        ),
        expert="9.3% arrival. Boost 47.25 W/pack, x30 = 1,658 W (13.8 A) > 1,440 W for one step; 26 max.",
    ),
    "boost-in-banks": L(
        standard=(
            "The same packs at 9.3 percent, charged 15 at a time. A bank on "
            "Boost draws 829 W, 6.9 A, and the second bank starts when the "
            "first is full. The cart is never over 1,440 W. The cost is "
            "time: the last pack is full 210 minutes after plugging in, "
            "against 105 with all 30 together."
        ),
        novice=(
            "The same nearly empty batteries, but now the cart charges "
            "fifteen laptops first and the other fifteen afterwards. "
            "Fifteen laptops on Boost take 829 watts, well inside what the "
            "wall socket can carry. Nothing is overloaded. The second half "
            "of the class has to wait, so charging everyone takes 210 "
            "minutes in place of 105."
        ),
        plain=(
            "The cart charges 15 laptops, then the other 15. The most it "
            "draws is 829 W, under the 1,440 W limit. Charging the class "
            "takes 210 minutes in place of 105."
        ),
        technical=(
            "Banks of 15 in sequence: Boost peak 15 x 55.3 W = 829 W (6.9 "
            "A), never above 1,440 W. Sequencing doubles the time to all "
            "full, 210 min against 105 min; a waiting bank holds its level."
        ),
        expert="2 x 15 sequential: peak 829 W (6.9 A); 210 min vs 105.",
    ),
    "full": L(
        standard=(
            "Every pack is full and the cart draws nothing in this model. "
            "What came out of the wall, times the adapter efficiency, times "
            "the charge efficiency, is what went into the packs; the rest "
            "left as heat in the adapters and the laptops."
        ),
        novice=(
            "All thirty batteries are full, so the cart has stopped taking "
            "power. Not all the energy from the wall ended up in the "
            "batteries. About one part in seven was lost as warmth in the "
            "chargers and the laptops, by this twin's guess."
        ),
        plain=(
            "Every pack is full. The cart draws nothing. Energy from the "
            "wall times 0.90 times 0.95 equals the energy stored."
        ),
        technical=(
            "All units at 100%. Wall Wh x 0.90 x 0.95 = Wh stored, on every "
            "step and in total; the 14.5% difference is adapter and charge "
            "loss (estimated efficiencies)."
        ),
        expert="All full. Wall x 0.855 = stored.",
    ),
}

DAY_INTRO_TITLE = L(
    standard="A classroom set is a battery question and a circuit question",
    novice="Will it last the school day, and can one socket charge the class?",
    plain="One day on battery, then 30 laptops on one socket",
    technical="45 Wh against a school day; 30 chargers against 1,440 W",
    expert="45 Wh day; 30 units on 15 A",
)

DAY_INTRO = L(
    standard=(
        "Follow one Chromebook through a school day, then follow all 30 "
        "into the charging cart. Dell's page gives the 45 Wh pack, the 65 W "
        "adapter and the 6 W processor. The day's watts, the charging "
        "efficiencies and the circuit are the twin's estimates and inputs, "
        "and each is labelled. Pick another scenario to age the pack or to "
        "switch the cart to Boost."
    ),
    novice=(
        "Watch one school laptop use its battery through a day of lessons. "
        "Then watch the whole class of thirty charge from one wall socket. "
        "Only three numbers here come from Dell: the size of the battery, "
        "the size of the charger and the power of the processor. The rest "
        "are this twin's guesses, and each step says so. The buttons on the "
        "right show an older battery and a faster way of charging."
    ),
    plain=(
        "One laptop's day on battery, then 30 laptops charging on one "
        "circuit. Dell gives the pack, the adapter and the processor. The "
        "other numbers are estimates and are labelled."
    ),
    technical=(
        "A 15-minute-step trace: discharge through four estimated load "
        "segments, then a 30-unit cart on 120 V, 15 A at 80 percent. "
        "Sourced: 45 Wh, 65 W, 6 W. Estimated: loads, 0.95 and 0.90 "
        "efficiencies, taper."
    ),
    expert="15-min trace: estimated day on 45 Wh, then 30-unit cart on 1,440 W.",
)

ESTIMATE_NOTE = L(
    standard=(
        "From Dell's page: 45 Wh, 65 W USB-C, the 6 W N150. Dell's, quoted "
        "from another twin and not re-read: ExpressCharge at 80 percent in "
        "about an hour and Boost at 35 percent in about 20 minutes. The "
        "twin's own: every watt of the school day, the 95 percent charge "
        "and 90 percent adapter efficiencies, the hand-over from Boost at "
        "35 percent, the taper above 80 percent, and charging a worn pack "
        "at a new pack's watts. The circuit is an input: 120 V, 15 A, held "
        "to 80 percent as US practice does."
    ),
    novice=(
        "Dell's own numbers here are the battery size, the charger size and "
        "the processor's power. The two fast-charging times are also "
        "Dell's, but they were copied from another page of this project "
        "and not checked again. All the other numbers are this twin's "
        "guesses: how much power each lesson uses, how much is lost while "
        "charging, and how charging slows down near full. The wall socket "
        "is an American one, and the rule of using only four fifths of it "
        "is common practice there."
    ),
    plain=(
        "Dell gives the 45 Wh pack, the 65 W adapter and the 6 W processor. "
        "The two fast-charge times are Dell's but were not re-read. The "
        "day's watts, the efficiencies and the taper are the twin's "
        "estimates. The circuit is an input."
    ),
    technical=(
        "Sourced (dell.com, 2026-12-19): 45 Wh, 65 W, N150 6 W. Quoted, "
        "not re-read: ExpressCharge 80%/60 min, Boost 35%/20 min. "
        "Estimated: segment loads, eta_charge 0.95, eta_adapter 0.90, "
        "Boost hand-over at 35%, linear taper from 80% with a 10% floor, "
        "charge power referred to rated Wh. Input: 120 V, 15 A, 0.8."
    ),
    expert=(
        "Dell: 45 Wh, 65 W, 6 W. Quoted: 80%/60 min, 35%/20 min. Rest "
        "estimated; circuit is an input."
    ),
)
