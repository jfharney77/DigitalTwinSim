"""Validation rules for the client-device simulator — evaluated on every
config change, each yielding ok | warning | error with a source. House
rule from the R760 thermal twin: warn about consequences the simulator
can demonstrate rather than blocking them (the undersized charger is a
scenario, not an error). Pure module: no FastAPI, no IO.
"""

from __future__ import annotations

from .constants import value as C
from .constants import POSTURE_RULES, PSU_CLASS_SOURCE
from .engine import sink_available_w, thermal_budget_w
from .models import Environment, Scenario, Validation


def validate(scenario: Scenario) -> list[Validation]:
    cfg = scenario.config
    env = scenario.environment
    laptop = cfg.form_factor == "laptop"
    out: list[Validation] = []

    # Rule 1 — the Pro Max Plus is a mobile workstation; there is no tower.
    if cfg.product == "promax" and cfg.form_factor != "laptop":
        out.append(Validation(
            rule_id="form-factor", level="error",
            message="The Pro Max Plus is a mobile workstation — laptop only.",
            source="Dell Pro Max Plus product line (physics_specs/07)",
        ))
    elif (cfg.product == "pro") != (cfg.form_factor == "aio"):
        out.append(Validation(
            rule_id="form-factor", level="error",
            message="This model's only Dell Pro machine is the Pro 24 All-in-One, and its only all-in-one.",
            source="Dell Pro 24 All-in-One QC24250 (app/pro24.py)",
        ))
    else:
        out.append(Validation(
            rule_id="form-factor", level="ok",
            message="Form factor is valid for the selected product.",
            source="physics_specs/07",
        ))

    # Rule 2 — the discrete NPU is a Pro Max Plus option.
    if cfg.npu and cfg.product != "promax":
        out.append(Validation(
            rule_id="npu", level="error",
            message=(
                "The discrete NPU card is a Pro Max Plus option — the "
                "Alienware machines do not offer it."
            ),
            source="Dell Pro Max Plus product brief (physics_specs/07)",
        ))
    else:
        out.append(Validation(
            rule_id="npu", level="ok",
            message="Accelerator options match the selected product.",
            source="physics_specs/07",
        ))

    # Rule 2b — the workload names an engine this build does not carry.
    # The engine falls back (NPU → GPU → CPU) and the readouts keep their
    # labels, so without this the reader records a CPU result as an NPU
    # one. Warn, don't block: the fallback run is still a valid run.
    all_workloads = [scenario.workload] + [
        e.workload for e in scenario.events
        if e.action == "set-workload" and e.workload is not None
    ]
    missing: list[str] = []
    if any(w.inference and w.npu_pct > 0 for w in all_workloads) and not cfg.npu:
        missing.append("NPU")
    if any(w.inference and w.gpu_pct > 0 for w in all_workloads) and cfg.gpu_tgp_w <= 0:
        missing.append("GPU")
    if missing:
        named = " and no ".join(missing)
        out.append(Validation(
            rule_id="engine-fitted", level="warning",
            message=(
                f"This build has no {named}, so an inference workload that "
                "asks for it runs on the next engine down (NPU → GPU → "
                "CPU). The tokens/s and tokens/joule readouts then describe "
                "that engine, not the one the workload is named after — the "
                "instrument says which. Fit the card in the build panel to "
                "compare engines."
            ),
            source="engine.py fallback order (physics_specs/07)",
        ))
    else:
        out.append(Validation(
            rule_id="engine-fitted", level="ok",
            message="Every selected workload's engine is fitted to this build.",
            source="physics_specs/07",
        ))

    # Rule 3 — undersized charger: warn, then let the sim demonstrate it.
    if laptop:
        full_draw = (
            cfg.cpu_pl1_w
            + cfg.gpu_tgp_w
            + (C("npu_max_w") if cfg.npu else 0)
            + (
                cfg.rest_w if cfg.rest_w is not None else
                C("base_laptop_w")
                + C("ram_w_per_16gb") * cfg.ram_gb / 16
                + C("nvme_w_each") * cfg.nvme_count
            )
            + (cfg.fan_count or C("fan_count_laptop")) * C("fan_pmax_laptop_w")
        )
        if full_draw > sink_available_w(cfg, cfg.charger_w):
            out.append(Validation(
                rule_id="charger", level="warning",
                message=(
                    f"Sustained full load ≈ {full_draw:.0f} W exceeds the "
                    f"{cfg.charger_w} W charger. The machine will run — "
                    "and the battery will drain while plugged in. Try it."
                ),
                source="estimate — spec 07's undersized-charger scenario",
            ))
        else:
            out.append(Validation(
                rule_id="charger", level="ok",
                message=(
                    f"The {cfg.charger_w} W charger covers sustained full "
                    f"load (≈ {full_draw:.0f} W)."
                ),
                source="estimate — spec 07",
            ))

    # Rule 4 — demand vs the shared thermal budget (laptop only).
    if laptop:
        budget = thermal_budget_w(cfg, Environment(perf_mode="balanced"))
        demand = cfg.cpu_pl1_w + cfg.gpu_tgp_w + (C("npu_max_w") if cfg.npu else 0)
        # An inference run loads one engine at a time, so the combined
        # limit cannot bind; warning about it there is noise.
        workloads = [scenario.workload] + [
            e.workload for e in scenario.events
            if e.action == "set-workload" and e.workload is not None
        ]
        one_engine_at_a_time = all(w.inference for w in workloads)
        if demand > budget and one_engine_at_a_time:
            out.append(Validation(
                rule_id="budget", level="ok",
                message=(
                    f"This build's CPU and GPU flat out together would ask "
                    f"for ≈ {demand:.0f} W of cooling against the ≈ "
                    f"{budget:.0f} W the chassis can shed. An inference "
                    "run loads one engine at a time, so that limit does "
                    "not come into play here."
                ),
                source="estimate — shared heat-pipe budget, spec 07",
            ))
        elif demand > budget:
            out.append(Validation(
                rule_id="budget", level="warning",
                message=(
                    f"CPU and GPU flat out together ask for ≈ {demand:.0f} W "
                    f"of cooling; the chassis can shed ≈ {budget:.0f} W "
                    "(its shared thermal budget). Under a workload that "
                    "loads both, the machine gives the GPU what it asks "
                    "for and cuts the CPU's power to fit. Watch the CPU "
                    "and GPU watts when the limit state reads "
                    "budget-limited."
                ),
                source="estimate — shared heat-pipe budget, spec 07",
            ))
        else:
            out.append(Validation(
                rule_id="budget", level="ok",
                message="Sustained component demand fits the thermal budget.",
                source="estimate — spec 07",
            ))

    # Rule 5a — the all-in-one's internal supply (DCI-162).
    if cfg.form_factor == "aio":
        pl2 = cfg.cpu_pl2_w if cfg.cpu_pl2_w is not None else cfg.cpu_pl1_w * C("pl2_multiplier")
        peak = (
            pl2 + cfg.panel_w + C("base_aio_w")
            + C("ram_w_per_16gb") * cfg.ram_gb / 16
            + C("nvme_w_each") * cfg.nvme_count
            + (cfg.fan_count or C("fan_count_aio")) * C("fan_pmax_aio_w")
        )
        out.append(Validation(
            rule_id="psu", level="warning" if peak > cfg.psu_capacity_w else "ok",
            message=(
                f"Worst-case burst ≈ {peak:.0f} W against the {cfg.psu_capacity_w} W internal supply"
                + (" — the supply will trip if it is sustained." if peak > cfg.psu_capacity_w else ".")
            ),
            source="estimate for the panel and platform; Intel's figure for the burst",
        ))
        if cfg.psu_capacity_w != 160:
            out.append(Validation(
                rule_id="psu-pairing", level="warning",
                message=(
                    f"Supply pairing to confirm: the QC24250 owner's manual lists only a 160 W "
                    f"80 PLUS Bronze supply, so the {cfg.psu_capacity_w} W choice is a what-if."
                ),
                source="Dell Pro 24 All-in-One QC24250 owner's manual, power ratings (app/pro24.py)",
            ))
    # Rule 5 — desktop PSU capacity (warn, then simulate the trip).
    elif not laptop:
        full_draw = (
            cfg.cpu_pl1_w * C("pl2_multiplier")
            + cfg.gpu_tgp_w * C("gpu_boost_multiplier")
            + C("base_desktop_w")
            + C("ram_w_per_16gb") * cfg.ram_gb / 16
            + C("nvme_w_each") * cfg.nvme_count
            + C("fan_count_desktop") * C("fan_pmax_desktop_w")
        )
        if full_draw > cfg.psu_capacity_w:
            out.append(Validation(
                rule_id="psu", level="warning",
                message=(
                    f"Worst-case draw ≈ {full_draw:.0f} W exceeds the "
                    f"{cfg.psu_capacity_w} W PSU. The simulator will let "
                    "you try it — and trip the supply if the overload "
                    f"sustains ({C('psu_trip_seconds'):g} s)."
                ),
                source="estimate — warn, don't block; simulate the consequence",
            ))
        else:
            out.append(Validation(
                rule_id="psu", level="ok",
                message=(
                    f"Worst-case draw ≈ {full_draw:.0f} W fits the "
                    f"{cfg.psu_capacity_w} W PSU."
                ),
                source="estimate",
            ))

    if cfg.form_factor == "desktop" and cfg.psu_class == "gold":
        out.append(Validation(
            rule_id="psu-class", level="ok",
            message=(
                "Supply read as 80 PLUS Gold on a 115 V outlet: 87, 90 and "
                "87% at 20, 50 and 100% load, flat below 20%. The default "
                "tower uses 90, 92 and 89%, which is Gold only at 230 V."
            ),
            source=PSU_CLASS_SOURCE,
        ))

    # Rule 6 — worn battery advisory.
    if laptop and cfg.battery_health_pct < 90:
        out.append(Validation(
            rule_id="battery-health", level="warning",
            message=(
                f"Battery at {cfg.battery_health_pct}% health: capacity "
                "is reduced and internal resistance adds heat under "
                "discharge — runtime and thermals both suffer."
            ),
            source="estimate — Li-ion wear model, spec 07",
        ))

    # Rule 7 — on-lap + performance mode is a fight with physics.
    if laptop and env.on_lap and env.perf_mode == "performance":
        out.append(Validation(
            rule_id="on-lap", level="warning",
            message=(
                "Performance mode with the bottom intake blocked: the "
                "raised budget cannot be dissipated and the skin cap "
                "will claw it back. Expect skin-limited within minutes."
            ),
            source="estimate — spec 07's on-lap scenario",
        ))

    # Rule 8 — a cap on what the hand feels needs to know the material.
    if cfg.skin_cap_mode == "contact" and cfg.shell.palm_rest == "not-stated":
        out.append(Validation(
            rule_id="skin-cap-mode", level="warning",
            message=(
                "The skin cap is set on contact temperature, but the palm "
                "rest's material is not stated, so there is no contact "
                "temperature to compare. The cap acts on the surface "
                "temperature, as in surface mode."
            ),
            source="contact temperature needs the shell's effusivity (constants.py, SHELL_MATERIALS)",
        ))
    elif cfg.skin_cap_mode == "contact" and laptop:
        out.append(Validation(
            rule_id="skin-cap-mode", level="warning",
            message=(
                "The skin cap is set on what the hand feels in a short "
                "touch of the palm rest, using this model's single 46 °C. "
                "No touch-temperature standard's limit table is applied. "
                "A long contact, and a laptop on a lap, feel the surface "
                "temperature itself."
            ),
            source="estimate — one cap for every material until IEC 62368-1 and ISO 13732-1 are read first-hand",
        ))

    # Rule 9 (DCI-317) — a posture past the clamshell's needs the hinge.
    # Listed only for a scenario that names a posture, so older answers do
    # not grow a row.
    postures = ([env.posture] if env.posture is not None else []) + [
        e.posture for e in scenario.events
        if e.action == "set-posture" and e.posture is not None
    ]
    if postures:
        folded = sorted({p for p in postures if POSTURE_RULES[p].needs_hinge})
        if not laptop:
            out.append(Validation(
                rule_id="posture", level="error",
                message="Postures apply to laptops. This machine stays where it is put.",
                source="app/constants.py, POSTURE_RULES",
            ))
        elif folded and not cfg.convertible:
            out.append(Validation(
                rule_id="posture", level="error",
                message=(
                    "This build is a clamshell: it has no hinge that reaches "
                    + ", ".join(POSTURE_RULES[p].label.lower() for p in folded) + "."
                ),
                source="app/constants.py, POSTURE_RULES",
            ))
        else:
            out.append(Validation(
                rule_id="posture", level="warning",
                message=(
                    "Each posture's share of the desk budget is this model's "
                    "estimate. Dell publishes no power limit by posture, and "
                    "the vent positions behind the tent, stand and tablet rows "
                    "are assumed."
                ),
                source="estimate — app/constants.py, POSTURE_RULES",
            ))

    # Rule 10 (DCI-287) — the charger against the laptop's charging window.
    # Listed only for a device that states one.
    if laptop and (cfg.sink_min_w is not None or cfg.sink_max_w is not None):
        took = sink_available_w(cfg, float(cfg.charger_w))
        window = (
            f"{cfg.sink_min_w:g} to {cfg.sink_max_w:g} W"
            if cfg.sink_min_w is not None and cfg.sink_max_w is not None
            else (f"at least {cfg.sink_min_w:g} W" if cfg.sink_min_w is not None
                  else f"at most {cfg.sink_max_w:g} W")
        )
        if took <= 0:
            out.append(Validation(
                rule_id="charging-window", level="warning",
                message=(
                    f"The {cfg.charger_w} W charger is under the {cfg.sink_min_w:g} W "
                    "this laptop charges at. The model takes nothing from it and "
                    "runs on the pack; what the real machine does is not published."
                ),
                source="dell.com charging window (app/pv14.py); the behaviour under the floor is the model's",
            ))
        elif took < cfg.charger_w:
            out.append(Validation(
                rule_id="charging-window", level="warning",
                message=(
                    f"This laptop charges at {window}. Of the {cfg.charger_w} W "
                    f"charger it takes {took:g} W; the rest goes unused."
                ),
                source="dell.com charging window (app/pv14.py)",
            ))
        else:
            out.append(Validation(
                rule_id="charging-window", level="ok",
                message=f"The {cfg.charger_w} W charger is inside the {window} this laptop charges at.",
                source="dell.com charging window (app/pv14.py)",
            ))

    return out
