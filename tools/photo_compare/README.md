# Twin maps against product photos

For every twin whose subject is a physical product, find a photo of the
product on the web, download it, and have a vision model compare each region
of the twin's anatomy map with what the photo shows.

## In the web app

Every twin's anatomy page ("Inside the chassis" and its equivalents) has a
**Compared with a photo** panel above Sources. It shows the photo, the model's
summary and every region's verdict; clicking a region pins it on the map.
**Compare with a photo** (or **Compare again**) runs the comparison from the
page on the provider in `tools/photo_compare/.env`, and **Search for a new
photo** searches the web again first. A run takes about a minute.

- The panel is the shared `PhotoComparison` component in `@twinsim/twin-ui`;
  the routes behind it (`GET /api/photo-compare`, `GET /api/photo-compare/photo`,
  `POST /api/photo-compare/run`) are mounted on every backend by
  `twinkit.api.make_app` from `twinkit/photo_compare/routes.py`.
- Twins that are not hardware show nothing. The static site shows nothing
  either: the routes are in `static_dispatch.UNPINNED`, so they are never
  snapshotted, pinned in `golden.json` or counted in budgets.
- A copyrighted photo is shown only from the local download, with a note that
  it is a copy on this computer only. A machine that has not downloaded it
  (any deployment from git) shows a link to the source instead.
- `PHOTO_COMPARE_DISABLED=1` in a backend's environment turns off the run
  button's route on that server.
- A backend reads the `.env` when a run starts, but the routes themselves are
  added at start-up: restart a twin that was running before this was added.

```bash
cp tools/photo_compare/.env.example tools/photo_compare/.env   # then fill in a key
python3 -m pip install --user -r tools/photo_compare/requirements.txt

python3 tools/photo_compare/photo_compare.py run                 # every hardware twin
python3 tools/photo_compare/photo_compare.py run DellPowerEdgeR760 NvidiaA100
python3 tools/photo_compare/photo_compare.py report              # rewrite REPORT.md
```

## The steps

| Command | What it does | Needs a model |
|---|---|---|
| `init` | Writes `targets.json` from `components.json`: hardware or not (with the reason), the search name and model numbers taken from the twin's own map, and the view to look for. Hand edits survive a rerun. | no |
| `find` | Gathers candidate photos, downloads the best eight into `.cache/<Twin>/`, asks the model about up to five, and records the pick in `.cache/<Twin>/selection.json`. With `--classify 0` it only downloads and takes the heuristic's first choice; a later `find` with a model judges those same files without searching again (`--refresh` searches again). | to judge |
| `compare` | Sends the photo and a drawing of the map, with the region list, and writes `reports/<Twin>.json`. | yes |
| `run` | `find`, then `compare` for every twin that got a photo. | yes |
| `report` | Tables every report in `REPORT.md`. | no |
| `promote <Twin>` | When the pick is an openly licensed Commons file, adds it to `<Twin>/images.json` so `scripts/fetch_images.py` can ship it. | no |
| `status`, `check` | What has a photo and a report; offline consistency (also a pytest). | no |

## Where photos come from

In this order, then ranked by a filename heuristic: the target's own `urls`;
Wikimedia Commons searched by product name; the product's review article on
ServeTheHome and StorageReview (found by the site's search on the model
number); every web page the twin already cites in `sources.json`, plus the
target's `pages`; image links in the twin's section of `RESEARCH_ASSETS.md`.
An image on a scraped page must name the product's model number in its URL or
alt text to rank well, and other vendors' names count against it.

To steer a twin, edit its entry in `targets.json`: put a known-good image URL
in `urls` (it always wins), a review page in `pages`, or a wrong pick in
`exclude`, then run `find <Twin> --refresh`.

## Licences, kept apart

- **open**: a Commons file whose licence `twinkit.images.classify_licence`
  allows (CC0, public domain, CC BY, CC BY-SA). It can be promoted into the
  shipping pipeline, which credits it.
- **reference**: everything else, which is nearly every photo: review-site and
  vendor photography is copyrighted. It is downloaded into `.cache/`, which git
  ignores, and used for the comparison only. A report records its URL, page and
  hash, never the image. `check` fails if anything under `.cache/` is tracked.

## The model

`twinkit/photo_compare/llm_client.py` is the llm-providers skill's layer, unchanged; the engine is `twinkit/photo_compare/core.py` and `photo_compare.py` here is its command line. Choose with
`LLM_PROVIDER` in the environment or `tools/photo_compare/.env`:

| `LLM_PROVIDER` | Key | Default model | Notes |
|---|---|---|---|
| `anthropic` | `ANTHROPIC_API_KEY` | `claude-opus-5-5` | |
| `openrouter` | `OPENROUTER_API_KEY` | `anthropic/claude-opus-5.5` | Any image-capable model with structured outputs; the request requires a provider that enforces the schema. |
| `cerebras` | `CEREBRAS_API_KEY` | `qwen-3.8-27b` | Image input is a preview. Every call here sends at most two images, PNG or JPEG, well under 10 MiB, which the free tier allows. |
| `ollama` | none | `OLLAMA_MODEL` | Needs a local vision model. |

`--provider` and `--model` override for one run. A different model gives
different verdicts: a 27B model reads small parts in a photo less reliably
than a large one, so compare a few twins on two providers before trusting a
whole run.

Cerebras's `qwen-3.8-27b` reasons before it answers, and the reasoning counts
against the answer limit, so the limits are 8,000 tokens to judge a photo and
32,000 to compare (an R760 comparison used about 15,000).

Calls per twin: up to five to judge photos (it stops at the first good
overhead shot) and one to compare. Each call carries one or two images of at
most 1568 pixels on the long side.

## Reading a report

Every region gets one verdict: `match`, `moved`, `wrong_size`, `wrong_count`,
`not_visible` (hidden from this side or by covers), `absent` (the photo shows
where it should be and it is not there) or `not_physical` (software, a link, a
logical group). `map_relation` says whether the map is drawn from the same side
as the photo, another side, or as a logical diagram; placement is only judged
when the views agree. `unmodelled` lists visible parts no region stands for.

These are one model's reading of one photo: leads to check against the
product's documentation, not findings. Many twin maps are logical or drawn
from the side on purpose (rack and fabric twins especially), and several twins
model a product that has no public interior photo.
