# McLaren Racing — Woking, UK + trackside

Open `setup.html` in a browser for the drawing.

The publicly reported facts: McLaren Racing has been a Dell Technologies partner since 2018,
extending the deal in February 2026 through the seasons that produced back-to-back F1
Constructors' Championships (2024, 2025). Named hardware: Dell PowerEdge servers and HPC
systems for CFD, simulation, and AI; PowerStore and PowerScale storage for modelling
workloads; a Dell AI Factory processing up to 1.5 TB of data per race weekend across
factory, road, and trackside.

Twins referenced by the drawing (frontend ports — start each with its `scripts/start_all.sh`):

| Block | Twin | Port |
|---|---|---|
| Factory HPC + garage edge servers | `DellPowerEdgeR760/` | 5174 |
| The accelerators' work (CFD/AI matmuls) | `GPU/` | 5173 |
| PowerStore block storage | `DellPowerStore/` | 5175 |
| Fleet observability (representative) | `DellCloudIQ/` | 5180 |
| Trackside edge management (representative; NativeEdge was renamed Dell Distributed Private Cloud in 2026) | `DellNativeEdge/` | 5187 |
| PowerScale file storage | `DellPowerScale/` | 5196 |

## Photos

Fetched by the licensed-image pipeline (`docs/IMAGE_PIPELINE.md`) from `images.json` into
`photos/`; `photos.lock.json` records each source, licence and credit. Captions say what a
photo shows and when, and what it does not show.

- `photos/mclaren-technology-centre-2008-1600.webp`: The glass front of the McLaren Technology Centre in Woking, curving along its lake, in November 2008. It shows the building from outside, ten years before the Dell partnership began, not the computing inside.
  Credit: Alistair Rickman · CC BY 2.0 · Wikimedia Commons
  Licence: CC BY 2.0. Source: <https://commons.wikimedia.org/wiki/File:Mclaren_Tecnology_Centre.jpg>
- `photos/mclaren-technology-centre-2015-1600.webp`: The McLaren Technology Centre in Woking, the team's factory, in May 2015.
  Credit: Alan Hunt · CC BY-SA 2.0 · Wikimedia Commons
  Licence: CC BY-SA 2.0. Source: <https://commons.wikimedia.org/wiki/File:McLaren_Technology_Centre_geograph-4478964-by-Alan-Hunt.jpg>

Looked at and not used (recorded under `declined` in `images.json`):

- Declined, File:2024 Singapore Grand Prix - Mclaren Pit Garage.jpg (checked 2026-11-30): Tagged CC BY 4.0 as own work and it would show the trackside garage in the Dell years, but the only copy is 651 x 869 pixels and the uploader's account name differs from the named author. That is not enough to trust the tag. The owner can accept it if the uploader confirms authorship.
- Declined, File:McLaren Malaysian GP 2010 garage.jpg (checked 2026-11-30): CC BY 2.0, reviewed from Flickr, and a real McLaren garage, but from 2010: eight years before the Dell partnership, so it shows none of this deployment.

<!-- photos:end -->

Sources:
- https://www.mclaren.com/racing/latest-news/2026/mclaren-racing-extends-relationship-with-dell-technologies/
- https://investors.delltechnologies.com/news-releases/news-release-details/mclaren-racing-extends-relationship-dell-technologies-accelerate
- https://www.dell.com/en-us/blog/mclaren-racing-turns-race-data-into-an-edge-with-dell-technologies-storage/
- https://channellife.com.au/story/mclaren-extends-dell-tech-deal-to-power-f1-data-push
