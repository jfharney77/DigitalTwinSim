"""Full-trace invariants for the ConnectX-8 transfer engine: assert over the
whole simulate() trace, no HTTP layer."""

from __future__ import annotations

from app.anatomy import ANATOMY, LINK_GBPS, RDMA_PATH, SOCKET_PATH
from app.engine import (
    ARITHMETIC,
    CONTROL_CALLS,
    CONTROL_PHASES,
    DATA_PHASES,
    MESSAGE_GB,
    MESSAGES_PER_TENSOR,
    PHASE_ORDER,
    REGISTER_MS,
    SETUP_MS,
    TENSOR_GB,
    control_calls_through,
    host_memory_writes,
    kernel_crossings_per_message,
    simulate,
    socket_transfer_ms,
    transfer_ms,
)
from app.models import DataPath
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PROFILE = TraceProfile(phases=list(PHASE_ORDER), anatomy=ANATOMY)
KIND = {r.id: r.kind for r in ANATOMY.regions}
QP_ORDER = ["none", "reset", "init", "rtr", "rts"]


def _first(phase: str) -> int:
    return next(i for i, s in enumerate(simulate()) if s.phase == phase)


def _kinds(state) -> set[str]:
    return {KIND[r] for r in state.active_regions}


def test_trace_invariants():
    """Steps from zero, phases in order and all reached, the clock advancing,
    only real regions lit, every step at least one cycle — and deterministic."""
    assert_trace_invariants(simulate(), PROFILE)
    assert_deterministic(simulate)


def test_engine_is_pure():
    import app.engine as engine_module

    assert_engine_is_pure(engine_module)


# --- the hero counters, both halves ------------------------------------------


def test_host_memory_copies_and_kernel_crossings_are_zero_on_every_step():
    """The hero counters. No step writes a payload byte into host RAM, and
    no step costs a system call per message."""
    for s in simulate():
        assert s.host_memory_copies == 0, f"step {s.step} ({s.phase})"
        assert s.kernel_crossings_per_message == 0, f"step {s.step} ({s.phase})"


def test_the_zeros_are_counted_from_the_drawn_path_not_asserted():
    """The zeros are the path model run on the RDMA path on the map — and
    the same functions run on the socket path on the same map are not zero,
    so the model is able to say something else."""
    assert host_memory_writes(RDMA_PATH) == 0
    assert kernel_crossings_per_message(RDMA_PATH) == 0
    assert host_memory_writes(SOCKET_PATH) == 4
    assert kernel_crossings_per_message(SOCKET_PATH) == 2
    for s in simulate():
        assert s.host_memory_copies == host_memory_writes(RDMA_PATH)
        assert s.kernel_crossings_per_message == kernel_crossings_per_message(RDMA_PATH)


def test_the_path_model_counts_by_region_kind():
    """Each visit to host RAM or a socket buffer is one write into host
    memory; each visit to a kernel stack is one system call. Classic RDMA
    with a host-RAM buffer (no GPUDirect) lands between the two routes."""
    socket_kinds = [KIND[r] for r in SOCKET_PATH.region_ids]
    assert socket_kinds.count("hostmemory") == 2
    assert socket_kinds.count("kernelstack") == 2
    host_registered = DataPath(
        id="rdma-host", kind="rdma", label="RDMA, host-memory buffer",
        region_ids=[
            "gpu-mem-a", "pcie-a", "host-ram-a", "nic-a", "wire", "nic-b",
            "host-ram-b", "pcie-b", "gpu-mem-b",
        ],
        description="no GPUDirect",
    )
    assert host_memory_writes(host_registered) == 2
    assert kernel_crossings_per_message(host_registered) == 0


def test_the_counterfactual_ledgers_follow_the_payload():
    """The socket path's totals are its per-message counts times what has
    actually been delivered; its per-message counts show only while data
    moves."""
    for s in simulate():
        assert s.cf_host_bytes_written_gb == 4 * s.payload_delivered_gb, s.step
        assert s.cf_kernel_crossings == 2 * s.messages_completed, s.step
        if s.phase in DATA_PHASES:
            assert (s.cf_host_memory_copies, s.cf_kernel_crossings_per_message) == (4, 2)
        else:
            assert (s.cf_host_memory_copies, s.cf_kernel_crossings_per_message) == (0, 0)
    last = simulate()[-1]
    assert last.cf_host_bytes_written_gb == 512 and last.cf_kernel_crossings == 256


# --- the kernel leaves the data path -----------------------------------------


def test_no_kernel_region_and_no_host_ram_is_lit_while_data_moves():
    """From armed through reuse nothing in the kernel row is lit: not the
    control path, not the TCP/IP stack, not host RAM."""
    for s in simulate():
        if s.phase == "armed" or s.phase in DATA_PHASES:
            assert not _kinds(s) & {"control", "kernelstack", "hostmemory"}, s.step


def test_the_tcp_stack_and_host_ram_are_never_lit_at_all():
    """They are on the map for the counterfactual. The trace never uses them."""
    for s in simulate():
        assert not _kinds(s) & {"kernelstack", "hostmemory"}, s.step


def test_the_control_path_is_lit_in_exactly_the_control_phases():
    lit = {s.phase for s in simulate() if "control" in _kinds(s)}
    assert lit == set(CONTROL_PHASES) == {"open", "register", "connect", "teardown"}
    for s in simulate():
        if "control" in _kinds(s):
            assert {"rdma-control-a", "rdma-control-b"} <= set(s.active_regions), s.step


def test_kernel_calls_grow_only_in_control_phases_and_are_flat_in_between():
    """The kernel's work is counted, not hidden: the ledger grows by exactly
    its listed calls in each control phase and by nothing anywhere else."""
    trace = simulate()
    assert trace[0].control_path_kernel_calls == 0
    for prev, cur in zip(trace, trace[1:]):
        grew = cur.control_path_kernel_calls - prev.control_path_kernel_calls
        if cur.phase in CONTROL_CALLS and cur.phase != prev.phase:
            assert grew == 2 * len(CONTROL_CALLS[cur.phase]), cur.step
        else:
            assert grew == 0, cur.step
    for s in trace:
        assert s.control_path_kernel_calls == control_calls_through(s.phase)
    armed = trace[_first("armed")].control_path_kernel_calls
    assert armed == 16
    for s in trace:
        if s.phase == "armed" or s.phase in DATA_PHASES:
            assert s.control_path_kernel_calls == armed, s.step
    assert trace[-1].control_path_kernel_calls == 26


def test_setup_comes_first_and_the_kernel_returns_only_at_the_end():
    assert _first("open") < _first("register") < _first("connect") < _first("transfer")
    assert _first("teardown") == len(simulate()) - 1


# --- setup, the honest cost --------------------------------------------------


def test_the_unique_longest_stage_is_a_whole_tensor_in_one_step():
    """Since the 2026-12-05 rebuild (DCI-020) registration is 8 ms, so the
    step that covers the most time is the reuse step: 640 ms, one whole
    tensor. Dwell follows time: no step that covers less time dwells longer."""
    trace = simulate()
    top = max(s.cycle_cost for s in trace)
    longest = [s for s in trace if s.cycle_cost == top]
    assert len(longest) == 1 and longest[0].phase == "reuse"
    spans = [b.elapsed_ms - a.elapsed_ms for a, b in zip(trace, trace[1:])]
    assert max(spans) == spans[longest[0].step - 1] == transfer_ms(TENSOR_GB)
    assert trace[_first("register")].cycle_cost == min(s.cycle_cost for s in trace)


def test_registration_is_inside_nvidias_bound_and_shorter_than_the_transfer():
    """NVIDIA's GPUDirect RDMA guide: pinning GPU memory takes "up to
    milliseconds". The trace's registration must stay inside that reading
    (single-digit milliseconds), and the old claim that setup outlasts the
    transfer must not come back."""
    trace = simulate()
    assert trace[_first("connect")].elapsed_ms == SETUP_MS == ARITHMETIC.setup_ms == 108
    register = trace[_first("register")]
    spent = register.elapsed_ms - trace[_first("open")].elapsed_ms
    assert spent == REGISTER_MS == 8
    assert 1 <= spent < 10
    assert SETUP_MS < transfer_ms(TENSOR_GB)
    # The cost that remains is the kernel's: registration is a kernel call
    # on each server and pins the whole region.
    assert register.control_path_kernel_calls - trace[_first("open")].control_path_kernel_calls == 2
    assert register.pinned_gb == TENSOR_GB


def test_memory_is_pinned_before_any_byte_moves_and_released_at_the_end():
    trace = simulate()
    reg, down = _first("register"), _first("teardown")
    for i, s in enumerate(trace):
        assert s.pinned_gb == (TENSOR_GB if reg <= i < down else 0), s.step
        if s.payload_delivered_gb > 0 and i < down:
            assert s.pinned_gb >= TENSOR_GB, s.step
    assert trace[reg].payload_delivered_gb == 0


def test_the_queue_pair_only_moves_forward_and_data_needs_ready_to_send():
    trace = simulate()
    states = [s.queue_pair_state for s in trace[:-1]]
    idx = [QP_ORDER.index(q) for q in states]
    assert idx == sorted(idx)
    assert trace[_first("open")].queue_pair_state == "reset"
    assert trace[_first("connect")].queue_pair_state == "rts"
    assert trace[-1].queue_pair_state == "none"
    for s in trace:
        if s.link_gbps > 0:
            assert s.queue_pair_state == "rts", s.step


def test_reuse_pays_no_setup():
    """The second tensor adds exactly its transfer time and no kernel call."""
    trace = simulate()
    reuse, before = trace[_first("reuse")], trace[_first("reuse") - 1]
    assert reuse.control_path_kernel_calls == before.control_path_kernel_calls
    assert reuse.elapsed_ms - before.elapsed_ms == transfer_ms(TENSOR_GB)
    assert reuse.payload_delivered_gb - before.payload_delivered_gb == TENSOR_GB
    assert reuse.pinned_gb == before.pinned_gb


# --- the payload ledger and its arithmetic -----------------------------------


def test_delivered_is_exactly_messages_times_message_size():
    trace = simulate()
    for s in trace:
        assert s.payload_delivered_gb == s.messages_completed * MESSAGE_GB, s.step
    delivered = [s.payload_delivered_gb for s in trace]
    assert delivered == sorted(delivered)
    assert delivered[0] == 0 and delivered[-1] == 2 * TENSOR_GB == 128
    assert MESSAGES_PER_TENSOR * MESSAGE_GB == TENSOR_GB


def test_nothing_is_delivered_before_the_transfer():
    trace = simulate()
    for s in trace[: _first("transfer")]:
        assert s.payload_delivered_gb == 0 and s.link_gbps == 0, s.step


def test_transfer_time_is_the_link_rate_exactly():
    """Every step that delivers payload advances the clock by exactly
    gigabytes x 8 / 800 Gb/s — integer milliseconds, no tolerance."""
    trace = simulate()
    assert transfer_ms(64) == 640 and transfer_ms(32) == 320
    for prev, cur in zip(trace, trace[1:]):
        moved = cur.payload_delivered_gb - prev.payload_delivered_gb
        if moved:
            assert cur.elapsed_ms - prev.elapsed_ms == moved * 8 * 1000 // LINK_GBPS, cur.step
            assert (moved * 8 * 1000) % LINK_GBPS == 0
            assert cur.link_gbps == LINK_GBPS
        else:
            assert cur.link_gbps == 0, cur.step


def test_the_link_is_busy_exactly_when_payload_moves_and_never_above_rating():
    for s in simulate():
        assert 0 <= s.link_gbps <= 800
        assert (s.link_gbps > 0) == (s.phase in {"transfer", "reuse"}), s.step


def test_moving_data_lights_the_whole_rdma_path_and_the_sender_only():
    """GPU memory to GPU memory in lockstep; the receiving application is
    not involved in an RDMA write."""
    for s in simulate():
        if s.link_gbps > 0:
            assert set(RDMA_PATH.region_ids) <= set(s.active_regions), s.step
            assert "app-a" in s.active_regions and "app-b" not in s.active_regions


def test_the_socket_path_is_slower_and_the_comparison_includes_setup():
    """The published arithmetic: the socket pipeline runs at its slowest
    copy, and RDMA's total includes its setup."""
    assert ARITHMETIC.transfer_ms == 640
    assert ARITHMETIC.socket_transfer_ms == socket_transfer_ms(TENSOR_GB) == 6400
    assert ARITHMETIC.setup_ms + ARITHMETIC.transfer_ms < ARITHMETIC.socket_transfer_ms
    # ...and the honest other side: small enough, the socket wins.
    # Break-even is 108 / (100 - 10) = 1.2 GB: one 1 GB message loses, 2 GB wins.
    assert SETUP_MS + transfer_ms(1) > socket_transfer_ms(1)
    assert SETUP_MS + transfer_ms(2) < socket_transfer_ms(2)
    assert (ARITHMETIC.rdma_host_memory_copies, ARITHMETIC.socket_host_memory_copies) == (0, 4)
    assert (
        ARITHMETIC.rdma_kernel_crossings_per_message,
        ARITHMETIC.socket_kernel_crossings_per_message,
    ) == (0, 2)


def test_step_prose_quotes_the_numbers_the_trace_carries():
    trace = simulate()
    done = trace[_first("transfer") + 1]
    assert done.payload_delivered_gb == 64 and done.elapsed_ms == 749
    assert "256" in done.label and done.cf_host_bytes_written_gb == 256
    assert "0.75" in done.description


def test_camel_case_wire_keys():
    data = simulate()[5].model_dump(by_alias=True)
    for key in (
        "hostMemoryCopies", "kernelCrossingsPerMessage",
        "controlPathKernelCalls", "pinnedGb", "queuePairState",
        "messagesCompleted", "payloadDeliveredGb", "linkGbps",
        "cfHostMemoryCopies", "cfKernelCrossingsPerMessage",
        "cfHostBytesWrittenGb", "cfKernelCrossings", "elapsedMs", "cycleCost",
    ):
        assert key in data, key
    arith = ARITHMETIC.model_dump(by_alias=True)
    assert "rdmaHostMemoryCopies" in arith and "socketTransferMs" in arith
