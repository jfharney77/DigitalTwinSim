# IMP-099 Put a concurrency and hourly limit on POST /api/ask

- **Category:** Security
- **Visual:** no
- **Priority:** P3
- **Effort:** S (<2 h)
- **Scope:** `twinkit/ask.py`, `twinkit/tests`

## Problem
`mount_ask` (`twinkit/ask.py`) adds `POST /api/ask` to four twins (`DellIR7000`, `DellPowerEdgeR760`, `DellPowerEdgeR760xa`, `DellPowerStore`). With `ANTHROPIC_API_KEY` set, each call sends the twin's content to a large model with `MAX_TOKENS = 16000` and a 120 s timeout. The question length is capped at 600 characters and the input types are checked, but there is no limit on how often or how many at once. The route is a sync function, so many calls run in parallel on the thread pool.

A stuck retry loop in a page, a script, or another machine on the network (the start scripts bind `0.0.0.0`) can spend the user's credit without bound. Nothing records how many calls were made.

## Proposed change
In `AskTwin.ask`, before building the request:
- allow at most 2 calls in flight per process;
- allow at most `TWIN_ASK_PER_HOUR` calls in a rolling hour, default 30.

Over either limit raise `AskError(429, ...)` with a plain sentence saying when to try again, which the panel already shows as its error text (check that it does). Log one line per call with the twin, the step and the token usage from the response.

## Implementation steps
1. Add a small limiter with a lock, taking an injectable clock for tests.
2. Call it in `AskTwin.ask` after validation, so bad requests do not use the budget.
3. Release the in-flight slot in a `finally`.
4. Exempt the injected-client path used by `scripts/eval_ask.py`, or give the script its own limit setting.
5. Add tests for both limits and for slot release after a failed call.

## Acceptance criteria
- The 31st call inside an hour answers 429 and makes no API request.
- A third simultaneous call answers 429.
- A call that raises still frees its slot.
- With no API key, behaviour is unchanged (503).

## Risks
The limit is per backend process, so four running twins allow four times as much, and a restart resets it. That is enough against accidents; it is not a billing control, and the account-level spend limit remains the real one.
