"""The ``predictive-failure`` trace: sixty days of a working server in which a
fan bearing and a power supply wear out, iDRAC's sensors see it, a trend line
says when each will reach its limit, and both parts are swapped first.

Pure, like the engine that calls it. The numbers come from
``prognostics.run_server``; this module turns its daily records into
``BringUpState`` steps and writes the prose. Each step also carries the same
day in the branch where nobody fitted a trend line, so the page can draw the
two side by side from one response.

What is Dell's and what is not is said in ``scenarios.py`` and ``MODEL.md``.
In short: that iDRAC reads fan speed, keeps a System Event Log, sends alerts
and streams telemetry is documented; the wear curves, the thresholds' values
and the trend detector are this twin's illustration.
"""

from __future__ import annotations

from .leveling import L
from .models import (
    BringUpState,
    HealthSnapshot,
    PartHealth,
    PartPrognosis,
    Prognosis,
)
from .prognostics import (
    DEFAULT_SEED,
    N_DAYS,
    C,
    DayRecord,
    PartDay,
    ServerRun,
    fan_healthy_rpm,
    nominal_dc_w,
    psu_efficiency,
    psu_worn_efficiency,
    run_server,
    trend_curve,
)

FAN_NAME = "Fan 3"
PSU_NAME = "PSU 2"

PHASES = [
    "baseline",
    "fan-alert",
    "fan-window",
    "psu-watch",
    "psu-alert",
    "psu-window",
    "renewed",
]

#: Illustrative draw of the BMC's own power domain, as in the update scenario.
BMC_WATTS = 6

_DAY_S = 86_400
_NOON_S = 43_200
_INTRA_S = 900


# --- records to wire models ---------------------------------------------------


def _part(kind: str, p: PartDay, rec: DayRecord) -> PartHealth:
    reading = p.reading
    if reading is not None:
        reading = round(reading, 1) if kind == "fan" else round(reading * 100.0, 3)
    curve = None
    if p.fit is not None:
        share = rec.dc_w / max(rec.alive_psus, 1)
        pts = trend_curve(kind, p.fit, rec.duty_pct, share, p.day + 30.0)
        curve = [
            [round(x, 3), round(y, 1) if kind == "fan" else round(y * 100.0, 3)]
            for x, y in pts
        ]
    return PartHealth(
        status=p.status,
        reading=reading,
        trend=curve,
        projected_limit_day=None if p.fit is None else round(p.fit.projected_day, 2),
        days_to_limit=None if p.fit is None else round(p.fit.days_to_limit, 2),
    )


def _snapshot(rec: DayRecord) -> HealthSnapshot:
    return HealthSnapshot(
        fan=_part("fan", rec.fan, rec),
        psu=_part("psu", rec.psu, rec),
        fan_duty_percent=round(rec.duty_pct, 1),
        alive_fans=rec.alive_fans,
        airflow_cfm=round(rec.airflow_cfm, 1),
        fan_power_watts=round(rec.fan_power_w, 2),
        host_dc_watts=round(rec.dc_w, 1),
        wall_ac_watts=round(rec.ac_w, 1),
        exhaust_celsius=round(rec.exhaust_c, 2),
        psu_ripple_millivolts=None if rec.ripple_mv is None else round(rec.ripple_mv, 1),
        psu_internal_celsius=None if rec.psu_internal_c is None else round(rec.psu_internal_c, 1),
        alive_psus=rec.alive_psus,
        host_powered=rec.host_powered,
    )


def _lead(alert_day: int | None, failed_day: int | None) -> int | None:
    if alert_day is None or failed_day is None:
        return None
    return failed_day - alert_day


def prognosis(seed: int = DEFAULT_SEED) -> Prognosis:
    """The chart's fixed facts for one seed: scales, limits, and the days."""
    on = run_server(seed, prediction=True)
    off = run_server(seed, prediction=False)
    share = nominal_dc_w() / C("psu_count")
    rpm0 = fan_healthy_rpm(C("fan_duty_pct"))
    return Prognosis(
        seed=seed,
        days=N_DAYS,
        window_days=int(C("window_days")),
        horizon_days=int(C("horizon_days")),
        persist_days=int(C("persist_days")),
        fan=PartPrognosis(
            label=f"{FAN_NAME} speed",
            unit="rpm",
            decimals=0,
            healthy_value=round(rpm0, 1),
            limit_value=round(rpm0 * C("fan_critical_ratio"), 1),
            limit_label="lower critical threshold (illustrative value)",
            warning_value=round(rpm0 * C("fan_warning_ratio"), 1),
            warning_label="lower warning threshold (illustrative value)",
            alert_day=on.fan.alert_day,
            projected_day_at_alert=(
                None if on.fan.alert_fit is None else round(on.fan.alert_fit.projected_day, 2)
            ),
            swap_day=on.fan.swap_day,
            counterfactual_failure_day=off.fan.failed_day,
            lead_days=_lead(on.fan.alert_day, off.fan.failed_day),
        ),
        psu=PartPrognosis(
            label=f"{PSU_NAME} efficiency",
            unit="%",
            decimals=2,
            healthy_value=round(psu_efficiency(share / C("psu_capacity_w")) * 100.0, 3),
            limit_value=round(psu_worn_efficiency(1.0, share) * 100.0, 3),
            limit_label="end-of-life efficiency (illustrative value)",
            alert_day=on.psu.alert_day,
            projected_day_at_alert=(
                None if on.psu.alert_fit is None else round(on.psu.alert_fit.projected_day, 2)
            ),
            swap_day=on.psu.swap_day,
            counterfactual_failure_day=off.psu.failed_day,
            lead_days=_lead(on.psu.alert_day, off.psu.failed_day),
        ),
        counterfactual_outage_day=off.outage_day,
        basis=BASIS_NOTE,
    )


BASIS_NOTE = (
    "Illustrative. Dell documents that iDRAC reads fan speed, logs events, "
    "sends alerts and streams telemetry. The wear curves, the threshold "
    "values, the noise and the trend line are this twin's own model. Dell "
    "does not document a fan-bearing or power-supply trend predictor inside "
    "iDRAC in the sources this twin cites."
)


# --- prose ----------------------------------------------------------------------

_HORIZON = int(C("horizon_days"))
_WINDOW = int(C("window_days"))


def _prose() -> dict[str, str]:
    return {
        "quiet": L(
            novice=(
                "The server is switched on and doing its work. The small "
                "management computer inside it, iDRAC, keeps checking the "
                "server's parts. Here it watches two of them: how fast one "
                "cooling fan spins, and how much of the electricity going "
                "into one power supply comes out as useful power. Every "
                "reading wobbles a little from day to day even when nothing "
                "is wrong. Today both readings are inside that normal "
                "wobble, so there is nothing to act on."
            ),
            standard=(
                "The host is up and working. iDRAC reads the speed of every "
                "fan over its sensor buses; Dell's telemetry reference lists "
                "it as RPMReading, sensed every five seconds. The chart "
                "keeps one averaged reading a day, which is this twin's "
                "simplification, and adds a supply efficiency reading of its "
                "own. Today both sit inside the noise around their healthy "
                "values, so there is no trend to fit."
            ),
            expert=(
                "Host up. Daily means of fan RPM and supply efficiency are "
                "within three sigma of healthy; nothing to fit."
            ),
        ),
        "trend": L(
            novice=(
                "Something has started to move. The fan is turning a little "
                "slower each day although nothing has asked it to. One slow "
                "day proves nothing, because the readings always wobble. So "
                "the twin looks at the last ten days together and draws the "
                "straight line that fits them best, then follows that line "
                "forward to see when the fan would reach the speed at which "
                "it counts as failed. That day is still more than a week "
                "away, so nothing is raised yet."
            ),
            standard=(
                "Readings have left the noise band, so the detector has "
                "something to fit. It converts each reading to a wear "
                f"estimate, fits a least-squares line through the last "
                f"{_WINDOW} days and extends it to the limit. The projected "
                f"crossing is still more than {_HORIZON} days out, so no "
                "alert is raised. Early in the wear the line swings from day "
                "to day; it settles as the readings pull away from the noise."
            ),
            expert=(
                f"Rolling {_WINDOW}-day least-squares fit on the wear index "
                f"is live; projected crossing beyond the {_HORIZON}-day "
                "horizon. No alert."
            ),
        ),
        "fan-alert": L(
            novice=(
                "The line now says the fan will reach its failure speed "
                "within a week, and it said the same yesterday. Two days in "
                "a row is the rule this twin uses before it raises an alarm, "
                "so that one odd reading cannot set it off. The fan still "
                "works. It is slower than it should be, the other five fans "
                "cover for it, and the server has not noticed anything. The "
                "warning comes days before the fan would stop."
            ),
            standard=(
                f"The fitted line reaches the limit inside {_HORIZON} days, "
                "for the second day running. That is this twin's alert "
                "rule. The fan is still above both of its speed thresholds: "
                "a fixed threshold has nothing to say yet, and a trend does. "
                "The trend detector is the twin's own illustration. In "
                "Dell's telemetry material the prediction is done by "
                "analytics tools that the stream is fed to."
            ),
            expert=(
                f"Projected crossing within {_HORIZON} days on two "
                "consecutive days: alert. Speed still above the warning "
                "threshold. Detector is illustrative, not an iDRAC feature."
            ),
        ),
        "sel": L(
            novice=(
                "iDRAC writes the warning into its logbook. The logbook is "
                "called the System Event Log, and it lives in iDRAC and not "
                "in the server's own operating system, so it can be read "
                "even if the server later stops. The exact words of this "
                "warning are made up for the twin, because the warning "
                "itself is the twin's idea. What Dell does document is the "
                "pair of messages a fan gets when it is already too slow."
            ),
            standard=(
                "A warning goes into the System Event Log, which iDRAC keeps "
                "alongside the Lifecycle Controller log. The wording shown "
                "is illustrative. Dell's documented fan messages are "
                "threshold messages: FAN0000 when speed is below the lower "
                "warning threshold and FAN0001 when it is below the lower "
                "critical one. Neither has fired, because the fan has "
                "crossed neither."
            ),
            expert=(
                "Warning written to the SEL (illustrative text). Dell's "
                "FAN0000 and FAN0001 are threshold events and have not "
                "fired."
            ),
        ),
        "out": L(
            novice=(
                "A warning nobody sees is no use, so iDRAC sends it out. It "
                "can send an email, and it can pass the message to the "
                "monitoring systems the administrators already watch. With "
                "the top licence it also sends a steady stream of its sensor "
                "readings to a collector on the network, and that stream is "
                "what a tool that looks for trends would read. The server "
                "itself is not involved in any of this. It carries on "
                "working."
            ),
            standard=(
                "The alert leaves the box. Dell lists email alerts, SNMP and "
                "remote syslog among iDRAC's alert routes. Telemetry "
                "streaming, which needs the Datacenter licence, pushes "
                "metric reports over Redfish server-sent events, a Redfish "
                "subscription or remote syslog, and that stream is what an "
                "analytics tool would fit a trend to. The management "
                "network port carries all of it; the host's own network is "
                "not used."
            ),
            expert=(
                "Alert out by email, SNMP or remote syslog; telemetry "
                "(Datacenter licence) over Redfish SSE, subscription or "
                "remote syslog. Out-of-band throughout."
            ),
        ),
        "fan-booked": L(
            novice=(
                "Someone reads the alert and books a time to change the fan. "
                "This is the whole point of an early warning. There is time "
                "to order the part, pick a quiet hour and tell the people "
                "who use the server. The visit is set for two days from now, "
                "which is an example figure, and that is still before the "
                "day the line says the fan would fail."
            ),
            standard=(
                "A service window is scheduled two days out (illustrative), "
                "ahead of the projected crossing. The value of the "
                "prediction is that the repair becomes planned work: the "
                "part is on site and the swap happens at a chosen hour "
                "instead of at the moment the bearing gives up."
            ),
            expert=(
                "Service window booked two days out (illustrative), inside "
                "the projected lead."
            ),
        ),
        "fan-wait": L(
            novice=(
                "The fan keeps slowing while everyone waits for the booked "
                "visit. That is expected, and it is why the line was drawn. "
                "The line keeps being redrawn each day with the newest "
                "readings, and it keeps pointing at about the same failure "
                "day. The other five fans still move nearly all the air the "
                "server needs."
            ),
            standard=(
                "Waiting for the window. The fan keeps losing speed along "
                "the fitted curve, and the projected crossing holds steady "
                "as new readings arrive. Airflow is down by a few percent "
                "and the exhaust is a fraction of a degree warmer, both "
                "computed with the R760 thermal twin's airflow and heat "
                "balance."
            ),
            expert=(
                "Window pending. Speed follows the fit; projection stable; "
                "airflow down a few percent."
            ),
        ),
        "fan-swap": L(
            novice=(
                "The worn fan is taken out and a new one goes in. The speed "
                "reading jumps back to the healthy value. The twin throws "
                "away the old fan's readings and starts a fresh record for "
                "the new one, because a line drawn through both fans would "
                "mean nothing. The old fan never reached its failure speed. "
                "The server kept running through all of it."
            ),
            standard=(
                "The fan is replaced in the window. Speed returns to the "
                "healthy value and the detector's history for that slot is "
                "cleared, since the old readings describe a different "
                "bearing. The old fan never crossed the lower critical "
                "threshold, so the hard-failure state was never reached."
            ),
            expert=(
                "Fan swapped; reading back at healthy; slot history reset. "
                "Critical threshold never crossed."
            ),
        ),
        "psu-quiet": L(
            novice=(
                "With the new fan in, attention moves to the power supply. "
                "A power supply turns mains electricity into the low voltage "
                "the server uses, and a little is always lost as heat. This "
                "one has begun to lose slightly more than it used to, by "
                "hundredths of a percent. That is too small to tell apart "
                "from the daily wobble yet, so the twin keeps collecting "
                "readings."
            ),
            standard=(
                "The fan slot is healthy again. The supply's efficiency has "
                "started to drift down as the equivalent series resistance "
                "of its output capacitors rises, but the change is still "
                "inside the deadband of three standard deviations, so those "
                "readings are not used and no line is fitted. The efficiency "
                "sensor and its noise figure are the twin's own."
            ),
            expert=(
                "Fan slot healthy. Supply efficiency drift still inside the "
                "three-sigma deadband; no fit."
            ),
        ),
        "psu-trend": L(
            novice=(
                "Now the power supply's readings have clearly left the "
                "normal wobble. The loss is still tiny, a fraction of one "
                "percent, and nobody would see it by looking at a single "
                "day. Put the last ten days together and the direction is "
                "plain. The twin draws its line and follows it forward. The "
                "day the supply would reach the end of its life is still "
                "more than a week off."
            ),
            standard=(
                "The supply's efficiency has left the deadband and a line is "
                "being fitted. The whole drift to end of life is about a "
                "quarter of a percentage point, so the trend is found in "
                "the average of many readings and not in any one of them. "
                "Ripple and internal temperature rise with the same wear. "
                f"The projected crossing is more than {_HORIZON} days out."
            ),
            expert=(
                "Supply fit live: total drift about a quarter point to end "
                f"of life, crossing beyond {_HORIZON} days. Ripple and "
                "internal temperature rising with ESR."
            ),
        ),
        "would-seize": L(
            novice=(
                "Look at the second chart, the one where nobody drew a line. "
                "Today is the day the old fan stops there. Its bearing "
                "seizes and the fan stands still. The five fans that are "
                "left have to spin faster to move the same air, and they use "
                "more power doing it. That server is still running, but it "
                "has lost its spare cooling and somebody now has an urgent "
                "repair. In this chart the same day passes with nothing to "
                "see."
            ),
            standard=(
                "In the branch with no prediction, this is the day the "
                "bearing seizes. Fan speed falls below the lower critical "
                "threshold, the condition Dell reports as FAN0001. Using the "
                "R760 thermal twin's fan physics, the five survivors need "
                "six fifths of the duty to move the same air, and fan power "
                "rises by the square of that ratio, 1.44 times. The host "
                "stays up. Here, with the fan already replaced, nothing "
                "happens."
            ),
            expert=(
                "Counterfactual: bearing seizes today (FAN0001 condition); "
                "five fans at 6/5 duty, 1.44 times the fan power. This "
                "branch: no event."
            ),
        ),
        "psu-alert": L(
            novice=(
                "The power supply's line now reaches its end-of-life mark "
                "within a week, two days in a row, so the twin raises a "
                "second alarm. This one matters more than the fan. The "
                "server draws more power than one supply can deliver alone, "
                "so it needs both of them. If this supply stopped without "
                "warning, the other would be overloaded and would switch "
                "itself off, and the server would go dark."
            ),
            standard=(
                f"The supply's fitted line reaches the limit inside "
                f"{_HORIZON} days for the second day running: alert. The "
                "stakes are higher than with the fan. This host draws more "
                "than one supply's rating, so the pair is not redundant at "
                "this load, and an unplanned loss of one would overload the "
                "other. The detector and the wear model are illustrative."
            ),
            expert=(
                f"Supply projection inside {_HORIZON} days twice running: "
                "alert. Load exceeds one supply's rating, so the pair is not "
                "redundant here."
            ),
        ),
        "psu-out": L(
            novice=(
                "As with the fan, iDRAC writes the warning into its logbook "
                "and sends it to the people and the monitoring systems that "
                "need to know. The stream of sensor readings carries the "
                "evidence with it, so whoever picks up the alert can look at "
                "the same falling line you see on this page and decide for "
                "themselves how urgent it is."
            ),
            standard=(
                "The warning is written to the System Event Log and sent "
                "out by the configured alert routes, with the telemetry "
                "stream carrying the readings behind it. The log wording "
                "shown is illustrative; this twin's authors found no Dell "
                "document describing a trend-based supply warning in iDRAC."
            ),
            expert=(
                "SEL entry and outbound alert, as for the fan. Wording "
                "illustrative; no documented iDRAC trend warning for "
                "supplies was found."
            ),
        ),
        "psu-booked": L(
            novice=(
                "A second visit is booked, again two days ahead. This one "
                "needs more planning than the fan did. Because the server "
                "needs both power supplies at full work, some of its work "
                "has to be moved elsewhere for a short time before the old "
                "supply is pulled out. An early warning gives the "
                "administrators the time to arrange that. A sudden failure "
                "would not."
            ),
            standard=(
                "A second window is scheduled two days out (illustrative). "
                "It has a precondition the fan swap did not. Dell's "
                "troubleshooting article says one of two supplies in "
                "redundant mode can be removed without shutting the server "
                "down. At this load the pair is not redundant, so the load "
                "has to come down below one supply's rating first."
            ),
            expert=(
                "Second window booked. Precondition: shed load below one "
                "supply's rating before pulling the unit."
            ),
        ),
        "psu-wait": L(
            novice=(
                "The supply keeps drifting while the visit is prepared. Its "
                "output is getting a little less smooth and it runs a little "
                "warmer inside, both for the same reason: a part inside it "
                "is ageing. It still delivers all the power the server asks "
                "for. The line still points at about the same day, which is "
                "after the booked visit."
            ),
            standard=(
                "Waiting for the window. Efficiency keeps falling along the "
                "fit, ripple is climbing toward its limit and the internal "
                "temperature is up several degrees, all from the same "
                "capacitor wear. The supply still carries its share of the "
                "load, and the projected crossing stays after the window."
            ),
            expert=(
                "Window pending. Efficiency, ripple and internal "
                "temperature track the same ESR rise; projection stays past "
                "the window."
            ),
        ),
        "psu-swap": L(
            novice=(
                "The window opens. Some of the server's work is moved away "
                "so that one power supply is enough for a while. The worn "
                "supply is pulled out and a new one is pushed in. Then the "
                "work comes back. The server stayed switched on the whole "
                "time, and the efficiency reading is back at the healthy "
                "value. The old supply never reached the point where it "
                "would have shut down."
            ),
            standard=(
                "In the window the load is drained below one supply's "
                "rating, the worn unit is replaced and the load is "
                "restored. Dell's guidance is to replace one supply at a "
                "time on a powered-on system. Efficiency is back at the "
                "healthy value, the detector's history for the slot is "
                "cleared, and the host never changed power state."
            ),
            expert=(
                "Load shed, supply swapped, load restored. Efficiency back "
                "at healthy; history reset; host power state unchanged."
            ),
        ),
        "renewed": L(
            novice=(
                "Both worn parts are gone and both readings are back inside "
                "their normal wobble. iDRAC goes on taking its readings "
                "every day, as it did before, and the twin goes on checking "
                "them. The second chart is still running toward the day the "
                "old power supply gives out."
            ),
            standard=(
                "Both slots hold new parts and both readings are back "
                "inside the noise band. The detector has fresh histories "
                "and nothing to fit. In the other branch the old supply is "
                "still wearing toward its limit."
            ),
            expert=(
                "Both parts renewed; readings in band; no fit. "
                "Counterfactual supply still degrading."
            ),
        ),
        "would-trip": L(
            novice=(
                "This is the day that matters in the second chart. The old "
                "power supply reaches the end of its life there and shuts "
                "down. The one supply left is asked for more power than it "
                "can give. After about half a minute it protects itself by "
                "switching off, and the server loses power with all its "
                "work. In this chart the same day is ordinary. That "
                "difference is what the early warning bought."
            ),
            standard=(
                "In the branch with no prediction the worn supply shuts "
                "down today. The survivor is asked for the whole load, "
                "which is above 1.05 times its rating, and by the R760 "
                "thermal twin's rule it trips after 30 seconds of sustained "
                "overcurrent. The host goes dark. Here the supply was "
                "replaced days ago and the host is up. The outage is the "
                "counterfactual's alone."
            ),
            expert=(
                "Counterfactual: supply fails, survivor above 1.05 times "
                "rating, trips after 30 s, host off. This branch: host up."
            ),
        ),
        "final": L(
            novice=(
                "Sixty days are over. In this chart two parts wore out and "
                "were changed during planned visits, and the server never "
                "stopped. In the other chart the same two parts wore out in "
                "the same way, on the same days, and nobody was warned: the "
                "fan seized and later the server lost power. The readings "
                "were identical until the repairs. The only thing that "
                "differed was whether somebody drew a line through them. "
                "The line and the wear are a model made for this lesson, "
                "not a description of a Dell feature."
            ),
            standard=(
                "End of the window. Same wear, same noise, two outcomes: "
                "with the trend line, two planned swaps and no hard "
                "failure; without it, a seized fan and then a host outage. "
                "Each alert came before the projected crossing and before "
                "the day the part fails in the other branch. The detector, "
                "the wear curves and the thresholds are illustrative. What "
                "is Dell's is the plumbing: sensor readings, the System "
                "Event Log, alerts and the telemetry stream."
            ),
            expert=(
                "Same wear and noise: two planned swaps and no hard failure "
                "with the trend, a seized fan and a host outage without. "
                "Model illustrative; logs, alerts and telemetry are Dell's."
            ),
        ),
    }


# --- the trace ----------------------------------------------------------------------


def simulate_predictive_failure(seed: int = DEFAULT_SEED) -> list[BringUpState]:
    """Sixty days, one step a day and a few more around each alert. The host
    is powered on every step, and neither part reaches its hard-failure
    state. Each step carries the same day of the no-prediction branch."""
    on: ServerRun = run_server(seed, prediction=True)
    off: ServerRun = run_server(seed, prediction=False)
    text = _prose()
    fa, fs = on.fan.alert_day, on.fan.swap_day
    pa, ps = on.psu.alert_day, on.psu.swap_day
    if fa is None or pa is None or fs is None or ps is None or not fs + 1 < pa:
        # The story is written for a fan alert, a fan swap, a supply alert
        # and a supply swap in that order. A seed that gives another order is
        # refused, not narrated wrongly.
        raise ValueError(f"seed {seed} does not produce the scenario's order of events")
    cf_seize = off.fan.failed_day
    cf_outage = off.outage_day

    states: list[BringUpState] = []

    def add(day, phase, label, key, regions, *, offset=0, cost=1, log=None):
        states.append(
            BringUpState(
                step=len(states),
                phase=phase,
                label=label,
                description=text[key],
                active_regions=regions,
                power_watts=BMC_WATTS,
                progress_percent=round(100 * day / (N_DAYS - 1)),
                elapsed_seconds=day * _DAY_S + _NOON_S + offset * _INTRA_S,
                cycle_cost=cost,
                host_powered=on.days[day].host_powered,
                log_entry=log,
                day=day,
                health=_snapshot(on.days[day]),
                counterfactual=_snapshot(off.days[day]),
            )
        )

    watch = ["soc", "monitor", "sb-i2c"]
    for day in range(N_DAYS):
        rec = on.days[day]
        if day < fa:
            key = "trend" if rec.fan.fit is not None else "quiet"
            what = "a trend, still far out" if key == "trend" else "readings in the noise"
            add(day, "baseline", f"Day {day}: {what}", key, watch)
        elif day == fa:
            fit = on.fan.alert_fit
            add(day, "fan-alert", f"Day {day}: the fan's line reaches the limit within {_HORIZON} days",
                "fan-alert", watch, cost=4)
            add(day, "fan-alert", "Warning written to the System Event Log", "sel",
                ["soc", "monitor", "dram"], offset=1, cost=3,
                log=(f"SEL, illustrative wording: {FAN_NAME} speed trend projects the lower "
                     f"critical threshold on day {fit.projected_day:.1f}, "
                     f"{fit.days_to_limit:.1f} days from now"))
            add(day, "fan-alert", "Alert sent out of band", "out",
                ["soc", "monitor", "nic"], offset=2, cost=3,
                log="Alert sent by the configured routes; telemetry stream carries the readings")
            add(day, "fan-alert", "Service window booked for the fan", "fan-booked",
                ["soc", "nic"], offset=3, cost=3,
                log=f"Service window: replace {FAN_NAME} on day {fs} (illustrative)")
        elif day < fs:
            add(day, "fan-window", f"Day {day}: waiting for the fan's window", "fan-wait", watch)
        elif day == fs:
            add(day, "fan-window", f"Day {day}: fan replaced in the window", "fan-swap",
                watch, cost=4, log=f"{FAN_NAME} replaced; speed back at the healthy value")
        elif day < pa:
            if day == cf_seize:
                add(day, "psu-watch", f"Day {day}: the day the old fan would have seized",
                    "would-seize", watch, cost=4,
                    log=("Other branch only: FAN0001 condition, fan speed below the lower "
                         "critical threshold"))
            else:
                key = "psu-trend" if rec.psu.fit is not None else "psu-quiet"
                what = "the supply's trend, still far out" if key == "psu-trend" else "the supply drifts inside the noise"
                add(day, "psu-watch", f"Day {day}: {what}", key, watch)
        elif day == pa:
            fit = on.psu.alert_fit
            add(day, "psu-alert", f"Day {day}: the supply's line reaches the limit within {_HORIZON} days",
                "psu-alert", watch, cost=4)
            add(day, "psu-alert", "Supply warning logged and sent", "psu-out",
                ["soc", "monitor", "dram", "nic"], offset=1, cost=3,
                log=(f"SEL, illustrative wording: {PSU_NAME} efficiency trend projects end of "
                     f"life on day {fit.projected_day:.1f}, {fit.days_to_limit:.1f} days from now"))
            add(day, "psu-alert", "Service window booked for the supply", "psu-booked",
                ["soc", "nic"], offset=2, cost=3,
                log=f"Service window: shed load, replace {PSU_NAME} on day {ps} (illustrative)")
        elif day < ps:
            add(day, "psu-window", f"Day {day}: waiting for the supply's window", "psu-wait", watch)
        elif day == ps:
            add(day, "psu-window", f"Day {day}: supply replaced in the window", "psu-swap",
                watch, cost=4, log=f"{PSU_NAME} replaced; efficiency back at the healthy value")
        elif day == cf_outage:
            add(day, "renewed", f"Day {day}: the day the server would have gone dark",
                "would-trip", watch, cost=4,
                log="Other branch only: supply shuts down, survivor trips on overcurrent, host off")
        elif day == N_DAYS - 1:
            add(day, "renewed", f"Day {day}: sixty days, two swaps, no failure", "final",
                ["soc", "monitor", "sb-i2c", "nic"], cost=4)
        else:
            add(day, "renewed", f"Day {day}: both parts renewed", "renewed", watch)
    return states
