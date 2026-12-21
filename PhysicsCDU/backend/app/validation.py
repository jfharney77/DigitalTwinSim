"""The validation-rules engine: evaluated on every config change, each
rule yielding ok | warning | error with a human-readable explanation and
a source citation — the miniature of a liquid-cooling site-readiness
checklist.

Pure module: no FastAPI, no IO — rules are data in, findings out, so the
tests exercise them directly.
"""

from __future__ import annotations

from .constants import value as C
from . import manifold as mf
from . import strainer as st
from .engine import bank_heat_kw, manifold_rig, pump_flow_lpm
from .leveling import L
from .models import Scenario, Validation


def worst_case_it_kw(tray_groups: int) -> float:
    """Everything at 100% utilization with no caps."""
    return tray_groups * bank_heat_kw(1.0, 1.0)


def validate(scenario: Scenario) -> list[Validation]:
    cfg = scenario.config
    env = scenario.environment
    out: list[Validation] = []

    # Rule 1 — condensation: the minimum-supply setpoint vs dew point.
    floor = env.dew_point_c + C("dew_margin_c")
    if cfg.min_supply_c < floor:
        out.append(Validation(
            rule_id="dew-point", level="error",
            message=(
                f"Minimum-supply setpoint {cfg.min_supply_c:g} °C is below "
                f"the room dew point ({env.dew_point_c:g} °C) plus the "
                f"{C('dew_margin_c'):g} K margin. Coolant that cold "
                "condenses room moisture onto cold plates and manifolds — "
                "water, dripping inside a live rack. The CDU "
                "will refuse the setpoint and hold "
                f"{floor:g} °C."
            ),
            source="ASHRAE liquid-cooling guidance — supply above dew "
                   "point plus margin",
        ))
    elif cfg.min_supply_c < env.dew_point_c + 5:
        out.append(Validation(
            rule_id="dew-point", level="warning",
            message=(
                f"Minimum-supply setpoint {cfg.min_supply_c:g} °C sits "
                f"within 5 K of the dew point ({env.dew_point_c:g} °C). "
                "Legal, but a humid afternoon erases the margin — the "
                "floor will chase the dew point up and your supply "
                "temperature is no longer yours to choose."
            ),
            source="ASHRAE liquid-cooling guidance",
        ))
    else:
        out.append(Validation(
            rule_id="dew-point", level="ok",
            message="Supply setpoint clears the dew point with margin.",
            source="ASHRAE liquid-cooling guidance",
        ))

    # Rule 2 — pump redundancy.
    if cfg.pumps < 3:
        out.append(Validation(
            rule_id="pump-redundancy", level="warning",
            message=(
                "Two pumps is N, not N+1: both are needed to hold the "
                "flow setpoint, so the first failure leaves one pump "
                "at about 62% flow and costs about 6 K of silicon "
                "margin. The simulator will let you try it: fail a "
                "pump and watch the loop rise and the cold plate, not "
                "the exchanger, take the loss."
            ),
            source="estimate — CDU redundancy practice; warn, don't block",
        ))
    else:
        out.append(Validation(
            rule_id="pump-redundancy", level="ok",
            message="N+1 pumps: one failure leaves the flow setpoint "
                    "reachable.",
            source="estimate — CDU redundancy practice",
        ))

    # Rule 3 — heat vs the CDU's rated class.
    worst = worst_case_it_kw(cfg.tray_groups)
    rated = C("hx_rated_kw")
    if worst > rated:
        out.append(Validation(
            rule_id="hx-sizing", level="warning",
            message=L(
                standard=(
                    f"Worst-case rack heat ≈ {worst:.0f} kW exceeds the "
                    f"CDU's {rated:.0f} kW class. Nothing explodes. The "
                    "facility valve opens further, and wide open the "
                    "facility water leaves with more than its 6 K "
                    "design rise. In this model a healthy branch still "
                    "carries a full rack on any water up to 45 °C; the "
                    "margin goes when the branch is starved or the "
                    "plates foul. Watch the facility valve position: it "
                    "is the spare capacity."
                ),
                novice=(
                    f"At full speed this rack makes about {worst:.0f} kW "
                    f"of heat, more than the {rated:.0f} kW the cooling "
                    "box is built to move. Nothing breaks. The box opens "
                    "its valve wider and uses more of the building's "
                    "water. While the building delivers all the water "
                    "it promised, that is enough even on warm water. It "
                    "stops being enough if the water supply runs short "
                    "or the plates inside get dirty. Watch the valve "
                    "reading: the further open it is, the less room is "
                    "left."
                ),
                expert=(
                    f"Worst case ≈ {worst:.0f} kW > {rated:.0f} kW class: "
                    "valve saturates at ΔT_fac > 6 K; cap = 1 holds "
                    "through W45 on a healthy branch (chip 73.6 °C at "
                    "6 banks)."
                ),
            ),
            source="Dell DTW 2026 announcement — C7000 220 kW class; "
                   "warn, don't block",
        ))
    else:
        out.append(Validation(
            rule_id="hx-sizing", level="ok",
            message=f"Worst-case rack heat ≈ {worst:.0f} kW fits the "
                    f"CDU's {rated:.0f} kW class.",
            source="Dell DTW 2026 announcement — C7000 220 kW class",
        ))

    # Rule 4 — facility water class.
    if env.facility_supply_c > C("ashrae_w45_c"):
        out.append(Validation(
            rule_id="facility-class", level="warning",
            message=(
                f"Facility supply {env.facility_supply_c:g} °C is beyond "
                "even the W45 envelope — every kelvin lands directly on "
                "the silicon."
            ),
            source="ASHRAE W-class envelopes",
        ))
    elif env.facility_supply_c > C("c7000_max_facility_c"):
        out.append(Validation(
            rule_id="facility-class", level="warning",
            message=(
                f"Facility supply {env.facility_supply_c:g} °C is above "
                f"the {C('c7000_max_facility_c'):g} °C facility-water "
                "inlet Dell states the C7000 supports. The simulator "
                "will run it; the product is not rated for it."
            ),
            source="Dell PowerRack blog, May 2026 — C7000 facility water "
                   "up to 40 °C (vendor claim); warn, don't block",
        ))
    elif env.facility_supply_c > C("ashrae_w32_c"):
        out.append(Validation(
            rule_id="facility-class", level="warning",
            message=(
                f"Facility supply {env.facility_supply_c:g} °C is a "
                "W40-class warm-water design: efficient (no chillers). "
                "The facility valve runs wide open and the coolant "
                "supply rides about 3 K above the water, so every "
                "kelvin of facility water lands on the silicon. A "
                "full rack still has margin here; a starved branch or "
                "a fouled exchanger on top of it does not."
            ),
            source="ASHRAE W-class envelopes",
        ))

    # Rule 4b — the facility branch and the plates, as the run starts.
    if env.facility_flow_pct < 100:
        out.append(Validation(
            rule_id="facility-flow", level="warning",
            message=(
                f"The facility branch delivers at most "
                f"{env.facility_flow_pct:g}% of its design flow. The "
                "valve reaches wide open sooner, and once it has, the "
                "water's own temperature rise sets the coolant supply."
            ),
            source="estimate — illustrative starved-branch condition",
        ))
    if env.hx_fouling_pct > 0:
        out.append(Validation(
            rule_id="hx-fouling", level="warning",
            message=(
                f"The exchanger starts fouled: {env.hx_fouling_pct:g}% "
                "added to its clean resistance. The valve hides it "
                "until it runs out of travel."
            ),
            source="estimate — illustrative fouling level, not a "
                   "measured fouling rate",
        ))

    # Rule 5 — flow setpoint reachable with the installed pumps.
    reachable, _ = pump_flow_lpm(cfg.pumps, cfg.flow_setpoint_lpm)
    if reachable < cfg.flow_setpoint_lpm - 0.5:
        out.append(Validation(
            rule_id="flow-setpoint", level="warning",
            message=(
                f"The {cfg.flow_setpoint_lpm} L/min setpoint is beyond "
                f"what {cfg.pumps} pumps can push through this loop "
                f"(≈{reachable:.0f} L/min at 100%). The pumps will pin "
                "and the loop runs flow-short."
            ),
            source="estimate — pump curve ∩ system curve",
        ))

    # Rule 5b — the strainer (TI-045): its drop over flow squared depends on
    # its resistance alone, so the service rule reads the worst resistance
    # the run asks for.
    clogs = [st.clamp(e.value) for e in scenario.events
             if e.action == "set-strainer" and e.value is not None]
    clogs += [st.clamp(e.value if e.value is not None else 4.0)
              for e in scenario.events if e.action == "load-strainer"]
    if scenario.strainer is not None:
        clogs.append(scenario.strainer.multiplier)
    if clogs:
        worst_clog = max(clogs)
        due = worst_clog >= st.service_ratio()
        out.append(Validation(
            rule_id="strainer", level="warning" if due else "ok",
            message=(
                f"The strainer reaches {worst_clog:g}× its clean resistance "
                "in this run: its pressure drop over flow squared is past "
                f"{st.service_ratio():g}× clean, so it is due for cleaning."
                if due else
                "The strainer stays under its service point."
            ),
            source="estimate — service threshold; Lenovo's RM100 CDU guide "
                   "gives a 0.2 bar filter differential (/api/strainer)",
        ))

    # Rule 6 — the policy itself.
    if cfg.policy == "uncoordinated":
        out.append(Validation(
            rule_id="policy", level="warning",
            message=L(
                standard=(
                    "Uncoordinated mode: no rack-level policy, so the "
                    "IRC cap reads 'off' and each tray bank self-protects "
                    "on its own firmware trip. When the loop cannot "
                    "carry the heat (a starved facility branch on warm "
                    "water, in this model) this becomes a staggered "
                    "cascade of trips instead of a graceful shed. The "
                    "model's trays are trip-only: real trays throttle "
                    "their own clocks before a hard trip, so read this "
                    "mode as the worst case. Run both."
                ),
                novice=(
                    "The rack controller is switched off, so nothing "
                    "slows the computers down together and the speed "
                    "limit reads 'off'. Each bank of computers looks "
                    "after only itself: when its chips get too hot it "
                    "shuts off completely. If the building cannot "
                    "deliver enough water on a warm day, the banks shut "
                    "off one after another instead of all slowing a "
                    "little. In this model a bank is either at full "
                    "speed or off. Real computers also slow themselves "
                    "first, so this is the worst case. Run both modes "
                    "and compare."
                ),
                expert=(
                    "Uncoordinated: cap off, per-bank firmware trip only "
                    "(no local throttling modeled — worst case). Loop "
                    "shortfall → staggered trip cascade, not a shed."
                ),
            ),
            source="estimate — the IRC's coordinated-response claim, "
                   "inverted",
        ))

    # Rule 7 — a flat cap needs the controller that sets caps.
    if cfg.outage_policy == "flat-cap" and cfg.policy == "uncoordinated":
        out.append(Validation(
            rule_id="outage-policy", level="warning",
            message=(
                "The flat-cap outage policy has no effect in uncoordinated "
                "mode: with no rack-level policy nothing sets a cap, so a "
                "chiller outage runs at full power until banks trip."
            ),
            source="model rule — the flat cap is set by the Integrated "
                   "Rack Controller (PhysicsCDU/spec_ride_through.md)",
        ))

    # Rule — the manifold (DCI-068): the network must solve at the design
    # point, and the page says how uneven the split will be.
    man = scenario.manifold
    if man is not None and man.enabled:
        n = cfg.tray_groups
        try:
            net = mf.network(manifold_rig(man), n, cfg.min_supply_c,
                             man.branch_factor)
            sp = mf.split(net, cfg.flow_setpoint_lpm, None,
                          manifold_rig(man).k_design)
        except (mf.ManifoldError, ValueError, ZeroDivisionError) as exc:
            out.append(Validation(
                rule_id="manifold", level="error",
                message=f"The manifold network did not solve: {exc}.",
                source="PhysicsCDU/spec_manifold.md",
            ))
        else:
            spread = 100.0 * (max(sp.fractions) - min(sp.fractions)) * n
            level = "warning" if spread > 20.0 else "ok"
            out.append(Validation(
                rule_id="manifold", level=level,
                message=(
                    f"Manifold: header-to-branch ratio ε = {sp.epsilon:.3f}, "
                    f"{spread:.0f}% flow spread across {n} banks at "
                    f"{cfg.flow_setpoint_lpm} L/min, {sp.dp_kpa:.1f} kPa "
                    "across the manifold."
                    + (" The headers cost more than the branches: expect "
                       "the starved bank to run visibly hotter."
                       if level == "warning" else "")
                ),
                source="PhysicsCDU/spec_manifold.md (estimated pressure "
                       "drops; /api/manifold)",
            ))
    return out
