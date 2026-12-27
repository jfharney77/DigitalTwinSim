# TI-114 DellPowerEdgeR960: protecting the memory by mirroring it halves 16 TB to 8 TB, and the 12 TB database no longer fits
- **Category:** Intelligence
- **Priority:** P2
- **Status:** Proposed
- **Effort:** M
- **Added:** 2026-12-12

## Summary
A four-socket server holding one large in-memory database is bought for capacity
and for staying up. These pull apart. With full memory mirroring the trace's
build offers 8 TB, 2 TB a socket, and its own 12 TB database does not fit. The
choices are a smaller database, partial mirroring of the critical ranges, or no
mirroring and accepting that an uncorrectable error can stop the server. The twin
shows none of this.

## Current state
- `DellPowerEdgeR960/backend/app/engine.py`: `MEMORY_TOTAL_GB` 16 TB,
  `DATABASE_GB` 12 TB; the ledger "used + free = online" assumes all installed
  memory is usable. The `service` step takes a socket offline; nothing models a
  memory fault or a protection mode.

## Proposed design
- Pure `protection.py`: `usable_gb(mode, installed, critical_gb)` for
  `independent`, `mirrored`, `partial`; `fits(database_gb, ...)`; per-socket
  figures.
- A planner card: database size slider, mode picker, and a bar per socket showing
  data, mirror copy, free, and overflow.
- Partial mirroring: the reader sets the protected GB; usable falls by that much.
- State which errors each mode survives only as far as a source says.
- API: `GET /api/protection?mode=&databaseGb=`; `/api/placement` unchanged.

## Implementation steps
1. Read the R960 memory guidelines and BIOS reference for the memory operating
   modes this server offers and their population rules. Stop if mirroring is not
   offered, and record that.
2. Functions and tests.
3. Route, golden digest, card on the use-case or trace page, leveled copy.

## Acceptance criteria
- Independent: 16,384 GB usable, 12 TB fits with 4 TB free.
- Mirrored: 8,192 GB usable, 2,048 a socket, 12 TB overflows by 4,096 GB.
- Partial with 1 TB protected: 15,360 GB usable.
- Every mode names the document it came from, or is marked unread.
- The placement trace digest is unchanged.

## Sources to confirm
Mode availability on the R960 with this processor, whether mirroring is per
socket or per memory controller, and what bandwidth cost writes pay. None was
read for this spec. No bandwidth or failure-rate figure is to be estimated.

## Risks
Dell may offer different protection features under other names. The card must
follow the manual's list; the capacity arithmetic above applies only to true
mirroring.
