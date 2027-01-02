# Dell BIOS recovery: wakes a dead PC with a spare copy from its own disk, unless somebody has tidied the disk

- **Twin:** `DellBIOSRecovery` · **Family:** client · **Status:** proposed
- **Nearest twin:** `DellSupportAssistOSRecovery` mends Windows, and when the disk is dying it fetches help over the network. `DellSafeBIOS` checks the firmware from outside. This one is the mirror of the first: here the disk is healthy, the part below it is broken, and the disk lends a hand to the thing that would have to wake it.

## The idea

When a PC is switched on, a small program in a chip runs first. If that is damaged, nothing else has a turn: no picture, no Windows, no sound. It happens seldom, most often when the power fails while this very program is being renewed. For that case Dell lays a spare copy on the disk, in a small partition that one never sees. If you hold two keys while switching on, a remnant of the program that can't be overwritten looks for the copy and puts it in place. Fifteen minutes later the PC is well again, without a technician and without the net. It is a good arrangement, and it has a weak spot that nobody would guess. The spare isn't in the chip and not in a safe. It is on the disk, among the things that one clears away when one sets up a PC anew. In many companies and schools that is the first thing that is done with a new PC. Nobody is warned, since a file that is needed once in ten years is missed by no one until then.

## What is known

"Summarised" means the page was read on 2027-01-02 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| The spare lies in a small partition on the disk that Windows doesn't show, on PCs made from December 2015 on | read from Dell, summarised ([article 000132453](https://www.dell.com/support/kbdoc/en-us/000132453/how-to-recover-the-bios-on-a-dell-computer-or-tablet)) |
| Desktops: switch on and hold Ctrl and Esc at once. Laptops: hold them and then plug in the power | read in the same article |
| It works only if the factory disk is in, hasn't been formatted, and the system hasn't been installed anew | read in the same article |
| It also says that the disk mustn't be encrypted with BitLocker or locked by a disk password | read in the same article |
| Otherwise a USB stick with the file under one exact name does it. One stick is good for one model | read in the same article |
| It takes at least 15 minutes with several restarts, and the settings go back to those from the factory unless one unticks that | read in the same article |
| On PCs from August 2016 on, it can be set to happen by itself | read in the same article |
| 20 desktops in a training room, 8 of them set up anew by the school | illustrative |

**Added up:** 20 less 8 is 12, and those wake from their own disks. The other 8 need a stick. With one stick and 15 minutes each, one after the other, that is two hours.

## The picture

No address of a picture was seen. Use a drawing of a house key hung on a nail in the garden shed. Do not copy anything.

## The map

A row of small houses, all alike. Each has a front door with a lock, and in front of each door stands somebody who can't get in. **In each garden is a shed, and on a nail inside hangs a spare key.** A narrow path leads from the door to the shed, and it can be walked in the dark. **In some gardens the shed is freshly painted and swept, and on the wall is a nail with nothing on it.** In front of it stands a dustbin. Nobody meant any harm. **At one house the key is just being turned in the lock, and behind the window a light goes on.** At the end of the street comes somebody with a single key on a large ring and goes from door to door. On the ring is a tag with the name of the street, for the key fits no other. **Inside the houses all clocks have gone back to twelve.** The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `the-nail-in-the-shed`. **Ledger:** the 20 PCs in the room: as before, dark, woken from their own disk, woken from a stick. The total is 20 on every step.

| Step | What happens | As before / dark / own disk / stick | What is needed |
|---|---|---|---|
| 1 | All are running. An update of the start program begins | 20 / 0 / 0 / 0 | nothing |
| 2 | The power fails in the middle of it | 0 / 20 / 0 / 0 | power |
| 3 | Two keys are held at each. Twelve find their spare | 0 / 8 / 12 / 0 | a finger on two keys |
| 4 | The other eight had been set up anew. Somebody makes a stick | 0 / 0 / 12 / 8 | another PC and two hours |
| 5 | All run again, and their own settings have to be entered once more | 0 / 0 / 12 / 8 | the list of settings |

Step 3 makes the claim: the same PC, the same fault, the same two keys, and 12 wake while 8 stay dark. What decides is something that happened years ago and was good housekeeping. On the day it was done, nothing told them. Step 4 isn't hard, but it needs a PC that works, and one stick for each model in the house. So the stick belongs in a drawer before the power fails. Step 5 is the small print. A PC that has come back may look for its system in the wrong place, and then the repair seems to have failed though it hasn't.

## Components, builds and tour

- **Categories:** house, door, shed, nail, spare key, dustbin, key ring, tag, clock.
- **Builds:** PCs as they came from the factory. PCs set up anew. A stick ready in the drawer. An encrypted disk.
- **Signature step:** `tidied-away-with-the-rest`
- **Question:** Two equal PCs lost their start program in a power cut. Holding two keys revives one and not the other. What is the likely reason? A: the second has a worse chip. B: its disk was once formatted, and the spare copy went with it. C: the keys were held too long. Answer: B.

## Tests that only this twin has

- The four figures add to 20 on every step.
- A PC with a formatted disk never wakes from it.
- A stick for one model wakes no other model.
- Nobody's own files change on any step.

## Open questions

- Is the article right that BitLocker stands in the way? The small partition itself isn't encrypted, from memory. If Dell's PCs recover all the same, the fourth build falls away. It should be tried or asked.
- Does a later update of the start program lay a new spare on the disk? Then a PC that was set up anew would be safe again after its next update, and the eight would be fewer.
- Newer PCs are said to keep a spare in a chip of its own, from memory. For them the shed is another one, and the page has to name the years it speaks of.
- Power cuts in the middle of an update are rare, and Dell's tool asks for a charged battery in laptops. That is why the twin takes desktops.
