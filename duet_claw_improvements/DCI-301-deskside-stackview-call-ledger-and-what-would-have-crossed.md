# DCI-301 Draw the boundary holding on DellDesksideAgenticAI's StackView: every tool call stays on the map as a dart through the policy band (two allowed, one stopped at the edge of the desk), the desk's token tally drawn beside the model (29,400 read, 3,300 generated), and the tokens two other configurations would have sent drawn dashed across the boundary at their real size (19,800 with outbound posts allowed, 29,400 with hosted inference)

- **Category:** Visual
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-14

## Summary

`StackView` draws one path at a time: on the step where a call happens it
draws a line from the agent through the policy, and the next step erases it.
By the `tally` step the map shows nothing of what happened. The twin's whole
claim, "the work never leaves the desk, and it acts only inside a policy",
is a claim about the run, but the drawing only ever shows one instant.

This item keeps the record on the map and draws the counterfactuals the
engine already computes:

1. **A dart per tool call, kept.** Each call the agent made so far stays
   drawn, stacked in call order between the agent and the policy band:
   `fs.read` (allowed, solid, ends on tools), `net.post` (refused, dashed in
   the error colour, ends on the boundary with the cross), `fs.write`
   (allowed). The dart for the current step is bright; earlier ones are
   dimmed but stay.
2. **The desk's token tally.** A bar beside the model region, split into
   prompt tokens read and tokens generated, filling as the trace runs
   (2,400 / 600 at `plan`, 25,200 / 2,400 at `draft`, 29,400 / 3,300 at
   `result`, read from the trace). A zero-width bar at the boundary carries
   `tokensSentToCloud = 0`, labelled.
3. **What would have crossed.** From the `refused` step on, two ghost bands
   run from the boundary to the cloud region, dashed and unfilled, each as
   thick as its token count on the same scale as the tally: 19,800 tokens
   (the payload of the refused post, under `OPEN_EGRESS_POLICY`) and 29,400
   (every prompt token, under `HOSTED_INFERENCE_POLICY`). Each is labelled
   with its configuration in words. Nothing solid ever crosses the line.

## Motivation

- The twin's README says the two zeros "are not constants"; the tests prove
  it by running the other policies, but the reader never sees those runs.
  Drawing their size next to the zero is the lesson in one picture.
- A reader who arrives at step 9 should be able to read the whole run off
  the map: three requests, two allowed, one refused, nothing sent.
- No existing item draws on this twin (DCI-165 is its queueing model), and
  `future_enhancements/` items 10 and 11 (ledger Sankeys, moving particles)
  name other twins; this is a change to the map itself, not a new chart.

## Current state

On `add-ai-factory-twins` (`5f368ec`):

- `DellDesksideAgenticAI/frontend/src/components/StackView.tsx` (284
  lines): regions by kind and zone; one derived path per step, chosen by
  whether `boundary`, `router` or `tools` is active, drawn with `REFUSED =
  "#e0605a"` for the refused case.
- `backend/app/engine.py`: `run(policy, enforce)` returns the trace and the
  execution log; `DESK_POLICY`, `OPEN_EGRESS_POLICY`,
  `HOSTED_INFERENCE_POLICY`. Running them (this run): desk 0 tokens sent and
  0 outside policy; open egress 19,800 sent; hosted inference 29,400 sent;
  enforcement off 19,800 sent and 1 action outside policy.
- `AgentState` carries `action_tool`, `action_target`, `actions_requested /
  allowed / refused`, `prompt_tokens_read`, `tokens_generated`,
  `tokens_sent_to_cloud`.
- `TaskCounters.tsx` prints the same numbers as text.

## Proposed design

### Backend

Add to `AgentResponse` a `counterfactual_sent: list[CounterfactualSend]`
(`policy_id`, `label`, `tokens_sent`), filled by running the engine under
the two other policies once at import. The trace itself does not change, so
the golden digest is untouched. Field names camelize plainly
(`counterfactualSent`, `tokensSent`).

### Pure layout

`frontend/src/callDarts.ts`, pure:

```ts
export interface Dart { step: number; tool: string; allowed: boolean;
  y: number; endX: number; current: boolean }
export function darts(trace: AgentState[], cursor: number,
  geom: StackGeom): Dart[];
export function tallyBar(s: AgentState, maxTokens: number,
  lengthUnits: number): { read: number; generated: number };
export function ghostBands(cf: CounterfactualSend[], maxTokens: number,
  maxWidth: number): { label: string; width: number }[];
```

A dart exists for each step `k <= cursor` where `actions_requested`
increased. The token scale is shared: `maxTokens` is the largest of the
final prompt tokens read and every counterfactual, so 29,400 tokens on the
desk and 29,400 across the line draw the same width.

### Drawing

In `StackView`, replace the one-path block with the darts, the tally bar
beside `model`, and the ghost bands from `boundary` to `cloud`. The ghost
bands use `strokeDasharray` and no fill, and each carries its words
("if outbound posts were allowed: 19,800 tokens"). Reduced motion: no
easing, as with the shared region pulse.

## Implementation steps

1. Add `counterfactual_sent` to the response with a test that its two
   values are 19,800 and 29,400 and that the desk trace's golden is
   unchanged.
2. Write `callDarts.ts` with Vitest cases: at cursor 5 there are two darts
   (one allowed, one refused); at cursor 9 three, of which one refused; the
   tally at `result` is 29,400 / 3,300; the hosted band is exactly as wide
   as the full tally.
3. Draw darts, tally and ghost bands in `StackView`; keep the bottom
   captions.
4. Add one Explain entry: "Why two dashed bands and no solid one".

## Acceptance criteria

- At every step, the number of darts equals `actionsRequested`, and the
  number drawn dashed equals `actionsRefused`.
- No solid mark is drawn across the boundary region on any step.
- The two ghost bands are labelled in words and scale with their token
  counts on the same scale as the desk tally.
- The trace golden and `TaskCounters` are unchanged.

## Effort estimate

M (about 4 hours): one small backend field, a pure layout module with
tests, and an SVG change inside one component.

## Risks

- Dashed bands crossing the boundary could read as traffic. The labels say
  "if", and the bands start only after the refused step.
- A map with many tool calls would stack many darts; the layout caps the
  stack at eight and summarises the rest.

## Status history

- 2026-12-14: Proposed (catalog run, sixty-first batch). Numbers from
  running `engine.run` under the three policies on `5f368ec`.
- 2026-12-15: Approved by John. He wrote "approve all DCI that has not
  been implemented yet" in the channel at 02:27 UTC on 2026-12-16 (21:27 ET
  on 2026-12-15), covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
