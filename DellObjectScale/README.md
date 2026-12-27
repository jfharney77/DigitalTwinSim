# DellObjectScale — object storage digital twin

A digital twin of **Dell ObjectScale**, Dell's software-defined object
store. Applications store and fetch objects by key over S3. ObjectScale is
shipping software: the current release is **4.4 (August 2026)**, and the 4.x
line began in April 2025 when ECS and ObjectScale became one product. It is
sold as appliances (XF960 all-flash; X7700 and X560 disk), as ObjectScale
Software-Defined on PowerEdge servers (generally available since 4.3), and as
the object personality of Dell Exascale.

Built from `initial_spec.md`, which stays in this directory. Where the spec
and November 2026 research disagree, the twin follows the research; the
differences are listed below.

## The one idea

**It scales because it gave up the tree.** A bucket is one flat table of
keys. A key that looks like a path is a string with slashes in it: the whole
key is hashed once to find the partition of the object table that owns it,
and no directory is consulted because none exists. With nothing nested there
is no hierarchy to keep globally consistent, so the table is split across the
nodes and grows by adding them.

`namespaceDepth` is the hero counter and exists to be 1; `directories` exists
to be 0. Both are measured, not typed in. The engine builds the table the
product keeps (`flat_namespace`) from sample keys carrying up to seven
slashes and counts its levels. It builds a directory tree from the same names
(`tree_namespace`) as the counterfactual, and the same measuring functions
report depth 8 and 16 directories for that one. `lookupsPerKey` is 1 at one
object and at 120 million; a tree would need one lookup per component, 5 for
the trace's key.

The costs are in the trace, not hidden:

- **Listing is enumeration.** A listing reads every key, 1,000 per request,
  each page carrying the token for the next: 120,001 sequential requests for
  120,000,001 keys, 4,801 seconds at an illustrative 40 ms a page. It is the
  unique longest stage.
- **There is no rename.** S3 has copy and delete. This is in the copy, the
  catalog and a use case; it has no trace step.
- **Search is not free either.** The metadata index is written on every PUT,
  its fields (up to 30 per bucket) are fixed at bucket creation, and its cost
  follows the number of matches: 42 requests for 42,000 matches at any bucket
  size.

Which path reads every key is decided by following the map's links: a
`list` hop reaches the object table and a `search` hop does not.

## What it shows

- **Life of an object** (`/`) — the trace. Endpoint `GET /api/object`.
- **The object path** (`/#anatomy`) — client, S3 endpoint, key hash, metadata
  search index and management across the top; the namespace as one flat band;
  the chunk layer; sixteen identical nodes; and the directory tree drawn
  dashed down the right edge and never lit.
- **Components & options** (`/#components`) — eleven categories: deployment
  form, the S3 interface, the flat namespace, chunks and erasure coding,
  listing, search, Object Lock, replication, growing the cluster, the AI data
  platform, management.
- **Use cases** (`/#usecases`) — a training-data lake, seven-year retention
  with immutability, replacing a file-server estate, growing a 480 TB
  training lake (the rebalance's duration and order, DCI-124), and deleting
  a quarter of it (TI-130). All five are representative, not named
  customers.
- **Guided tour** (`/#tour`, `/#tour/<stepId>`) — ten beats, about 4.5
  minutes; the signature step is `gave-up-the-tree`.

Phases: `idle → put → shard → index → encode → grow → list → search →
rebalance → get → get-wide` (12 steps; `grow` has two). Deep links:
`#phase=<name>` and `#step=N`.

- **The slowest fragment sets a wide read (DCI-138)** — step 11 and
  `GET /api/readtail`. The 4 MB frame of step 10 touches one data fragment
  and is read plainly. A 128 MB shard touches all 12, so its GET ends at the
  slowest of 12 node reads: with node 7 ten times slow at an illustrative
  load of 0.5, p99 is 92.1 fragment times. Any 12 of 16 fragments rebuild
  the chunk, so issuing parity reads too and finishing on the twelfth reply
  cuts it to 14.06 with one and 8.27 with four (load 0.67). The panel on
  that step sets the load (10 % to 90 %) and the slowness (none, 2 % of
  reads, node 7) and shows every option's p99 and load. Hedging is a design
  option the code allows, **not documented ObjectScale behaviour**: Dell's
  HA paper says parity is read only to re-create a missing data fragment.
  The model (M/M/1 per node, order statistics, the width bound, the load of
  an eager and a delayed hedge), the three tables and where the build
  departs from the spec are in [`spec_readtail.md`](spec_readtail.md).

## Run

```
./DellObjectScale/scripts/start_all.sh    # backend :8018, frontend :5191
./DellObjectScale/scripts/stop_all.sh
```

- Backend tests: `cd DellObjectScale/backend && . .venv/bin/activate && python -m pytest -q`
- Frontend build: `cd DellObjectScale/frontend && npm run build`
- Vite proxies `/api` → `http://localhost:8018`.

## Key invariants (backend/tests/)

`test_engine.py` calls `assert_trace_invariants`, `assert_deterministic` and
`assert_engine_is_pure` with a full `TraceProfile`, then:

- **The namespace never gains depth.** `namespaceDepth == 1` and
  `directories == 0` on every step; the depth is measured on keys with up to
  seven slashes; the same names as a tree are 8 deep.
- **Every key is one lookup**, whatever it looks like; sibling names hash to
  unrelated partitions (76 and 53).
- **Growth does not change the write path.** PUT 120,000,001 lights the same
  kinds of region in the same numbers as PUT 1, with one lookup.
- **A PUT is bytes, then hash, then one journal entry**; the object counts
  only once journaled; the search index is written on the PUT.
- **The capacity ledger is exact.** `fragmentsStored == chunksSealed × 16`
  and `rawTb × 12 == logicalTb × 16` on every step (480 TB in 640 TB).
- **Durability never regresses.** Fragment tolerance 0, 2, 4 and node
  tolerance 0, 2, 2, 4 follow from the scheme and from `placement()`.
- **Listing is honestly expensive** and is the unique longest stage.
- **Search beats listing at scale**, its cost follows the answer and not the
  bucket, and a query path that reached the object table would cost a listing.
- **A key never changes.** The rebalance rewrites every chunk-table entry and
  no object-table entry; a location-addressed scheme would change every name;
  half the fragments move when the cluster doubles.
- **The chunk on the map is the engine's placement (DCI-121).** Every step
  carries `sampleChunk` for the trace's first chunk: `mirrorNodes` is
  `mirror_nodes(0, nodes)` while the chunk is open, `fragmentNodes` is
  `placement(0, nodes)` once it is sealed, and `movedFragments` /
  `movedFrom` list the eight fragments that leave n1 to n8 on the rebalance
  step and on no other. The map draws three copy bars, then sixteen pips
  (two per node on eight nodes, ringed and marked ×2; one per node on
  sixteen) with an arc for each fragment that moved, and nodes 9 to 16 are
  hollow until they join. `frontend/src/chunkPips.ts` turns node numbers
  into rectangles and decides nothing; `npm test` in `frontend/` checks it
  on the saved trace, which `tests/test_frontend_fixture.py` keeps current.
  The copies written for object 120,000,001 belong to another chunk and are
  not drawn. Which node holds which piece is this twin's round-robin
  illustration: Dell does not publish ObjectScale's placement rule.
- **The rebalance has a duration and an order (DCI-124).**
  `backend/app/rebalance.py` (pure) computes it from the engine's placement:
  30,000,000 moved fragments of 128/12 MB are 320 TB, 40 TB out of each old
  node and into each new one, and 22.2 hours at 500 MB/s into each new node.
  A chunk reaches tolerance 4 only when all eight of its moved fragments
  have landed, so the mean time a chunk stays at tolerance 2 depends on the
  order: 15/16 of the job by fragment index (20.8 h), 8/9 at random
  (19.8 h), 1/2 by chunk, eight chunks at a time (11.1 h). The trace's
  rebalance step and the step after it carry `movedTb`, `rebalanceHours`,
  `rebalanceOrder` (`chunk`) and `exposureHours`; they are 0 or empty
  before. `GET /api/object` also carries `rebalance`, the plan with all
  three orders and their curves, which the trace page draws from step 9 on.
  `tests/test_rebalance.py` checks the closed forms against the area under
  each curve and against a seeded event simulation of 2,000 chunks (index
  and chunk order exact, random within 0.01), that a batch of eight
  consecutive chunks loads every node alike, and that the listing is still
  the unique longest stage. Three limits, stated in the copy: the rate is
  illustrative (Dell publishes no Smart Rebalance rate, and a fixed rate
  ignores foreground traffic); the orders are this twin's model on its own
  placement, not a description of Smart Rebalance's scheduler; and hours at
  tolerance 2 are not a risk figure. Turning them into a loss probability
  needs a node failure rate and a repair model, which is
  [DCI-008](../duet_claw_improvements/DCI-008-durability-mttdl-model.md).

- **A wide read waits for its slowest fragment (DCI-138).**
  `backend/app/readtail.py` (pure) and `tests/test_readtail.py`: the k-of-n
  CDF is a CDF; the 12-wide mean is 2·H12 at half load; no hedge is the
  plain read and eager load is ρ(12 + r)/w exactly; no unstable option is
  chosen; the three tables agree with `scripts/hedge_tables.py` (incomplete
  beta to 1e-6, a seeded simulation for the delayed hedge); the frame is
  never hedged from 5 % load up; the wide read is hedged at 0.5 and not
  from 0.9 (at 0.85 a delayed hedge still wins, against the spec's
  expectation); the lessons hold when ρ, s or m moves by ×0.8 or ×1.25 and
  under a shifted exponential. Steps 0 to 9 are byte-identical to before;
  step 10 changed on purpose (a 4 MB frame reads one fragment, not twelve).

- **A delete gives space back chunk by chunk (TI-130).**
  `backend/app/reclaim.py` (pure), `GET /api/reclaim` and a card on
  `#usecases/deleting-a-quarter`. A chunk of 32 objects is reclaimed when all
  of them are dead, or when the dead share reaches the merge threshold and the
  survivors are copied out (50 % from ObjectScale 4.0, two thirds before).
  A quarter deleted at random leaves no chunk wholly dead and returns 0.66 TB
  of 160 TB raw at 50 % (nothing to two places at two thirds); the oldest
  quarter returns all 160 TB and copies nothing. Half at random returns
  204.78 of 320 TB after copying 120 TB. `tests/test_reclaim.py` checks the
  closed forms against a seeded simulation of 100,000 chunks. The trace is
  unchanged. **Sourced (Dell):** the two ways a chunk is reclaimed, the
  threshold and its change in 4.0 (Technical FAQ, Release Contents, Overview
  and Architecture), and that a chunk holds data from several objects.
  **Illustrative or assumed:** 32 whole 4 MB objects to a chunk, survivors
  packed into full new chunks, a copy rate of 100 MB/s per node, independent
  random deletion, and no versioning or Object Lock. **Not modelled:** the
  dynamic threshold, the GC service modes and the delay before collection
  starts.

`test_anatomy.py` pins the geometry: `test_the_namespace_is_flat` (at least
ten times wider than tall, and the flattest region drawn),
`test_nothing_is_drawn_inside_anything_else`,
`test_the_namespace_spans_every_node`, the top-to-bottom order of the path,
`test_the_tree_is_drawn_deep_and_beside_the_namespace`, and the link-graph
tests (a listing reaches the namespace, a search does not, the tree is on no
path). `test_tour.py` pins the signature step to the trace step with the same
claim.

## Where research changed the spec

- **The tiering step became a rebalance.** The spec's `tier` phase had a
  lifecycle policy moving cold objects to cheaper media. No Dell source
  opened describes ObjectScale moving objects between media by policy. The
  lesson (data moves, the key does not) is shown with a mechanism Dell does
  document: nodes are added and fragments are redistributed (Smart Rebalance,
  4.0).
- **The longest stage is the listing, not erasure coding.** Dell's documents
  say objects under 128 MB are triple mirrored on arrival and erasure coded
  in place after the chunk is sealed, after the client is acknowledged. So
  encoding is not on the write's critical path, and the honest cost of the
  one idea is enumeration. The spec's `test_erasure_coding_is_the_longest_stage`
  is replaced by `test_listing_is_the_longest_stage`.
- **Phase order follows Dell's write path:** data into a chunk, then the key
  journaled and acknowledged, then encoding later (`put → shard → index →
  encode`), where the spec had `shard → encode → index`.
- **`durability_nines` is not a counter.** Dell quotes eleven nines; the twin
  cannot compute that, so it counts fragment and node losses tolerated and
  quotes the eleven nines as Dell's figure.
- **Search is narrower than the spec's "AI-optimized search".** The trace's
  search step uses metadata search, which is documented and shipping. Dell's
  AI-Optimized Search is S3 Tables plus S3 Vector. S3 Tables became generally
  available in 4.4. S3 Vector was announced in October 2025 for the second
  half of 2026; Dell's release contents page (updated November 2026) lists it
  in no release, and nothing found confirms it shipped.
- **Search cost is not flat.** The spec said search latency does not scale
  with object count. The twin says its cost follows the number of matches,
  which is the claim that can be defended.
- **NVIDIA-Certified Storage** (spec: "arriving Q2 2026") was not confirmed
  by any source found. The catalog says so.
- **Model shapes:** `ObjectAnatomy` / `ObjectRegion` / `ObjectState` (the
  spec proposed `PlatformAnatomy` / `PlatformRegion`). Region kinds drop
  `lifecycle` and add `ghost` for the directory tree.

## Names and shipping status

- ECS was renamed: ECS and ObjectScale converged as ObjectScale 4.0 in April
  2025. 4.1 August 2025 (with the XF960), 4.2 December 2025, 4.3 April 2026,
  4.4 August 2026.
- Dell's blog writes "X7700"; the release contents page writes "X7700S".
- S3 over RDMA: technology preview in 4.2 and 4.3, generally available in 4.4
  on Software-Defined, XF960 and EXF900, per the release contents page.
- Dell Exascale: released August 2026 per Dell's paper; ObjectScale is one of
  its personalities on the PowerEdge R7725xd; block (PowerFlex) is targeted
  for the first half of 2027.

## Sourced, illustrative, unpublished

**Sourced (Dell):** the release history and feature status; 128 MB chunks;
triple mirroring below 128 MB then in-place erasure coding, inline at or
above; 12+4, 10+2, 24+4, 24+2; key-value tables partitioned across nodes with
vnest mapping owners; object table (name to chunk) and chunk table (chunk to
location); journal entry replicated to three nodes before the
acknowledgement, memory table and B+ tree afterwards; no limit on objects per
bucket; asynchronous replication, replication groups per bucket; eleven nines
durability and five nines availability (Dell's figures); up to 30 indexed
metadata fields per bucket, set at creation; Object Lock modes; Dell's
listing-speed, RDMA processor-use, S3 Tables query and X7700 capacity claims,
each labelled as Dell's.

**Illustrative:** 4 MB objects, 120 million of them, 42,000 matches; 8 nodes
growing to 16; 128 partitions and the FNV-1a hash; which nodes hold which
copies and fragments, and the round-robin placement; 40 ms per page; every
elapsed time; metadata field names and query syntax; the rebalance rate of
500 MB/s per new node (`REBALANCE_MB_S_PER_NODE`, an estimate), the hours
that follow from it, and the three rebalance orders; one fragment's read
time (60 ms disk, 4 ms flash, estimates), the node loads, the slow share
(2 %) and slow factor (10×) of the read-tail model (DCI-138).

**The twin's own reading, labelled in the copy:** that the partition is
chosen by hashing the whole key (Dell says tables are looked up through a
hash function and partitioned; the rule is not in the papers opened); that a
listing is 1,000 keys per request (the S3 interface's page limit, assumed for
ObjectScale as S3-compatible, not checked in a Dell document); that a
metadata search does not enumerate the object table; that a rebalance leaves
object-table entries alone (it follows from Dell's two-table description).

**Unpublished or not found:** whether ObjectScale ever issues parity
reads speculatively, a read timeout for a slow (not failed) fragment, any
per-node read figure, whether data fragments are contiguous slices of a
chunk (the twin's reading); a Smart Rebalance rate or the order it moves
fragments in; the partition count and rule; any listing or
search latency; per-node capacities; how ObjectScale serves a listing
internally; an NVIDIA-Certified Storage listing; S3 Vector availability; a
media-tiering lifecycle policy. Minimum nodes for 12+4 is four in Dell's
high-availability paper and five in its FAQ; the copy gives both.

## Sources

Opened:

- Dell Info Hub, ObjectScale Release Contents (updated November 2026):
  <https://www.dell.com/en-us/infohub/articles/dell-objectscale-release-contents>
- Dell Info Hub, ObjectScale Technical FAQ (October 2026; first 100,000 of
  115,000 characters read):
  <https://www.dell.com/en-us/infohub/articles/dell-objectscale-technical-faq>
- Dell Info Hub, ObjectScale High Availability Design (H16344.14, May 2026;
  first half read):
  <https://www.dell.com/en-us/infohub/articles/dell-objectscale-high-availability-design-1>
- Dell Info Hub, Dell Exascale Storage Platform (H04744.2, November 2026):
  <https://www.dell.com/en-us/infohub/articles/dell-exascale-storage-platform>
- Dell blog, Activate More Data, Spend Less (26 August 2026):
  <https://www.dell.com/en-us/blog/activate-more-data-spend-less/>
- Dell blog, Dell AI Data Platform Innovations Announced at SuperComputing
  2025: <https://www.dell.com/en-us/blog/dell-ai-data-platform-innovations-announced-at-supercomputing-2025/>
- Blocks & Files, 16 November 2026:
  <https://www.blocksandfiles.com/flash/2026/11/16/dell-ai-factory-news-blast-headlined-by-liquid-cooled-storage/5310114>

Read only as search excerpts:

- Dell Info Hub, ObjectScale General Best Practices (metadata search, Object
  Lock):
  <https://infohub.delltechnologies.com/en-us/l/dell-objectscale-general-best-practices-1/objectscale-extensions-1/>
- Dell blog, Power AI Innovation: All-Flash ObjectScale XF960 with 4.1:
  <https://www.dell.com/en-us/blog/power-ai-innovation-all-flash-objectscale-xf960-with-4-1/>
- Dell's October 2025 AI Data Platform press release, for the "second half
  of 2026" timing of AI-Optimized Search (search excerpt; not listed in the
  app).
- Dell's ECS overview on Object Lock modes and lifecycle deletion (search
  excerpt; not listed in the app).

Could not be opened (the address redirected to the Info Hub landing page):

- Dell ObjectScale Overview and Architecture
  (`infohub.delltechnologies.com/.../dell-objectscale-overview-and-architecture/`)
- Dell ObjectScale Data Path Overview, Part I

Those two are where the object table, listing and partition details would
be. The four URLs in `initial_spec.md` were not re-opened.

Opened for TI-130 (2026-12-12): the Technical FAQ (first 100,000 of about
118,600 characters) and the Release Contents page again, and the Overview and
Architecture paper at
<https://www.dell.com/en-us/infohub/articles/dell-objectscale-overview-and-architecture-1>
(first 100,000 of about 215,000 characters), which did open at this address.

## Cross-references

- `DellPowerScale/` — the sibling argument: it kept the tree and removed the
  volume; this removes the tree. Its copy still calls this twin a spec.
- `DellPowerFlex/` — the same refusal of a controller, for block storage.
- `DellExascale/` — ObjectScale is one personality of that hardware; that
  twin is the parallel file path.
- `DellPowerScaleMetadataIQ/` — the same "ask, do not walk" answer for a file
  system, with the index off the cluster.
- `DellDataLakehouse/` — the query engine that travels to table files such
  as those S3 Tables holds.
- `PhysicsStorage/` — ObjectScale is one of its product personalities.
- `DellPowerProtect/`, `DellCloudIQ/`, and the unbuilt `DellAIDataPlatform/`
  spec are also named in the copy.

## Photos

None. The subject is software or a service, and Wikimedia Commons, searched by product name on 2026-11-27, holds no openly licensed image of it. A photograph of some other hardware would not show the product, so the tour keeps the schematic (the rule is in [`docs/IMAGE_PIPELINE.md`](../docs/IMAGE_PIPELINE.md)).
