# OneFS clock skew: turns away the right password when the clock is five minutes off, so a wrong time looks like a wrong password

- **Twin:** `DellOneFSClockSkew` · **Family:** storage · **Status:** proposed
- **Nearest twin:** The spec for `DellPowerScaleAccessZones` decides which directory a person is looked up in. The spec for `DellCoinCell` is about a server that forgets the time. `DellPowerEdgeXR8720t` waits for a clock before it sends. This one is about a clock that runs, and is only a little wrong.

## The idea

In the morning nobody gets to the files. The passwords are right, the storage runs, the network runs, no disk is broken. All that is wrong is the time. When somebody signs in to a Windows network, they get a slip of paper, and on it stands when it was written. They show it at the storage's door. The door looks at the slip and at its own clock. If the two are more than five minutes apart, it doesn't believe the slip. That is meant well. Somebody could have copied an old one, and a slip that is only good for a few minutes is of no use to a thief. But the door can't tell an old slip from a new one read by a slow clock. It says no in both cases and doesn't say why. A clock doesn't jump there either. It loses a second a day, for months, and nobody looks at it, and then comes the day on which it is one second too many for everybody at once.

## What is known

"Summarised" means the page was read on 2026-12-31 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| If the storage and Active Directory are more than five minutes apart, signing in through Active Directory stops working | read from Dell, summarised ([article on OneFS and time](https://www.dell.com/en-us/infohub/articles/onefs-time-synchronization-and-ntp)) |
| From four minutes on OneFS reports an event | read in the same article |
| If no time server is set and the storage has joined a domain, it takes the time from the domain controller | read in the same article |
| A few nodes ask outside for the time, and the others ask them: three in a cluster with more than three nodes, otherwise one | read in the same article |
| Differences of seconds between nodes, up to a minute, are normal. The log says "Clock skew too great" | read from Dell, summarised ([article 000104070](https://www.dell.com/support/kbdoc/en-us/000104070/powerscale-klyngen-synkroniseres-ikke-med-active-directory?lang=en)) |
| Setting the clock right in one large step can do harm too. Slips that are still good then look as if they had run out | read in the same article |
| That article puts the point at which people may be refused at four minutes, not at five | read there. The two of Dell's pages differ |
| 1,000 people, of whom 200 use no such slip, and five nodes that share them evenly | illustrative |

**Added up:** 800 people come with a slip, 160 to each node. If one node of five is wrong, 160 are refused. If all are wrong, it is 800. The other 200 notice nothing in either case.

## The picture

No address of a picture was seen. Use a drawing of a door with a porter and two clocks. Do not copy anything.

## The map

A door stands in the middle, and a porter in front of it. **On the left hangs the clock of the office that writes the slips, on the right the porter's own.** **Everybody who comes shows a slip with a time on it, and the porter looks from the slip to the clock on the right.** Between the two clocks a rod is stretched, and it has two marks. **At four a yellow lamp comes on. At five the rod snaps.** From then on the porter shakes their head at each slip, however new it is. **People take their slips back and type their passwords again, and the slip that they get is just as good and just as useless.** A second, smaller door has no porter, and people go in and out there as always. Behind the wall five nodes stand, each with its own small clock, and three of them have a wire to the outside. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `two-clocks`. **Ledger:** the 1,000 people on one morning: let in with a slip, refused, those who need none. The total is 1,000 on every step.

| Step | What happens | Let in / refused / need none | Minutes off |
|---|---|---|---|
| 1 | Both clocks say the same | 800 / 0 / 200 | 0 |
| 2 | The time server hasn't been reached for months. An event is reported, and nobody reads it | 800 / 0 / 200 | 4.5 |
| 3 | Three months later, at a second a day | 0 / 800 / 200 | 6 |
| 4 | Another storage, on which only one node in five is wrong | 640 / 160 / 200 | 6 |
| 5 | The clock is set right in one step, and everybody fetches a new slip | 800 / 0 / 200 | 0 |

Step 3 makes the claim: from one day to the next all 800 are refused, and not one of them has a wrong password. Step 4 is worse to find, for whoever tries it again may land on another node and get in. Step 5 costs everybody one more sign-in. What it really costs is the hour before it, in which passwords were changed that were right.

## Components, builds and tour

- **Categories:** office clock, porter's clock, slip, rod with two marks, yellow lamp, door without a porter, node, wire to the outside.
- **Builds:** All nodes in step. All wrong together. One node wrong.
- **Signature step:** `eight-hundred-right-passwords-refused`
- **Question:** Nobody can sign in to a PowerScale cluster through Active Directory, and the log says that the clock skew is too great. What helps? A: new passwords. B: setting the clock right. C: joining the domain again. Answer: B.

## Tests that only this twin has

- The three figures add to 1,000 on every step.
- No step ever changes a password.
- The number refused depends on the difference between the clocks and not on which of them is right.
- The event always comes before the first refusal.

## Open questions

- Four minutes or five? One of Dell's pages says that people may be refused from four on, the other from five. The build needs one figure and should show the other.
- Windows can fall back to an older way of signing in that needs no slip. If it does so here, some of the 800 get in all the same, and step 3 is too hard. It must be read before building.
- How fast does a node's clock drift without a time server? The months in step 2 are made up.
