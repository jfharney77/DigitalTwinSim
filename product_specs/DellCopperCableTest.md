# PowerSwitch cable test: calls into a dead copper cable and hears from the echo how many meters away the break is

- **Twin:** `DellCopperCableTest` · **Family:** network · **Status:** proposed
- **Nearest twin:** `DellPowerSwitchS4348T` gets ten gigabits out of cables that are already in the walls. `DellTransceiver10GBaseT` reaches thirty meters. The spec for `DellSwitchPing` is about a switch that answers late for itself. Here the cable is broken, and the switch uses the break itself as a mirror.

## The idea

A cable runs from the cellar through a shaft, over a ceiling and down to a desk. Sixty meters, and one sees two of them. The socket is dead. Somewhere a wire is broken or two touch each other, and one could now take down one ceiling panel after another. But the switch in the cellar is already holding one end. It can send a short pulse into it. In a whole cable with a device at the other end the pulse disappears. At a break it turns round and comes back. From the time in between follows the distance, just as one counts the seconds after a lightning. It takes a few seconds and needs no ladder. Then one knows that it is at forty-two meters, give or take five. That isn't the place. It is four ceiling panels in place of forty. And one shouldn't try it out of curiosity on a line on which somebody is talking, because while the switch calls into the cable, nobody else can be heard.

## What is known

"Summarised" means the page was read on 2027-01-02 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| "TDR is an assistance tool to resolve link issues". It finds plain breaks and short circuits in any of the four pairs of a copper cable | quoted from a Dell manual in a copy, summarised ([Z9000 manual](https://www.manualslib.com/manual/1247046/Dell-Z9000.html?page=339)) |
| On Dell's N-series the command is "test copper-port tdr", and the answer gives a status and a length | read in a forum, summarised ([thread](https://admin-ahead.com/forum/general-discussion/testing-the-physical-status-of-a-cable-connected-to-a-dell-switch/)) |
| It mustn't be run on a line that is carrying traffic | read in the same thread |
| On the Dell N3248PXE under Cumulus Linux, faults are found to within 5 meters, and the link goes down during the test | read at NVIDIA, summarised ([TDR diagnostics](https://docs.nvidia.com/networking-ethernet-software/cumulus-linux-41/Monitoring-and-Troubleshooting/Monitoring-System-Hardware/TDR-Cable-Diagnostics)) |
| There it can tell apart good, open, short and crosstalk for each pair. It doesn't work for plug-in modules | read on the same page |
| A pulse runs through such a cable at about two thirds of the speed of light | from memory |
| A cable of 60 meters with a break at 43 | illustrative |

**Added up:** Two thirds of the speed of light are 200 meters in a microsecond. There and back over 42 meters are 84 meters, or 0.42 microseconds. Within 5 meters either way means from 37 to 47, so 10 meters are left to search and 50 are ruled out.

## The picture

No address of a picture was seen. Use a drawing of somebody calling into a well. Do not copy anything.

## The map

A house cut open from the cellar to the second floor. In the cellar stands a switch, and from one of its sockets a cable runs up a shaft, over a ceiling and down to a desk. On the desk is a dark telephone. **From the switch a small ring travels along the cable, like a call in a tunnel.** **Over the ceiling a wire has been pinched by a clamp, and there the ring turns round.** In the cellar hangs a stopwatch. **Along the cable lies a tape measure, and most of it has been painted over in gray. Only a piece of ten meters is still white.** Under the white piece stands a ladder, and above it four panels have been taken down. All the others are in their place. At the next desk sits somebody with a receiver at their ear, and their cable has a small sign on it: not now. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `from-the-echo`. **Ledger:** the 60 meters of cable: still to search, ruled out. The total is 60 on every step.

| Step | What happens | To search / ruled out | Ceiling panels taken down |
|---|---|---|---|
| 1 | The telephone is dead. The fault can be anywhere | 60 / 0 | 0 |
| 2 | Somebody looks at both ends. The plugs and the first meters are good | 55 / 5 | 0 |
| 3 | The switch calls into the cable. Open, at about 42 meters | 10 / 50 | 0 |
| 4 | At the third panel from the ladder the pinched place is found, at 43 | 0 / 60 | 3 |
| 5 | It is mended, and the switch calls once more. All four pairs are good | 0 / 60 | 0 |

Step 3 makes the claim: in a few seconds 45 meters are struck off, and nobody has stood up. What does it is the fault itself. A cable that is only bad, with a bend or a damp joint, may give no clear echo, and then the switch says "good" or "unknown" and the line still makes errors. A clean break is the easiest patient. Step 5 is the cheap habit that is often left out. The same test on a good cable tells its length, and whoever writes that down for each socket on the first day knows later which one ends in the ceiling.

## Components, builds and tour

- **Categories:** switch, cable, ring, clamp, stopwatch, tape measure, ladder, ceiling panel, desk.
- **Builds:** A break. A short circuit at the plug. A whole cable. A test on a line that is in use.
- **Signature step:** `the-break-is-the-mirror`
- **Question:** A switch sends a pulse into a dead cable, and it comes back after 0.42 microseconds. What does one learn? A: how old the cable is. B: about how far away the break is. C: who unplugged it. Answer: B.

## Tests that only this twin has

- The two figures add to 60 on every step.
- The real break always lies in the part that is still to be searched, until it is found.
- While the test runs, the line carries nothing.
- A cable with a fibre module in the port gives no answer at all.

## Open questions

- Which of today's PowerSwitch models can do it, and with which command? The sentence "on all" comes from the manual of a model that is no longer sold. The N-series and the E3200 should be looked up.
- How exact is Dell's own software? The five meters are from NVIDIA's page about one Dell switch with another system on it.
- Does the N-series take the link down by itself for the test, or does it refuse if the link is up? The page needs the exact behavior.
- The panels are counted at about a meter each. That is an invention, and it should be said on the map.
