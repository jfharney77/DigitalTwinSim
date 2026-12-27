# 30. Progress that survives the browser

- **Category:** Teaching
- **Effort:** medium (about a week)
- **Status:** built 2026-12-05 — export, import, a printable summary and a class table in `Learn/` (`progress.js`, `progress.html`, `teacher.html`), pinned by `Learn/tests/test_progress.py` and `e2e/learn_progress.check.mjs`. The hash is unkeyed, so the file is a record and the pages say so; lab scores are typed in by the reader.

## Problem

The course keeps completion in `localStorage` only. Clearing site data or changing device loses it, and a teacher cannot see what a class has done.

## Proposal

Add export and import of progress as a small signed-by-hash JSON file, and a printable completion summary.

## Design notes

- No accounts and no server: the file is the record. It lists module ids, lab scores as reported by the grading app, and dates.
- Include a hash of `course.js` so a summary states which version of the course it was earned on.
- A teacher view loads several files and shows a table.

## Acceptance checks

- Export then import on a clean profile restores the same state.
- A file from an older course version imports with unknown modules listed, not dropped.

## Risks and open questions

- Self-reported progress can be edited; say plainly that it is a record, not a credential.
