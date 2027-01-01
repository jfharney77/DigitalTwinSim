"""The tour: three computers, three rooms, and one message on one day."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "the-same-day-for-everyone"
_CALENDARS = ["workshop-calendar", "office-calendar", "bare-calendar"]
_SCREENS = ["workshop-screen", "office-screen", "bare-screen"]
_MATS = ["workshop-mat", "office-mat", "bare-mat"]

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk past three computers, to find out what one of them knows about its own dust.", standard="Seven stops at 100 desktops in three kinds of rooms, and one reminder.", expert="A day counter against real dust."),
    beats=[
        beat("three-rooms", "Three rooms", "Three rooms, and a mat on the front", _MATS, dict(
            novice="Three computers, each of which stands for many. One is in a workshop, one in an office, and one never had a dust filter. The filter is a mat on the front that keeps dust away from the fan.",
            standard="Three desktops: a workshop, an office, and one without a dust filter. The filter is a mat on the front that the fan draws its air through.", expert="Heavy dust, light dust, no filter."), ms=18_000),
        beat("mat-and-calendar", "A mat and a calendar", "A mat that fills, and a calendar that counts", ["workshop-mat", "office-mat", *_CALENDARS], dict(
            novice="The mat fills with dust, quickly on the left and slowly in the middle. Above it is a setting: after how many days should the computer remind you to clean it?",
            standard="In this story a filter is full after 45 days in the workshop and after a year in the office. Above it is the reminder, which can be set to between 15 and 180 days.", expert="45 against 365 days. Interval 15 to 180."), whole=True, ms=20_000),
        beat("nobody-told", "Nobody was told", "Nobody has set anything", ["workshop-mat", "workshop-fan", "workshop-screen"], dict(
            novice="As it comes, the reminder is off. In the workshop the mats have been full for six weeks, and the fans get too little air. So it would be good if the computer said something. Somebody switches the reminder on for all of them.",
            standard="The reminder is off as delivered. The workshop's filters have been full since day 45, and nobody knows. So the reminder is switched on everywhere.", expert="Disabled by default: 20 clogged, 0 alerts."), whole=True, ms=26_000,
             question=question(L, dict(novice="One morning a computer says that its dust filter is due. What does it know about the filter?", standard="A computer says that its dust filter is due. What does it know about the filter?", expert="Filter alert at POST. What has been sensed?"),
                               [(dict(novice="How full it is, because it measures the air", standard="How full it is", expert="Airflow"), False),
                                (dict(novice="That there is one, and when it was put on", standard="That there is one", expert="Presence"), False),
                                (dict(novice="Nothing at all. It has counted days", standard="Nothing. It has counted days", expert="Nothing, it's a counter"), True)],
                               dict(novice="No part of the computer looks at the mat. The message comes when the chosen number of days is over.", standard="Nothing in the computer measures the filter. The message comes when the days are over.", expert="No sensor, only elapsed days."))),
        beat(SIGNATURE_STEP_ID, "The same day for everyone", "The same day for everyone", [*_CALENDARS, *_SCREENS], dict(
            novice="Day 90. All three calendars have reached their number, and all 100 computers say the same sentence on the same morning. On the left it comes 45 days too late. In the middle it comes nine months too early. On the right somebody is on their knees and "
                   "looks for a mat that was never there. Look for a line from the mats up to the calendars. There isn't one, in any of the three.",
            standard="On day 90 all 100 computers show the same message. The workshop needed it 45 days ago, the offices will need it in nine months, and 20 computers have no filter at all. Nothing leads from the filter to the calendar, so the message can't be anything "
                     "but the same for everyone.",
            expert="100 alerts on one day: 20 late by 45 days, 60 early by 275, 20 void."), whole=True, ms=38_000),
        beat("three-hundred-messages", "Three hundred messages", "More often, for everyone", ["workshop-mat", "counter", *_SCREENS], dict(
            novice="With 30 days the workshop is saved. But the bar on the right is full: 300 messages, and 240 of them for nothing. People learn quickly to click such a message away.", standard="Thirty days keep the workshop's filters clear, at the price of 300 reminders, "
            "240 of them needless. People stop reading them.", expert="0 clogged at 300 alerts, 80% noise."), whole=True, ms=22_000),
        beat("somebody-looked", "Somebody looked", "Somebody looked at the rooms", [*_CALENDARS, "counter"], dict(
            novice="Then somebody walked through the rooms and gave each its own number. 60 messages, all of them right. It was the person who knew.", standard="Set by room, 60 reminders are enough, and all of them are right. The knowledge came from a person.", expert="Per-room: 60 alerts, 0 clogged."),
             whole=True, ms=18_000),
        beat("and-a-restart", "And only at a restart", "The same, and nobody restarts", ["workshop-calendar", "workshop-screen", "workshop-mat"], dict(
            novice="And the message shows only when a computer starts. If yours runs day and night, put the date in your own calendar. If you have no filter, leave the reminder off. And if you have one, look at it after a few weeks. Its color tells you more than the computer can.",
            standard="The message shows only at a restart, so it is no use on a computer that never stops. Look at the filter yourself a few times, take your number from that, and leave the reminder off where there is no filter.",
            expert="Needs reboots. Measure your own fill time, then set it below that."), whole=True, ms=28_000),
    ],
)
