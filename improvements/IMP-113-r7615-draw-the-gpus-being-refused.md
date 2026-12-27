# IMP-113 DellPowerEdgeR7615: draw the GPUs in the risers, with a mark on the part that refuses them

- **Category:** Visual
- **Visual:** yes
- **Priority:** P2
- **Effort:** M
- **Scope:** `DellPowerEdgeR7615/frontend`

## Problem
Half of this trace is about graphics cards, and no card is ever drawn. From step 4 the story tries two double-width GPUs, has them refused by the drive chassis, then by the fans, then accepted, and then a third refused. In `e2e/artifacts/DellPowerEdgeR7615/step-7.png` the last of these is four yellow risers. Yellow means both "refused" here and "legal" at step 6, when the fans, processor and two risers light in the same way. The `legal` and `rule` fields never reach `ServerView.tsx`; the side column prints the raw rule id, "refused (max-two-double-width)".

The map also leaves the front drives and fans the same when the build swaps them.

## Proposed change
Draw each card as a thick slab: two slots tall, in risers R1 and R4, which the page's own hint names as the double-width positions. An accepted card is solid. A refused one is an outline with a cross.

The part that causes the refusal carries a tag in plain words: "12 x 3.5-inch: no GPU" on the drive bays, "needs HPR Gold fans" on the fan block. For the count rule the third card is drawn beside the risers with no slot under it, and the tag reads "two at most".

The drive and fan blocks take their names from `build`, so "standard fans" becoming "HPR Gold fans" at step 6 is a visible change that turns two outlines solid.

Replace the raw rule id in the counters with the same short words.

## Implementation steps
1. Add a table from the six rule ids in `rules.py` (the trace uses three) to a region and a short text, with a fallback that shows `ruleText`.
2. Write a pure helper from `build.gpuCount`, `gpu`, `legal` and `rule` to card positions and states.
3. Draw the cards as an overlay in `ServerView.tsx`, above the risers.
4. Test that every `rule` the backend can return has an entry in the table.

## Acceptance criteria
- The number of cards drawn equals `gpus` on every step.
- Cards are solid if and only if `legal` is true.
- Steps 4, 5 and 7 put the tag on three different places.
- Steps 0 to 3 draw no card and look as they do now.
- No kebab-case rule id is visible on the page.

## Risks
Single-width cards are allowed up to eight, and the form can choose them, so the helper needs a compact form for more than two. Where cards sit by riser configuration was taken from the hint text, not from Dell's table. The DIMM failure story uses the same map and must not inherit card marks.
