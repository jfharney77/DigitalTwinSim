# Dell USB-C hub monitor: goes dark when you turn it off, and goes on feeding the laptop all night

- **Twin:** [`DellMonitorOffCharging/`](../DellMonitorOffCharging/README.md) · **Family:** client · **Status:** built 2027-01-01. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellThunderboltDock` settles with the laptop how many watts it gets. `DellUltraSharp34` shares one cable between picture and data. `Dell27Plus4K` gives the watts of a monitor without such a job. This one asks what "off" means.

## The idea

A monitor used to be a lamp with a picture in front of it. Off was off. Since one cable carries picture, data and power, it is a power supply as well, with a lamp in front. On its label stands 0.3 watts when it is turned off, and that is true if nothing is plugged in. On the same label stands 210 watts as the highest it can draw, for a picture that needs 26. The rest is meant for other devices. Now it is evening. Somebody presses the button on the monitor, the picture goes, and they go home. The laptop is still on the cable, awake or half asleep, and the monitor goes on feeding it. For this there is a line in the menu, called USB-C charging in off mode. If one turns it off, the evening is as dark as it looks. But then the laptop lives on its battery through the night, and if it stayed awake, it is empty in the morning. So neither setting is the right one. The right one depends on what the laptop does when nobody is looking.

## What is known

"Summarised" means the page was read on 2026-12-30 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| P2724DEB: 0.3 W off, 0.3 W in standby, 0.9 W in standby with a network, 26 W with a picture, 210 W at most | read in Dell's guide at a manuals site, summarised ([page 21](https://www.manualslib.com/manual/3362214/Dell-P2724deb.html?page=21)) |
| The 210 W are with full brightness and every USB port under full load | read in the same guide |
| A line in the menu decides whether a laptop on the USB-C cable is charged while the monitor is off | read from Dell, summarised ([article 000192322](https://www.dell.com/support/kbdoc/en-in/000192322/dell-u3821dw-monitor-usb-charging-issues)), and for the U2724DE in its guide, with 90 W |
| It doesn't work with laptops that share their power button with the monitor | read in the same article |
| Charging can't be turned off while the picture is on. Several users wanted that | read in [Dell's forum](https://www.dell.com/community/en/conversations/latitude/how-to-disable-usb-c-charging-on-dell-u2723qe/647f9fc9f4ccf8a8de4b183d), summarised |
| A laptop that needs 30 W by day and 15 W if it stays awake at night, with a battery of 60 Wh. Losses in the monitor's supply aren't counted | illustrative |

**Added up:** Eight hours of picture at 26 W and 16 hours at 0.3 W are 213 Wh. The laptop adds 240 Wh by day. If it stays awake at night, 16 times 15 W are 240 more, and the day comes to 693 Wh. A battery of 60 Wh lasts four of the 16 hours.

## The picture

No address of a picture was seen. Use a drawing of a dark screen with a glowing cable behind it. Do not copy anything.

## The map

On a desk stands a monitor, and a laptop hangs on its cable. The back of the monitor is open. **Inside is a small lamp for the picture and a large power supply beside it. Two lines go out from the supply, one to the lamp and one to the cable.** On the front is a button. **It cuts the first line, and the second runs past it.** In the menu there is a little switch for the second. **Under the desk an electricity meter turns, and at night one sees that it doesn't stop.** Beside the laptop stands a battery that fills or empties. On the wall hangs the label with its 0.3 W. **It is put on a monitor from which every cable has been pulled.** The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `lights-out`. **Ledger:** the 24 hours of a day: with a picture, dark and charging, dark and idle. The total is 24 on every step.

| Step | What happens | Picture / charging / idle (hours) | Wh from the wall, and the laptop in the morning |
|---|---|---|---|
| 1 | The monitor as on its label, with no laptop | 8 / 0 / 16 | 213, none |
| 2 | With a laptop by day, which is taken home | 8 / 0 / 16 | 453, elsewhere |
| 3 | The laptop stays on the cable and stays awake | 8 / 16 / 0 | 693, full |
| 4 | The same with charging turned off for the dark hours | 8 / 0 / 16 | 453, empty after 4 hours |
| 5 | Charging is on again, but the laptop is shut down | 8 / 16 / 0 | 453, full |

Step 3 makes the claim: the screen is dark for 16 hours, and more than half as much again goes through the meter. Step 4 is the cost of the simple cure. What helps is step 5, and that isn't a setting of the monitor.

## Components, builds and tour

- **Categories:** picture, power supply, button, cable, menu line, label, laptop awake or shut down, battery.
- **Builds:** A P2724DEB with an ordinary laptop. A U2724DE with 90 W. A Dell laptop that shares its power button with the monitor, where one press turns off both.
- **Signature step:** `dark-is-not-off`
- **Question:** The label says 0.3 W when off. The monitor is off, and the meter shows 15. Is it broken? A: yes. B: no, it is feeding the laptop on its cable. C: the meter is wrong. Answer: B.

## Tests that only this twin has

- The three figures add to 24 on every step.
- With nothing on the cable, the setting for charging changes nothing.
- The button of the monitor never changes what the laptop draws, if charging is on.
- With charging off at night, a laptop that stays awake is never fuller in the morning than in the evening.

## Open questions

- How is the setting when the monitor comes out of the box? That decides what most people have at home, and it wasn't read.
- What does a laptop really draw at night? A modern one doesn't sleep deeply and wakes from time to time. 15 W is a guess for one that stays awake.
- The supply in the monitor loses something too, above all with a small load. No figure was read, so the real numbers are higher.
