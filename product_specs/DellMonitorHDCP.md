# Dell monitors and HDCP: everything between the film and the screen has to know the same secret, and the oldest device decides what you see

- **Twin:** `DellMonitorHDCP` · **Family:** client · **Status:** proposed
- **Nearest twin:** `Dell27Plus4K` has a cable that decides what the panel shows. `DellPro24AllInOnePlus` has an input with an older version of this. `DellUniversalDockD6000S` sends pictures in another way. In those it is a matter of room on the line. Here there is room enough, and permission is missing.

## The idea

Whoever lends out a film doesn't want it copied from the cable. So the player and the screen greet each other before the film starts, with a secret handshake called HDCP. If the handshake is right, the picture goes out encrypted, and the screen can read it. For films in 4K it has to be version 2.2 or newer. A Dell monitor with 4K has had that for years, and so has the laptop. But on a desk there are other things between them. There is a dock, a switch box, a small splitter from a drawer. Each of them receives the picture and passes it on, so each must be able to shake hands too. If one is from 2012, the chain is only as new as that one. Mostly no message comes. The film simply runs, a little less sharp than was paid for. And people change the cable, and then the monitor, and look everywhere but in the small box behind the plant.

## What is known

"Summarised" means the page was read on 2027-01-01 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| For 4K streaming "every device in that chain needs HDCP 2.2 or later." Switch boxes, splitters and sound bars are part of the chain | read at gHacks, summarised ([guide](https://www.ghacks.net/hdcp/)) |
| If one device lacks it, the picture may drop to 1080p or 720p without a message, or an error comes and nothing plays. It depends on the service | read in the same guide |
| Version 1.4 is of 2009, and 2.2 was first published in 2012 | read in the same guide |
| On the Dell U2718Q all video inputs have HDCP 2.2, by Dell's community manager. One user says that DisplayPort only did it after a firmware update | read in Dell's forum, summarised ([thread](https://www.dell.com/community/Monitors/U2718Q-HDCP-2-2-support-using-DP/m-p/6059413/highlight/true)) |
| With Dell's dock UD22 and an AMD graphics chip, protected films fail over DisplayPort, because that driver has no HDCP there. Dell calls it expected and says to use HDMI or USB-C | read from Dell, summarised ([article 000199314](https://www.dell.com/support/kbdoc/en-bg/000199314/powerdvd-errors-playing-hdcp-video-through-the-dell-universal-dock-ud22-using-amd-graphics)) |
| The input of Dell's Pro 24 All-in-One Plus has HDCP 1.4 | read in this repo, in the facts of that twin |
| A film of 120 minutes and a splitter from a drawer | illustrative |

**Added up:** 4K has 3,840 by 2,160 points, which is 8,294,400. 1080p has 1,920 by 1,080, which is 2,073,600, and that is a quarter. So a film that drops one level loses three points in four.

## The picture

No address of a picture was seen. Use a drawing of a row of people who pass a sealed letter along. Do not copy anything.

## The map

A table seen from above, with a laptop on the left and a monitor on the right. Between them stand a dock and a small grey box without a name. **Each of the four has a hand, and each pair of neighbors has to shake hands.** **Three of the hands wear a new ring, and the one on the grey box an old one.** From the laptop a stream of points runs to the right. Up to the box it could be as wide as a river. **Behind the laptop it is already as narrow as a brook, because the laptop asks at the beginning what the oldest hand can do.** On the monitor a film runs, and in the corner is a small magnifying glass that shows the grain. No sign says that anything is wrong. Behind the table, half hidden by a plant, the box blinks green. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `hand-to-hand`. **Ledger:** the 120 minutes of the film: seen in 4K, seen in 1080p, still to come. The total is 120 on every step.

| Step | What happens | In 4K / in 1080p / to come | Oldest version in the chain |
|---|---|---|---|
| 1 | The laptop is connected straight to the monitor, and the film is chosen | 0 / 0 / 120 | 2.2 |
| 2 | It runs as it should | 30 / 0 / 90 | 2.2 |
| 3 | Somebody puts the splitter in, so that a second screen can show it too | 30 / 30 / 60 | 1.4 |
| 4 | It looks dull. They try another cable and then another monitor | 30 / 50 / 40 | 1.4 |
| 5 | The splitter comes out again | 70 / 50 / 0 | 2.2 |

Step 3 makes the claim: everything works, no message appears, and three quarters of the points are gone. The laptop is new, the monitor is new, and the film was paid for in 4K. Step 4 is twenty minutes spent on the two best parts of the chain. The rule was made against copying, and here nobody was copying. The cost falls on the person who bought everything properly and had one old thing in between. A newer splitter would do it, and on its package one has to look for a number that hardly any shop explains.

## Components, builds and tour

- **Categories:** laptop, dock, grey box, monitor, hand, ring, stream of points, magnifying glass, plant.
- **Builds:** Laptop straight to the monitor. Through a new dock. Through an old splitter. A service that refuses outright.
- **Signature step:** `the-oldest-hand-decides`
- **Question:** A new laptop plays a 4K film on a new monitor, and the picture is only 1080p. Between them is an old splitter. What is the reason? A: the cable is too long. B: the splitter knows only the old handshake. C: the film is worn out. Answer: B.

## Tests that only this twin has

- The three figures add to 120 on every step.
- The picture is in 4K exactly when every device in the chain has version 2.2 or later.
- Changing the cable or the monitor at step 4 changes no figure.
- Ordinary work on the desktop has its full sharpness on every step.

## Open questions

- Do all services drop the picture at once in the middle of a film, or only at the next start? The trace lets it happen directly after the splitter goes in.
- Most of this comes from a general guide. A Dell page on HDCP and its 4K monitors should be found before building, and the forum thread is old.
- Streaming in a browser has limits of its own, and some programs never show 4K on a PC. The page mustn't promise it for every service.
- The twin shows what to look for and nothing about ways around the protection. It should stay that way.
