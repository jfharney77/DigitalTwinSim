# PowerSwitch route dampening: gives a road that comes and goes a bad mark, and stays away from it for half an hour after it is sound again

- **Twin:** `DellRouteDampening` · **Family:** network · **Status:** proposed
- **Nearest twin:** `DellPowerPath` benches a path that loses one request in a hundred, and the others carry its load. The spec for `DellRouteTableFull` knows roads that its chip has no room for. `DellUplinkFailureDetection` passes on bad news at once. This one holds news back. It punishes a road for having changed its mind too often, and the punishment fades by itself.

## The idea

Between large networks the switches tell each other which places can be reached by which road. If a road breaks, that is passed on, and everybody reckons anew. If it is back, that too is passed on, and everybody reckons once more. For a road that breaks once a year this is right. But some roads break every two minutes and are back a minute later, because somewhere a plug is loose. Then the news of it runs through all the networks without end, and far away switches are busy with a plug they have never heard of. So a switch can keep a list of bad marks. Each break earns 1,024 points. In a quarter of an hour half of them fade. Whoever has more than 2,000 is left out: the road may be there, but it isn't used and isn't mentioned to anyone. Only below 750 is it believed again. That brings peace. It also means that the plug has been pushed in properly, all is well, and for half an hour nobody takes the road.

## What is known

"Summarised" means the page was read on 2027-01-01 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| A route that flaps gets a penalty of 1,024 each time, and the penalties add up | read in Dell's OS10 manual for the S4128F-ON, release 10.4.3.0, in a copy, summarised ([page 457](https://www.manualowl.com/m/Dell/PowerSwitch-S4128F-ON/Manual/591955?page=457)) |
| The half-life is 15 minutes unless another is set, and can be 1 to 45 | read on the same page |
| Under 750 points a route is used and announced again | read on the same page |
| Over 2,000 points it is suppressed, and for no longer than four half-lives or 60 minutes | read in the same manual, summarised ([page 458](https://www.manualowl.com/m/Dell/PowerSwitch-S4128F-ON/Manual/591955?page=458)) |
| A suppressed route "is not advertised, even if the route is up" | quoted from page 457 |
| The reason is that the constant notices make the whole exchange of routes restless | read on the same page |
| It is meant for routes that come from other networks, and it is off until somebody turns it on | the first read on the same page, the second from memory |
| Breaks of one minute at minutes 10, 12 and 14 | illustrative |

**Added up:** 1,024 points after two minutes are 934. With the second break they are 1,958, which is just under the limit. Two minutes later 1,785 are left, and the third break makes 2,809. From there down to 750 takes 28.6 minutes, so the road is believed again at minute 43. After minute 60 there are 335 points.

## The picture

No address of a picture was seen. Use a drawing of a country road with a barrier and a guard's slate. Do not copy anything.

## The map

A crossroads with two roads to the same town. One is straight, the other goes round by the hills. At the crossroads stands a hut. **On its wall hangs a slate with chalk marks, and a slow rain washes them off from the bottom up.** In the straight road there is a small bridge with a plank that now and then falls out. Somebody puts it back each time. **Each time it falls, the guard runs out and makes a thick mark.** Two lines are drawn across the slate, a red one high up and a green one lower down. **The chalk has passed the red line, and the barrier to the straight road is down.** **Behind the barrier the bridge lies there in the sun, whole, with new screws, and nobody drives over it.** The cars take the way by the hills. From the hut a telephone wire goes to many other huts, and it is silent. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `three-times-too-many`. **Ledger:** the 60 minutes of an hour for the straight road: used, broken, sound and left out, still to come. The total is 60 on every step.

| Step | What happens | Used / broken / left out / to come | Points |
|---|---|---|---|
| 1 | Ten quiet minutes | 10 / 0 / 0 / 50 | 0 |
| 2 | The first break is over, and the road is used again at once | 11 / 1 / 0 / 48 | 934 |
| 3 | The third break within five minutes. Somebody screws the plank down for good | 12 / 3 / 0 / 45 | 2,682 |
| 4 | Nothing has happened for 28 minutes. Only now is the barrier raised | 12 / 3 / 28 / 17 | 735 |
| 5 | The hour is over, and the road was in use to the end | 29 / 3 / 28 / 0 | 335 |

Step 4 makes the claim: the road was broken for three minutes and empty for 31. Most of the loss comes from the remedy. All the same it is no mistake, because the guard can't see the screws. From the hut, a road that is mended and a road that is between two breaks look the same. Only time tells them apart. What it brings isn't to be seen here at all: dozens of other huts that weren't rung up. And whoever has only this one road should think twice, since for them there is no way by the hills.

## Components, builds and tour

- **Categories:** crossroads, hut, slate, rain, red line, green line, barrier, bridge, telephone wire.
- **Builds:** One break. Three breaks. Breaks without end. No dampening. A half-life of five minutes.
- **Signature step:** `mended-and-still-avoided`
- **Question:** A route broke three times in five minutes, was then repaired and has been sound for twenty minutes. The switch doesn't use it. Why? A: it has forgotten the route. B: its bad marks haven't faded far enough yet. C: the repair failed. Answer: B.

## Tests that only this twin has

- The four figures add to 60 on every step.
- Two breaks two minutes apart don't reach the limit, and three do.
- While points are between 750 and 2,000, what counts is whether the road was left out before.
- The points fall by half in every half-life and never by a sudden step.

## Open questions

- Is the penalty for a break alone, or also for the return? The page tells of 1,024 for a flap. The trace counts once for each break.
- What happens at 60 minutes if the road goes on breaking? The longest time counts from somewhere, and the page doesn't say from where.
- The advice of many network people today is to leave this off or to set the limits higher, from memory. The page should say so if a source is found.
- The manual that was read is an older release of OS10. The defaults should be compared with a current one.
