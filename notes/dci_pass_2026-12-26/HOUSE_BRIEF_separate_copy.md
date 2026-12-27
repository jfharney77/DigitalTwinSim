# Brief for the 2026-12-26 pass (finishing catalog work)

Read `notes/dci_pass_2026-12-19/HOUSE_BRIEF.md` in full first: its rules and its 2026-12-19 addendum still hold. This file overrides it where they differ.

## Where you work
- **Only in `/home/john/fable5/DigitalTwinSim-dci`** (a git worktree, branch `dci-pass-2026-12-26`, from commit 085dc252). Never read from or write to `/home/john/fable5/DigitalTwinSim`: another session is working there. Every path in the old brief means this worktree.
- `node_modules` and each `backend/.venv` are links to the main tree's installs. Never run `npm install` / `pip install`. If a dependency is missing, stop and say so.
- **Python must import this worktree's `twinkit`.** The venvs carry a `.pth` that points at the main tree. Prefix every Python command with `PYTHONPATH=/home/john/fable5/DigitalTwinSim-dci` (pytest via a conftest is fine, but set it anyway). `scripts/smoke.sh` sets it itself.
- **Smoke ports.** Other sessions run servers on twins' own ports. Always run `SMOKE_BACKEND_PORT=<b> SMOKE_FRONTEND_PORT=<f> scripts/smoke.sh <Component>` with the pair your prompt gives you. Check a port is free first (`ss -ltn | grep :<port>`).
- Reports go to `notes/dci_pass_2026-12-26/reports/DCI-NNN.md`. Hand-back under 150 words.

## What this pass is
Each item was started before. Your prompt says which part is missing. Read the earlier report (`notes/dci_pass_2026-12-19/reports/DCI-NNN.md`, or the `IMPLEMENTATION_2026-12-10b.md` row for DCI-008 to 125) and the spec, see what exists in the code, and build only the missing part. Where a part cannot be built because a source cannot be read or because it needs an owner's decision that is not yours, leave it and say exactly why.

Dates: sources read today are dated 2026-12-26.
