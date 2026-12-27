# IMP-062 A failed Pyodide boot is cached forever: every later run fails until the page is reloaded

- **Category:** Correctness
- **Visual:** no
- **Priority:** P2
- **Effort:** S
- **Scope:** `packages/twin-ui/src/staticApi.ts`, `packages/twin-ui/test/dom/staticApi.test.ts`

## Problem
In the worker source inside `staticApi.ts`, the engine starts with `if (!ready) ready = boot(m.cfg);`. `boot` loads Pyodide from the jsDelivr CDN, loads pydantic and fetches `py/bundle.zip`. If any step rejects (a dropped connection, a CDN error, a blocked host), the `catch` posts `{ id, error }` but leaves `ready` holding the rejected promise. Every later request awaits it and fails at once. There is no retry.

The message handler on the page then makes it quieter. Any reply that is not a progress note sets `engineReady = true` and calls `notice(null)`, error replies included. So the "cannot start, check the network" text is only shown by `worker.onerror`, which a caught boot failure never triggers. The reader sees whatever the app prints for a rejected fetch, and moving a slider again cannot recover.

## Proposed change
Separate "the engine failed to boot" from "this request failed", retry the boot on the next request, and say what happened.

## Implementation steps
1. In the worker, set `ready = null` in the catch when boot itself failed, and post `{ id, error, boot: true }`.
2. On the page, set `engineReady = true` only on a successful result.
3. On `boot: true`, keep the bottom notice with the "could not start" text and add a "Try again" button that calls `warmEngine()`.
4. Leave `engineCache` as it is: a boot failure rejects before the `set`, so nothing about it is cached. Cover that in a test.
5. Give the notice the theme's colour tokens instead of the hard-coded white so it reads in dark mode.
6. Add two cases to `staticApi.test.ts`: boot fails once then succeeds; a request error after a good boot does not reboot.
7. Rebuild the frontends and run `scripts/smoke_static.sh` on one Physics app.

## Acceptance criteria
- With the CDN blocked, then unblocked, the next run succeeds without a reload.
- A boot failure leaves a visible status message.
- The new tests fail against today's code.

## Risks
Automatic retry on every slider move could hammer a blocked CDN; retry only on a new request after a short delay. A real CDN outage was not reproduced here; the finding is from reading the code.
