# Dell wireless mouse receiver: goes deaf beside a fast USB stick, and hears again at the end of a short cable

- **Twin:** `DellWirelessReceiverNoise` · **Family:** client · **Status:** proposed
- **Nearest twin:** `DellAlienwareProMouse` counts how often a mouse reports. `DellCompactKeyboardKB740` is about typing into the wrong computer. The spec for `DellWirelessRadioControl` turns Wi-Fi off when a cable is in. This one is about two things in neighbouring sockets that have nothing to do with each other.

## The idea

A wireless mouse talks to a receiver the size of a fingernail, which sits in a USB socket. They talk on a band of radio that is free for everybody. Now somebody plugs a fast disk into the next socket and starts a backup, and the pointer begins to stick. They suspect the battery. They change it, and it still sticks. When the backup is over, the mouse is well again, and nobody puts the two together, for what has a disk to do with a mouse? But fast USB makes noise. Not for the ear, but for a receiver. The cable and the plug give off a hiss over just the band on which the mouse speaks, and the receiver sits a finger's breadth away from it. The mouse is half a metre off and whispers, and the disk hisses in the receiver's ear. The disk isn't faulty and nor is the mouse. One has to move the ear. A short extension cable for a few dollars does it, or the socket on the other side.

## What is known

"Summarised" means the page was read on 2027-01-01 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| Dell describes keyboards and mice that fail now and then when the receiver is close to a USB 3.0 socket, cable or device, and calls it "an industry-wide behavior" | read from Dell, summarised ([article 000204867](https://www.dell.com/support/kbdoc/en-us/000204867/)). It is about the KM5221W |
| The noise lies between 2.4 and 2.5 GHz, where wireless mice and keyboards speak, and makes the receiver less sensitive | read in the same article |
| Dell advises moving the receiver away from the USB 3.0 sockets in use, with an extension cable, and moving a Wi-Fi router away | read in the same article |
| Docks, monitors and computers can disturb it as well. One should take a socket on the opposite side | read from Dell, summarised ([questions and answers on keyboards and mice](https://www.dell.com/support/kbdoc/en-uk/000202575/&)) |
| Intel has written a guide on this noise and what can be done about it | read from Intel, summarised ([page](https://www.intel.com/content/www/us/en/content-details/841692/usb-3-0-radio-frequency-interference-impact-on-2-4-ghz-wireless-devices-white-paper.html)). The guide itself wasn't read |
| That strength falls quickly with distance, so that a few centimetres beside the noise matter more than half a metre to the mouse | from memory. It is ordinary physics |
| 1,000 messages from the mouse, and how many get through | illustrative. No measurement was read |

**Added up:** if the hiss comes from 2 cm away and the receiver is moved to 20 cm, it is ten times as far, and the hiss arrives with about a hundredth of its strength. The mouse is then 60 cm away instead of 50 and keeps about 70 in 100 of its own.

## The picture

No address of a picture was seen. Use a drawing of the side of a laptop with two sockets. Do not copy anything.

## The map

The side of a laptop, large, with two sockets side by side. **In one sits a tiny ear on a plug.** **In the other there is the thick cable of a disk, and a grey cloud comes out of it that grows when the disk is at work.** On the right, further away, a mouse moves and sends out thin arcs, one after another. **While the cloud is small, the arcs reach the ear. When it is large, they run into it and don't come out.** On the screen the pointer jumps from place to place instead of gliding. On the table lie three new batteries, all unpacked. **From a third picture a short cable leads away from the laptop, with the ear at its end, and the cloud stays where it was.** The disk copies at full speed in all three. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `hiss-in-the-ear`. **Ledger:** 1,000 messages from the mouse: heard at once, heard on a second try, lost. The total is 1,000 on every step.

| Step | What happens | At once / second try / lost | What the person suspects |
|---|---|---|---|
| 1 | The receiver is in, and the socket beside it is empty | 990 / 10 / 0 | nothing |
| 2 | A fast disk is plugged in beside it and starts a backup | 600 / 250 / 150 | the battery |
| 3 | The mouse gets a new battery | 600 / 250 / 150 | the mouse |
| 4 | The receiver goes to the end of a short cable, and the backup runs on | 980 / 20 / 0 | nothing |
| 5 | The cable is left out, and the backup is over | 990 / 10 / 0 | that it has mended itself |

Steps 2 and 3 make the claim: two sound devices, and together one of them fails. Step 5 is why it takes so long to find. The fault goes away by itself and comes back with the next backup. The cure costs a small cable that sticks out, and on a laptop that is carried about nobody likes that. Bluetooth mice need no receiver in a socket, but they speak on the same band.

## Components, builds and tour

- **Categories:** ear, disk, cloud, mouse, arcs, pointer, extension cable, batteries.
- **Builds:** Receiver beside the disk. On the other side of the laptop. At the end of a cable. In the monitor's hub.
- **Signature step:** `two-good-things-side-by-side`
- **Question:** A wireless mouse sticks only while an external disk is copying. What is the first thing to try? A: a new battery. B: moving the receiver away from the disk's socket. C: a slower disk. Answer: B.

## Tests that only this twin has

- The three figures add to 1,000 on every step.
- Changing the battery never changes the ledger.
- The disk's speed is the same whether the receiver is near or far.
- With nothing plugged in beside it, the receiver loses no message.

## Open questions

- How much is really lost? No measurement from Dell was read. Intel's guide has measurements, and it should be read before a build shows numbers.
- Do Dell's newer receivers that serve keyboard and mouse with one plug suffer less? The article is about an older set.
- How large is the effect with the metal case of a modern laptop, and with USB-C? It probably differs from one model to the next.
- Dell's questions and answers advise in one place against extension cables and in another for a short one. The twin should show the short one and say why.
