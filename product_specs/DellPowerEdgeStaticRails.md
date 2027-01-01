# PowerEdge static rails: carry the server in racks where no other rail fits, and never let it be opened there

- **Twin:** [`DellPowerEdgeStaticRails/`](../DellPowerEdgeStaticRails/README.md) · **Family:** server · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** the spec [`DellCableManagementArm`](DellCableManagementArm.md) is about cables that move along when a server is pulled out. `DellPowerEdgeHS5610` puts the plugs into the rack. Here the server doesn't come out at all, and the question is what one gets in return.

## The idea

When a server is ordered, one line on the form asks for the rails, and hardly anyone thinks about it for long. There are two kinds. Sliding rails are drawers: one pulls, the server comes out, the lid goes off, a fan is changed, and it goes on working all the while. Static rails are shelves. The server lies on them and stays. So why would anybody buy the shelf? Because a drawer is thick and long and wants a certain rack. The shelf needs little. It also fits in shallow racks, and it is the only one that holds on two posts, as they stand in many a telephone room. One pays for it later. A fan that could be changed while everything runs lies beneath a lid that can't be reached. So the server is switched off, unplugged and carried to a table by two people.

## What is known

"Summarised" means the page was read on 2026-12-29 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| With sliding rails a server can be pulled out in full for service. Static rails as a rule don't allow it, and the cable arm doesn't fit them | read from Dell, summarised ([rail matrix](https://www.delltechnologies.com/asset/en-us/services/services-for-isg-products/announcements-communications/dell-technologies-enterprise-systems-rail-sizing-and-rack-compatibility-matrix.pdf)) |
| Only static rails of the kind that is pushed in fit a rack with two posts | read in the same matrix |
| R760, square holes: sliding from 685 to 868 mm between the posts, static from 608 to 879 | read in the same matrix |
| R760, depth of the rail itself: 766 mm sliding, 622 mm static | read in the same matrix |
| The versions of the R670 and R770 with their plugs at the front are listed with static rails | read in the same matrix |
| With static rails a server directly above has to be taken out before one can work on the lower one | read from Dell, summarised ([support article](https://www.dell.com/support/kbdoc/en-us/000139234/server-rack-rails-information-and-resources)) |
| The fans of an R760 can be changed while it runs | taken from the `DellPowerEdgeR760` twin, which calls its six fans hot-swap |
| What each kind costs | not known |
| 12 servers in three racks | illustrative |

**Added up:** Eight servers stand in a rack with 740 mm between the posts, two in a shallow one with 620, and two on two posts. Sliding rails fit the first eight, for 740 lies between 685 and 868, and 620 doesn't. Static rails fit all twelve. So the shelf wins by four places and loses eight servers that could have been opened where they stand.

## The picture

No address of a picture of these rails was seen. Use a drawing of a drawer and a shelf. Do not copy anything.

## The map

Three racks stand side by side, seen from the side. The first is deep and has four posts, the second is shallow, and the third consists of only two posts. **In the first a server is on a drawer and pulled halfway out, with its lid off and its fans turning.** In the second the drawer sticks out at the back and doesn't fit. **In all three there is a server on a shelf, and it sits right.** In front of the shelf stands a table. **From the shelf a dashed line leads to the table, and along it all the cables hang loose.** Below runs a ruler in millimetres with two bars, a short one for the drawer and a longer one for the shelf. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `mount`. **Ledger:** 12 servers: can be opened in the rack, have to come out first, find no place. The total is 12 on every step.

| Step | What happens | Open in place / come out first / no place | A fan fails in one of them |
|---|---|---|---|
| 1 | Sliding rails are ordered for all | 8 / 0 / 4 | it keeps running, if it has a place |
| 2 | Sent back, and static rails for all | 0 / 12 / 0 | not yet |
| 3 | In the deep rack a fan fails | 0 / 12 / 0 | it is switched off, and so is the one above it |
| 4 | The eight in the deep rack get sliding rails after all | 8 / 4 / 0 | it keeps running in the deep rack |
| 5 | The shallow rack gives way to a deep one | 10 / 2 / 0 | the same in both deep racks |

Step 2 makes the claim: everything has a place, and nothing can be opened. Step 3 is the cost, and it hits a neighbour too. Step 4 is what would have been right at once. The rack decides about the rail, and not the server.

## Components, builds and tour

- **Categories:** sliding rails, static rails, posts, hole shape, depth, cable arm, fans, lid, table.
- **Builds:** A new hall with deep racks throughout. A telephone room with two posts. A cupboard in a branch that is 620 mm deep.
- **Signature step:** `everything-fits-nothing-opens`
- **Question:** In a rack with two posts, a server's fan is to be changed while it runs. Which rail makes that possible? A: the sliding one. B: the static one. C: none, since only the static one fits, and it doesn't open. Answer: C.

## Tests that only this twin has

- The three figures add to 12 on every step.
- No server on static rails is ever counted as open in place.
- On two posts, only static rails find a place.
- A rail is only used if the distance between the posts lies within its range.

## Open questions

- Dell says "typically" of the static rails. Are there servers whose fans can be reached from the front or the back even so? For those step 3 would be wrong.
- Why do the servers with their plugs at the front get static rails? Perhaps because with cables in front nothing can be pulled out. That would make a good fourth build, but the reason was not read.
- Does the upper server really have to come out for a 2U machine with air above it? Dell's article says so in general.
