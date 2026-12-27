"""Use-case build sheets for the Dell Pro 14 Premium twin — backend data.
Every ``category_id``/``option_id`` must resolve against catalog.py
(enforced in tests/test_catalog.py). Times and counts in the outcomes are
the twin's illustrative arithmetic unless labelled otherwise; all three
cases are representative, not reported deployments."""

from __future__ import annotations

from .leveling import L
from .models import Stat, UseCase, UseCaseItem

USE_CASES: list[UseCase] = [
    UseCase(
        id="remote-worker-boot-loop",
        title="A remote worker's laptop that will not boot",
        summary=(
            "The trace itself: a boot loop at a kitchen table, repaired "
            "through the management engine over home Wi-Fi, with nothing "
            "put in a box."
        ),
        narrative=[
            (
                L(
                    standard=(
                        "A company with most of its staff at home has one failure "
                        "it dreads: a laptop whose Windows will not start. Every "
                        "tool it owns runs through an agent inside Windows, so the "
                        "laptop goes silent, and the only repair is a courier in "
                        "each direction and a bench visit between them. The twin "
                        "puts that round trip at about five working days, an "
                        "illustrative figure."
                    ),
                    novice=(
                        "Picture a company where most people work from "
                        "home. There is one fault it dreads above all: a "
                        "laptop on which Windows will not start. Every "
                        "tool the IT team owns works through a program "
                        "running inside Windows. If Windows is down, the "
                        "laptop simply goes silent. The only cure is to "
                        "send it in by courier, have a technician fix it "
                        "on a workbench, and send it back by courier. The "
                        "twin puts that round trip at about five working "
                        "days. That figure is an example, not a "
                        "measurement."
                    ),
                    expert=(
                        "The remote-first company's dreaded fault: "
                        "Windows will not start, every tool is in-band, "
                        "the laptop goes silent, and repair is a courier "
                        "each way plus a bench visit. About five working "
                        "days in the twin (illustrative)."
                    ),
                )
            ),
            (
                L(
                    standard=(
                        "With AMT provisioned in Admin Control Mode, Wi-Fi profiles "
                        "synchronized and a CIRA tunnel to the management server, "
                        "the same failure is a phone call. The technician powers "
                        "the laptop on into the recovery environment, gets the "
                        "consent code, and removes the bad update through the "
                        "hardware KVM. It works because three conditions hold: the "
                        "laptop is on its charger, the firmware knows the home "
                        "network, and the SSD still boots the recovery partition."
                    ),
                    novice=(
                        "Now give the same laptop a management engine "
                        "that has been fully set up. That means three "
                        "things. AMT, its management software, was set up "
                        "in Admin Control Mode, the mode with full "
                        "control. The home Wi-Fi's name and password were "
                        "copied into the firmware. And the engine keeps "
                        "an outgoing connection open to the management "
                        "server, called a CIRA tunnel. The same fault is "
                        "now a phone call. The technician switches the "
                        "laptop on from far away and has it start its "
                        "built-in repair system. The user reads out the "
                        "code on the screen to give permission. The "
                        "technician then removes the faulty update while "
                        "watching the laptop's real screen through "
                        "hardware KVM, the screen sharing that works "
                        "below Windows. It works because three things are "
                        "true. The laptop is plugged into its charger. "
                        "The firmware knows the home network. And the SSD "
                        "can still start the repair system."
                    ),
                    expert=(
                        "With AMT in Admin Control Mode, Wi-Fi profiles "
                        "synchronized and a CIRA tunnel up, the fault is "
                        "a phone call: power on into WinRE, take the "
                        "consent code, remove the bad update over "
                        "hardware KVM. Three conditions: on AC, a known "
                        "home network, an SSD that still boots the "
                        "recovery partition."
                    ),
                )
            ),
        ],
        config=[
            UseCaseItem(category_id="management-tier", option_id="vpro-enterprise", qty=1,
                        rationale="AMT is the out-of-band channel; without it there is no trace."),
            UseCaseItem(category_id="provisioning", option_id="acm", qty=1,
                        rationale="Full feature set, and out-of-band over Wi-Fi."),
            UseCaseItem(category_id="connectivity", option_id="wifi-profile-sync", qty=1,
                        rationale="The firmware must hold the home network's profile before the day it is needed."),
            UseCaseItem(category_id="connectivity", option_id="cira-tunnel", qty=1,
                        rationale="The laptop is behind a home router; it has to make the call."),
            UseCaseItem(category_id="remote-actions", option_id="power-control", qty=1,
                        rationale="The user powered it off; someone has to power it on into recovery."),
            UseCaseItem(category_id="remote-actions", option_id="ocr-winre", qty=1,
                        rationale="The recovery target that works over Wi-Fi."),
            UseCaseItem(category_id="remote-actions", option_id="kvm", qty=1,
                        rationale="The repair is done on the laptop's real screen."),
            UseCaseItem(category_id="consent", option_id="consent-kvm", qty=1,
                        rationale="The worker is present and should agree to being watched."),
            UseCaseItem(category_id="power", option_id="on-ac", qty=1,
                        rationale="With the host off, the engine is awake on AC only."),
        ],
        outcomes=[
            Stat(label="Devices shipped", value="0 (computed in the trace)"),
            Stat(label="Failure to hand-back", value="about 70 minutes (illustrative)"),
            Stat(label="Same steps, no out-of-band", value="1 shipped, about 5 working days (illustrative)"),
            Stat(label="User actions", value="2: a phone call and a consent code"),
        ],
    ),
    UseCase(
        id="field-engineer-on-5g",
        title="A field engineer whose only link is 5G",
        summary=(
            "The honest negative: on cellular alone the in-band agent "
            "works and the out-of-band channel does not exist."
        ),
        narrative=[
            (
                L(
                    standard=(
                        "A field engineer orders the 5G option and works from a "
                        "van, never near Wi-Fi the laptop knows. While Windows "
                        "runs, the fleet sees the laptop normally: the agent "
                        "checks in over the modem like any other traffic. That is "
                        "the whole of the management story on this link."
                    ),
                    novice=(
                        "A field engineer orders the laptop with the 5G "
                        "modem and works out of a van. The laptop is "
                        "never near a Wi-Fi network it knows. As long as "
                        "Windows is running, the IT team sees the laptop "
                        "as usual. The management program inside Windows "
                        "reports in over the mobile network, just like "
                        "any other internet traffic. On this kind of "
                        "connection, that is everything management can "
                        "do."
                    ),
                    expert=(
                        "A field engineer on the 5G option, never on "
                        "known Wi-Fi. While Windows runs the in-band "
                        "agent checks in over the modem as ordinary "
                        "traffic. That is the entire management story on "
                        "this link."
                    ),
                )
            ),
            (
                L(
                    standard=(
                        "If Windows fails to boot in the van, nothing answers. The "
                        "management engine cannot drive the modem, so the engine's "
                        "reachability function returns false for a cellular-only "
                        "laptop whatever its power state, and the test suite pins "
                        "that. The practical plan is a known Wi-Fi network the "
                        "firmware already holds a profile for, such as the "
                        "engineer's own phone hotspot joined once in advance; the "
                        "twin offers that as a reading of how profile "
                        "synchronization works, not as a documented Dell "
                        "procedure. The DellProRugged14 twin covers the laptop "
                        "built for this kind of work."
                    ),
                    novice=(
                        "If Windows fails to start while the engineer is "
                        "in the van, nothing answers. The management "
                        "engine has no way to use the 5G modem. So the "
                        "function in the twin that works out whether a "
                        "laptop can be reached gives the answer no for a "
                        "laptop with only a mobile connection, whether it "
                        "is on, off or plugged in. The twin's tests make "
                        "sure that stays so. The sensible plan is to make "
                        "sure there is one Wi-Fi network the firmware "
                        "already knows. The engineer's own phone, used as "
                        "a hotspot and joined once ahead of time, would "
                        "do. The twin suggests this from the way the "
                        "copying of Wi-Fi profiles works. It is not a "
                        "procedure Dell has published. The "
                        "DellProRugged14 twin covers the laptop that is "
                        "built for this kind of work."
                    ),
                    expert=(
                        "Windows fails in the van and nothing answers: "
                        "the engine cannot drive the modem, so "
                        "reachability is false for a cellular-only laptop "
                        "in every power state, test-pinned. Practical "
                        "plan: a Wi-Fi network the firmware already "
                        "holds, such as the engineer's hotspot joined "
                        "once in advance. That is the twin's reading of "
                        "profile sync, not a Dell procedure. See the "
                        "DellProRugged14 twin."
                    ),
                )
            ),
        ],
        config=[
            UseCaseItem(category_id="connectivity", option_id="wwan-5g", qty=1,
                        rationale="The link the work needs, and one the firmware cannot use."),
            UseCaseItem(category_id="consoles", option_id="in-band-agent", qty=1,
                        rationale="Carries all management while Windows is up."),
            UseCaseItem(category_id="management-tier", option_id="vpro-enterprise", qty=1,
                        rationale="Still worth having for the days the laptop is on known Wi-Fi."),
            UseCaseItem(category_id="connectivity", option_id="wifi-profile-sync", qty=1,
                        rationale="A pre-joined hotspot is the fallback path."),
            UseCaseItem(category_id="power", option_id="battery-60", qty=1,
                        rationale="Away from sockets; note that off and on battery is unreachable anyway."),
        ],
        outcomes=[
            Stat(label="In-band over 5G", value="works while Windows runs"),
            Stat(label="Out-of-band over 5G", value="none: AMT has no cellular path"),
            Stat(label="Boot failure on cellular only", value="1 device shipped (computed)"),
        ],
    ),
    UseCase(
        id="office-fleet-after-hours",
        title="An office fleet patched after hours",
        summary=(
            "Docked laptops on AC, woken at night, updated and shut down, "
            "with desk-side visits kept for hardware faults."
        ),
        narrative=[
            (
                L(
                    standard=(
                        "A firm with a few thousand laptops left docked on desks "
                        "overnight wants firmware and operating-system updates "
                        "applied while nobody is working. On AC the management "
                        "engine is awake with the host off, so the console can "
                        "power each laptop on, let the in-band agent do the "
                        "update, and power it off again. The out-of-band channel "
                        "does the part the agent cannot: starting a machine that "
                        "is off."
                    ),
                    novice=(
                        "A firm has a few thousand laptops. At night they "
                        "are left on their desks, plugged into docks. The "
                        "firm wants updates to firmware and to Windows "
                        "put on while nobody is working. A laptop on "
                        "mains power keeps its management engine awake "
                        "even when the laptop itself is switched off. So "
                        "the console can switch each laptop on, let the "
                        "management program inside Windows do the "
                        "updating, and then switch the laptop off again. "
                        "The management engine does the one thing the "
                        "program inside Windows cannot do. It starts a "
                        "machine that is off."
                    ),
                    expert=(
                        "A few thousand laptops docked overnight. On AC "
                        "the engine is awake with the host off, so the "
                        "console powers each on, lets the in-band agent "
                        "update, and powers it off. Out-of-band does what "
                        "the agent cannot: start a machine that is off."
                    ),
                )
            ),
            (
                L(
                    standard=(
                        "Here the consent policy is the real decision. Unattended "
                        "work needs consent switched off for power control, and "
                        "most firms keep it on for KVM, so a laptop that fails "
                        "its update waits for its owner in the morning. Desk-side "
                        "visits remain for what no firmware can fix: a dead SSD, "
                        "a cracked panel. The DellThinClient twin is the opposite "
                        "answer to the same problem, an endpoint with nothing on "
                        "it to repair; the DellOpenManageEnterprise twin shows the "
                        "same baseline-and-window discipline for servers."
                    ),
                    novice=(
                        "The real decision here is about permission. For "
                        "work to happen with nobody present, the firm has "
                        "to stop asking the user's permission for "
                        "switching laptops on and off. Most firms still "
                        "ask for permission before anyone can see the "
                        "screen. So if an update goes wrong on a laptop "
                        "overnight, that laptop waits until its owner "
                        "arrives in the morning. Someone still has to "
                        "visit the desk for faults that no firmware can "
                        "fix, such as a dead SSD or a cracked screen. Two "
                        "other twins are worth a look. The DellThinClient "
                        "twin answers the same problem the opposite way, "
                        "with a desk device that has nothing on it to "
                        "repair. The DellOpenManageEnterprise twin shows "
                        "the same routine of an agreed set of versions "
                        "and an agreed time window, for servers."
                    ),
                    expert=(
                        "The decision is consent policy: unattended work "
                        "needs consent off for power control, and most "
                        "firms keep it on for KVM, so a failed update "
                        "waits for its owner. Desk-side visits remain for "
                        "dead SSDs and cracked panels. Compare the "
                        "DellThinClient twin (nothing to repair) and "
                        "DellOpenManageEnterprise (baseline and window, "
                        "for servers)."
                    ),
                )
            ),
        ],
        config=[
            UseCaseItem(category_id="management-tier", option_id="vpro-enterprise", qty=1,
                        rationale="Remote power-on is an AMT function."),
            UseCaseItem(category_id="provisioning", option_id="acm", qty=1,
                        rationale="Unattended actions need consent to be a policy, not a mandate."),
            UseCaseItem(category_id="remote-actions", option_id="power-control", qty=1,
                        rationale="Wake, update, shut down."),
            UseCaseItem(category_id="consoles", option_id="in-band-agent", qty=1,
                        rationale="The agent does the patching once Windows is up."),
            UseCaseItem(category_id="consoles", option_id="dell-command-vpro", qty=1,
                        rationale="Out-of-band actions from the console the firm already runs."),
            UseCaseItem(category_id="consent", option_id="consent-kvm", qty=1,
                        rationale="Screens stay private; failures wait for the owner."),
            UseCaseItem(category_id="power", option_id="on-ac", qty=1,
                        rationale="Docked overnight is what makes the laptops reachable when off."),
        ],
        outcomes=[
            Stat(label="Reachable when off", value="only the laptops left on AC"),
            Stat(label="Desk-side visits", value="kept for hardware faults"),
            Stat(label="Unattended KVM", value="not under this consent policy"),
        ],
    ),
]
