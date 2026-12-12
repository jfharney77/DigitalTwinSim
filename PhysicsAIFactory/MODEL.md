# The balancer: what it computes and what it leaves out

`backend/app/balance.py` (DCI-009) searches four knobs of a factory build:
storage bandwidth, fabric oversubscription, rack count and checkpoint
interval. It looks for the lowest $ per million tokens inside the power
budget. It adds no physics. Every build it scores is run through the
engine's own `simulate`, and every figure it reports is read from that trace.
`backend/app/balance_copy.py` writes the sentences at the reader's level.
Tests: `backend/tests/test_balance.py`.

## The score

For one build, `measure` runs the whole scenario with no timed events and
reads:

- tokens kept over the run, net of failure rollbacks (`summary.tokens_total_b`);
- cost over the run, `sum over hours of (facility_MW × 1000 × $/kWh + capex $/h)`,
  where capex $/h is `racks × capex per rack / (amortization years × 8760)`.
  This is the engine's own cost identity, summed again from the trace so it
  keeps more than the trace's three decimals;
- $/Mtok = cost / (tokens in millions);
- idle for data: the mean of `gpu_idle_data_pct` over training hours;
- feasible: no `error` from `validation.py`, no power-capped hour, and peak
  facility draw at or under the budget.

## The search

Greedy, one knob at a time. From the current build it simulates one
increment of each knob in each direction: storage by one rack's appetite
(`gpus_per_rack × data_gbps_per_gpu`, at least 10 GB/s), oversubscription by
0.5, racks by 1. While the racks are short of data, storage also tries a
quarter, a half and the whole of the gap in whole increments. These longer
strides only save steps.

A neighbour is "better" when it

1. stays feasible (from a build already over budget: gets no further over),
2. keeps at least as many tokens,
3. adds no more than 0.05 points of idle-for-data, and
4. cuts $/Mtok by at least 0.1 % (`MIN_GAIN`).

The best "better" neighbour is taken. When none is left and the build is
still over budget, a rack is shed regardless and the step is marked forced.
The search stops after 96 steps at most.

The constraint named on each step is read from the build before it:
storage up while GPUs wait for data is "data"; storage up once they are fed
(it only shortens checkpoint writes) is "failures"; any fabric move is
"fabric"; a rack shed while the build is over budget, or while the next
storage increment would be over budget, is "power"; the checkpoint step is
"failures".

Rule 2 is there because $/Mtok in this model is nearly independent of size.
Energy and capex both scale with racks, and so do tokens. A smaller factory
is a little cheaper per token only because it finishes installing sooner.
Without the rule the search would shrink every factory toward one rack.

## The checkpoint interval

The engine ticks in whole hours, so the trace cannot rank intervals under an
hour. The checkpoint knob is scored by arithmetic instead.

Let `t` be one checkpoint write (cluster state over storage bandwidth,
`state_gb_per_gpu × GPUs / storage_gbps`, the same expression the engine
uses), `M` the cluster MTBF (`gpu_mtbf_h / GPUs`) and `I` the interval. Over
one period `P = I + t`:

- writing costs `t / P` of the time;
- a failure lands uniformly in the period and throws away `P / 2` of work on
  average, once every `M`, so rework costs `P / (2M)`.

Restart time is the same at every interval and drops out.

    W(I) = t / (I + t) + (I + t) / (2M)
    dW/dI = 0  ⇒  (I + t)² = 2tM  ⇒  I* = sqrt(2tM) − t

`W` is convex in `I`, so the best whole minute is one of the two either side
of `I*`, clipped to the model's 5 to 1440 min range. The Young/Daly
approximation `sqrt(2tM)` (the seed, and the figure `validation.py` already
shows) is the same expression without the `− t`. The two differ by
`t / sqrt(2tM)`, which stays under 20 % while a write takes less than 8 % of
the MTBF. At the minimum the writing and rework terms are equal and
`W(I*) = sqrt(2t/M)`.

Hand check on the default factory: 576 GPUs × 10 GB / 1,200 GB/s = 4.8 s per
write; 50,000 h / 576 = 86.8 h between failures; Young/Daly
`sqrt(2 × 4.8 s × 86.8 h)` = 28.87 min; refined 28.79 min; chosen 29 min.
Expected waste falls from 0.71 % at 60 min to 0.55 % at 29 min.

Limiting cases, all tested: a free write saves as often as the range allows;
no failures saves as rarely as it allows; slower storage or a longer MTBF
lengthens the interval; the refinement tends to the seed as the write gets
short. Above one hour, where the engine's tick can see rollbacks, the trace
prefers the interval the arithmetic prefers.

Because this step is scored by arithmetic, the trace can show a small loss
for it (sub-hour rollback rounds to the hour tick). The result says so in
its checkpoint note.

## What the balancer does not capture

- **It is a local search.** It returns a "best found" build and the table of
  every single-knob neighbour of it with the reason each was refused. That
  table proves local optimality only; two knobs moved together could do
  better.
- **Capacity is priced by watts only.** Storage and fabric bandwidth cost
  nothing in this model except their power draw, so a less oversubscribed
  fabric always pays and storage is never bought back for its price. Real
  prices would change the answer. The prices that are here are illustrative.
- **Nominal conditions.** Timed events (degraded storage, a warm day, GPU
  failures added to the timeline) are left out of the search. A build sized
  this way can still be capped on a warm day.
- **A capped build is refused even when it makes more tokens.** Since the
  cap acts through the clock (DCI-084), a build over its budget runs every
  GPU slower and can deliver more tokens than the largest build that fits.
  The balancer still treats any power-capped hour as infeasible, so from an
  over-budget start it sheds racks as forced steps and the token total
  falls while $/Mtok improves (16 racks at 1 MW: 379.9 to 266.5 billion
  tokens, $2.73 to $2.26 per million). Whether to admit capped builds is a
  design question this item did not open.
- **Four knobs.** GPU model, cooling type, fabric type and the job are not
  searched.
- **The labs.** The balancer would hand out a graded answer, so the app does
  not show it while the labs are open, and `/api/labs` carries no reference
  to it.
