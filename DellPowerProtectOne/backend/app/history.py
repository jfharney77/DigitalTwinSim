"""How deep the history is after a retention change (TI-087).

Pure arithmetic: no IO, no clock, no randomness. The twin's ``change`` step
extends retention from 30 to 60 days. A policy writes its retention into each
copy it makes, so an edit does not put older days back on the shelf. This
module counts what is there, day by day.

The model
---------

One copy a day. The policy has already run for at least as many days as the old
retention. Day 0 is the day of the edit and ``day`` counts days since it. On a
given day the copy of age ``a`` (in days, 1 and up; today's copy is not yet
counted) was written ``day - a`` days after the edit:

* written before day 0, it carries the old retention;
* written on day 0 or later, it carries the new one;
* it is on the shelf while ``a`` is at most the retention it carries.

``extend_existing`` is the second action: an administrator raises the retention
of the copies already on the shelf to the new period, copy by copy. It can
lengthen a copy's life and can bring back nothing that has already expired.

What is documented and what is assumed
--------------------------------------

Dell's Data Manager 19.22 Administrator Guide (February 2026) says that saved
policy changes mostly take effect immediately and does not say whether a new
retention period reaches copies already written
(https://manuals.plus/m/b641e2060a6a786d0b3b1006491eed2201c5b3aed74d1d89157e5fcf6c35ebea.pdf,
a copy of Dell's guide). The same guide documents "Edit Retention" on selected
copies, extending or shortening them, with a retention-locked copy extendable
only unless governance lock is overridden
(https://www.dell.com/support/manuals/en-us/enterprise-copy-data-management/pp-dm_19.15_ag/edit-the-retention-period-for-backup-copies?guid=guid-a3c67dff-7a70-4681-9606-de135053c70c&lang=en-us).
Both are about Data Manager. Nothing read says what PowerProtect One does.
So "the policy edit applies to new copies only" is this twin's assumption, and
the daily cadence and both periods are illustrative. The governance override is
not modelled: a shortened policy leaves the locked copies alone.
"""

from __future__ import annotations

from twinkit.models import CamelModel

from .leveling import L

OLD_DAYS = 30
NEW_DAYS = 60
#: The auditor's requirement: this many days of history.
REQUIRED_DAYS = 60
#: Days after the edit that the strip's slider reaches.
HORIZON = 90


class Copy(CamelModel):
    age: int
    #: "old" or "new": the rule the copy was written under.
    rule: str
    written_days: int  # the retention that rule carried
    kept_days: int  # the retention the copy carries now


def copies_on(day: int, old: int = OLD_DAYS, new: int = NEW_DAYS,
              extend_existing: bool = False) -> list[Copy]:
    """The daily copies on the shelf ``day`` days after the edit, newest first."""
    out = []
    for age in range(1, max(old, new) + 1):
        before = age > day  # written before day 0
        written = old if before else new
        # Only a copy still on the shelf on day 0 can be extended: one already
        # past its period at the edit (age on day 0 above ``old``) is gone.
        on_shelf_at_edit = before and age - day <= old
        kept = max(written, new) if extend_existing and on_shelf_at_edit else written
        if age <= kept:
            out.append(Copy(age=age, rule="old" if before else "new",
                            written_days=written, kept_days=kept))
    return out


def oldest_age(day: int, old: int = OLD_DAYS, new: int = NEW_DAYS,
               extend_existing: bool = False) -> int:
    return max((c.age for c in copies_on(day, old, new, extend_existing)), default=0)


def first_day_met(old: int = OLD_DAYS, new: int = NEW_DAYS,
                  required: int = REQUIRED_DAYS,
                  extend_existing: bool = False) -> int | None:
    for day in range(max(old, new) + 1):
        if oldest_age(day, old, new, extend_existing) >= required:
            return day
    return None


# --- the served answer -------------------------------------------------------


class Band(CamelModel):
    """A run of consecutive ages written and kept under the same rule."""

    rule: str
    from_age: int
    to_age: int
    written_days: int
    kept_days: int


class Day(CamelModel):
    day: int
    count: int
    oldest_age: int
    bands: list[Band]


class Plan(CamelModel):
    id: str
    label: str
    old_days: int
    new_days: int
    extend_existing: bool
    #: First day the required depth is there; None for the shortening edit.
    met_day: int | None
    caption: str
    days: list[Day]


class HistoryResponse(CamelModel):
    required_days: int
    horizon: int
    #: The sentence shown under the ``change`` step's own description.
    step_sentence: str
    plans: list[Plan]
    note: str
    sources: list[dict[str, str]]


def bands(copies: list[Copy]) -> list[Band]:
    out: list[Band] = []
    for c in copies:
        last = out[-1] if out else None
        if last and (last.rule, last.kept_days, last.to_age) == (c.rule, c.kept_days, c.age - 1):
            last.to_age = c.age
        else:
            out.append(Band(rule=c.rule, from_age=c.age, to_age=c.age,
                            written_days=c.written_days, kept_days=c.kept_days))
    return out


def _day(day: int, old: int, new: int, extend: bool) -> Day:
    copies = copies_on(day, old, new, extend)
    return Day(day=day, count=len(copies),
               oldest_age=max((c.age for c in copies), default=0), bands=bands(copies))


STEP_SENTENCE = L(
    standard=(
        "With the policy edit alone, the 60 days of history the auditor asked "
        "for are first on the shelf on day 60 after the edit; until then the "
        "shelf holds less than that."
    ),
    novice=(
        "The auditor wants to be able to go back 60 days. Changing the rule "
        "does not bring back copies already thrown away, so with that change "
        "alone it is first possible 60 days after the change, not on the day."
    ),
    expert="Edit alone: 60 d depth first met on day 60.",
)

CAPTION_EDIT = L(
    standard=(
        "The rule changes once and each new copy is kept 60 days. The copies "
        "already written keep their 30. For the first 30 days nothing visible "
        "happens: an old copy expires each day as a new one arrives. From day "
        "30 nothing expires and the history grows a day at a time, to 60 "
        "copies on day 60."
    ),
    novice=(
        "One copy is made each day. New copies are now kept for 60 days, but "
        "the ones made before the change still disappear after 30. So for a "
        "month the shelf looks just as before. Then it starts to fill, one "
        "copy a day, and reaches 60 copies two months after the change."
    ),
    expert="Forward only: 30 copies to day 30, then +1/day to 60 on day 60.",
)

CAPTION_EXTEND = L(
    standard=(
        "A second action: the retention of the copies already on the shelf is "
        "raised to 60 days, copy by copy. None of them expires, so the history "
        "grows from day 0 and holds 60 days on day 30. It cannot be 60 days on "
        "the day of the edit, because copies older than 30 days are gone."
    ),
    novice=(
        "Here someone also goes through the copies already made and tells the "
        "system to keep those for 60 days too. Nothing is thrown away from now "
        "on, so the goal arrives after one month instead of two. It still "
        "cannot arrive at once: the older copies were already deleted."
    ),
    expert="Edit plus per-copy Edit Retention: 60 d depth on day 30.",
)

CAPTION_REVERSE = L(
    standard=(
        "The opposite edit, 60 days back to 30. The copies already locked keep "
        "their 60, so the count stays at 60 until day 30 and reaches 30 only "
        "on day 60. Between those days there is a gap: new copies expire at 30 "
        "days while locked older ones are still there."
    ),
    novice=(
        "Now suppose the rule is shortened instead, from 60 days to 30. Copies "
        "already locked cannot be thrown away early, so space is not freed at "
        "once. Nothing changes for a month, and only after two months is the "
        "shelf down to 30 copies."
    ),
    expert="60 to 30: locked copies age out; 60 copies to day 30, 30 on day 60.",
)

NOTE = L(
    standard=(
        "Assumption: a retention change in the policy applies to new copies "
        "only. Dell's Data Manager guide does not say either way, and nothing "
        "read describes PowerProtect One. Data Manager does let an "
        "administrator edit the retention of selected copies, which is the "
        "second button. One copy a day and both periods are illustrative. The "
        "strip counts copies; deduplicated capacity does not grow in step with "
        "the count and is not modelled."
    ),
    novice=(
        "This panel assumes that changing the rule affects only copies made "
        "from then on. Dell's manuals that were read do not say for certain. "
        "The numbers are examples. More copies do not mean the same amount "
        "more disk space, because repeated data is stored once, and the panel "
        "does not work out the space."
    ),
    expert=(
        "Assumed: policy edit is forward-only (undocumented). Per-copy edit "
        "per Data Manager. Illustrative cadence; capacity not modelled."
    ),
)

SOURCES = [
    {
        "label": "Dell Data Manager 19.22 Administrator Guide, February 2026 (copy of Dell's PDF on manuals.plus)",
        "url": "https://manuals.plus/m/b641e2060a6a786d0b3b1006491eed2201c5b3aed74d1d89157e5fcf6c35ebea.pdf",
    },
    {
        "label": "Dell, Data Manager 19.15: edit the retention period for backup copies",
        "url": "https://www.dell.com/support/manuals/en-us/enterprise-copy-data-management/pp-dm_19.15_ag/edit-the-retention-period-for-backup-copies?guid=guid-a3c67dff-7a70-4681-9606-de135053c70c&lang=en-us",
    },
]

#: id, button label, old, new, extend the copies already written, caption.
PLANS = (
    ("edit", "Policy edit only, 30 to 60 days", OLD_DAYS, NEW_DAYS, False, CAPTION_EDIT),
    ("extend", "Also extend copies already written", OLD_DAYS, NEW_DAYS, True, CAPTION_EXTEND),
    ("shorten", "Reverse edit, 60 to 30 days", NEW_DAYS, OLD_DAYS, False, CAPTION_REVERSE),
)


def answer() -> HistoryResponse:
    """Every day of every plan, so the slider needs no further request."""
    return HistoryResponse(
        required_days=REQUIRED_DAYS,
        horizon=HORIZON,
        step_sentence=STEP_SENTENCE,
        plans=[
            Plan(
                id=pid, label=label, old_days=old, new_days=new, extend_existing=extend,
                met_day=first_day_met(old, new, extend_existing=extend) if new > old else None,
                caption=caption,
                days=[_day(d, old, new, extend) for d in range(HORIZON + 1)],
            )
            for pid, label, old, new, extend, caption in PLANS
        ],
        note=NOTE,
        sources=SOURCES,
    )
