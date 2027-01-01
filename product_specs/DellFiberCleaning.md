# Dell fiber connectors: pass their dirt on, so trying one cable in every port spoils the ports

- **Twin:** `DellFiberCleaning` · **Family:** network · **Status:** proposed
- **Nearest twin:** `PhysicsFabric` has a dirty optic that slows a network without any alarm. `NvidiaQuantumXPhotonics` moves the optics inside the switch. The spec for `DellDesktopDustFilter` is about dirt that somebody has to take out in time. This one is about dirt that is handed from one part to the next by the person who is looking for it.

## The idea

A link over glass makes errors. What does one do? One does what has always helped. One pulls the cable and puts it into another port to see whether the port is to blame. Then one puts another cable into the first port to see whether the cable is. With copper that is a clean way to find out. With glass the two ends are pressed face to face, and the light goes through a spot in the middle that is thinner than a hair. If a speck of dust lies on one of the two faces, after pressing there is some on both. So the bad cable makes the good port bad, and the bad port makes the next cable bad. After two swaps four parts are dirty instead of one, all four give errors, and the conclusion is that it must be the switch. The order that works is the other way round. Look first, clean both sides, look again, then plug in.

## What is known

"Summarised" means the page was read on 2026-12-31 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| Dust or oil on a connector can show as errors, a lower speed, broken links and slow input and output | read from Dell, summarised ([article 000246018](https://www.dell.com/support/kbdoc/en-us/000246018/contaminants-such-as-dust-on-fiber-optic-connector-end-face-causes-poor-io-performance)) |
| Dell says to look at a connector, at 200 times or more, before it is joined and before it is cleaned, and to check both ends of the cable and the modules it goes into | read in the same article |
| If a connector can't be cleaned, it should not be used | read in the same article |
| "Most connectivity issues are related to contaminated cables" | quoted from Dell's article on its Connectrix switches ([000058192](https://www.dell.com/support/kbdoc/en-ca/000058192/connectrix-connection-issue-or-port-problem-cleaning-cables)) |
| Joining a dirty connector to a clean one usually leaves both dirty | read in a trade magazine, summarised ([Electrical Contractor](https://www.ecmag.com/magazine/articles/article-detail/dishing-on-dirt-the-importance-of-clean-connectors)). Corning shows a clean connector that picked up dirt from a dirty one ([white paper](https://www.corning.com/catalog/coc/documents/white-papers/LAN-2730-AEN.pdf)) |
| A speck of 9 micrometers could cover the whole core of a single-mode fiber | read from Corning, summarised ([page on cleaning](https://www.corning.com/data-center/au/en/home/knowledge-center/importance-of-cleaning.html)) |
| New cables in closed bags should be looked at as well, and caps can bring dust with them | read in the same magazine |
| Two cables and four ports, and dirt that is passed on every time | illustrative. In truth it happens usually and not always |

**Added up:** one dirty face, joined to a port: 2. That cable in a second port and a second cable in the first: 4 of 6 faces. Three movements of the hand, and nobody did anything wrong by the rules for copper.

## The picture

No address of a picture was seen. Use a drawing of two round faces that are pressed together. Do not copy anything.

## The map

Four ports in a row, and below them two cables that end in a round face. **Each face is drawn as large as a plate, with a small bright spot in the middle.** **On one of them, cable A, a grey speck lies on the spot.** When a cable goes into a port, the two plates are pressed together and come apart again. **Then there is a speck on both.** At the side a hand moves cables from port to port and writes its findings on a list: port 1 bad, port 2 bad, cable B bad. **Nowhere on the list does it say "looked".** On a table beside it, unused, lie a magnifier with a screen and a pen with a cleaning ribbon. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `face-to-face`. **Ledger:** six faces, two of cables and four of ports: clean and never touched, dirty, cleaned and looked at. The total is 6 on every step.

| Step | What happens | Clean / dirty / cleaned and looked at | What the list says is broken |
|---|---|---|---|
| 1 | Cable A has a speck on it and isn't plugged in yet | 5 / 1 / 0 | nothing |
| 2 | Cable A goes into port 1, and there are errors | 4 / 2 / 0 | cable A or port 1 |
| 3 | To find out, cable A goes into port 2, and cable B into port 1 | 2 / 4 / 0 | both cables and both ports |
| 4 | Cable A is cleaned and put back into port 2, and the port is not | 2 / 4 / 0 | both cables and both ports |
| 5 | Both sides are looked at, cleaned and looked at again | 2 / 0 / 4 | nothing |

Step 3 makes the claim: the test meant to find the one bad part made three more. Step 4 is the trap for people who do clean. One side alone is dirty again at the next press. The cost of step 5 is time, a magnifier and a habit. It means standing still for a few minutes in front of a link that is down, while everybody is waiting for somebody to try something.

## Components, builds and tour

- **Categories:** face, bright spot, speck, cable, port, magnifier, cleaning pen, list.
- **Builds:** Swap first. Clean the cable only. Look, clean both, look.
- **Signature step:** `the-test-spreads-the-fault`
- **Question:** A fiber link gives errors. Somebody tries the same cable in three other ports, and all three give errors. What is the likeliest state now? A: four bad ports. B: one dirty cable and four ports that are dirty too. C: a bad switch. Answer: B.

## Tests that only this twin has

- The three figures add to 6 on every step.
- No face becomes dirty without touching a dirty one or coming out of its cap.
- Cleaning one of two joined faces never changes the count after the next press.
- A face is only counted in the third column if it was looked at after cleaning.

## Open questions

- How often is dirt really passed on? The magazine says "usually". The twin treats it as always and has to say so.
- Dell's article was read in a summary that gives two different accounts of when to clean wet and when dry. It should be read in full before the twin shows the way to do it.
- The thicker core of multi-mode glass forgives more. A second build could show the same speck on both.
- Copper cables with fixed plugs have no such face. Should the twin say that, for a short distance, this is a reason for copper?
