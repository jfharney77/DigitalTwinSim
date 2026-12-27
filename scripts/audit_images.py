#!/usr/bin/env python3
"""Re-validate every locked image and keep IMAGE_CREDITS.md current.

    python3 scripts/audit_images.py            # offline audit, rewrite IMAGE_CREDITS.md
    python3 scripts/audit_images.py --check    # offline audit, fail if IMAGE_CREDITS.md is stale
    python3 scripts/audit_images.py --online   # also ask each source whether it still agrees

Offline (every merge request, and the root test suite): each lock entry's files
exist and hash to what was recorded, its licence is on the allow-list, its
credit line is not empty, and no file sits in a photos folder unlocked.

Online (a scheduled job, never a merge request, so an outside site being down
cannot block a commit): each Wikimedia Commons file is looked up again and
reported if it has gone, changed licence, been replaced by different bytes, or
been filed under a deletion or missing-permission category; for any other
source, the source page and the page that states the licence must still
resolve, and the licence page must still name the licence. Problems are
printed and the exit status is non-zero. Nothing is ever deleted: a person
decides what to do with a vanished source.
"""

from __future__ import annotations

import argparse
import pathlib
import sys
import urllib.error

ROOT = pathlib.Path(__file__).resolve().parent.parent
for _p in (str(ROOT), str(pathlib.Path(__file__).resolve().parent)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import fetch_images as net  # noqa: E402  (path set up above)
from twinkit import images as lib  # noqa: E402


def credits_problems(root: pathlib.Path, *, write: bool) -> list[str]:
    path = root / lib.CREDITS_NAME
    text = lib.render_credits(root)
    current = path.read_text(encoding="utf-8") if path.exists() else None
    if current == text:
        return []
    if write:
        path.write_text(text, encoding="utf-8")
        print(f"wrote {lib.CREDITS_NAME}")
        return []
    return [f"{lib.CREDITS_NAME} is stale; run python3 scripts/audit_images.py"]


def offline(root: pathlib.Path, *, write_credits: bool) -> list[str]:
    return lib.validate_all(root) + credits_problems(root, write=write_credits)


def online(root: pathlib.Path) -> list[str]:
    """Ask every source again. Returns one line per image that no longer agrees."""
    problems: list[str] = []
    entries = lib.lock_entries(root)
    commons = [(lay, e) for lay, e in entries if e["source"]["kind"] == "commons"]
    others = [(lay, e) for lay, e in entries if e["source"]["kind"] != "commons"]

    if commons:
        titles = sorted({e["source"]["commons_title"] for _, e in commons})
        try:
            facts = net.commons_query(titles)
        except (urllib.error.URLError, OSError, ValueError) as exc:
            return [f"Wikimedia Commons could not be queried: {exc}"]
        for lay, e in commons:
            where = f"{lay.name}: {e['id']} ({e['source']['page']})"
            now = facts.get(e["source"]["commons_title"])
            if now is None:
                problems.append(f"{where}: the file has vanished from Wikimedia Commons")
                continue
            try:
                family = lib.classify_licence(now["licence_name"], now["licence_code"]).family
            except lib.LicenceRefused as exc:
                problems.append(f"{where}: licence changed and is no longer allowed — {exc}")
                family = None
            if family and now["licence_name"] != e["licence"]["name"]:
                problems.append(
                    f"{where}: licence changed from {e['licence']['name']!r} to {now['licence_name']!r}")
            if now["sha1"] != e["source"].get("sha1"):
                problems.append(f"{where}: the file on Commons has been replaced (SHA-1 differs)")
            _, credit = net.commons_credit(now)
            if family and credit != e["credit"]:
                problems.append(f"{where}: attribution changed; Commons now gives {credit!r}")
            if now["trouble"]:
                problems.append(f"{where}: Commons lists the file under {now['trouble']}")

    for lay, e in others:
        where = f"{lay.name}: {e['id']}"
        for label, url in (("source page", e["source"]["page"]),
                           ("licence page", e["licence"]["stated_at"])):
            try:
                body = net.http_get(url, timeout=60).decode("utf-8", "replace")
            except (urllib.error.URLError, OSError) as exc:
                problems.append(f"{where}: {label} {url} no longer resolves ({exc})")
                continue
            if label == "licence page":
                name, lic_url = e["licence"]["name"], e["licence"]["url"]
                bare = lic_url.split("://", 1)[-1].rstrip("/")
                if name.lower() not in body.lower() and bare not in body:
                    problems.append(f"{where}: {url} no longer states {name!r}")
    return problems


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--check", action="store_true", help=f"do not write; fail if {lib.CREDITS_NAME} is stale")
    ap.add_argument("--online", action="store_true", help="also re-query every source (network)")
    ap.add_argument("--root", type=pathlib.Path, default=ROOT, help=argparse.SUPPRESS)
    args = ap.parse_args(argv)
    root = args.root.resolve()

    problems = offline(root, write_credits=not args.check)
    n = len(lib.lock_entries(root))
    if args.online:
        gone = online(root)
        if gone:
            print(f"\n{len(gone)} image source(s) need a person to look. Nothing was deleted.\n")
        problems += gone
    for p in problems:
        print(f"PROBLEM {p}", file=sys.stderr)
    if problems:
        print(f"\n{len(problems)} problem(s) across {n} locked image(s).", file=sys.stderr)
        return 1
    print(f"ok: {n} locked image(s) pass the {'online and offline' if args.online else 'offline'} audit.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
