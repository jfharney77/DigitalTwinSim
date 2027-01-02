"""Scenario headlines for scripts/sensitivity.py: one yes/no claim per line of
narration, for the guided scenarios of every swept app except PhysicsCDU and
PhysicsFabric (whose headlines live in the script itself).

Each headline is a function of the POST /api/simulate response for one guided
scenario (``r["trace"]``, ``r.get("summary")``, ``r.get("log")``, and
``r["_scenario"]``, the request body). Each encodes a qualitative claim the
scenario's level-3 narration or question makes, and each is True at the
baseline. Exact quoted numbers are left to the course pins. Claims the
narration makes but the trace does not show are deliberately absent; they are
listed in DISAGREEMENTS in scripts/sensitivity.py and in the report.

Three groups, each in its own function so their small helpers stay private.
"""

import re  # noqa: F401  (used by group A)

def _group_a():
    """Headline claims, part A: DellPowerEdgeR760Thermal, PhysicsAIFactory,
    PhysicsClient, PhysicsCompute, PhysicsData.

    Each headline is a yes/no function of the POST /api/simulate response for one
    guided scenario, encoding a qualitative claim the scenario's level-3
    narration or question makes. Every one is True at baseline.
    """
    import re


    def _at(trace, t):
        return trace[min(t, len(trace) - 1)]


    def _ev(r, i=0, key="atS"):
        return r["_scenario"]["events"][i][key]


    def _first(trace, pred, key="t"):
        for s in trace:
            if pred(s):
                return s[key]
        return None


    # --- DellPowerEdgeR760Thermal -------------------------------------------------

    def _r760_power_then_fans(r):
        tr, t0 = r["trace"], _ev(r)
        pre = _at(tr, t0 - 1)
        tp = _first(tr[t0:], lambda s: s["dcPowerW"] > pre["dcPowerW"] + 50)
        tf = _first(tr[t0:], lambda s: s["fanRpmPct"] > pre["fanRpmPct"] + 1)
        return tp is not None and tf is not None and tf > tp


    def _r760_temp_then_fans(r):
        tr, t0 = r["trace"], _ev(r)
        pre = _at(tr, t0 - 1)
        tt = _first(tr[t0:], lambda s: s["cpuTempC"] > pre["cpuTempC"] + 1)
        tf = _first(tr[t0:], lambda s: s["fanRpmPct"] > pre["fanRpmPct"] + 1)
        return tt is not None and tf is not None and tf > tt


    def _r760_no_throttle(r):
        return r["summary"]["throttleSeconds"] == 0 and not any(s["cpuThrottling"] for s in r["trace"])


    def _boost_end_logged(r):
        return any("boost" in e["message"].lower() and "not throttling" in e["message"].lower()
                   for e in r["log"])


    R760 = {
        "idle-to-full": [
            ("power steps up before the fans respond",
             _r760_power_then_fans),
            ("CPU temperature rises before fan rpm does",
             _r760_temp_then_fans),
            ("the full load runs without throttling",
             _r760_no_throttle),
        ],
        "fan-feedback": [
            ("CPU power does not move when the inlet warms",
             lambda r: r["trace"][-1]["cpuPowerW"] == _at(r["trace"], _ev(r) - 1)["cpuPowerW"]),
            ("the fans run faster against 40 °C air",
             lambda r: r["trace"][-1]["fanRpmPct"] > _at(r["trace"], _ev(r) - 1)["fanRpmPct"]),
            ("fan power and wall power both rise at constant work",
             lambda r: r["trace"][-1]["fanPowerW"] > _at(r["trace"], _ev(r) - 1)["fanPowerW"]
             and r["trace"][-1]["acPowerW"] > _at(r["trace"], _ev(r) - 1)["acPowerW"]),
            ("the rules panel flags the 40 °C inlet",
             lambda r: any(v["ruleId"] == "inlet-allowable" and v["level"] != "ok" for v in r["validations"])),
        ],
        "kill-a-fan": [
            ("the run never throttles",
             _r760_no_throttle),
            ("the early CPU power step is logged as the boost window ending",
             _boost_end_logged),
            ("five survivors draw more fan power than six did",
             lambda r: r["trace"][-1]["aliveFans"] == 5
             and r["trace"][-1]["fanPowerW"] > _at(r["trace"], _ev(r) - 1)["fanPowerW"]),
            ("CPUs barely notice: settled temperature stays under the throttle line",
             lambda r: r["trace"][-1]["cpuTempC"] < 98 and r["trace"][-1]["poweredOn"]),
        ],
        "350w-problem": [
            ("the fans saturate at 100%",
             lambda r: any(s["fanRpmPct"] >= 100 for s in r["trace"])),
            ("the CPUs throttle during the boost window",
             lambda r: r["summary"]["throttleSeconds"] > 0
             and _first(r["trace"], lambda s: s["cpuThrottling"]) <= 60),
            ("it settles under the 98 °C line with the fans still pinned",
             lambda r: not r["trace"][-1]["cpuThrottling"] and r["trace"][-1]["cpuTempC"] < 98
             and r["trace"][-1]["fanRpmPct"] >= 100),
            ("the validation panel warns about the hot ambient",
             lambda r: any(v["ruleId"] == "ambient" and v["level"] != "ok" for v in r["validations"])),
        ],
        "recirculation": [
            ("the server powers off on inlet air over limit",
             lambda r: r["summary"]["shutdown"] and "inlet" in r["summary"]["shutdownReason"]),
            ("the 30% step is absorbed: still running before 60%",
             lambda r: all(s["poweredOn"] for s in r["trace"][: _ev(r, 1)])),
            ("the power-off comes only after the last (85%) step",
             lambda r: _first(r["trace"], lambda s: not s["poweredOn"]) >= _ev(r, 2)),
        ],
        "psu-sweet-spot": [
            ("DC power stays put when one PSU fails",
             lambda r: abs(r["trace"][-1]["dcPowerW"] - _at(r["trace"], _ev(r) - 1)["dcPowerW"]) < 2),
            ("the survivor's operating point moves toward half load, and its efficiency rises",
             lambda r: r["trace"][-1]["alivePsus"] == 1
             and r["trace"][-1]["psuLoadPct"] > _at(r["trace"], _ev(r) - 1)["psuLoadPct"]
             and r["trace"][-1]["psuEfficiency"] > _at(r["trace"], _ev(r) - 1)["psuEfficiency"]),
            ("so AC power moves (falls) while DC does not",
             lambda r: r["trace"][-1]["acPowerW"] < _at(r["trace"], _ev(r) - 1)["acPowerW"]),
        ],
        "altitude": [
            ("silicon still holds its temperature without throttling",
             lambda r: _r760_no_throttle(r) and r["trace"][-1]["cpuTempC"] < 98),
            ("the validation panel carries the altitude derating warning",
             lambda r: any(v["ruleId"] == "altitude" and v["level"] != "ok" for v in r["validations"])),
        ],
    }


    # --- PhysicsAIFactory ---------------------------------------------------------

    def _aif_ttft(r):
        return _first(r["trace"], lambda s: s["tokensPerS"] > 0, key="tH")


    def _aif_rollbacks(r):
        out = []
        for e in r["log"]:
            m = re.search(r"rolled back ([\d.]+) B", e["message"])
            if m:
                out.append(float(m.group(1)))
        return out


    def _aif_counter_rewinds(r):
        tr = r["trace"]
        for e in r["log"]:
            if "rolled back" in e["message"] and re.search(r"rolled back [\d.]+ B", e["message"]):
                t = e["tH"]
                if t >= 1 and _at(tr, t)["tokensTotalB"] < _at(tr, t - 1)["tokensTotalB"]:
                    return True
        return False


    AIFACTORY = {
        "stand-up": [
            ("no tokens before the training phase",
             lambda r: all(s["tokensPerS"] == 0 for s in r["trace"] if s["phase"] != "train")),
            ("the cost meter charges while tokens are still zero",
             lambda r: _at(r["trace"], _aif_ttft(r) - 1)["costUsdM"] > r["trace"][0]["costUsdM"]),
            ("training starts only after install and bring-up",
             lambda r: {"install", "bringup"} <= {s["phase"] for s in r["trace"] if s["tH"] < _aif_ttft(r)}),
            ("at steady state $/Mtok falls as tokens accumulate",
             lambda r: r["trace"][-1]["usdPerMtok"] < _at(r["trace"], 249)["usdPerMtok"]),
        ],
        "starved-cluster": [
            ("GPUs are not data-idle before the storage degrades",
             lambda r: _at(r["trace"], _ev(r, key="atH") - 1)["gpuIdleDataPct"] == 0),
            ("after it, idle jumps but stays under 75% (the platform had headroom)",
             lambda r: 0 < _at(r["trace"], _ev(r, key="atH") + 1)["gpuIdleDataPct"] < 75),
            ("tokens/s falls by a larger share than facility power",
             lambda r: (lambda a, b: (1 - b["tokensPerS"] / a["tokensPerS"])
                        > (1 - b["facilityMw"] / a["facilityMw"]) > 0)(
                 _at(r["trace"], _ev(r, key="atH") - 1), _at(r["trace"], _ev(r, key="atH") + 50))),
            ("$/Mtok climbs for the rest of the run",
             lambda r: r["trace"][-1]["usdPerMtok"] > _at(r["trace"], _ev(r, key="atH") - 1)["usdPerMtok"]),
        ],
        "checkpoint-goldilocks": [
            ("a failure rewinds the token counter",
             _aif_counter_rewinds),
            ("rollback losses shrink failure by failure",
             lambda r: len(_aif_rollbacks(r)) >= 2
             and all(a > b for a, b in zip(_aif_rollbacks(r), _aif_rollbacks(r)[1:]))),
            ("the validation panel flags the 480 min interval",
             lambda r: any(v["ruleId"] == "checkpoint" and v["level"] != "ok" for v in r["validations"])),
        ],
        "warm-day": [
            ("no capping before the warm day",
             lambda r: not any(s["powerCapped"] for s in r["trace"] if s["tH"] < _ev(r, 0, "atH"))),
            ("the warm day caps GPU clocks",
             lambda r: _at(r["trace"], _ev(r, 0, "atH"))["powerCapped"]),
            ("while capped, facility power sits on the budget and tokens/s dips",
             lambda r: all(abs(s["facilityMw"] - s["mwBudget"]) < 1e-3
                           and s["tokensPerS"] < _at(r["trace"], _ev(r, 0, "atH") - 1)["tokensPerS"]
                           for s in r["trace"] if s["powerCapped"])),
            ("the cap releases once the weather breaks",
             lambda r: not any(s["powerCapped"] for s in r["trace"] if s["tH"] >= _ev(r, 1, "atH"))),
        ],
    }


    # --- PhysicsClient ------------------------------------------------------------

    CLIENT = {
        "benchmark-lie": [
            ("fps at minute 1 beats fps at minute 15",
             lambda r: r["summary"]["fpsMinute1"] > r["summary"]["fpsMinute15"]),
            ("the shared budget arbitrates between CPU and GPU",
             lambda r: any(s["plState"] == "budget-limited" for s in r["trace"])),
        ],
        "on-lap": [
            ("the skin governor engages only after the move on-lap",
             lambda r: (lambda t: t is not None and t > _ev(r))(
                 _first(r["trace"], lambda s: s["plState"] == "skin-limited"))),
            ("fans ramp before the skin governor steps in",
             lambda r: (lambda ts: max(s["fanRpmPct"] for s in r["trace"][_ev(r):ts])
                        > _at(r["trace"], _ev(r) - 1)["fanRpmPct"])(
                 _first(r["trace"], lambda s: s["plState"] == "skin-limited"))),
            ("FPS sags on the lap",
             lambda r: r["trace"][-1]["fpsProxy"] < _at(r["trace"], _ev(r) - 1)["fpsProxy"]),
        ],
        "quiet-cost": [
            ("quiet mode lowers the noise",
             lambda r: r["trace"][-1]["noiseDba"] < _at(r["trace"], _ev(r) - 1)["noiseDba"]),
            ("and costs GPU watts and FPS",
             lambda r: r["trace"][-1]["gpuPowerW"] < _at(r["trace"], _ev(r) - 1)["gpuPowerW"]
             and r["trace"][-1]["fpsProxy"] < _at(r["trace"], _ev(r) - 1)["fpsProxy"]),
        ],
        "undersized-charger": [
            ("the pack discharges while the charger is plugged in",
             lambda r: any(s["acInputW"] > 0 and s["batteryDischargeW"] > 0 for s in r["trace"])),
            ("the battery ends lower than it started",
             lambda r: r["trace"][-1]["batteryPct"] < r["trace"][0]["batteryPct"]),
        ],
        "three-engines": [
            ("system tok/J is below engine tok/J on every leg",
             lambda r: all(s["systemTokensPerJoule"] < s["tokensPerJoule"]
                           for s in r["trace"] if s["tokensPerS"] > 0)),
            ("the NPU leads tok/J on engine watts",
             lambda r: (lambda c, g, n: n["tokensPerJoule"] > g["tokensPerJoule"]
                        and n["tokensPerJoule"] > c["tokensPerJoule"])(
                 _at(r["trace"], _ev(r, 0) - 1), _at(r["trace"], _ev(r, 1) - 1), r["trace"][-1])),
            ("counted on system watts the NPU lead shrinks but survives",
             lambda r: (lambda g, n: 1 < n["systemTokensPerJoule"] / g["systemTokensPerJoule"]
                        < n["tokensPerJoule"] / g["tokensPerJoule"])(
                 _at(r["trace"], _ev(r, 1) - 1), r["trace"][-1])),
        ],
        "render-on-battery": [
            ("the trace ends in the low-battery power-off",
             lambda r: r["summary"]["shutdown"] and "battery" in r["summary"]["shutdownReason"]),
            ("the pack is gone long before 8 hours",
             lambda r: _first(r["trace"], lambda s: not s["poweredOn"]) < 8 * 3600),
        ],
        "meeting-room": [
            ("the GPU leg opens with a louder burst than it settles to",
             lambda r: max(s["noiseDba"] for s in r["trace"][:60]) > _at(r["trace"], _ev(r) - 1)["noiseDba"]),
            ("the NPU leg draws less and is quieter",
             lambda r: r["trace"][-1]["systemPowerW"] < _at(r["trace"], _ev(r) - 1)["systemPowerW"]
             and r["trace"][-1]["noiseDba"] < _at(r["trace"], _ev(r) - 1)["noiseDba"]),
            ("on the NPU the fans fall to their floor",
             lambda r: r["trace"][-1]["fanRpmPct"] <= min(s["fanRpmPct"] for s in r["trace"] if s["poweredOn"])),
            ("and tokens/s is lower than on the GPU",
             lambda r: 0 < r["trace"][-1]["tokensPerS"] < _at(r["trace"], _ev(r) - 1)["tokensPerS"]),
        ],
    }


    # --- PhysicsCompute -----------------------------------------------------------

    def _pauses(r):
        return sum(1 for e in r["_scenario"]["events"]
                   if e["action"] == "set-workload" and e["workload"]["gpuPct"] == 0)


    def _full_ranges(r):
        return [c["rangeK"] for c in r["fatigue"][0]["cycles"] if c["weight"] == 1.0]


    COMPUTE = {
        "positional": [
            ("hottest and coolest GPUs diverge",
             lambda r: r["trace"][-1]["gpuTempHotC"] > r["trace"][-1]["gpuTempCoolC"]),
            ("throttling starts with one position, not all at once",
             lambda r: _first(r["trace"], lambda s: s["gpusThrottled"] > 0, key="gpusThrottled") == 1),
            ("the fan wall climbs to its ceiling",
             lambda r: any(s["fanRpmPct"] >= 100 for s in r["trace"])),
        ],
        "power-plant": [
            ("idle GPUs still draw power",
             lambda r: _at(r["trace"], _ev(r) - 1)["gpuPowerW"] > 0),
            ("DC power steps up at once when training lands",
             lambda r: _at(r["trace"], _ev(r))["dcPowerW"] > 3 * _at(r["trace"], _ev(r) - 1)["dcPowerW"]),
            ("and climbs further as the fans reach full speed",
             lambda r: r["trace"][-1]["dcPowerW"] > _at(r["trace"], _ev(r))["dcPowerW"]
             and r["trace"][-1]["fanRpmPct"] >= 100),
            ("the NIC bank draws the same at idle and under load",
             lambda r: len({s["nicPowerW"] for s in r["trace"]}) == 1 and r["trace"][0]["nicPowerW"] > 0),
        ],
        "starved": [
            ("tokens/s falls by a larger share than DC power",
             lambda r: (lambda a, b: (1 - b["tokensPerS"] / a["tokensPerS"])
                        > (1 - b["dcPowerW"] / a["dcPowerW"]) > 0)(
                 _at(r["trace"], _ev(r) - 1), r["trace"][-1])),
            ("the GPU-hours-wasted ledger starts at the starvation and keeps growing",
             lambda r: _at(r["trace"], _ev(r) - 1)["gpuHoursWasted"] == 0
             and r["trace"][-1]["gpuHoursWasted"] > _at(r["trace"], _ev(r) + 60)["gpuHoursWasted"] > 0),
        ],
        "air-vs-liquid": [
            ("most of the heat leaves in the liquid loop",
             lambda r: r["trace"][-1]["liquidWatts"] > r["trace"][-1]["airWatts"]),
            ("the measured return rise lags the settled ΔT, then catches up",
             lambda r: (lambda d: _at(r["trace"], 60)["coolantReturnC"] - _at(r["trace"], 60)["coolantSupplyC"] < 0.9 * d
                        and r["trace"][-1]["coolantReturnC"] - r["trace"][-1]["coolantSupplyC"] > 0.95 * d)(
                 r["trace"][-1]["coolantDeltaTC"])),
            ("cooling overhead stays below the ~5% of the H100 air build",
             lambda r: r["trace"][-1]["coolingOverheadPct"] < 5),
        ],
        "slowest-sets-the-step": [
            ("before steering the job runs below the mean of the GPUs' own rates",
             lambda r: _at(r["trace"], _ev(r) - 1)["paceSync"] < _at(r["trace"], _ev(r) - 1)["paceIndependent"]),
            ("the front GPUs busy-wait at the barrier",
             lambda r: _at(r["trace"], _ev(r) - 1)["barrierWaitW"] > 0),
            ("steering holds tokens/s",
             lambda r: abs(r["trace"][-1]["tokensPerS"] - _at(r["trace"], _ev(r) - 1)["tokensPerS"]) < 0.5),
            ("and DC power falls",
             lambda r: r["trace"][-1]["dcPowerW"] < _at(r["trace"], _ev(r) - 1)["dcPowerW"]),
        ],
        "jitter-grows-with-gpus": [
            ("nothing is throttled",
             lambda r: all(s["gpusThrottled"] == 0 for s in r["trace"]) and r["summary"]["throttleSeconds"] == 0),
            ("yet the rack runs below its jitter-free pace",
             lambda r: r["trace"][-1]["paceSync"] < 1 and r["summary"]["stragglerLossPct"] > 0),
            ("and the barrier wait shows up as watts",
             lambda r: r["trace"][-1]["barrierWaitW"] > 0),
        ],
        "checkpoint-every-10-min": [
            ("rainflow finds one full cycle per checkpoint",
             lambda r: round(r["fatigue"][0]["fullCycles"]) == _pauses(r)),
            ("each pause is a large swing that wears the solder",
             lambda r: r["fatigue"][0]["maxRangeK"] > 20 and r["summary"]["wearRefCyclesPerDay"] > 0),
        ],
        "checkpoint-every-30-min": [
            ("rainflow finds one full cycle per checkpoint",
             lambda r: round(r["fatigue"][0]["fullCycles"]) == _pauses(r)),
            ("every cycle is the same swing",
             lambda r: len(_full_ranges(r)) >= 2 and max(_full_ranges(r)) - min(_full_ranges(r)) < 0.5),
        ],
        "populate": [
            ("the shelf rule errors at once",
             lambda r: any(v["ruleId"] == "shelf" and v["level"] == "error" for v in r["validations"])),
            ("sustained overcurrent trips the shelves mid-run",
             lambda r: r["summary"]["shutdown"] and "overcurrent" in r["summary"]["shutdownReason"]
             and 0 < _first(r["trace"], lambda s: not s["poweredOn"]) < len(r["trace"]) - 1),
        ],
        "warm-water": [
            ("ΔT hardly moves with the supply excursion",
             lambda r: abs(r["trace"][-1]["coolantDeltaTC"] - _at(r["trace"], _ev(r) - 1)["coolantDeltaTC"]) < 0.1),
            ("the return translates upward",
             lambda r: r["trace"][-1]["coolantReturnC"] > _at(r["trace"], _ev(r) - 1)["coolantReturnC"]),
            ("but stays under the 65 °C throttle line, nothing throttles",
             lambda r: max(s["coolantReturnC"] for s in r["trace"]) < 65
             and r["summary"]["throttleSeconds"] == 0),
        ],
        "pump-down": [
            ("a quarter of the flow roughly quadruples ΔT",
             lambda r: 3.5 < _at(r["trace"], _ev(r) + 1)["coolantDeltaTC"] / _at(r["trace"], _ev(r) - 1)["coolantDeltaTC"] < 4.5),
            ("the return crosses the 65 °C throttle line",
             lambda r: max(s["coolantReturnC"] for s in r["trace"]) > 65),
            ("protection steps every tray down together",
             lambda r: _first(r["trace"], lambda s: s["gpusThrottled"] > 0, key="gpusThrottled")
             == max(s["gpusThrottled"] for s in r["trace"])),
            ("it stays under the 75 °C trip, running at partial performance",
             lambda r: max(s["coolantReturnC"] for s in r["trace"]) < 75 and not r["summary"]["shutdown"]
             and 0 < r["trace"][-1]["effectiveGpuUtilPct"] < 100),
        ],
    }


    # --- PhysicsData --------------------------------------------------------------

    def _flag_order(r):
        out = []
        for e in r["log"]:
            m = re.search(r"Anomaly flagged: '(\w[\w-]*)'", e["message"])
            if m:
                out.append(m.group(1))
        return out


    DATA = {
        "find-the-bottleneck": [
            ("before the fix, process sets the pace, lag grows and GPUs sit partly idle",
             lambda r: (lambda a: a["limiter"] == "process" and a["gpuIdleDueToDataPct"] > 0
                        and a["freshnessLagH"] > r["trace"][0]["freshnessLagH"])(_at(r["trace"], _ev(r, key="atH") - 1))),
            ("the validation panel warned about starvation",
             lambda r: any(v["ruleId"] == "starvation" and v["level"] != "ok" for v in r["validations"])),
            ("while the backlog drains, index binds and idle falls to 0",
             lambda r: (lambda s: s["limiter"] == "index" and s["gpuIdleDueToDataPct"] == 0)(_at(r["trace"], _ev(r, key="atH") + 1))),
            ("at the end arrival limits, index is still the slowest stage, and idle settles lower than it opened",
             lambda r: (lambda e: e["limiter"] == "arrival" and e["bottleneck"] == "index"
                        and 0 < e["gpuIdleDueToDataPct"] < r["trace"][0]["gpuIdleDueToDataPct"])(r["trace"][-1])),
        ],
        "kv-trick": [
            ("session capacity rises at the toggle",
             lambda r: r["trace"][-1]["sessionsCapacity"] > _at(r["trace"], _ev(r, key="atH") - 1)["sessionsCapacity"]),
            ("active long-context sessions jump",
             lambda r: r["trace"][-1]["sessionsActive"] > _at(r["trace"], _ev(r, key="atH") - 1)["sessionsActive"]),
            ("the per-token latency tax appears only after the toggle",
             lambda r: _at(r["trace"], _ev(r, key="atH") - 1)["tokenLatencyTaxPct"] == 0
             and r["trace"][-1]["tokenLatencyTaxPct"] > 0),
        ],
        "stale-data": [
            ("freshness lag climbs without bound",
             lambda r: all(b["freshnessLagH"] >= a["freshnessLagH"] for a, b in zip(r["trace"], r["trace"][1:]))
             and r["trace"][-1]["freshnessLagH"] > r["trace"][0]["freshnessLagH"]),
            ("served data stays plentiful: the GPUs never idle for data",
             lambda r: all(s["gpuIdleDueToDataPct"] == 0 for s in r["trace"])),
            ("and nothing raises an error",
             lambda r: all(e["severity"] == "info" for e in r["log"])),
        ],
        "tune-the-detector": [
            ("the three issues are flagged in the order they were injected",
             lambda r: _flag_order(r) == ["capacity", "gray", "fan"]),
            ("noise excursions add false positives",
             lambda r: r["trace"][-1]["falsePositivesCum"] > 0 and r["summary"]["precisionPct"] < 100),
        ],
        "days-to-full": [
            ("the expansion averts the outage",
             lambda r: r["summary"]["capacityOutage"] is False),
            ("the forecast reads a finite days-to-full before the expansion",
             lambda r: _at(r["trace"], _ev(r, 1, "atH") - 1)["daysToFullForecast"] < 999),
            ("the forecast error settles as the window fills with the new slope",
             lambda r: _at(r["trace"], _ev(r, 1, "atH") - 1)["forecastErrorDays"]
             < _at(r["trace"], _ev(r, 0, "atH") + 12)["forecastErrorDays"]),
        ],
        "green-but-sick": [
            ("device status stays all green for the whole trace",
             lambda r: all(s["deviceStatusAllGreen"] for s in r["trace"])),
            ("the anomaly feed catches the gray failure after onset",
             lambda r: "gray" in _flag_order(r) and r["trace"][-1]["truePositivesCum"] >= 1
             and _first(r["trace"], lambda s: s["truePositivesCum"] > 0, key="tH") > _ev(r, key="atH")),
        ],
    }


    HEADLINES_PART = {
        "DellPowerEdgeR760Thermal": R760,
        "PhysicsAIFactory": AIFACTORY,
        "PhysicsClient": CLIENT,
        "PhysicsCompute": COMPUTE,
        "PhysicsData": DATA,
    }

    return HEADLINES_PART

def _group_b():
    """Headline claims for PhysicsDataDomain, PhysicsDisplay, PhysicsFleet,
    PhysicsLifecycle and PhysicsME5 guided scenarios (DCI-050, part b).

    Each headline is a qualitative claim the scenario's level-3 narration makes,
    checked against the response of POST /api/simulate. Exact numbers are left to
    the course pins.
    """


    def _at(trace, t):
        return trace[min(t, len(trace) - 1)]


    # --- small helpers -----------------------------------------------------------

    def _ev(r, i, key):
        """Time of the i-th event in the request (atS / atDay / atD / atMin)."""
        return r["_scenario"]["events"][i][key]


    def _by_t(r, minute):
        """ME5: the tick whose t (minutes) is the first at or after `minute`."""
        for s in r["trace"]:
            if s["t"] >= minute:
                return s
        return r["trace"][-1]


    def _me5_after(r, minute):
        return [s for s in r["trace"] if s["t"] >= minute]


    def _me5_before(r, minute):
        return [s for s in r["trace"] if s["t"] < minute]


    def _first_rebuild_done_idx(r):
        """second-failure: index of the tick where the rebuild target first changes
        from the spare to another slot (the first rebuild completed)."""
        tr = r["trace"]
        first = None
        for i, s in enumerate(tr):
            tgt = s.get("rebuildTarget")
            if tgt is None:
                continue
            if first is None:
                first = tgt
            elif tgt != first:
                return i
        return None


    def _wave_days(r):
        """Fleet: lengths of each run of consecutive days with updating=True."""
        runs, n = [], 0
        for s in r["trace"]:
            if s["updating"]:
                n += 1
            elif n:
                runs.append(n)
                n = 0
        if n:
            runs.append(n)
        return runs


    def _deployed_sites(r):
        return sum(e["value"] for e in r["_scenario"]["events"] if e["action"] == "deploy-sites")


    HEADLINES_PART = {
        # ------------------------------------------------------------------ DataDomain
        "PhysicsDataDomain": {
            "thirty-fulls": [
                ("the final store is under 2x the first backup's footprint",
                 lambda r: r["summary"]["finalPhysicalTb"] < 2 * r["trace"][1]["physicalTb"]),
                ("each later full adds only a small slice of the first one's footprint",
                 lambda r: max(s["todaysNovelPhysicalTb"] for s in r["trace"][2:])
                 < 0.1 * r["trace"][1]["physicalTb"]),
                ("the dedupe ratio climbs with every retained generation",
                 lambda r: all(b["dedupeRatio"] > a["dedupeRatio"]
                               for a, b in zip(r["trace"][1:], r["trace"][2:]))),
            ],
            "encrypted-source": [
                ("before encryption each night stores a small fraction of the backup",
                 lambda r: _at(r["trace"], _ev(r, 0, "atDay") - 1)["todaysNovelPhysicalTb"]
                 < 0.1 * _at(r["trace"], _ev(r, 0, "atDay") - 1)["todaysLogicalTb"]),
                ("after encryption every night stores the whole backup (no dedupe, no compression)",
                 lambda r: all(s["todaysNovelPhysicalTb"] >= s["todaysLogicalTb"]
                               for s in r["trace"][_ev(r, 0, "atDay"):] if s["todaysLogicalTb"] > 0)),
                ("the store fills mid-simulation, after encryption starts",
                 lambda r: _ev(r, 0, "atDay") < r["summary"]["capacityFullDay"] <= r["_scenario"]["durationDays"]),
            ],
            "entropy-alarm": [
                ("the entropy alarm fires almost immediately after the attack starts",
                 lambda r: 0 <= r["summary"]["alarmDay"] - _ev(r, 0, "atDay") <= 1),
                ("capacity is slower: the capacity notice comes after the entropy alarm",
                 lambda r: r["summary"]["capacityNoticeDay"] > r["summary"]["alarmDay"] >= 0),
                ("after the halt daily novel data falls below the pre-attack baseline",
                 lambda r: all(s["todaysNovelPhysicalTb"] < _at(r["trace"], _ev(r, 0, "atDay") - 1)["todaysNovelPhysicalTb"]
                               for s in r["trace"][_ev(r, 1, "atDay"):])),
                ("the ratio recovers after the halt",
                 lambda r: r["trace"][-1]["dedupeRatio"] > _at(r["trace"], _ev(r, 1, "atDay"))["dedupeRatio"]),
            ],
            "index-knee": [
                ("cache misses per duplicate chunk rise from day 2 to day 60",
                 lambda r: _at(r["trace"], 60)["lpcMissRate"] > _at(r["trace"], 2)["lpcMissRate"]),
                ("the Summary Vector thins and its false-positive rate climbs",
                 lambda r: _at(r["trace"], 60)["filterBitsPerChunk"] < _at(r["trace"], 2)["filterBitsPerChunk"]
                 and _at(r["trace"], 60)["filterFpr"] > _at(r["trace"], 2)["filterFpr"]),
                ("the disk ceiling falls and the nightly ingest time grows",
                 lambda r: _at(r["trace"], 60)["diskCeilingGbps"] < _at(r["trace"], 2)["diskCeilingGbps"]
                 and _at(r["trace"], 60)["backupWindowHours"] > _at(r["trace"], 2)["backupWindowHours"]),
            ],
            "retention-dial": [
                ("the ratio rises through the retention window",
                 lambda r: _at(r["trace"], r["_scenario"]["schedule"]["retentionDays"])["dedupeRatio"]
                 > _at(r["trace"], 30)["dedupeRatio"]),
                ("after the window fills the ratio never improves again",
                 lambda r: max(s["dedupeRatio"] for s in r["trace"][r["_scenario"]["schedule"]["retentionDays"]:])
                 <= _at(r["trace"], r["_scenario"]["schedule"]["retentionDays"])["dedupeRatio"] + 0.01),
                ("GC reclaims nothing until generation 1 expires, then reclaims",
                 lambda r: all(s["gcReclaimedTb"] == 0 for s in r["trace"][:r["_scenario"]["schedule"]["retentionDays"] + 1])
                 and any(s["gcReclaimedTb"] > 0 for s in r["trace"][r["_scenario"]["schedule"]["retentionDays"] + 1:])),
            ],
            "licence-bump": [
                ("the store crosses 85% of the licence before the key arrives",
                 lambda r: _at(r["trace"], _ev(r, 0, "atDay") - 1)["capacityUsedPct"] >= 85),
                ("the key drops the used share with no hardware change",
                 lambda r: _at(r["trace"], _ev(r, 0, "atDay"))["capacityUsedPct"]
                 < _at(r["trace"], _ev(r, 0, "atDay") - 1)["capacityUsedPct"]
                 and len({s["installedCeilingTbu"] for s in r["trace"]}) == 1),
                ("the store never fills",
                 lambda r: r["summary"]["capacityFullDay"] == -1),
            ],
            "installed-ceiling": [
                ("the log warns about the installed ceiling before the shelf is ordered",
                 lambda r: any(e["day"] < _ev(r, 0, "atDay") and "shelf must arrive" in e["message"] for e in r["log"])),
                ("the store fills at the licence before the shelf arrives",
                 lambda r: _ev(r, 0, "atDay") < r["summary"]["capacityFullDay"]
                 < _ev(r, 0, "atDay") + r["_scenario"]["events"][0]["value"]),
                ("the shelf raises the installed ceiling",
                 lambda r: _at(r["trace"], _ev(r, 1, "atDay"))["installedCeilingTbu"]
                 > _at(r["trace"], _ev(r, 1, "atDay") - 1)["installedCeilingTbu"]),
                ("the ingest time drops the day the shelf arrives",
                 lambda r: _at(r["trace"], _ev(r, 1, "atDay"))["backupWindowHours"]
                 < _at(r["trace"], _ev(r, 1, "atDay") - 1)["backupWindowHours"]),
            ],
        },
        # ------------------------------------------------------------------ Display
        "PhysicsDisplay": {
            "dark-mode": [
                ("the lit fraction falls when the content goes dark",
                 lambda r: _at(r["trace"], _ev(r, 0, "atS"))["litFraction"]
                 < _at(r["trace"], _ev(r, 0, "atS") - 1)["litFraction"]),
                ("the backlight watts follow it down",
                 lambda r: _at(r["trace"], _ev(r, 0, "atS"))["backlightW"]
                 < _at(r["trace"], _ev(r, 0, "atS") - 1)["backlightW"]),
            ],
            "brightness-bill": [
                ("each brightness step raises the power",
                 lambda r: _at(r["trace"], _ev(r, 0, "atS") - 1)["acPowerW"]
                 < _at(r["trace"], _ev(r, 1, "atS") - 1)["acPowerW"]
                 < r["trace"][-1]["acPowerW"]),
                ("backlight watts scale linearly with the slider",
                 lambda r: (lambda a, b, c: abs(a / 25 - c / 100) <= 0.01 * c / 100
                            and abs(b / 50 - c / 100) <= 0.01 * c / 100)(
                     r["trace"][0]["backlightW"],
                     _at(r["trace"], _ev(r, 0, "atS"))["backlightW"],
                     r["trace"][-1]["backlightW"])),
                ("the electronics floor stays put",
                 lambda r: len({s["electronicsW"] for s in r["trace"]}) == 1),
            ],
            "hdr-burst": [
                ("the lit fraction drops on HDR content",
                 lambda r: _at(r["trace"], _ev(r, 0, "atS"))["litFraction"]
                 < _at(r["trace"], _ev(r, 0, "atS") - 1)["litFraction"]),
                ("the HDR peak still exceeds the SDR bright-field peak",
                 lambda r: max(s["acPowerW"] for s in r["trace"][_ev(r, 0, "atS"):])
                 > max(s["acPowerW"] for s in r["trace"][:_ev(r, 0, "atS")])),
            ],
            "hub-meter": [
                ("wall power jumps by more than the 90 W delivered",
                 lambda r: _at(r["trace"], _ev(r, 0, "atS"))["acPowerW"]
                 - _at(r["trace"], _ev(r, 0, "atS") - 1)["acPowerW"] > r["_scenario"]["events"][0]["value"]),
                ("most of the jump leaves over the cable, not as heat",
                 lambda r: (_at(r["trace"], _ev(r, 0, "atS"))["heatW"] - _at(r["trace"], _ev(r, 0, "atS") - 1)["heatW"])
                 < 0.5 * (_at(r["trace"], _ev(r, 0, "atS"))["acPowerW"] - _at(r["trace"], _ev(r, 0, "atS") - 1)["acPowerW"])),
                ("the panel's own budget never changes",
                 lambda r: len({round(s["backlightW"] + s["electronicsW"], 6) for s in r["trace"]}) == 1),
            ],
            "embodied-surprise": [
                ("at 16 h/day the use phase overtakes the embodied share",
                 lambda r: r["summary"]["carbon"]["usePct"] > r["summary"]["carbon"]["embodiedPct"]),
            ],
        },
        # ------------------------------------------------------------------ Fleet
        "PhysicsFleet": {
            "rolling-upgrade": [
                ("automated patching costs zero outage minutes",
                 lambda r: r["summary"]["outageMinutes"] == 0),
                ("the updating flag shows a rolling window of a few days per release",
                 lambda r: len(_wave_days(r)) >= 3 and all(n <= 7 for n in _wave_days(r)[:-1])),
                ("version currency is back at 100% after each wave",
                 lambda r: r["summary"]["finalVersionCurrentPct"] == 100
                 and all(s["versionCurrentPct"] == 100 for s in r["trace"] if not s["updating"])),
            ],
            "three-node-trap": [
                ("the validation panel warns before the run",
                 lambda r: any(v["ruleId"] == "three-node" and v["level"] == "warning" for v in r["validations"])),
                ("HA restarts the VMs with a short outage",
                 lambda r: 0 < r["summary"]["outageMinutes"] < 60),
                ("exposure stays up for the whole repair, then closes",
                 lambda r: all(s["exposure"] for s in r["trace"] if s["nodesHealthy"] < r["_scenario"]["config"]["nodesPerSite"])
                 and r["summary"]["exposureDays"] > 1 and not r["trace"][-1]["exposure"]),
            ],
            "catalog-vs-artisanal": [
                ("each catalog deploy is charged far less than a hand-built one (16 h)",
                 lambda r: r["summary"]["workloadsDeployed"] > 0
                 and r["summary"]["deployHours"] / r["summary"]["workloadsDeployed"] < 16),
                ("the patch wave is only part of the monthly admin rate",
                 lambda r: _at(r["trace"], 31)["adminHoursPerMonth"] > _at(r["trace"], 30)["adminHoursToday"]),
            ],
            "spiky-demand": [
                ("on spiky demand as-a-service costs less per VM-hour than owning",
                 lambda r: r["summary"]["meanCostPerVmHourAsvc"] < r["summary"]["meanCostPerVmHourCapex"]),
            ],
            "roll-out-500": [
                ("admin hours never exceed the 16 h/day budget",
                 lambda r: all(s["adminHoursToday"] <= 16 for s in r["trace"])),
                ("even a zero-touch wave queues past its first day",
                 lambda r: any(_at(r["trace"], e["atD"] + 1)["adminHoursToday"] > 0
                               for e in r["_scenario"]["events"] if e["action"] == "deploy-sites")),
            ],
            "disconnected": [
                ("drift accumulates while the WAN is down",
                 lambda r: max(s["driftCount"] for s in r["trace"][_ev(r, 0, "atD"):_ev(r, 0, "atD") + int(r["_scenario"]["events"][0]["value"]) + 1]) > 0),
                ("reconciliation drains drift back to zero",
                 lambda r: r["trace"][-1]["driftCount"] == 0
                 and _at(r["trace"], _ev(r, 0, "atD") + int(r["_scenario"]["events"][0]["value"]) + 3)["driftCount"] == 0),
                ("workloads keep running: the WAN outage adds no outage minutes",
                 lambda r: _at(r["trace"], _ev(r, 0, "atD") + int(r["_scenario"]["events"][0]["value"]))["outageMinutesCum"]
                 == _at(r["trace"], _ev(r, 0, "atD"))["outageMinutesCum"]),
                ("2-node HA absorbs the fault without a truck roll",
                 lambda r: r["summary"]["faults"] > 0 and r["summary"]["truckRolls"] == 0),
            ],
            "failed-in-test": [
                ("the gated bad change at day 20 costs no outage minutes",
                 lambda r: _at(r["trace"], _ev(r, 1, "atD") - 1)["outageMinutesCum"] == 0
                 and any(e["tD"] == _ev(r, 0, "atD") and "CAUGHT IN TEST" in e["message"] for e in r["log"])),
            ],
        },
        # ------------------------------------------------------------------ Lifecycle
        "PhysicsLifecycle": {
            "hundred-sites": [
                ("Blocks deploys with no mismatch events",
                 lambda r: r["summary"]["mismatchEvents"] == 0),
                ("Blocks integration costs less than the DIY 10 h per site",
                 lambda r: 0 < r["summary"]["integrationHours"] < 10 * _deployed_sites(r)),
            ],
            "heatwave": [
                ("standard-temp sites go dark in the heatwave and coverage dips",
                 lambda r: r["summary"]["minCoveragePct"] < 100
                 and _at(r["trace"], _ev(r, 0, "atD"))["sitesUp"] < r["trace"][0]["sitesUp"]),
                ("a minority of sites is lost, not the fleet",
                 lambda r: r["summary"]["minCoveragePct"] > 50),
                ("every site is back on air after repair",
                 lambda r: r["trace"][-1]["sitesUp"] == r["trace"][0]["sitesUp"]),
            ],
            "friday-patch": [
                ("Blocks with N+1 spares updates with zero coverage loss",
                 lambda r: r["summary"]["minCoveragePct"] == 100 and r["summary"]["availabilityPct"] == 100),
                ("the update rolls in days, inside a week",
                 lambda r: 0 < sum(1 for s in r["trace"] if s["updating"]) < 7),
            ],
            "sealed-vs-serviceable": [
                ("the serviceable design resolves every event as a part: one device",
                 lambda r: r["summary"]["devicesConsumed"] == 1),
                ("it gets a second life",
                 lambda r: r["summary"]["gotSecondLife"] is True),
                ("the ledger closes: total equals embodied plus use",
                 lambda r: all(abs(s["totalCarbonKg"] - s["embodiedKgCum"] - s["useKgCum"]) <= 0.15 for s in r["trace"])),
            ],
            "grid-matters": [
                ("on the coal grid the use phase starts below embodied and crosses it within the run",
                 lambda r: r["trace"][0]["useKgCum"] < r["trace"][0]["embodiedKgCum"]
                 and r["trace"][-1]["useKgCum"] > r["trace"][-1]["embodiedKgCum"]),
            ],
            "battery-year": [
                ("the sealed battery wear adds a whole device",
                 lambda r: _at(r["trace"], 1278)["devicesConsumed"] > _at(r["trace"], 1277)["devicesConsumed"]),
                ("and pays the embodied carbon again",
                 lambda r: _at(r["trace"], 1278)["embodiedKgCum"] - _at(r["trace"], 1277)["embodiedKgCum"]
                 >= 0.5 * r["trace"][0]["embodiedKgCum"]),
                ("the TCO line rises with it",
                 lambda r: _at(r["trace"], 1278)["tcoUsd"] > _at(r["trace"], 1277)["tcoUsd"]),
            ],
            "keep-or-replace": [
                ("on the coal grid at 200 kWh the break-even saving is below 1",
                 lambda r: r["summary"]["breakevenSaving"] < 1),
                ("so a replacement can pay back",
                 lambda r: r["summary"]["replacement"]["canPayBack"] is True),
            ],
        },
        # ------------------------------------------------------------------ ME5
        "PhysicsME5": {
            "write-penalty": [
                ("on RAID 10 each host write becomes 2 disk I/Os",
                 lambda r: all(abs(s["backendDiskKiops"] - 2 * s["servedWriteKiops"]) <= 0.02 for s in r["trace"])),
                ("the pure-write load works the drives flat out",
                 lambda r: all(s["saturated"] for s in r["trace"])),
            ],
            "rebuild-20tb": [
                ("the rebuild window is measured in days",
                 lambda r: r["summary"]["rebuildHoursTotal"] > 24),
                ("RAID 6 keeps the exposure index low through the window",
                 lambda r: max(s["riskIndex"] for s in r["trace"]) < 50),
                ("no data is lost",
                 lambda r: r["summary"]["dataLost"] is False and all(s["online"] for s in r["trace"])),
            ],
            "mirror-rebuild": [
                ("a mirror rebuild reads exactly one drive",
                 lambda r: any(s["rebuilding"] for s in r["trace"])
                 and all(len(s["rebuildReads"]) == 1 for s in r["trace"] if s["rebuilding"])),
                ("and that drive is the lost member's mirror partner",
                 lambda r: all(s["rebuildReads"] == ["drive-%d" % (r["_scenario"]["events"][0]["index"] ^ 1)]
                               for s in r["trace"] if s["rebuilding"])),
            ],
            "second-failure": [
                ("RAID 6 keeps serving through two concurrent losses",
                 lambda r: r["summary"]["dataLost"] is False and all(s["online"] for s in r["trace"])
                 and max(s["drivesFailed"] for s in r["trace"]) == 2),
                ("with both tolerated failures used the index goes to the top of its scale",
                 lambda r: _by_t(r, _ev(r, 1, "atMin"))["riskIndex"] == 100),
                ("the index stays high until the first rebuild completes",
                 lambda r: (lambda i: i is not None
                            and min(s["riskIndex"] for s in r["trace"][int(_ev(r, 1, "atMin") / r["_scenario"]["tickMinutes"]):i])
                            > max(s["riskIndex"] for s in r["trace"][i:]))(_first_rebuild_done_idx(r))),
                ("the second member waits for the fresh drive and queues behind the first rebuild",
                 lambda r: (lambda i: i is not None and r["trace"][i]["t"] > _ev(r, 2, "atMin"))(_first_rebuild_done_idx(r))),
            ],
            "controller-failover": [
                ("service survives the controller loss",
                 lambda r: all(s["online"] for s in r["trace"]) and r["trace"][-1]["controllersAlive"] == 1),
                ("served IOPS holds on spindles",
                 lambda r: all(abs(s["servedKiops"] - _by_t(r, _ev(r, 0, "atMin") - 1)["servedKiops"]) < 1e-9
                               for s in _me5_after(r, _ev(r, 0, "atMin")))),
                ("latency pays a failover cost",
                 lambda r: _by_t(r, _ev(r, 0, "atMin"))["latencyMs"] > _by_t(r, _ev(r, 0, "atMin") - 1)["latencyMs"]),
            ],
            "flash-ceiling": [
                ("with both controllers the doubled load is bound by the drives",
                 lambda r: all(s["diskUtilPct"] >= 99.9 for s in r["trace"]
                               if _ev(r, 0, "atMin") <= s["t"] < _ev(r, 1, "atMin"))),
                ("after a controller fails served IOPS falls",
                 lambda r: _by_t(r, _ev(r, 1, "atMin"))["servedKiops"] < _by_t(r, _ev(r, 1, "atMin") - 1)["servedKiops"]),
                ("and the array flattens against the controller, not the disks",
                 lambda r: all(s["diskUtilPct"] < 100 and s["saturated"] for s in _me5_after(r, _ev(r, 1, "atMin")))),
            ],
        },
    }

    return HEADLINES_PART

def _group_c():
    """Headline claims for PhysicsMX7000, PhysicsRackPower, PhysicsResilience,
    PhysicsStorage and PhysicsXR guided scenarios (DCI-050, part C).

    Each headline is a qualitative claim the scenario's level-3 narration or
    question makes, as a yes/no function of the POST /api/simulate response.
    Trace index equals simulated time (seconds for MX7000, RackPower and XR;
    hours for Resilience and Storage).
    """


    def _at(trace, t):
        return trace[min(t, len(trace) - 1)]


    def _ev(r, i=0):
        """Time of the i-th scripted event (atS or atH)."""
        e = r["_scenario"]["events"][i]
        return e.get("atS", e.get("atH"))


    def _first(trace, pred):
        """Index of the first tick where pred holds, or None."""
        for i, s in enumerate(trace):
            if pred(s):
                return i
        return None


    def _validation(r, rule_id):
        for v in r.get("validations") or []:
            if v["ruleId"] == rule_id:
                return v["level"]
        return None


    def _log_has(r, text):
        return [e for e in (r.get("log") or []) if text in e["message"]]


    HEADLINES_PART = {
        # ------------------------------------------------------------------ MX7000
        "PhysicsMX7000": {
            "noisy-neighbor": [
                ("the shared fan wall ramps after sled 1 goes busy",
                 lambda r: r["trace"][-1]["fanPowerW"] > _at(r["trace"], _ev(r) - 1)["fanPowerW"]
                 and r["trace"][-1]["fanRpmPct"] > _at(r["trace"], _ev(r) - 1)["fanRpmPct"]),
                ("sleds 2 to 8 draw the same watts before and after; only sled 1 climbs",
                 lambda r: r["trace"][-1]["sledPowerW"][1:] == _at(r["trace"], _ev(r) - 1)["sledPowerW"][1:]
                 and r["trace"][-1]["sledPowerW"][0] > _at(r["trace"], _ev(r) - 1)["sledPowerW"][0]),
                ("the idle sleds run cooler once the fans ramp",
                 lambda r: all(r["trace"][-1]["sledTempC"][i] < _at(r["trace"], _ev(r) - 1)["sledTempC"][i]
                               for i in range(1, 8))),
            ],
            "grid-feed-loss": [
                ("feed A takes three PSUs dark at once",
                 lambda r: _at(r["trace"], _ev(r) - 1)["alivePsus"] == 6 and _at(r["trace"], _ev(r))["alivePsus"] == 3),
                ("the survivors' load fraction jumps",
                 lambda r: r["trace"][-1]["psuLoadPct"] > _at(r["trace"], _ev(r) - 1)["psuLoadPct"]),
                ("the chassis rides through the feed loss",
                 lambda r: all(s["poweredOn"] for s in r["trace"]) and not r["summary"]["shutdown"]),
            ],
            "nplus1-feed-loss": [
                ("the chassis runs until the feed is lost",
                 lambda r: all(s["poweredOn"] for s in r["trace"][:_ev(r)])),
                ("losing the feed empties the PSU pool and the chassis goes dark",
                 lambda r: r["summary"]["shutdown"] and _at(r["trace"], _ev(r))["alivePsus"] == 0
                 and not r["trace"][-1]["poweredOn"]),
            ],
            "composability": [
                ("bay 7 falls to idle power when its owner changes",
                 lambda r: r["trace"][-1]["sledPowerW"][6] < _at(r["trace"], _ev(r) - 1)["sledPowerW"][6]
                 and r["trace"][-1]["sledPowerW"][6] == r["trace"][-1]["sledPowerW"][7]),
                ("the chassis stays up through the reassignment",
                 lambda r: all(s["poweredOn"] for s in r["trace"])),
            ],
            "power-cap": [
                ("eight sleds at 100% start above the 4000 W budget",
                 lambda r: r["summary"]["peakDcW"] > 4000),
                ("DC settles under the 4000 W ceiling",
                 lambda r: r["trace"][-1]["dcPowerW"] <= 4000 and r["trace"][-1]["chassisCapped"]),
                ("the clamp walks every compute sled down together",
                 lambda r: len(set(r["trace"][-1]["sledPowerW"])) == 1
                 and r["trace"][-1]["sledPowerW"][0] < r["trace"][0]["sledPowerW"][0]),
            ],
            "fan-bill": [
                ("the seven quiet sleds need only the fan floor",
                 lambda r: all(n == min(s["fanRpmPct"] for s in r["trace"])
                               for n in _at(r["trace"], _ev(r) - 1)["sledFanNeedPct"][1:])),
                ("sled 1 pays nearly all of the fan bill before t=600 s",
                 lambda r: _at(r["trace"], _ev(r) - 1)["sledFanBillW"][0]
                 > 0.9 * _at(r["trace"], _ev(r) - 1)["fanPowerW"]),
                ("the split by sled power charges the quiet sleds more",
                 lambda r: all(_at(r["trace"], _ev(r) - 1)["sledFanBillByPowerW"][i]
                               > _at(r["trace"], _ev(r) - 1)["sledFanBillW"][i] for i in range(1, 8))),
                ("sled 2 going busy leaves fan watts unchanged and halves sled 1's bill",
                 lambda r: r["trace"][-1]["fanPowerW"] == _at(r["trace"], _ev(r) - 1)["fanPowerW"]
                 and abs(r["trace"][-1]["sledFanBillW"][0] - r["trace"][-1]["sledFanBillW"][1]) < 0.01
                 and r["trace"][-1]["sledFanBillW"][0] < _at(r["trace"], _ev(r) - 1)["sledFanBillW"][0]),
            ],
        },
        # --------------------------------------------------------------- RackPower
        "PhysicsRackPower": {
            "balance-the-phases": [
                ("the imbalance collapses after the moves",
                 lambda r: r["trace"][-1]["imbalancePct"] < r["trace"][0]["imbalancePct"]),
                ("total PDU input stays flat across the moves",
                 lambda r: len(set(s["pduInputW"] for s in r["trace"])) == 1),
                ("phase A gains headroom",
                 lambda r: r["trace"][-1]["phaseAPct"] < r["trace"][0]["phaseAPct"]),
                ("nothing trips",
                 lambda r: r["summary"]["trippedPhases"] == []),
            ],
            "old-batteries": [
                ("the rack goes dark on battery",
                 lambda r: r["summary"]["rackWentDark"] and r["summary"]["darkReason"] == "battery exhausted"),
                ("it goes dark before the predicted runtime",
                 lambda r: r["summary"]["actualRuntimeMinSurvived"] < r["summary"]["predictedRuntimeMinAtFailure"]),
                ("actual over predicted runtime matches the capacity fraction",
                 lambda r: abs(r["summary"]["actualRuntimeMinSurvived"] / r["summary"]["predictedRuntimeMinAtFailure"]
                               - r["summary"]["batteryCapacityFraction"]) < 0.02),
            ],
            "self-test-truth": [
                ("the self-test corrects the prediction before the outage",
                 lambda r: _at(r["trace"], _ev(r, 1) - 1)["selfTested"]
                 and _at(r["trace"], _ev(r, 1) - 1)["predictedRuntimeMin"] < r["trace"][0]["predictedRuntimeMin"]),
                ("predicted and actual runtimes agree",
                 lambda r: abs(r["summary"]["predictedRuntimeMinAtFailure"] - r["summary"]["actualRuntimeMinSurvived"]) <= 0.1),
                ("the battery is still faded",
                 lambda r: r["summary"]["batteryCapacityFraction"] < 1 and r["summary"]["rackWentDark"]),
            ],
            "breaker-math": [
                ("the panel warns at t=0 past the 80% continuous line",
                 lambda r: _validation(r, "breaker") == "warning" and r["trace"][0]["phaseAPct"] > 80),
                ("the breaker holds before the step",
                 lambda r: all(s["trippedPhases"] == [] for s in r["trace"][:_ev(r) + 1])),
                ("the overload trips phase A and drops every load on it",
                 lambda r: "A" in r["summary"]["trippedPhases"] and r["trace"][-1]["phaseAW"] == 0),
            ],
            "chemistry-choice": [
                ("lithium loses less than VRLA's 24%",
                 lambda r: r["summary"]["batteryCapacityFraction"] > 0.76),
                ("predicted and actual runtime nearly coincide without a self-test",
                 lambda r: r["summary"]["actualRuntimeMinSurvived"] >= 0.9 * r["summary"]["predictedRuntimeMinAtFailure"]
                 and not any(s["selfTested"] for s in r["trace"])),
            ],
        },
        # -------------------------------------------------------------- Resilience
        "PhysicsResilience": {
            "backups-arent-enough": [
                ("every repository copy is corrupt in the incident's first hour",
                 lambda r: _at(r["trace"], _ev(r))["repoCopiesIntact"] == 0),
                ("the vault keeps intact copies when the restore is ordered",
                 lambda r: _at(r["trace"], _ev(r, 2))["repoCopiesIntact"] == 0
                 and _at(r["trace"], _ev(r, 2))["vaultCopiesIntact"] > 0),
                ("the restore from the vault succeeds",
                 lambda r: r["summary"]["recoverySucceeded"] and r["summary"]["failedRestores"] == 0),
                ("recovery takes the RTO quoted before the run",
                 lambda r: abs(r["summary"]["rtoHours"] - r["trace"][0]["rtoHours"]) <= 1),
            ],
            "rto-surprise": [
                ("moving data is the larger RTO term",
                 lambda r: r["trace"][0]["transferHours"] > r["trace"][0]["decisionHours"]),
                ("the RTO clock starts at the restore order",
                 lambda r: _first(r["trace"], lambda s: s["recovered"]) == _ev(r, 2) + round(r["summary"]["rtoHours"])),
                ("down since onset is the RTO plus the wait before the order",
                 lambda r: r["trace"][-1]["outageHours"] == r["summary"]["rtoHours"] + (_ev(r, 2) - _ev(r, 0))),
            ],
            "slow-burn": [
                ("content analysis fires within about 20 h of onset",
                 lambda r: 0 < r["summary"]["detectionLatencyH"] <= 24),
                ("detection comes before containment",
                 lambda r: _first(r["trace"], lambda s: s["detected"]) < _first(r["trace"], lambda s: s["contained"])),
                ("the named clean point restores with no failed attempt",
                 lambda r: r["summary"]["recoverySucceeded"] and r["summary"]["failedRestores"] == 0),
                ("the clean point is dated days before anyone acted",
                 lambda r: r["summary"]["rpoHours"] >= 48),
            ],
            "two-am": [
                ("detection fires before anyone contains",
                 lambda r: _first(r["trace"], lambda s: s["detected"]) < _first(r["trace"], lambda s: s["contained"])),
                ("in-house containment waits past Monday 08:00",
                 lambda r: _first(r["trace"], lambda s: s["contained"]) >= 7 * 24 + 8),
                ("the response wait, not detection, dominates time to contain",
                 lambda r: r["summary"]["timeToContainH"] - r["summary"]["detectionLatencyH"]
                 > r["summary"]["detectionLatencyH"]),
            ],
            "alert-fatigue": [
                ("the backlog integrates upward",
                 lambda r: _at(r["trace"], _ev(r))["alertsBacklog"] > r["trace"][0]["alertsBacklog"]
                 and r["trace"][-1]["alertsBacklog"] > _at(r["trace"], _ev(r))["alertsBacklog"]),
                ("the real alert is detected but containment waits behind the queue",
                 lambda r: any(s["detected"] for s in r["trace"])
                 and _first(r["trace"], lambda s: s["contained"]) is None),
                ("the validation panel calls it before the run",
                 lambda r: _validation(r, "fatigue") == "warning"),
            ],
            "stolen-laptop": [
                ("nothing is reachable before the compromise",
                 lambda r: all(s["reachableAssets"] == 0 for s in r["trace"][:_ev(r)])),
                ("the perimeter flood reaches most of the estate",
                 lambda r: r["summary"]["peakReachableAssets"] > 0.5 * r["_scenario"]["config"]["assets"]),
                ("a perimeter session costs one check",
                 lambda r: all(s["policyChecksPerSession"] == 1 for s in r["trace"])),
            ],
        },
        # ----------------------------------------------------------------- Storage
        "PhysicsStorage": {
            "find-the-knee": [
                ("latency at least doubles by 75% of the ceiling",
                 lambda r: _at(r["trace"], _ev(r, 0))["latencyMs"] >= 2 * r["trace"][0]["latencyMs"]),
                ("the last step toward the ceiling costs more latency than the first",
                 lambda r: _at(r["trace"], _ev(r, 1))["latencyMs"] - _at(r["trace"], _ev(r, 0))["latencyMs"]
                 > _at(r["trace"], _ev(r, 0))["latencyMs"] - r["trace"][0]["latencyMs"]),
                ("below the ceiling delivered equals demanded",
                 lambda r: all(s["iopsDeliveredK"] == s["iopsDemandK"] for s in r["trace"] if not s["saturated"])),
            ],
            "controller-failover": [
                ("one controller failing halves the ceiling",
                 lambda r: _at(r["trace"], _ev(r))["iopsCapacityK"] == _at(r["trace"], _ev(r) - 1)["iopsCapacityK"] / 2),
                ("latency jumps by an order of magnitude or more",
                 lambda r: _at(r["trace"], _ev(r))["latencyMs"] >= 10 * _at(r["trace"], _ev(r) - 1)["latencyMs"]),
                ("availability is preserved: the same demand is still delivered",
                 lambda r: all(s["online"] and s["iopsDeliveredK"] == s["iopsDemandK"] for s in r["trace"])),
            ],
            "snapshot-bill": [
                ("the 80, 90 and 95% alerts fire in sequence",
                 lambda r: (lambda ts: len(ts) == 3 and ts == sorted(ts))(
                     [next((s["tH"] for s in r["trace"] if s["capacityAlert"] == a), None) for a in ("80", "90", "95")])
                 if all(any(s["capacityAlert"] == a for s in r["trace"]) for a in ("80", "90", "95")) else False),
                ("the snapshot share of used capacity grows",
                 lambda r: (lambda a, b: b["snapshotTb"] / b["usedTb"] > a["snapshotTb"] / a["usedTb"])(
                     _at(r["trace"], 24), next(s for s in r["trace"] if s["capacityAlert"] == "90"))),
            ],
            "sync-distance": [
                ("the light tax exceeds 10x the rest of the latency at 800 km",
                 lambda r: r["trace"][-1]["srdfLatencyMs"] > 10 * (r["trace"][-1]["latencyMs"] - r["trace"][-1]["srdfLatencyMs"])),
                ("sync replication holds zero RPO",
                 lambda r: all(s["rpoSeconds"] == 0 for s in r["trace"])),
                ("the validation panel warns about the distance",
                 lambda r: _validation(r, "srdf-distance") == "warning"),
            ],
            "async-rpo": [
                ("RPO is zero before the burst",
                 lambda r: all(s["rpoSeconds"] == 0 for s in r["trace"][:_ev(r)])),
                ("the RPO gauge climbs during the burst",
                 lambda r: _at(r["trace"], _ev(r) + 5)["rpoSeconds"] > _at(r["trace"], _ev(r))["rpoSeconds"] > 0),
                ("the backlog drains after the burst",
                 lambda r: r["trace"][-1]["rpoSeconds"] == 0),
                ("async adds no distance tax to latency",
                 lambda r: all(s["srdfLatencyMs"] == 0 for s in r["trace"])),
            ],
            "scale-out-rebuild": [
                ("the rebuild finishes inside one hourly tick",
                 lambda r: 0 < r["trace"][-1]["lastRebuildH"] < 1 and not any(s["rebuilding"] for s in r["trace"])),
                ("one dead drive never raises the exposure flag",
                 lambda r: not any(s["exposure"] for s in r["trace"])),
                ("data survives",
                 lambda r: r["summary"]["dataSurvived"]),
            ],
            "network-is-the-array": [
                ("the 10 GbE NICs cap the pool below the nodes' 3000k ceiling",
                 lambda r: r["trace"][0]["iopsCapacityK"] < 3000 and _validation(r, "network") == "warning"),
                ("demand outruns the ceiling and delivery plateaus",
                 lambda r: all(s["saturated"] and s["iopsDeliveredK"] < s["iopsDemandK"] for s in r["trace"])),
            ],
            "immutable-bucket": [
                ("both delete attempts bounce off the object lock",
                 lambda r: len(_log_has(r, "WORM")) == 2),
                ("used capacity never drops",
                 lambda r: all(b["usedTb"] >= a["usedTb"] for a, b in zip(r["trace"], r["trace"][1:]))),
                ("the latency floor is ms-class",
                 lambda r: r["trace"][0]["latencyMs"] >= 1),
            ],
            "right-size-the-mix": [
                ("the Lightning pool runs past saturation, and only it",
                 lambda r: r["trace"][0]["poolUtilPct"]["lightning"] > 100
                 and all(v <= 100 for k, v in r["trace"][0]["poolUtilPct"].items() if k != "lightning")),
                ("GPU idle due to data sits above zero",
                 lambda r: all(s["gpuIdleDueToDataPct"] > 0 for s in r["trace"])),
                ("the 6-hourly checkpoint spikes it",
                 lambda r: all(_at(r["trace"], h)["gpuIdleDueToDataPct"] > _at(r["trace"], h + 1)["gpuIdleDueToDataPct"]
                               for h in range(6, len(r["trace"]) - 1, 6))),
            ],
            "same-load-fuller-array": [
                ("demand never moves",
                 lambda r: len(set(s["iopsDemandK"] for s in r["trace"])) == 1),
                ("the ceiling comes down as the array fills",
                 lambda r: r["trace"][-1]["iopsCapacityK"] < r["trace"][0]["iopsCapacityK"]
                 and r["trace"][-1]["utilizationPct"] > r["trace"][0]["utilizationPct"]),
                ("years to rated wear fall",
                 lambda r: r["trace"][-1]["yearsToRatedWear"] < r["trace"][0]["yearsToRatedWear"]),
                ("a capacity alert has fired by the time utilization passes 80%",
                 lambda r: (lambda s: s is not None and s["capacityAlert"] != "none")(
                     next((s for s in r["trace"] if s["utilizationPct"] > 80), None))),
            ],
        },
        # ---------------------------------------------------------------------- XR
        "PhysicsXR": {
            "phoenix-rooftop": [
                ("fans are not pinned before the afternoon",
                 lambda r: all(s["fanRpmPct"] < 100 for s in r["trace"][:_ev(r)])),
                ("fans pin at 100% after the step",
                 lambda r: r["trace"][-1]["fanRpmPct"] == 100),
                ("the afternoon costs fan watts",
                 lambda r: r["trace"][-1]["fanPowerW"] > _at(r["trace"], _ev(r) - 1)["fanPowerW"]),
                ("the CPU holds under its throttle point",
                 lambda r: not any(s["cpuThrottling"] for s in r["trace"]) and r["summary"]["throttleSeconds"] == 0),
            ],
            "fargo-february": [
                ("the validation panel flags -15 °C as outside the rating",
                 lambda r: _validation(r, "envelope") == "warning"),
                ("thermally a non-event: fans never leave their starting speed",
                 lambda r: len(set(s["fanRpmPct"] for s in r["trace"])) == 1),
                ("nothing throttles",
                 lambda r: r["summary"]["throttleSeconds"] == 0
                 and not any(s["cpuThrottling"] or s["accelThrottling"] for s in r["trace"])),
            ],
            "filter-nobody-changed": [
                ("the fouled build opens with fans pinned and no throttling",
                 lambda r: all(s["fanRpmPct"] == 100 and not s["accelThrottling"] and not s["cpuThrottling"]
                               for s in r["trace"][:_ev(r)])),
                ("the accelerators throttle after the heat wave",
                 lambda r: _first(r["trace"], lambda s: s["accelThrottling"]) is not None
                 and _first(r["trace"], lambda s: s["accelThrottling"]) >= _ev(r)
                 and r["trace"][-1]["accelPerfLostPct"] > 0),
                ("wall power falls with the lost work",
                 lambda r: r["trace"][-1]["acPowerW"] < _at(r["trace"], _ev(r) - 1)["acPowerW"]),
                ("the CPU stays under its 98 °C limit at full clocks",
                 lambda r: all(s["cpuTempC"] < 98 and not s["cpuThrottling"] and s["perfLostPct"] == 0
                               for s in r["trace"])),
            ],
            "brownout": [
                ("the sag raises input current",
                 lambda r: _at(r["trace"], _ev(r))["inputCurrentA"] > _at(r["trace"], _ev(r) - 1)["inputCurrentA"]),
                ("the PSU trips during the sag, not before",
                 lambda r: r["summary"]["shutdown"]
                 and _ev(r) <= _first(r["trace"], lambda s: not s["poweredOn"]) < _ev(r) + r["_scenario"]["events"][0]["seconds"]),
                ("the box stays dark after the feed recovers",
                 lambda r: not r["trace"][-1]["poweredOn"]),
            ],
            "hdd-mistake": [
                ("vibration costs storage performance",
                 lambda r: all(s["storagePerfLostPct"] > 0 for s in r["trace"])),
                ("nothing fails",
                 lambda r: not r["summary"]["shutdown"] and r["summary"]["throttleSeconds"] == 0
                 and all(s["poweredOn"] for s in r["trace"])),
                ("the validation panel warned at configuration time",
                 lambda r: _validation(r, "vibration") == "warning"),
            ],
            "mountain-site": [
                ("the validation panel flags the altitude derating",
                 lambda r: _validation(r, "altitude") == "warning"),
                ("fans work harder after the afternoon arrives",
                 lambda r: r["trace"][-1]["fanRpmPct"] > _at(r["trace"], _ev(r) - 1)["fanRpmPct"]),
                ("the sim holds without throttling",
                 lambda r: r["summary"]["throttleSeconds"] == 0 and not r["summary"]["shutdown"]),
            ],
        },
    }

    return HEADLINES_PART

def all_headlines() -> dict:
    """{app: {scenario id: [(label, fn), ...]}} across the three groups."""
    merged: dict = {}
    for group in (_group_a, _group_b, _group_c):
        for app, scenarios in group().items():
            assert app not in merged, f"{app} appears in two groups"
            merged[app] = scenarios
    return merged
