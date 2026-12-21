# DellExascale — parallel-storage digital twin (thirteenth component)

A digital twin of **Dell Exascale Storage** and the **Lightning File
System**. Exascale (announced March 2026) runs PowerScale (file),
ObjectScale (object) and the Lightning File System (parallel file) as
software personalities on common PowerEdge servers; Dell targets PowerFlex
(block) for 1H 2027 and claims up to 6 TB/s of reads per rack on the
Lightning personality. Project Lightning produced two parallel paths:
pNFS (parallel NFS) with a metadata server and Flex Files layouts inside
PowerScale's OneFS 9.15, and the Lightning File System itself, which is a
separate file system (not OneFS) with its own client and distributed
metadata. The trace narrates the pNFS form, because the protocol is public
and names its parts; both paths share the one idea below.

The **data** pillar of the AI Factory quartet in this repo — compute
(XE9712), cooling (IR7000), data (this), fabric (SN6000).

## The one idea

The controller arrays here, PowerStore and PowerMax, move every byte
through a controller, and that controller's ceiling is the system's
ceiling. PowerFlex and PowerScale make the sibling refusals; a parallel
file system refuses that bargain this way: the client asks the metadata server **one** question
— where do this file's stripes live? — gets a layout, and then reads
straight from every data server at once with the metadata server out of the
path. Throughput becomes the *sum* of the servers rather than the *maximum*
of one. `test_engine.py` enforces exactly that, and `test_anatomy.py` even
pins the metadata server's geometry above the data-server band, because the
diagram is the lesson.

## What it shows

- **Data path** (`/`) — an AI job's data: mount, layout, parallel stripe
  fan-out, GPUs saturated at ~6 TB/s, checkpoint burst, tiering to object,
  steady training loop.
  Drawn over the map on that page (DCI-356, `frontend/src/stripeGlyphs.ts`):
  - **The one question.** On the `layout` step a token goes from the clients
    to the metadata server and back, once. From then on it rests in a
    "layout held" badge on the client block for as long as `layoutHeld` is
    true.
  - **Four pipes.** On every bulk step one pipe per streaming data server,
    as wide as `throughputGbps / dataServersStreaming` (3,000 Gb/s each at
    first stripe, 12,000 at full feed, 9,000 on the checkpoint, 2,000 while
    tiering). The arrows point at the clients on a read, at the data servers
    on the checkpoint's write, and at the object engine while tiering. The
    metadata block reads "0 Gb/s of data" and no pipe reaches it. The flow
    markers from `anatomy.flowPaths` ride inside the pipes and run backwards
    on the write and follow the pipes to the object engine while tiering.
  - **The sum bar.** Under the map, `throughputGbps` against Dell's "up to
    6 TB/s of read performance per rack" (48,000 Gb/s, re-read 2026-12-18).
    The reads meet the line at `feed` and `steady`. The checkpoint is drawn
    outlined at 75% and labelled a write on an estimated rate: Dell's figure
    is a read claim.
  Each drawn server stands for a quarter of the rack's data servers, not one
  machine, and the bar's caption says so.
- **Inside the rack** (`/#anatomy`) — clients, fabric, the metadata server
  drawn above the path, four data servers with their NVMe, and the file /
  object / block protocol engines.
- **Components & options** (`/#components`) — platform, Lightning, data
  servers, media, object, block, client paths (GPUDirect, pNFS), fabric,
  management, services.
- **Use cases** (`/#usecases`) — feeding an eight-rack AI factory,
  replacing a legacy parallel file system at an HPC centre, consolidating
  three storage silos.

## Small files and the metadata ceiling (DCI-269)

The metadata server leaves the path only for files big enough to pay for the
question. `backend/app/smallfiles.py` states it as throughput = min(D, M x s):
D is the data servers' sum, M the files opened per second (summed over however
many metadata servers there are) and s the file size. The crossover is D / M.
`GET /api/smallfiles?metaFilesPerS=` serves it, and the data-path page draws it
at the `feed` step (`/#phase=feed`) with a slider for M.

- At 500,000 opens a second the crossover is 12 MB, and 110 KB files get
  55 GB/s, 0.92% of 6 TB/s.
- A billion 110 KB samples take 2,000 s a pass as separate files (opening them
  sets the pace) and 18.3 s packed into 429,688 files of 256 MB (the data
  servers set it). Opens and reads overlap, so a pass takes the longer.
- Invariants (`tests/test_smallfiles.py`): throughput is exactly the min, D is
  read from the trace and not typed again, the tables above hold, and the
  trace itself is unchanged.

**Sourced:** D is Dell's claim of up to 6 TB/s a rack. **Illustrative:** M
(1.5 million metadata operations a second at three a file) and the dataset. No
Dell metadata rate is cited, and Dell's documents were not searched for one
when this was built. The model leaves out layout caching and stripe placement;
the panel says what each would change.

## Run

```
./DellExascale/scripts/start_all.sh   # backend :8011, frontend :5184
./DellExascale/scripts/stop_all.sh
```

Backend tests: `cd backend && . .venv/bin/activate && python -m pytest -q`
Frontend build: `cd frontend && npm run build`

## Key invariants (backend/tests/)

- Engine purity (AST-checked); the playback clock lives in `App.tsx`.
- Phase order `idle→mount→layout→stripe→feed→checkpoint→tier→steady` never
  regresses.
- **Metadata leaves the data path**: the `metadata` region is absent from
  every bulk-data phase, and active in exactly `mount` and `layout`.
- **Layout precedes data**: nothing streams before the client holds a
  layout, and the layout is never lost mid-job.
- **Throughput requires fan-out**: any nonzero throughput means all four
  data servers are streaming; zero servers means zero throughput.
- Data servers light in lockstep, each with its media; peak reaches
  48,000 Gbps (~6 TB/s); the UI dwells longest on the checkpoint burst.
- **The checkpoint is bytes over bandwidth**: 12 TB of state (10^12
  parameters at 12 bytes each with optimizer state, an estimate) at 4.5 TB/s
  is 2.7 s of writing; the step lasts that rounded up plus a 2 s commit
  allowance, and the later clock times follow from it. The write rate is an
  estimate too: no Dell write figure was found (searched 2026-12-12; the Dell
  spec sheet returned 403). The same state at 0.5 TB/s, a comparison and not
  a product, takes 24 s. Only the storage write and commit are counted;
  gathering state from the GPUs often takes longer.

- **The pipes are the trace** (`tests/test_stripe_fixtures.py`,
  `frontend/test/stripeGlyphs.test.ts`, run with `npm test`): every bulk
  step's throughput divides evenly by the servers streaming, the four shares
  add back up to it, only the checkpoint points at the servers, no pipe at
  its full width touches the metadata block, and the fixtures the frontend
  tests draw from are what the backend serves.

Counts, bandwidths, and timings are illustrative, anchored to Dell's
Lightning and Exascale material (see anatomy `sources`); the 6 TB/s, 6×
and "fastest" figures are Dell's own claims and are labeled so in the UI.
The PowerFlex block region is drawn but planned (it never lights). A real rack holds
many more data servers than the four drawn.

## Photos

None. Wikimedia Commons was searched on 2026-11-27 by product name, by product family and through its Dell hardware categories. It holds no openly licensed photograph of this product, so the tour keeps the schematic and shows no look-alike (the rule is in [`docs/IMAGE_PIPELINE.md`](../docs/IMAGE_PIPELINE.md)).
