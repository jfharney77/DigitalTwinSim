# DCI-140 Size GeForce NOW's jitter buffer from the path: the twin's 16 ms slack holds 2 ms of mean jitter to one late frame in 25 s and fails eight times a second on 6 ms, and a faster frame rate does not shrink the buffer in milliseconds

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-08

## Summary

In `NvidiaGeForceNOW`, a frame is late when the bits queued ahead of it
take longer than `SLACK_US = 16_000` to drain (`run_queue`), and the
engine calls that slack "the receiver's jitter buffer, about two frames at
120 fps. Illustrative." The slack is a constant, and the arrival jitter
it exists to absorb is zero in the model: on a healthy path no frame is
ever late.

This item makes the slack an output of the path. Each frame's arrival is
delayed by its queue wait q plus a random jitter J; it is late when
q + J > slack. With an exponential jitter tail of mean m_J (an estimate
per path type),

    P(late) = exp(−(slack − q) / m_J)   for q < slack, else 1,

and the slack needed for a late-frame target p is

    slack(p) = m_J · ln(1/p),   rounded up to whole frame intervals 1/fps.

On the twin's numbers (q = 0 on the healthy path, 120 fps unless stated):

| Mean jitter m_J | Late frames at today's 16 ms | Slack for 1 in 1,000 | Frames at 120 fps | Frames at 360 fps |
|---|---|---|---|---|
| 1 ms | one every 20 h | 6.9 ms | 1 (8.3 ms) | 3 (8.3 ms) |
| 2 ms | one every 24.8 s | 13.8 ms | 2 (16.7 ms) | 5 (13.9 ms) |
| 4 ms | 2.2 a second | 27.6 ms | 4 (33.3 ms) | 10 (27.8 ms) |
| 6 ms | 8.3 a second | 41.4 ms | 5 (41.7 ms) | 15 (41.7 ms) |

Three things the twin then shows:

1. **Today's two frames are right for a clean wired path** (about 2 ms of
   jitter) and wrong for a busy Wi-Fi path: at 6 ms of mean jitter the
   stream needs five frames, 25.7 ms more round trip (42.5 → 68.2 ms).
2. **The buffer's size is set in milliseconds by the network, not in
   frames by the display.** At 360 fps a frame is 2.78 ms, so the same
   jitter needs three times as many frames and nearly the same time. The
   360 fps mode's latency gain is in render, encode and display, not in
   the buffer.
3. **Jitter and queueing share the slack.** In the `degrade` step's
   reaction window the queue wait grows by 6.25 ms a frame (24 Mbit/s
   against 42); with jitter added, the three frames before the queue
   passes 16 ms are late with probability e^(−(16 − 6.25i)/m_J), adding
   0.18 expected late frames at 2 ms and 0.82 at 6 ms to the twin's 9.

An adaptive buffer closes the item: estimate m_J online from arrival
deviations (an exponentially weighted mean of the excess over the minimum
delay, the receiver-side method real-time media stacks use), set the
slack to m̂_J·ln(1/p) rounded up to frames, and grow fast and shrink
slowly (hysteresis of one frame) so a jitter spike does not oscillate the
buffer.

## Motivation

- The twin's headline is "the round trip is the budget", and the jitter
  buffer is the one budget line set by a target rather than a cost. It is
  currently a guess with no lever.
- "Why does my wired PC feel snappier than my laptop on Wi-Fi at the same
  ping?" is exactly result 1: ping measures the mean, the buffer pays for
  the tail.
- Result 2 corrects an easy misreading of NVIDIA's 360 fps claim without
  disputing the claim.
- No item touches this twin; DCI-136 draws its ledger, and this item makes
  one of the ledger's inputs honest. `TWIN_IMPROVEMENTS.md` and
  `future_enhancements/` do not mention a jitter buffer.

## Current state

Read on `add-ai-factory-twins` at `8a5be8a`.

- `NvidiaGeForceNOW/backend/app/engine.py`: `SLACK_US = 16_000`
  (illustrative), `REACTION_FRAMES = 12`, `run_queue` and
  `run_queue_dropping` with the slack test, `arithmetic()` exposing
  `slack_us`; `DISPLAY_US = 5_000` is the display stage in the ledger.
- Running `simulate()` this slot: `steady` 42,500 µs and 0 late of 121;
  `degrade` 128,583 µs with 75,000 µs of queue wait and 9 late of 133;
  `adapt` 43,250 µs and 38 late of 241.
- No jitter variable anywhere in the twin.

## Proposed design

- `NvidiaGeForceNOW/backend/app/jitter.py` (pure):
  - `late_probability(q_us, slack_us, mean_jitter_us)`.
  - `slack_for(target, mean_jitter_us, fps)` → (µs, frames), rounded up
    to whole frames.
  - `expected_late(queue_waits_us, slack_us, mean_jitter_us)`: Σ of the
    per-frame probabilities over a run, so the `degrade` window's 9
    becomes 9 + the jitter term.
  - `adaptive_slack(arrival_excess_us, target, fps, alpha)`: the EWMA
    estimator with grow-fast, shrink-slow hysteresis, deterministic on a
    seeded arrival series.
- Constants (all flagged estimates): `PATHS = {"wired": 2_000,
  "wifi-busy": 6_000}` mean jitter in µs, `LATE_TARGET = 1e-3`.
- A `path` scenario input (default `"none"`, mean jitter 0, so the
  golden trace is unchanged and the slack stays 16,000 µs); with `wired`
  or `wifi-busy` the slack becomes `slack_for(...)`, `displayUs` gains
  the buffer's extra time over today's 16 ms (the buffer sits before
  display), and the trace gains `jitterMeanUs`, `expectedLateFrames`.
- `arithmetic()` gains the table above for the UI.
- Counters: the late-frames counter shows "+0.82 expected from jitter"
  beside the queue's 9 when a path is set; a path selector in
  `StreamControls`.

## Implementation steps

1. Write `jitter.py` with tests: the table's four rows (to the 0.1 ms
   and whole frames); 16 ms at 2 ms jitter is 3.35e-4 per frame (one in
   24.8 s at 120 fps); the degrade-window terms 0.182 and 0.824; frames at
   360 fps are about three times those at 120 for the same jitter while
   the milliseconds agree within one frame interval.
2. Test the adaptive estimator on a seeded series with a step from 2 to
   6 ms: it grows to five frames within a bounded number of frames and
   does not shrink back for a configured hold time.
3. Add the `path` input and trace fields with the default unchanged;
   pin the golden digest.
4. Counters, controls and one tour stop, "Ping is the mean, the buffer
   pays for the tail".
5. Run the twin's tests, units check and the build.

## Acceptance criteria

- Default trace byte-identical; with `wifi-busy` the round trip at
  `photon` is 42,500 + (41,667 − 16,000) = 68,167 µs.
- The table and the degrade-window terms are reproduced exactly.
- Every jitter figure is labelled an estimate; NVIDIA's own figures stay
  as the README quotes them.

## Effort estimate

M (about 5 hours). A small pure module with closed forms, one seeded
estimator, one scenario input and counter changes; the ledger identity is
kept by adding the buffer to the display stage.

## Risks

- Real jitter tails are heavier than exponential on Wi-Fi (bursts of
  retransmissions). The spec should show the lognormal alternative's
  slack for the same mean and say the exponential is the optimistic
  case.
- Players and the real client trade late frames against latency
  differently (some prefer a dropped frame to more delay). The target p
  is a visible input, not a fixed answer.
- If DCI-136 is built first, its ring and slack tick read `slackUs` from
  `arithmetic()`, so the ring grows with the buffer without further work.

## Status history

- 2026-12-08: Proposed (20:00 ET slot).
- 2026-12-09: Approved. John wrote "ok i approve all 100 of those new items"
  in the channel at 21:46 UTC, answering the list of the 100 items then
  marked Proposed; priority unchanged.
- 2026-12-12 00:00 ET check: **In progress** after John's `15ddf9c5` on `add-ai-factory-twins`. Partly built: the commit edits the code this item changes, but it adds no files; still missing jitter.py. Next step: commit the missing files, then check what is left against the acceptance criteria.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
