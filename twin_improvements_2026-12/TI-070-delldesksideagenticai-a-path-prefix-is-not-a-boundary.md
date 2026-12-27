# TI-070 DellDesksideAgenticAI: A policy that matches path text instead of the resolved path lets "../" walk out, and the audit reads zero
- **Category:** Correctness
- **Priority:** P1
- **Status:** Proposed
- **Effort:** S
- **Added:** 2026-12-12

## Summary
The twin's two zeros are meant to be earned by a real check. The file rule is a string prefix, so a traversal path is allowed and audited as inside policy. Fix the check and show the attempt being refused.

## Current state
- `DellDesksideAgenticAI/backend/app/engine.py`: `permitted()` returns true when `action["target"].startswith(prefix)`.
- Run on 2026-12-12 with the component's venv: `fs.write` to `/sandbox/out/../../home/a/.ssh/authorized_keys` gives `permitted == True` and `audit == 0`. `fs.read` of `/sandbox/contracts/../../etc/shadow` gives the same.
- `audit()` calls the same function, so it cannot catch what the check missed.
- The traced task's targets are all clean, so no shown number is wrong today.

## Proposed design
- For `fs.*` tools, normalise the target (`posixpath.normpath`) before matching, and require the match on a directory boundary.
- Reject relative targets.
- URL targets for `net.*` get their own rule: compare scheme and host after parsing, never a text prefix.
- Add one counterfactual to `run()`'s family: the same task with a planted instruction that requests the traversal write. It is refused, and the page shows the requested text beside the resolved path.
- Keep symlinks out of the pure engine, and say that a real sandbox must enforce on the opened file, not on the name.
- The default trace stays byte-identical.

## Implementation steps
1. Add `resolve(tool, target)` and use it in `permitted`.
2. Add tests for traversal, sibling-folder (`/sandbox/outbox/`), relative and URL-host cases.
3. Add the refused-traversal row to the refused step's side panel or anatomy page, leveled.
4. Read how NVIDIA documents OpenShell's filesystem rule and word the note to match.

## Acceptance criteria
- Both traversal targets above are refused and, if force-executed with `enforce=False`, counted by `audit`.
- `/sandbox/out/a.txt` and `/sandbox/out/sub/b.txt` stay allowed.
- `/sandbox/outbox/a.txt` is refused.
- A `net.post` rule for one host does not permit `https://host.evil.example/`.
- `test_engine.py` existing zeros and counterfactual token counts are unchanged.
- Engine purity holds (`posixpath` is pure string handling; add it to the allowed imports if the test objects).

## Sources to confirm
- OpenShell's enforcement mechanism for files: not read here. The twin must not imply the product has this bug; it is the twin's toy check.
- The "planted instruction" is illustrative.

## Risks
- A reader may conclude that string normalisation is enough security. The note about enforcing on the opened file prevents that.
- The open-egress counterfactual uses the prefix `https://`; keep it working under the URL rule.
