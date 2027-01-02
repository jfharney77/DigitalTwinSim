# Dell monitor with several USB-C sockets: takes a picture at one of them, and the others that look just like it only know mice

- **Twin:** `DellMonitorUSBCPorts` · **Family:** client · **Status:** proposed
- **Nearest twin:** `DellUltraSharp49` divides four wires in a cable in two ways. `DellMonitorP2424HT` takes the picture in by one road and sends the finger out by another. `DellThunderboltDock` settles the watts by a handshake. The spec for `DellMonitorAutoSelect` has the right socket and the wrong computer. Here the computer and the cable are right, and the plug even fits.

## The idea

In the past each thing had its own plug. A picture had a wide one with pins, a mouse had a small flat one, and if something didn't fit, it was wrong. USB-C has done away with that. One plug for everything, and it always goes in. So a modern monitor has several holes of the same shape. Behind one of them sits the whole apparatus: the picture comes in, and the laptop gets power. Behind the others sits only a small hub, for a stick, a mouse, a phone. They are meant to go out from the monitor, not into it. From outside one sees no difference. And the one with the picture is at the back, below, where it is dark, while the others are at the front within reach. So you plug in the laptop where it is easy. It fits, it clicks. The screen says "no signal". That is true. What it doesn't say is: you are at the wrong door. The only hint stands under the hole in tiny print, and it is a number of watts.

## What is known

"Summarised" means the page was read on 2027-01-02 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| No picture over USB-C "may be caused by connecting to the wrong Type-C port on the monitor". "Some USB Type-C ports do not support video." | quoted from Dell, summarised ([article 000217958](https://www.dell.com/support/kbdoc/en-us/000217958/no-display-or-video-when-connecting-monitor-using-a-usb-type-c-port)) |
| One should look at the sign under the socket. Sockets with 90 W, 65 W or 15 W carry a picture. Those with 10 W or 5 W don't | read in the same article |
| A laptop is charged only by the sockets with 90 W and 65 W | read in the same article |
| The laptop's own socket may be the cause too. It has to be able to send a picture, and not each one can | read from Dell, summarised ([article 000326500](https://www.dell.com/support/kbdoc/en-us/000326500/dell-monitor-usb-c-port-displays-no-video)) |
| A monitor with four such sockets, one with 90 W and three without a picture | illustrative |

**Added up:** One of four takes the picture. Anyone who tries at random needs 2.5 tries on average: one, two, three or four, each equally likely, and that is 10 divided by 4.

## The picture

No address of a picture was seen. Use a drawing of four doors that look alike. Do not copy anything.

## The map

The back of a monitor, seen from below, with a wall behind it so that it is in shadow. **Four little doors of exactly the same shape: two at the front at the lower edge in bright light, two at the back in the dark.** One has been cut open, and so one sees what is behind each. **Behind the three there is a tiny room with a mouse, a stick and a telephone in it. Behind the fourth, at the back, there is a hall with a projector and a thick power cable.** From the right comes a laptop with a plug in its hand and is standing before one of the two front doors, since it is nearest. **Over each door hangs a sign no larger than a grain of rice: 5, 10, 10, 90.** On the large screen stands "no signal", and beside it a cable is moving from one corner to another. On the table lie three other cables, pulled out of their bags. **A lamp is shining on the grain of rice with the 90.** A hand holds a sticker that is as large as a thumb. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `it-fits`. **Ledger:** the monitor's four USB-C sockets: tried without a picture, with a picture, not yet tried. The total is 4 on every step.

| Step | What happens | Without / with / not tried | What one suspects |
|---|---|---|---|
| 1 | A new laptop is standing on the desk | 0 / 0 / 4 | nothing |
| 2 | It is plugged in at the front. "No signal" | 1 / 0 / 3 | the cable |
| 3 | Another cable, and then a third, in the same socket | 1 / 0 / 3 | the laptop |
| 4 | The socket beside it, also at the front | 2 / 0 / 2 | the monitor |
| 5 | The tiny figure 90 at the back. Picture and power | 2 / 1 / 1 | nothing |

Step 3 makes the claim: with each new cable the ledger stays as it is, for the cable was never the point. The plug has promised something that the hole doesn't keep. Before, the shape would have said so. Now a number says it, and the number is about something else. One has to know that ninety watts means "the picture goes in here too". There is a reason for the arrangement. The apparatus for a picture costs money, and a monitor needs one way in and several ways out. But it could say so itself. If a laptop is plugged into an outlet for mice, the monitor might notice. Whether any model does wasn't read.

## Components, builds and tour

- **Categories:** four doors, small room, hall, projector, power cable, signs, laptop, sticker.
- **Builds:** The right socket at once. A socket at the front. A laptop whose own socket sends no picture. A phone at the 90 W socket.
- **Signature step:** `three-cables-in-the-same-hole`
- **Question:** Your laptop is connected to a monitor by USB-C, and the screen says "no signal". What should you look at first? A: whether the cable is long enough. B: the small sign under the socket, as not each one takes a picture. C: the brightness. Answer: B.

## Tests that only this twin has

- The three figures add to 4 on every step.
- Another cable in the same socket changes nothing.
- A picture and power for the laptop begin on the same step.
- A laptop that can't send a picture stays dark at all four.

## Open questions

- The sockets with 15 W "support video" by the article. Probably that one sends a picture on to a second monitor and doesn't take one in. It has to be cleared up for a real model, or else the page says something wrong.
- Which of Dell's monitors has how many such sockets, and where are they? One model should be chosen and its manual read, in place of the four here.
- Newer monitors have small signs of a screen beside the socket, from memory. Since when?
- What happens if a laptop is plugged into an outlet for mice? Both want to be the host. Presumably nothing, and that wasn't read.
