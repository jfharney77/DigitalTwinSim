"""The ``dimm-fails`` trace: one of twelve DIMMs dies.

Every channel has one socket, so a dead module empties a channel. Dell's R7615
installation page allows an odd count, so eleven may run and no partner has to
come out; it warns that the build loses performance and gives no figure, so the
trace carries no bandwidth while a channel is empty. No FastAPI, no IO, no
clock, no randomness (AST-checked).

That the BIOS maps the failed module out at the next restart is the twin's
assumption, and so is every time.
"""

from __future__ import annotations

from .engine import DIMMS
from .leveling import L
from .models import PopulationState, ScenarioInfo, SourceLink
from .rules import (
    INSTALL_URL,
    MEMORY_RULE_BY_ID,
    SOCKETS,
    Build,
    evaluate_population,
    run_mts,
)

SCENARIO_ID = "dimm-fails"
FAILED = "dimm-c"
DIMM_GB = Build().dimm_gb

STORY = ScenarioInfo(
    id="label-and-gpus",
    name="Memory speed and GPUs",
    summary="The page default's memory speed, the 6400 MT/s upgrade, then two GPUs against the kit's rules.",
    hero_metric="peak memory bandwidth",
    basis="Dell's product page and manual. Times are illustrative.",
)

SCENARIO = ScenarioInfo(
    id=SCENARIO_ID,
    name="A DIMM fails",
    summary=L(
        novice=(
            "One of the twelve memory sticks breaks. The server can run on the other eleven while a "
            "new one is on its way, but one of the processor's twelve paths to memory sits empty."
        ),
        standard=(
            "One of twelve DIMMs fails. Eleven is an allowed count, so nothing healthy has to come "
            "out, but the build is unbalanced until the replacement arrives."
        ),
        expert="1 of 12 RDIMMs fails; run 11 (odd allowed, unbalanced) until replaced.",
    ),
    hero_metric="healthy modules removed",
    basis=(
        "Allowed counts and warnings: the R7615 manual's memory installation guidelines. That the "
        "BIOS maps the failed module out at restart, which channel fails and all times are the "
        "twin's assumptions."
    ),
    sources=[SourceLink(label="R7615 Installation and Service Manual: memory module installation guidelines",
                        url=INSTALL_URL)],
)

SCENARIOS = [STORY, SCENARIO]


def _state(step: int, phase: str, label: str, description: str, regions: list[str], *, fitted: int,
           in_use: int, elapsed: int, failed: str = FAILED, cost: int = 1) -> PopulationState:
    p = evaluate_population(in_use, DIMM_GB)
    return PopulationState(
        step=step, phase=phase, label=label, description=description, active_regions=regions,
        dimms_fitted=fitted, channels_populated=p.channels, memory_gb=p.memory_gb,
        dimm_run_mts=run_mts(Build().dimm_mts), peak_bandwidth_gbs=p.peak_bandwidth_gbs,
        # Modules taken out, less the failed one. Nothing healthy is ever pulled here.
        healthy_removed=max(0, SOCKETS - fitted - 1), failed_dimm=failed,
        rule_text=MEMORY_RULE_BY_ID[p.flag].text if p.flag else "",
        elapsed_seconds=elapsed, cycle_cost=cost,
    )


def simulate_dimm_fails() -> list[PopulationState]:
    """Twelve, then one failure, a choice, a removal and a replacement."""
    full = evaluate_population(SOCKETS, DIMM_GB)
    one = evaluate_population(SOCKETS - 1, DIMM_GB)
    two = evaluate_population(SOCKETS - 2, DIMM_GB)
    peak = f"{full.peak_bandwidth_gbs:g}"
    allowed = MEMORY_RULE_BY_ID["any-count-to-twelve"].text
    same = MEMORY_RULE_BY_ID["same-capacity"].text
    return [
        _state(0, "all-twelve", f"Twelve 64 GB DIMMs on twelve channels: {full.memory_gb} GB, {peak} GB/s peak",
               L(
                   novice=(
                       f"The server starts this story healthy. All twelve memory slots hold a 64 GB "
                       f"stick, one for each of the processor's twelve memory channels (its separate "
                       f"paths to memory). That is {full.memory_gb} GB, and at most {peak} gigabytes a "
                       f"second. There is no spare slot anywhere."
                   ),
                   plain=(
                       f"Twelve 64 GB sticks fill the twelve slots, one per memory channel: "
                       f"{full.memory_gb} GB and a ceiling of {peak} GB/s. No slot is spare."
                   ),
                   standard=(
                       f"12 x 64 GB, one DIMM per channel: {full.memory_gb} GB, {peak} GB/s peak. There "
                       f"is no spare socket."
                   ),
                   technical=f"1 DPC on 12 channels, {full.memory_gb} GB, {peak} GB/s peak, no spare socket.",
                   expert=f"12 x 64, {full.memory_gb} GB, {peak} GB/s.",
               ),
               list(DIMMS), fitted=SOCKETS, in_use=SOCKETS, elapsed=0, failed=""),
        _state(1, "dimm-errors", "The DIMM on channel C reports errors that cannot be corrected",
               L(
                   novice=(
                       "The memory stick in channel C starts returning wrong data that the server "
                       "cannot repair on the spot. Ordinary small errors are fixed as they happen; "
                       "this kind is not, so the stick can no longer be trusted."
                   ),
                   plain=(
                       "The stick on channel C returns errors the server cannot repair, so it can no "
                       "longer be trusted."
                   ),
                   standard=(
                       "The channel C module reports uncorrectable errors. The counters have not moved "
                       "yet: the module is still mapped in."
                   ),
                   technical="Uncorrectable ECC errors on channel C; population unchanged until restart.",
                   expert="Ch C UCE; still mapped.",
               ),
               [FAILED], fitted=SOCKETS, in_use=SOCKETS, elapsed=5, cost=2),
        _state(2, "mapped-out", f"The server restarts on eleven: {one.memory_gb} GB, bandwidth not published",
               L(
                   novice=(
                       f"The server restarts and leaves the bad stick out, although it is still in its "
                       f"slot. Eleven sticks are in use, so there is {one.memory_gb} GB, 64 GB less "
                       f"than before. One memory channel now has nothing on it. Dell says a lopsided "
                       f"set like this is slower and does not say by how much, so no speed figure is "
                       f"shown. That the server leaves the stick out by itself is our assumption."
                   ),
                   plain=(
                       f"After a restart the bad stick is left out: {one.memory_gb} GB on eleven "
                       f"channels. It is slower, and Dell gives no figure for how much. (The automatic "
                       f"leaving-out is assumed.)"
                   ),
                   standard=(
                       f"Assumed BIOS behaviour: the module is mapped out at restart. {one.channels} "
                       f"channels, {one.memory_gb} GB. The build is unbalanced, and Dell publishes no "
                       f"bandwidth for it."
                   ),
                   technical=(
                       f"Module mapped out at POST (assumed): {one.channels} channels, {one.memory_gb} GB, "
                       f"unbalanced interleave, peak not published."
                   ),
                   expert=f"Mapped out (assumed): 11 ch, {one.memory_gb} GB, BW n/p.",
               ),
               [FAILED, "cpu"], fitted=SOCKETS, in_use=one.count, elapsed=300, cost=3),
        _state(3, "run-or-pull", "Run on eleven: Dell allows an odd count, and pulling a partner buys nothing",
               L(
                   novice=(
                       f"Should a second, healthy stick come out to make an even number? Dell's manual "
                       f"says an odd number is allowed. Ten sticks would still leave the set lopsided, "
                       f"with two channels empty instead of one, and would give up another 64 GB "
                       f"({two.memory_gb} GB in all). So the healthy sticks stay, and the server runs "
                       f"on eleven while the new part is on its way."
                   ),
                   plain=(
                       f"No healthy stick has to come out: an odd number is allowed. Ten would be just "
                       f"as lopsided and leave only {two.memory_gb} GB."
                   ),
                   standard=(
                       f"{allowed} Eleven may run. Emptying a second socket would give ten channels and "
                       f"{two.memory_gb} GB, still unbalanced, so it gains nothing the manual states."
                   ),
                   technical=(
                       f"11 is in the A1-A12 order (odd allowed). 10 DIMMs: {two.memory_gb} GB, also "
                       f"unbalanced; no documented reason to pull a partner."
                   ),
                   expert=f"Odd OK; don't pull a partner (10 = {two.memory_gb} GB, still unbalanced).",
               ),
               ["cpu", *DIMMS], fitted=SOCKETS, in_use=one.count, elapsed=360),
        _state(4, "remove-failed", "Powered off, the failed DIMM comes out: eleven fitted, none healthy removed",
               L(
                   novice=(
                       "The server is shut down, the lid comes off and only the broken stick is taken "
                       "out. Every healthy stick stays where it is. The server starts again on the same "
                       "eleven it was already using. Whether to open it now or wait until the new part "
                       "is in hand is the owner's choice; this story opens it now."
                   ),
                   plain=(
                       "With the power off, only the broken stick is removed. The server comes back on "
                       "the same eleven."
                   ),
                   standard=(
                       f"Service: power off, remove the failed module only. {one.channels} channels and "
                       f"{one.memory_gb} GB as before; the warning about unbalanced memory still applies. "
                       f"Removing it before the part arrives is this story's choice."
                   ),
                   technical=f"Failed RDIMM removed offline; {one.count} fitted and in use, {one.memory_gb} GB.",
                   expert="Failed module pulled; 11 fitted.",
               ),
               [FAILED], fitted=one.count, in_use=one.count, elapsed=1200, cost=2),
        _state(5, "restored", f"The replacement goes in: {full.memory_gb} GB and {peak} GB/s peak again",
               L(
                   novice=(
                       f"The new stick arrives. It has to be the same 64 GB size as the others. With "
                       f"the power off it goes into the empty slot, and the server is back to "
                       f"{full.memory_gb} GB on twelve channels, at most {peak} gigabytes a second."
                   ),
                   plain=(
                       f"A new 64 GB stick fills the slot: {full.memory_gb} GB and {peak} GB/s at most, "
                       f"as at the start."
                   ),
                   standard=(
                       f"A like-for-like 64 GB RDIMM goes in ({same}). Twelve channels, "
                       f"{full.memory_gb} GB, {peak} GB/s peak."
                   ),
                   technical=f"Matched 64 GB RDIMM refitted: 12 channels, {full.memory_gb} GB, {peak} GB/s peak.",
                   expert=f"12 x 64 restored: {peak} GB/s.",
               ),
               ["cpu", *DIMMS], fitted=SOCKETS, in_use=SOCKETS, elapsed=14400, failed=""),
    ]
