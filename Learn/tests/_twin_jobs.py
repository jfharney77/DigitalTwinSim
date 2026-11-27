"""What the course tests ask of one twin's backend.

Each function here assumes the name ``app`` resolves to the twin being asked
(every component's backend package is called ``app``). There are two ways to
arrange that, and ``test_links.py`` uses both:

- in-process: the test interpreter claims ``app`` for the twin with
  ``twinkit.testing.claim_backend`` (the mechanism the root ``pytest`` uses to
  let 90-odd backends take turns), calls the function, and hands the name back;
- as a script, in the twin's own ``.venv``, with the backend as the working
  directory::

      <twin>/backend/.venv/bin/python Learn/tests/_twin_jobs.py <job> '<json args>'

  which prints the JSON result as the last line of stdout.

One implementation, so the two paths cannot drift apart. Everything returned
is plain JSON data. Not collected by pytest (the name does not match test_*.py).
"""

import json
import os
import sys
import warnings


def default_trace():
    """The twin's default trace: ``simulate()`` with no arguments."""
    from app.engine import simulate

    return [s.model_dump(mode="json") for s in simulate()]


def _client():
    from fastapi.testclient import TestClient

    from app.main import app

    return TestClient(app)


def _merge(a, b):
    for k, v in b.items():
        if isinstance(v, dict) and isinstance(a.get(k), dict):
            _merge(a[k], v)
        else:
            a[k] = v


def guided_trace(scenario, patch):
    """A physics app's guided scenario through the app's own routes: the body
    GET /api/scenarios serves, with ``patch`` merged in (the change the course
    tells the reader to make), POSTed to /api/simulate."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        c = _client()
        listed = c.get("/api/scenarios").json()
        body = [s for s in listed if s["id"] == scenario][0]["scenario"]
        _merge(body, patch)
        return c.post("/api/simulate", json=body).json()["trace"]


def scenario_probe(scenario, req):
    """A narrative twin's failure scenario through its real routes: the ids
    GET /api/scenarios lists, the scenario's trace and status, and the status
    an unknown id gets."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        c = _client()

        def call(sid):
            url = "/api/" + req["endpoint"] + "?scenario=" + sid
            return c.post(url, json=req["body"]) if req["method"] == "POST" else c.get(url)

        r = call(scenario)
        body = r.json()
        return {
            "ids": [s["id"] for s in c.get("/api/scenarios").json()],
            "status": r.status_code,
            "trace": body.get("trace") if isinstance(body, dict) else None,
            "unknown": call("no-such-scenario").status_code,
        }


JOBS = {f.__name__: f for f in (default_trace, guided_trace, scenario_probe)}

if __name__ == "__main__":
    # A script's own directory is on the path, not the working directory, and
    # `app` lives in the working directory (the twin's backend).
    sys.path.insert(0, os.getcwd())
    result = JOBS[sys.argv[1]](*json.loads(sys.argv[2]))
    print(json.dumps(result))
