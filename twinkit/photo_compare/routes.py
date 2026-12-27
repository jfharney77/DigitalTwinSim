"""The photo comparison inside every twin's web app.

``twinkit.api.make_app`` calls :func:`mount` for every backend, which works out
which twin it is from where the backend's ``app`` package sits and adds:

    GET  /api/photo-compare          the twin's report, its photo's source and
                                     whether a model is set up to run one
    GET  /api/photo-compare/photo    the downloaded photo (a local reference
                                     copy; absent on any machine that did not
                                     download it)
    POST /api/photo-compare/run      find a photo and compare, in a background
                                     thread; GET reports progress

The routes are left out of static hosting and the golden digests
(``static_dispatch.UNPINNED``): a report changes every time it is re-run, and a
copyrighted photo must never be baked into a published build.
"""

from __future__ import annotations

import json
import os
import pathlib
import sys
import threading
import traceback
from types import SimpleNamespace
from typing import Any

__all__ = ["mount", "twin_of_caller"]

PREFIX = "/api/photo-compare"

#: One run at a time per backend process, and what it last said.
_STATE: dict[str, dict[str, Any]] = {}
_LOCK = threading.Lock()


def twin_of_caller() -> str | None:
    """The component directory of the backend being built (``<Twin>/backend/app``)."""
    mod = sys.modules.get("app")
    path = getattr(mod, "__file__", None)
    if not path:
        return None
    p = pathlib.Path(path).resolve()
    return p.parents[2].name if len(p.parents) > 2 and p.parents[1].name == "backend" else None


def _provider() -> dict[str, Any]:
    from . import core
    from .llm_client import LLMError, check

    core.load_env()
    try:
        return {"configured": True, "name": check(), "error": None}
    except LLMError as e:
        return {"configured": False, "name": None, "error": e.message}


def _camel(name: str) -> str:
    head, *rest = name.split("_")
    return head + "".join(w.title() for w in rest)


def _camelise(value: Any) -> Any:
    if isinstance(value, dict):
        return {_camel(k): _camelise(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_camelise(v) for v in value]
    return value


def status(twin: str) -> dict[str, Any]:
    from . import core

    target = core.load_targets().get(twin) or {"hardware": False, "reason": "not in targets.json"}
    out: dict[str, Any] = {
        "twin": twin,
        "hardware": bool(target.get("hardware")),
        "reason": target.get("reason"),
        "product": target.get("product"),
        "report": None,
        "photo": None,
        "provider": _provider() if target.get("hardware") else None,
        "run": _STATE.get(twin, {"state": "idle"}),
    }
    if not out["hardware"]:
        return _camelise(out)
    rep_path = core.REPORTS / f"{twin}.json"
    if rep_path.exists():
        rep = json.loads(rep_path.read_text())
        out["report"] = {k: rep[k] for k in ("date", "provider", "model", "result", "unassessed", "tokens")}
        out["report"]["counts"] = core.tally(rep)
        photo = rep["photo"]
    else:
        sel = core.CACHE / twin / "selection.json"
        photo = (json.loads(sel.read_text()).get("pick") or {}) if sel.exists() else {}
    if photo and photo.get("url"):
        cached = _cached_file(twin, photo.get("sha256"))
        out["photo"] = {
            "url": photo.get("url"),
            "page": photo.get("page"),
            "licence_class": photo.get("licence_class"),
            "licence": photo.get("licence"),
            "author": photo.get("author"),
            "view": (photo.get("judgement") or {}).get("view"),
            "local": cached is not None,
        }
    return _camelise(out)


def _cached_file(twin: str, sha: str | None) -> pathlib.Path | None:
    from . import core

    if not sha:
        return None
    path = core.CACHE / twin / f"cand-{sha[:12]}.jpg"
    return path if path.exists() else None


def _run(twin: str, refresh: bool) -> None:
    from . import core

    def say(state: str, message: str) -> None:
        with _LOCK:
            _STATE[twin] = {"state": state, "message": message}

    try:
        core.load_env()
        target = core.load_targets()[twin]
        args = SimpleNamespace(provider=None, model=None, classify=core.CLASSIFY_LIMIT, refresh=refresh, jobs=1)
        say("running", "Looking for photos and asking the model which shows the product")
        sel = core.find_one(twin, target, args)
        if not sel.get("pick"):
            say("failed", "No photo of the product was found. Name one in targets.json (urls) and run again.")
            return
        say("running", "Comparing every region of the map with the photo")
        core.compare_one(twin, target, args)
        core.write_report()
        say("done", "Compared")
    except Exception as e:  # noqa: BLE001 - shown to the reader, and the server keeps serving
        traceback.print_exc()
        say("failed", str(e)[:400])


def mount(app: Any, twin: str | None = None) -> None:
    """Add the photo-comparison routes to a twin's FastAPI app."""
    twin = twin or twin_of_caller()
    if not twin:
        return
    from fastapi import Body, HTTPException
    from fastapi.responses import FileResponse

    @app.get(PREFIX)
    def get_photo_compare() -> dict[str, Any]:
        return status(twin)

    @app.get(f"{PREFIX}/photo")
    def get_photo_compare_photo() -> Any:
        from . import core

        rep_path = core.REPORTS / f"{twin}.json"
        sha = None
        if rep_path.exists():
            sha = json.loads(rep_path.read_text())["photo"].get("sha256")
        else:
            sel = core.CACHE / twin / "selection.json"
            if sel.exists():
                sha = (json.loads(sel.read_text()).get("pick") or {}).get("sha256")
        path = _cached_file(twin, sha)
        if path is None:
            raise HTTPException(status_code=404, detail="no local copy of the photo on this machine")
        return FileResponse(path, media_type="image/jpeg", headers={"Cache-Control": "no-store"})

    @app.post(f"{PREFIX}/run")
    def post_photo_compare_run(refresh: bool = Body(False, embed=True)) -> dict[str, Any]:
        from . import core

        if not (core.load_targets().get(twin) or {}).get("hardware"):
            raise HTTPException(status_code=404, detail=f"{twin} has no product to photograph")
        if os.environ.get("PHOTO_COMPARE_DISABLED"):
            raise HTTPException(status_code=403, detail="photo comparison is turned off on this server")
        prov = _provider()
        if not prov["configured"]:
            raise HTTPException(status_code=409, detail=f"no model is set up: {prov['error']}")
        with _LOCK:
            if _STATE.get(twin, {}).get("state") == "running":
                return _camelise({"run": _STATE[twin]})
            _STATE[twin] = {"state": "running", "message": "Starting"}
        threading.Thread(target=_run, args=(twin, refresh), daemon=True).start()
        return _camelise({"run": _STATE[twin]})
