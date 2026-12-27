# Mixture-of-experts: capacity, router skew, expert placement (DCI-208)

A mixture-of-experts (MoE) layer sends each token to k of E expert networks,
chosen by a router, and the experts sit on G GPUs. Three choices decide the
step time: the capacity factor, whether overflow is dropped, and which GPU
holds which expert.

Code: `backend/app/moe.py`. Independent check: `tools/gpu_moe_tables.py`.
Tests: `backend/tests/test_moe.py`. Route: `POST /api/moe`; UI: `#moe`.

## Model

T tokens per step, E experts, top-k routing, G GPUs, hidden width h. Token t
gets a set of k distinct experts. q_e is the probability that a token picks
expert e, so sum_e q_e = k and q_e <= 1. Tokens are independent and share q.
The scale case uses q_e proportional to rank^-s; s = 0 is a fair router. s is
a teaching knob, not a measured router. X_e is expert e's load, mu = Tk/E the
fair share, C = ceil(cf mu) the capacity.

- **Padded mode:** every expert processes exactly C slots and tokens past C
  are dropped (they pass through the residual). Expert compute per GPU is
  (E/G) C, proportional to cf. Dropped fraction
  D(cf) = sum_e E[(X_e - C)+] / (Tk).
- **Dropless mode:** every routed token is processed. GPU g's compute is
  proportional to L_g = sum of X_e over the experts on g, and the layer waits
  for max_g L_g.
- **All-to-all:** dispatch and combine move 2 (T/G) k h b (1 - 1/G) bytes per
  GPU per layer, b bytes per element. With tokens spread evenly over the
  source GPUs this does not depend on placement in expectation: averaged over
  sources, the share of picks that stay home is 1/G whatever each GPU holds.
  At T = 32,768, k = 8, G = 8, h = 7,168 (illustrative), bf16: 0.822 GB. It is
  reported, not used to rank options.

## Lemma 1: the marginals are exact

If tokens are routed independently with the same q, then X_e is exactly
Binomial(T, q_e), whatever the correlation between one token's k picks.

*Proof.* X_e is the sum over t of the indicator that token t picked e. The
indicators belong to different tokens, so they are independent, and each is 1
with probability q_e. QED

*Corollary.* D(cf) is a sum of one-expert expectations, so it needs only q. No
joint top-k simulation is required. (The Monte Carlo does one anyway, with 8
distinct picks per token, and agrees.)

## Lemma 2: expected overflow

For X normal with mean m and spread sigma, and z = (C - m)/sigma,

    E[(X - C)+] = sigma [phi(z) - z (1 - Phi(z))].

*Proof.* Write X = m + sigma Z. Then
E[(X - C)+] = sigma E[(Z - z)+] = sigma (int_z^inf x phi(x) dx - z P(Z > z)),
and int_z^inf x phi(x) dx = phi(z) because phi'(x) = -x phi(x). QED

Here sigma = sqrt(T q (1 - q)). The exact binomial sum, the closed form and
500 trials of the seeded Monte Carlo (seed 208) agree to within 0.01
percentage points on every cell below.

## Theorem 1: skew dominates noise

Let D_det(cf) = sum_e (T q_e - C)+ / (Tk), the overflow if every load sat at
its mean.

**Lower bound.** D >= D_det.
*Proof.* x -> (x - C)+ is convex, so by Jensen
E[(X_e - C)+] >= (E X_e - C)+. QED

**Upper bound.** D - D_det <= sum_e c sigma_e / (Tk), with c as follows.

1. *Any law:* c = 1/2. (X - C)+ <= (X - m)+ + (m - C)+, and
   E(X - m)+ = E|X - m|/2 <= sigma/2.
2. *Normal law:* c = phi(0) = 1/sqrt(2 pi). The gap
   E(X - C)+ - (m - C)+ has derivative in C equal to 1 - P(X > C) >= 0 below m
   and -P(X > C) <= 0 above m, so it peaks at C = m, where by Lemma 2 it is
   sigma phi(0).
3. *Binomial with a whole-number mean m = Tq, at C = m:* c = 1/sqrt(2 pi).
   Since (x - Tq) p(x) = (1-q) [x p(x) - (x+1) p(x+1)], the sum over x > m
   telescopes to E(X - m)+ = (1-q)(m+1) p(m+1) = sigma^2 P(X = m). Robbins'
   form of Stirling's formula gives P(X = m) <= 1/sqrt(2 pi sigma^2). The
   product is at most sigma/sqrt(2 pi). The fair router at the scale case
   (mean 4,096) is this case.
4. *Binomial with any other mean:* c = 1/sqrt(2 pi) is **not proved here**.
   It holds on every point of a grid of T, q and whole-number C
   (`test_the_binomial_constant_on_a_grid`) and on every skewed row.

**Independent of skew.** By Cauchy-Schwarz,
sum_e sigma_e <= sqrt(E sum_e sigma_e^2) <= sqrt(E sum_e T q_e) =
sqrt(E T k). So the random part of the drop is at most
c sqrt(E/(Tk)): **0.62 %** at the scale case with c = phi(0), and 0.78 % with
the fully proved c = 1/2.

**Zero systematic drop** (D_det = 0) needs C >= T max q_e, that is
cf >= E max q_e / k. QED

## Theorem 2: padded against dropless

The padded layer's expert work per GPU is C E/G, which is cf Tk/G. The
dropless layer's is max_g L_g, and by Jensen
E max_g L_g >= max_g E L_g = max_g sum_{e on g} T q_e. *Proof:* max is convex.
QED

The excess of E max_g L_g over that figure is at most
sum_g E(L_g - E L_g)+ <= sum_g sd(L_g)/2. L_g is a sum of T independent
per-token counts, each between 0 and k, so its spread is of order sqrt(T).

For a drop target eps, the padded layer therefore costs
cf_eps / (max_g E L_g / mean) times the dropless layer, up to that noise term.
cf_eps is found by bisection on D (D falls as C rises).

With a fair router and 8 experts per GPU, noise alone puts the busiest GPU
0.76 % over the mean (500 trials, seed 208).

## Theorem 3: placement

Minimising max_g E L_g is makespan scheduling of E jobs of size T q_e on G
identical machines.

**Lower bound.** OPT >= max(mean, max_e T q_e): the busiest GPU carries at
least the average, and someone holds the largest expert.

**LPT** (next hottest expert to the least-loaded GPU) satisfies
LPT <= (4/3 - 1/(3G)) OPT (Graham 1969).
*Proof.* Let job n be the one that finishes last under LPT; jobs after it do
not change the makespan, so drop them, which cannot raise OPT. Job n is then
the smallest, of size p. It was placed on the least-loaded machine, so
LPT <= (W - p)/G + p with W the total.
If p <= OPT/3, then LPT <= OPT + (1 - 1/G) p <= (4/3 - 1/(3G)) OPT.
If p > OPT/3, every job exceeds OPT/3, so an optimal schedule puts at most two
on a machine and there are at most 2G jobs. LPT then gives the G largest a
machine each and pairs the rest largest-remaining with smallest-first. That
this pairing is optimal is an exchange argument, cited from Graham and not
written out here. QED

**The bound is against OPT, not against the lower bound.** Three experts with
q = 2/3 on G = 2, k = 2: LPT is optimal and its makespan is 4/3 of
max(mean, max), past 4/3 - 1/6. DCI-208's wording asked for the factor against
the lower bound. With many small experts it holds (200 seeded routers are
tested), but it is not a theorem.

**One expert per GPU** (k/G < 1, here G = 64). The hottest expert alone is
E max q_e / k times the mean and no placement helps. r = ceil(G max q_e / k)
replicas, each taking 1/r of its tokens, bring every copy under the mean. Other
experts above the mean need copies too: at s = 0.5 the layout needs 90 copies
in all, 26 more than there are GPUs, so the replica count is a lower bound on
memory, not a plan.

## Worked tables (E = 64, k = 8, G = 8, T = 32,768, mu = 4,096)

Dropped tokens, padded mode:

| Router skew s | Hottest / fair | cf 1.0 | cf 1.25 | cf 1.5 | cf 2.0 | cf for < 1 % |
|---|---|---|---|---|---|---|
| 0 (fair) | 1.00 | 0.58 % | 0.00 % | 0.00 % | 0.00 % | 0.99 |
| 0.25 | 2.17 | 9.53 % | 4.11 % | 1.83 % | 0.26 % | 1.68 |
| 0.5 | 4.38 | 20.80 % | 14.99 % | 11.19 % | 6.57 % | 3.74 |
| 0.7 | 7.23 | 30.91 % | 25.49 % | 21.49 % | 15.89 % | 6.59 |

The fair router needs cf 0.993 for under 1 % (DCI-208 rounded it to 1.0), and
at s = 0.25 the figure is 1.6750 (DCI-208 printed 1.67).

Dropless mode, busiest GPU over the mean:

| s | Index order | Round-robin | LPT | LPT, 8 per GPU | Experts per GPU under LPT | Padded at 1 % / LPT | G = 64 hottest, replicas |
|---|---|---|---|---|---|---|---|
| 0 | 1.000 | 1.000 | 1.000 | 1.000 | 8 each | 0.99 | 1.00, 1 |
| 0.25 | 1.578 | 1.103 | 1.048 | 1.048 | 8 each | 1.60 | 2.17, 3 |
| 0.5 | 2.395 | 1.305 | 1.037 | 1.113 | 6 to 9 | 3.61 | 4.38, 5 |
| 0.7 | 3.213 | 1.574 | 1.037 | 1.263 | 3 to 10 | 6.35 | 7.23, 8 |

**The 1.037 needs unequal GPUs.** DCI-208's model says E/G experts each, and
its LPT figures of 1.037 come out only when a GPU may hold more: up to 9
experts at s = 0.5 and 10 at s = 0.7 (25 % more expert memory on that GPU).
Held to 8 each, the greedy longest-first rule gives 1.113 and 1.263. At s = 0.7
no 8-per-GPU layout can reach 1.037, because the hottest expert plus the seven
coldest already exceed 1.2 times the mean. At s = 0.5 a better 8-per-GPU search
than greedy may do better than 1.113; none is implemented.

## The drawn case

The twin's two dies, N tokens (2 to 8, also the hidden width), E = 4, two
experts per die, k = 1 or 2, seeded gate matrices with a bias toward low
numbers set by the skew control. Each die gates its own half of the tokens
(an N/2 x N x 4 matmul), token rows cross the link, each expert runs one
M x N x N matmul, rows cross back. A real expert is a two-matrix MLP; one
matmul keeps the trace short. LPT in the drawn case places on the batch's own
token counts; a real system places on measured history.

## Not modelled

The router's own matmul cost beyond the gate, per-GPU memory limits for
replicas, batching experts into one kernel, and any figure for a real router.
