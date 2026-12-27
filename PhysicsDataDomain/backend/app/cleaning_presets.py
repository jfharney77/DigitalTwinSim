"""The cleaning schedule's teaching layer (DCI-294): two guided scenarios on
the branch-office preset, the sources and the assumptions.

Served by ``GET /api/cleaning``; each scenario's body goes to
``POST /api/cleaning/simulate``. Pure data, leveled like the other guided
scenarios. The figures in the prose are the engine's, pinned in
``tests/test_cleaning.py``.
"""

from __future__ import annotations

from twinkit.models import CamelModel

from .cleaning import SPACE_ALERT_PCT, CleanPolicy, CleanScenario
from .leveling import L
from .presets import BRANCH

# Dell's default: one clean a week. Day 2 of the cycle stands for Tuesday
# when day 0 is a Sunday; the model has no calendar, only a 7-day cycle.
WEEKLY = CleanPolicy(clean_every_days=7, clean_weekday=2)

TUESDAYS_CLEAN = CleanScenario(
    **BRANCH.model_dump(exclude={"duration_days"}),
    duration_days=60,
    cleaning=WEEKLY,
)

# The day the refused deletes are sent again: a few days after the space
# alert (day 659), so the reclaim lands on the next weekly clean (day 667).
RETRY_DAY = 663

LOCK_OUTLIVED = CleanScenario(
    **BRANCH.model_dump(exclude={"duration_days"}),
    duration_days=730,
    cleaning=CleanPolicy(
        clean_every_days=7, clean_weekday=2, lock_days=45,
        delete_retry="never", retry_from_day=RETRY_DAY,
    ),
)


class CleanGuided(CamelModel):
    id: str
    title: str
    narration: list[str]
    question: str
    scenario: CleanScenario


class CleanSource(CamelModel):
    label: str
    url: str
    how_read: str


class CleaningGuide(CamelModel):
    scenarios: list[CleanGuided]
    default_policy: CleanPolicy
    weekly_policy: CleanPolicy
    space_alert_pct: float
    sources: list[CleanSource]
    assumptions: list[str]


CLEAN_GUIDED = [
    CleanGuided(
        id="tuesdays-clean",
        title="Tuesday's clean",
        narration=[
            L(
                novice=(
                    "When a backup gets too old, the backup software "
                    "deletes it. That does not empty the disk. The "
                    "appliance only crosses the backup off its list; the "
                    "space comes back later, when a clean-up job runs, and "
                    "by default that job runs once a week. So for six days "
                    "out of seven the disk is holding backups that are "
                    "already deleted. Watch the stacked chart from day 31, "
                    "when the first backup gets too old: a grey band grows "
                    "for six days, then drops to nothing on the day of the "
                    "clean. On this small office appliance the fullest day "
                    "holds 6.42 terabytes and the day of the clean holds "
                    "6.13."
                ),
                plain=(
                    "Deleting an old backup does not free its space. The "
                    "appliance frees space only when its cleaning job runs, "
                    "and Dell's default is one clean a week. Between cleans "
                    "the deleted backups pile up: here about 0.05 TB a day, "
                    "so the store climbs from 6.13 TB on the clean day to "
                    "6.42 TB the day before the next one, then drops back. "
                    "The grey band on the stacked chart is that deleted, "
                    "not yet cleaned space."
                ),
                standard=(
                    "The branch preset with the cleaner on Dell's default "
                    "weekly schedule. From day 31 a generation expires "
                    "every day and its 0.0475 TB moves to reclaimable, "
                    "where it waits for the clean. End-of-day physical "
                    "is a sawtooth with a 7-day period: 6.133 TB on a clean "
                    "day, 6.418 TB the day before the next, 4.7% above the "
                    "daily-clean figure. The engine's default path, a clean "
                    "every day, is the lower line."
                ),
                technical=(
                    "Weekly clean, 30-day retention, no lock. Expiry "
                    "d = 0.0475 TB/day with overhead; steady S = 6.133 TB. "
                    "Expiry is booked before the same day's clean, so the "
                    "peak is S + d·(c − 1) = 6.418 TB at c = 7 and the "
                    "trough is S. The clean reclaims whole in one day; its "
                    "duration at the 50% throttle is not modelled."
                ),
                expert=(
                    "c = 7, L = 0. Sawtooth S..S + 6d = 6.133..6.418 TB, "
                    "+4.7%, period 7 from day 31."
                ),
            ),
        ],
        question="Why is the disk fuller on Monday than on Wednesday?",
        scenario=TUESDAYS_CLEAN,
    ),
    CleanGuided(
        id="lock-outlived-catalog",
        title="The lock outlived the catalog",
        narration=[
            L(
                novice=(
                    "A Retention Lock is a promise the appliance makes: "
                    "this backup cannot be deleted for a set number of "
                    "days, by anyone. Here the lock is 45 days, but the "
                    "backup software only keeps backups for 30. On day 30 "
                    "the software tries to delete the backup and the "
                    "appliance says no. In this run the software does not "
                    "try again. From then on its list shows 30 backups "
                    "while the appliance keeps every one ever made. Nothing "
                    "warns anyone until the disk reaches 90% full on day "
                    "659, nearly two years in. A few days later someone "
                    "sends the deletes again, and the next weekly clean "
                    "frees about 30 terabytes at once."
                ),
                plain=(
                    "The backups are locked for 45 days and kept for 30. "
                    "Each delete arrives while the lock still stands, so it "
                    "is refused, and in this run the backup software never "
                    "sends it again. The lock ending does not delete "
                    "anything by itself. The store grows by about 0.05 TB "
                    "a day from day 31 and reaches the 90% space alert on "
                    "day 659, with 659 backups on the appliance and 30 in "
                    "the catalog. On day 663 the deletes are sent again and "
                    "the clean on day 667 brings the store back to 6.85 TB."
                ),
                standard=(
                    "The branch preset with a 45-day Retention Lock on "
                    "30-day retention, weekly cleans, and an application "
                    "that does not re-send a refused delete. From day 31 "
                    "each expiry is refused and held; from day 46 the locks "
                    "start to end and the held generations become orphans "
                    "no clean can touch. Physical grows 0.0475 TB a day "
                    "from 6.133 TB and crosses the 90% alert on the 40 TB "
                    "DD3410 on day 659. Deletes re-sent on day 663 make "
                    "everything past its lock reclaimable, and the day-667 "
                    "clean returns the store to 6.846 TB: the steady state "
                    "with a lock 15 days longer than retention."
                ),
                technical=(
                    "L = 45 > R = 30, retry never. Held from day R + 1, "
                    "orphaned from day L + 1; both occupy space, so the "
                    "leak of d = 0.0475 TB/day starts on day 31. Alert day "
                    "= R + ceil((0.9·40 − S)/d) = 30 + 629 = 659. After "
                    "the retry on day 663 the floor is S + d·(L − R) = "
                    "6.846 TB with the weekly sawtooth on top (peak "
                    "7.131 TB). Whether an application re-sends a refused "
                    "delete is product-specific and assumed here."
                ),
                expert=(
                    "L 45, R 30, no retry: leak d/day from day 31, 90% on "
                    "day 659 (30 + 629). Retry day 663, clean day 667: "
                    "floor S + 15d = 6.846 TB."
                ),
            ),
        ],
        question=(
            "The catalog says 30 backups. How many does the appliance hold?"
        ),
        scenario=LOCK_OUTLIVED,
    ),
]

CLEAN_GUIDED_BY_ID = {g.id: g for g in CLEAN_GUIDED}

SOURCES = [
    CleanSource(
        label="Dell KB 000012089: scheduling cleaning (default Tuesday 06:00)",
        url="https://www.dell.com/support/kbdoc/en-us/000012089/1327-scheduling-cleaning-on-a-ddr",
        how_read="Search summary read 2026-12-19; the page returned 403.",
    ),
    CleanSource(
        label="Dell KB 000028858: the cleaning throttle (default 50)",
        url="https://www.dell.com/support/kbdoc/en-us/000028858/85715-checking-and-changing-the-cleaning-throttle",
        how_read="Search summary read 2026-12-19; the page was not opened.",
    ),
    CleanSource(
        label="Dell KB 000079803: Retention Lock FAQ (locked files are "
              "read-only until the retention period ends; governance locks "
              "can be reverted, compliance locks cannot)",
        url="https://www.dell.com/support/kbdoc/en-us/000079803/data-domain-retention-lock-frequently-asked-questions-faq",
        how_read="Search summary read 2026-12-19; the page returned 403.",
    ),
    CleanSource(
        label="Dell KB 000068028: space usage alert (warning at 90%, "
              "critical at 95% by default; only a clean reclaims space)",
        url="https://www.dell.com/support/kbdoc/en-us/000068028/data-domain-space-usage-in-data-collection-has-exceeded-threshold",
        how_read="Search summary read 2026-12-19; the page was not opened.",
    ),
]

ASSUMPTIONS = [
    "A clean reclaims everything reclaimable on the day it runs. A real "
    "clean takes hours at the default 50% throttle and may need repeating, "
    "so the real peak is a little higher.",
    "Each day's expiry is booked before that day's clean, so the fullest "
    "day holds one interval less one day of expired backups.",
    "The appliance does not delete a file when its lock ends. This is the "
    "DellPowerProtect twin's reading of Dell KB 000079803, not re-read for "
    "this model: the page returned 403 on 2026-12-19.",
    "Whether a backup application sends a refused delete again is "
    "product-specific. 'Never' and 'daily' are this model's two cases, not "
    "a claim about PowerProtect Data Manager or any other product.",
    "Daily cleaning carries no fragmentation cost here. Dell's advice "
    "against it is quoted by the DellPowerProtect twin and was not re-read.",
    "The cycle has no calendar: day 2 of a 7-day cycle stands for Tuesday.",
    f"The {SPACE_ALERT_PCT:g}% alert is Dell's default warning threshold "
    "and is configurable on a real appliance.",
    "Replication and snapshot holds, which also keep deleted space from "
    "being cleaned, are not modelled.",
]

CLEANING_GUIDE = CleaningGuide(
    scenarios=CLEAN_GUIDED,
    default_policy=CleanPolicy(),
    weekly_policy=WEEKLY,
    space_alert_pct=SPACE_ALERT_PCT,
    sources=SOURCES,
    assumptions=ASSUMPTIONS,
)
