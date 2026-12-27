"""What the provision step takes over a slow or failing WAN (DCI-265). Pure.

The trace gives provisioning 240 s and no link speed. This model adds one. All
endpoints pull at the same time over one site link, so the work is
W = endpoints x image size x 8 bits and the transfer alone takes t = W / B. A
fixed verify-and-install time I follows.

The link is up for a mean time U and then down for a mean time D, both
exponential, and starts up. Every outage also costs a reconnect time r.

* Resume: progress survives an outage. E[T] = t + (t / U)(D + r) + I.
* Restart: an outage loses the whole pull.
  E[T] = (U + D + r)(e^(t / U) - 1) + I.

The reconnect is charged in both cases. Because e^x - 1 >= x, resume can then
never be slower than restart, whatever the inputs. (The spec charged it only to
resume, which makes restart look better on a very fast link.)

Every input is illustrative: no image size, link speed or outage rate here
comes from Dell, and that a download resumes is the trace's own claim. Real
outages cluster, and endpoints may not pull in lockstep; neither is modelled.
"""

from __future__ import annotations

import math

from .leveling import L
from .models import WanInput, WanProvision, WanRequest, WanRow

#: The provision step's length in the trace (elapsed 360 s to 600 s).
TRACE_PROVISION_S = 240.0
LINKS_MBPS = (1000.0, 100.0, 50.0, 20.0, 10.0)
DEFAULTS = WanRequest()


def work_megabits(q: WanRequest) -> float:
    return q.endpoints * q.image_gb * 8_000.0


def transfer_s(q: WanRequest, link_mbps: float) -> float:
    return work_megabits(q) / link_mbps


def clean_s(q: WanRequest, link_mbps: float) -> float:
    return transfer_s(q, link_mbps) + q.install_s


def resume_s(q: WanRequest, link_mbps: float) -> float:
    t = transfer_s(q, link_mbps)
    outages = t / (q.up_min * 60)
    return t + outages * (q.down_min * 60 + q.reconnect_s) + q.install_s


def restart_s(q: WanRequest, link_mbps: float) -> float:
    up = q.up_min * 60
    cycle = up + q.down_min * 60 + q.reconnect_s
    return cycle * math.expm1(transfer_s(q, link_mbps) / up) + q.install_s


def implied_link_mbps(q: WanRequest, provision_s: float = TRACE_PROVISION_S) -> float:
    """The outage-free link on which provisioning takes ``provision_s``."""
    if provision_s <= q.install_s:
        raise ValueError("the install time alone fills the provision step")
    return work_megabits(q) / (provision_s - q.install_s)


def row(q: WanRequest, link_mbps: float) -> WanRow:
    return WanRow(
        link_mbps=link_mbps,
        clean_min=clean_s(q, link_mbps) / 60,
        resume_min=resume_s(q, link_mbps) / 60,
        restart_min=restart_s(q, link_mbps) / 60,
        expected_outages=transfer_s(q, link_mbps) / (q.up_min * 60),
    )


def table(q: WanRequest = DEFAULTS) -> list[WanRow]:
    return [row(q, link) for link in LINKS_MBPS]


def build(q: WanRequest = DEFAULTS) -> WanProvision:
    def given(id: str, label: str, value: float, unit: str) -> WanInput:
        return WanInput(
            id=id, label=label, value=value, unit=unit, basis="illustrative"
        )

    return WanProvision(
        inputs=[
            given("endpoints", "Devices pulling at once", q.endpoints, "devices"),
            given("imageGb", "Download for each device", q.image_gb, "GB"),
            given("linkMbps", "Site link", q.link_mbps, "Mb/s"),
            given("upMin", "Mean time between outages", q.up_min, "min"),
            given("downMin", "Mean length of an outage", q.down_min, "min"),
            given("reconnectS", "Reconnect after an outage", q.reconnect_s, "s"),
            given("installS", "Verify and install", q.install_s, "s"),
        ],
        total_gb=q.endpoints * q.image_gb,
        trace_provision_s=TRACE_PROVISION_S,
        implied_link_mbps=implied_link_mbps(q),
        link_up_fraction=q.up_min / (q.up_min + q.down_min),
        selected=row(q, q.link_mbps),
        rows=table(q),
        lesson=L(
            novice=(
                "If the connection drops halfway through a short download, "
                "starting over costs little. If the download takes hours, the "
                "connection will probably drop before it ends, and starting "
                "over can happen again and again. Carrying on from where it "
                "stopped avoids that."
            ),
            standard=(
                "On a fast link it hardly matters whether a download resumes. "
                "Once the download lasts about as long as the time between "
                "outages, it matters a great deal: restart time grows "
                "exponentially, and resume time grows in proportion."
            ),
            expert=(
                "Resume is linear in t/U; restart is exponential in it."
            ),
        ),
    )
