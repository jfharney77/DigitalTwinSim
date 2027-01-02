# Dell P3424WEB and a Dell Pro laptop: a cable that should bring power, two ends that don't finish talking, and a battery that runs down on the plug

- **Twin:** `DellMonitorPowerTalk` · **Family:** client · **Status:** proposed
- **Nearest twin:** `DellThunderboltDock` has a handshake that decides how many watts come. `DellUSBCAdapter280W` gives its full power only to Dell's own machines. `DellPeakShift` uses the battery on purpose while the cable is in. Here the battery is used by nobody's wish, and both devices would be able to do better.

## The idea

A monitor with USB-C takes two cables off the desk. It brings the picture and it feeds the laptop. Before a single watt flows, the two have a short talk. What can you give? What do you need? Then let's say so and so much. This talk has rules, and both keep to them. But in some pairs each has understood the rules in a slightly different way, and the talk ends without a result. Then no power flows, or not enough. The picture is there, the keyboard works, the plug is in the socket, and nobody thinks of the battery. A laptop also doesn't complain. It has a battery, and it uses it. Two hours later somebody wants to go to a meeting with it and sees sixty percent. Nothing is broken. The remedy is a new version of what one of the two says at the beginning.

## What is known

"Summarised" means the page was read on 2027-01-01 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| With the monitor P3424WEB on USB-C, the battery of some Dell Pro laptops goes on running down, even with the charger in | read from Dell, summarised ([article 000385683](https://www.dell.com/support/kbdoc/en-qa/000385683/dell-laptop-battery-always-in-use-if-connected-to-p3424web-monitor-using-usb-c)) |
| Dell names as the reason "A power delivery (PD) communications gap between the monitor and platform." | quoted from the same article |
| Either of two updates cures it: the monitor's firmware M2T108 or the laptop's BIOS 2.7.4 or later | read in the same article |
| The laptops are the Dell Pro 13 Premium PA13250, the Pro 14 Plus PB14250 and the Pro 14 Premium PA14250 | read in the same article |
| On USB-C the two ends agree on voltage and current before more than a small basic supply flows | from memory |
| A battery of 60 Wh and a laptop that uses 12 W | illustrative |

**Added up:** 12 W over four hours are 48 Wh. Two hours on the battery take 24 of 60 Wh, and 36 are left, which is 60%. After five hours it would be empty.

## The picture

No address of a picture was seen. Use a drawing of two people at a market stall. Do not copy anything.

## The map

A desk with a wide monitor and a laptop, and one cable between them. **In the cable is a tiny room with a table, and at it sit two delegates, one from each end.** **Each has a sheet with figures before them, each waits for the other to sign, and the pen lies in the middle.** Above them a broad pipe with a valve runs from the monitor to the laptop, and the valve is shut. Through a thin tube beside it the picture flows without trouble, and on the monitor one sees somebody's work. **Inside the laptop is a tank, and its level sinks, slowly and without a sound.** In the corner of the screen is a small picture of a battery with a plug beside it. On the shelf lie two envelopes with a new text, one for each delegate. It would be enough to open one. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `nobody-signs`. **Ledger:** the 48 Wh that the laptop needs in four hours: from the mains, from the battery, still to come. The total is 48 on every step.

| Step | What happens | Mains / battery / to come | Charge of the battery |
|---|---|---|---|
| 1 | The laptop is connected with one cable. Picture and keyboard are there | 0 / 0 / 48 | 100% |
| 2 | An hour of work. Nobody looks at the battery | 0 / 12 / 36 | 80% |
| 3 | A second hour. Somebody wants to leave and sees it | 0 / 24 / 24 | 60% |
| 4 | The cable comes out, and the laptop gets its own charger for an hour | 12 / 24 / 12 | rising |
| 5 | The monitor has its new firmware. Back on the one cable | 24 / 24 / 0 | rising |

Step 3 makes the claim: a laptop that has been on the mains for two hours has used two hours of battery. Everything that one can see was working. The thing that failed was a conversation, and it leaves no trace on the desk. Step 4 helps at once and brings back the second cable, which the monitor was bought to save. Step 5 needs only one of the two updates, and it is the sort of thing that nobody does to a monitor. Who thinks of a screen as something that has to learn new manners?

## Components, builds and tour

- **Categories:** monitor, laptop, cable, delegate, sheet, pen, valve, tank, envelope.
- **Builds:** The pair as delivered. The monitor updated. The laptop updated. The laptop on its own charger.
- **Signature step:** `two-hours-on-the-mains-two-hours-lighter`
- **Question:** A laptop hangs on a monitor by USB-C, the picture is perfect, and the battery is running down. What does that show? A: the battery is worn out. B: picture and power are agreed on separately, and the talk about power failed. C: the monitor is switched off. Answer: B.

## Tests that only this twin has

- The three figures add to 48 on every step.
- The picture is there on every step on which the cable is in.
- One of the two updates is enough, whichever it is.
- The battery gives exactly the second figure and no more.

## Open questions

- Does no power at all come, or too little? Dell's text says that the battery goes on running down. The trace takes the simple case of none.
- What does the laptop's own display say at step 2? If it shows a charging sign, the twin can show why nobody noticed. It wasn't read.
- Dell's article mentions the charger as connected. Is it the laptop's own, and does it then not help either as long as the monitor is on the cable? Step 4 therefore takes the cable out.
- It is a fault in one pair of products and has been cured. The idea behind it is older, and the page should say that other pairs can have the same talk go wrong.
