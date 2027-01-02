# PowerEdge filter bezel: blows all its fans at full speed for a moment, because only then can it feel how dirty its filter is

- **Twin:** `DellFilterBezel` · **Family:** edge · **Status:** proposed
- **Nearest twin:** `DellPowerEdgeXR5610` faces one way for good and carries such a front. `PhysicsXR` lets a filter fill up and counts the fans' watts. The spec for `DellDesktopDustFilter` reminds by the calendar, even if there is no filter. This one has both the calendar and a sense of its own, and is about what feeling costs and when it is blind.

## The idea

A server beside a cement mixer needs a cloth in front of its nose. The cloth gets full. How does one know when? One can change it every three months. In a clean shop that is a good cloth in the bin, and in a dusty one it is two months too late. So Dell's front has a second way. Behind the cloth sits a sensor that feels the pressure of the air. If air is drawn in hard, and there is little of it behind the cloth, the cloth is full. But a server in ordinary work draws gently, now a little more and now a little less, and from that nothing can be read. So at a set time it takes a deep breath. All fans go to full speed, for a moment it roars, the sensor looks, and then it is quiet again. Between two such breaths it knows nothing. If a sack bursts next to it an hour after the last one, it will find out at the next. And when a new cloth goes in somebody has to tell it, or else it goes on measuring against the old one.

## What is known

"Summarised" means the page was read on 2027-01-02 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| Some PowerEdge servers can have a front with a dust filter, among them the XR series and many of the R series | read from Dell, summarised ([article 000217749](https://www.dell.com/support/kbdoc/en-us/000217749/how-to-configure-air-filter-bezel-and-replace-dust-filter)) |
| There are two modes. "Countdown" has an interval that one sets. "Active Sensing" has a pressure sensor and checks at an interval that one sets | read in the same article |
| At a check "system fans run at full speed to get a viable airflow reading" | quoted from the same article |
| When the alarm comes the filter must be replaced. It is bought as a kit | read in the same article |
| After that one presses "Reset AirFilter Life", and only with a clean new filter, since it sets a new zero | read in the same article |
| A check every 30 days, and how fast the cloth fills | illustrative. Dell's article has no figures |

**Added up:** The cloth has 100 parts of open surface. 20 are full after 30 days. A burst sack adds 40 on day 40, so it is about 65 at the check on day 60. For 20 days nobody knew.

## The picture

No address of a picture was seen. Use a drawing of somebody breathing through a scarf. Do not copy anything.

## The map

A workshop with a server in a low cabinet, and beside it a grinding machine. **Before the server's face is a frame with a gray cloth, darker in the middle than at the edges.** Behind the cloth hangs a little flag on a thread. In ordinary work it only trembles. **In the second picture all fans behind it are a blur, the flag stands out straight, and above the whole machine is the word for a roar.** Two people turn their heads. **On the cabinet's door hangs a sheet with boxes. In two of them stands a figure, and between them the boxes are empty.** On the floor lies a burst sack, and its cloud is just reaching the cloth. In the corner stands a second server with the same front. It has no flag but a calendar, and on the calendar a date is circled. Its cloth is as white as on the first day, and somebody is taking it out. **On the new cloth is a label: tell it that I am new.** The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `a-deep-breath`. **Ledger:** the filter's surface in parts of a hundred: open, clogged. The total is 100 on every step.

| Step | What happens | Open / clogged | What the server knows |
|---|---|---|---|
| 1 | A new filter, and the zero has been set | 100 / 0 | clean |
| 2 | Day 30. The fans roar for a moment, and it reads | 80 / 20 | a little dust |
| 3 | Day 40. A sack bursts next to it | 40 / 60 | a little dust |
| 4 | Day 60. The next breath, and now the alarm | 35 / 65 | full |
| 5 | A new filter goes in, and somebody presses the button | 100 / 0 | clean |

Step 3 makes the claim: the sense is good, and it is asleep. For twenty days the server works behind a cloth that is mostly shut, and its record says "a little dust". One can have it breathe deeply more often. Then it roars more often, and in a shop with customers that is soon switched off. The calendar mode never roars and never knows anything. What protects the server in the twenty days isn't the filter's sensor at all. It is the temperature inside, which makes the fans turn faster. Step 5 has a trap. If the button isn't pressed the new cloth is judged by the old zero, and if it is pressed with a dirty one, the dirt becomes the new "clean".

## Components, builds and tour

- **Categories:** server, frame, cloth, flag, fans, sheet with boxes, calendar, sack, button.
- **Builds:** The sensor with a check each month. The sensor with a check each day. The calendar in a clean room. The calendar in a dusty one. The button forgotten.
- **Signature step:** `asleep-between-two-breaths`
- **Question:** Once a month a server's fans roar for a moment, although it has nothing to do. Why? A: it is too hot. B: it can only measure its dust filter with a strong draft. C: a fan is broken. Answer: B.

## Tests that only this twin has

- The two figures add to 100 on every step.
- What the server knows changes only at a check or at the button.
- In calendar mode the alarm comes on the same day, whatever the cloth is like.
- The button pressed with a dirty filter never gives an alarm in time.

## Open questions

- How long does the roar last, and how often does the check come as delivered? The article gives no figure. The page needs them.
- At which pressure does the alarm come? It was not read. The twin may show "full" and no number.
- Does the server also look if it is getting warm between two checks? That would be sensible, and nothing was read about it.
- The servers without a sensor can only count days. Which fronts have one should be listed before building.
