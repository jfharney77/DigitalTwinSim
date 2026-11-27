# GPU

The GPU digital twin: a matmul simulator, a die-anatomy page, live CUDA
co-browsing and guided lessons. How it is built and what its tests enforce is
in [`CLAUDE.md`](CLAUDE.md); the design is [`initial_spec.md`](initial_spec.md)
and the numbered `spec_NN_*.md` files.

## Photographs

The die-anatomy page shows photographs of real parts. Each is a local file
under `frontend/public/photos/`, fetched from Wikimedia Commons and locked by
`scripts/fetch_images.py` (the repo's [image pipeline](../docs/IMAGE_PIPELINE.md)).
Nothing is hotlinked. The manifest is [`images.json`](images.json), the record
of source, licence, author and hashes is [`photos.lock.json`](photos.lock.json),
and the credits are collected in [`IMAGE_CREDITS.md`](../IMAGE_CREDITS.md).

Licences were read from the Commons API on 2026-11-27.

| Image | Shown on | Credit |
|---|---|---|
| `gp100-package` | HBM stacks (GH100, GA100, GB200, GB300, MI300X) | FritzchensFritz · CC0 · Wikimedia Commons |
| `ad102-die` | AD102 die, its L2 and compute regions | Fritzchens Fritz · CC0 · Wikimedia Commons |
| `navi22-die` | Navi 31 shader engines (a Navi 22 die standing in) | FritzchensFritz · CC0 · Wikimedia Commons |
| `rx7900xtx-card` | Navi 31 as a whole | Geni · CC BY-SA 4.0 · Wikimedia Commons |
| `rtx3060-gddr6-board` | GDDR PHYs (AD102, GB202) | Inobump · CC0 · Wikimedia Commons |
| `h100-card` | GH100 as a whole | 极客湾Geekerwan · CC BY 3.0 · Wikimedia Commons |
| `h100-nvlink-connectors` | NVLink regions | 极客湾Geekerwan · CC BY 3.0 · Wikimedia Commons |
| `gb200-board` | GB200 and GB300 packages | 极客湾Geekerwan · CC BY 3.0 · Wikimedia Commons |

### Two photographs removed

The page used to hotlink ten images. Two were not brought across, and the
regions that showed them now show the schematic alone:

- **The GA100 die shot** (Commons file "GA100 Die Shot.jpg"), formerly on the
  GA100 and GH100 compute clusters and the GA100 L2 blocks. Commons tags it
  CC BY 3.0 with the author unknown and no permission on record, and names a
  Kurnal Insights page as its source. That page reads "© 2026 Kurnal Insights ·
  All rights reserved". A licence tag its own source contradicts is not a
  licence.
- **The A100 card image** (Commons file "Nvidia Tesla A100.png"), formerly the
  GA100 die's headline photo. Commons tags it CC BY-SA 4.0, but the stated
  author is Nvidia, the stated source is an nvidia.com marketing page, and the
  permission field is empty. Nothing shows NVIDIA released it under that
  licence.

Both tags are on the pipeline's allow-list, so the script alone would have
accepted them; they were declined by reading the pages. `images.json` lists
them under `declined` so they are not added again without new evidence. No
openly licensed GA100 die shot or A100 photograph was found on Commons to
replace them (searched 2026-11-27: "Nvidia A100", "GA100", "Nvidia DGX A100").
