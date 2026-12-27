# PowerEdge R640: the R740's processors in half the height: twenty servers house forty processors in 20U, and give up a hundred slots

- **Twin:** [`DellPowerEdgeR640/`](../DellPowerEdgeR640/README.md) · **Family:** server · **Status:** built 2026-12-25
- **Nearest twin:** `DellPowerEdgeR740`: the same processors and memory in twice the height.

## The idea

The PowerEdge R640 is Dell's 14th-generation two-socket 1U server. It has the same two Xeon Scalable sockets and the same 24 DDR4 slots as the 2U R740. What it does not have is height, and height is where cards and large drives go. The act houses forty processors in R640s and in R740s and keeps both sums: rack units and card slots.

## What is known

| Fact | How it is known |
|---|---|
| Read from Dell: the parts and their places in Dell's figure | read from Dell; `sources.json` says how each page was read |
| Processors: 2 × Xeon Scalable, up to 28 cores each | from memory |
| Memory: 24 DDR4 slots, up to 3 TB | from memory |
| Front drives: 10 × 2.5-inch or 4 × 3.5-inch | from memory |
| Expansion: up to 3 PCIe Gen3 slots | from memory |
| Fans: 8, where the R740 has 6 | from memory |
| Power: two supplies, 495 to 1,600 W | from memory |
| Height: 1U | from memory |

## The picture

- **Inside the system**: [Dell's page](https://www.dell.com/support/manuals/en-us/oth-r640/per640_ism_pub/inside-the-system?guid=guid-3f3b99cc-d6ee-4d5c-9cc1-51f98e96b084&lang=en-us), [the picture](https://dl.dell.com/content/guides/public/Html/per640_ism_pub/images/GUID-6978014C-97AE-4F03-BFBE-A381FD45D5EC-low.jpg), 1636 x 1123 pixels, front on the left, 23 parts paired.

## The map

Front to rear: Drive bay, Backplane, Fan 1, Fan 2, Fan 3, Fan 4, Fan 5, Fan 6, Fan 7, Fan 8, Air shroud, DIMMs, CPU 2, CPU 2, DIMMs, CPU 1, CPU 1, System board, iDRAC9, BOSS card, PERC, Network, Power supply, Rear drives, Riser 1.

## The trace

Twelve shared power-on steps, then the `rack` phase:

| Step | What happens | Ledger | Total |
|---|---|---|---|
| 1 | Half the rack stays empty | 20 × R640, 1U each: 20; Left empty: 20 | 40 U |
| 2 | Count the card slots | 20 × R640, 3 each: 60; Given up for the height: 100 | 160 slots |
| 3 | Full load through a thin box | 20 × R640, 1U each: 20; Left empty: 20 | 40 U |

Rack units for forty processors in two-processor servers, 1U each beside 2U each, and the slots each fleet can hold (3 and 8 at most a server).

## Components, builds and tour

- **Categories:** processors, memory, drives, storage controllers, card slots, networking, power supplies, management.
- **Builds:** *Twenty web servers in half a rack.* A travel site needs many processors and almost nothing else. *A storage gateway that outgrew 1U.* Three fast cards fit. The fourth is the problem.
- **Signature step:** `half-the-rack-fewer-slots`
- **Question:** What does the R640 give up to halve its height? A: Processor speed, with slower models only; B: Card slots and large drive bays; C: Power redundancy, with one supply only. Answer: Card slots and large drive bays.

## Tests that only this twin has

`DellPowerEdgeR640/backend/tests/test_idea.py`.

## Open questions

- Check the limits marked "from memory" against Dell's current spec sheet.
- Illustrative, and labelled so: the job of forty processors. The slot maxima are from memory.
