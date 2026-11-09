"""End-to-end check of the self-hosted Trackio server.

1. GET /version answers and reports the expected Trackio version.
2. A write without the token is rejected.
3. The real client logs a run (metrics, a table, an image) with the token.
4. The run and its metrics can be read back through the server's API.

Run via:  ./scripts/smoke-test.sh
(or: docker compose --profile tools run --rm trackio-tools python /opt/trackio-tools/smoke_test.py)
Exits non-zero on the first failed check.
"""

from __future__ import annotations

import json
import os
import sys
import time
import urllib.error
import urllib.request
import uuid

SERVER = os.environ.get("TRACKIO_SERVER_URL", "http://trackio:7860").rstrip("/")
TOKEN = os.environ.get("TRACKIO_WRITE_TOKEN", "")
PROJECT = os.environ.get("SMOKE_PROJECT", "smoke-test")
TIMEOUT = 10


def fail(msg: str) -> None:
    print(f"FAIL  {msg}", file=sys.stderr)
    sys.exit(1)


def ok(msg: str) -> None:
    print(f"ok    {msg}")


def http(method: str, path: str, body: dict | None = None, token: str | None = None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(f"{SERVER}{path}", data=data, method=method)
    req.add_header("Content-Type", "application/json")
    if token:
        req.add_header("X-Trackio-Write-Token", token)
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
            return r.status, json.loads(r.read() or b"null")
    except urllib.error.HTTPError as e:
        try:
            payload = json.loads(e.read() or b"null")
        except ValueError:
            payload = None
        return e.code, payload


def api(name: str, **kwargs):
    status, payload = http("POST", f"/api/{name}", {"kwargs": kwargs})
    if status != 200 or not isinstance(payload, dict) or "data" not in payload:
        fail(f"/api/{name} -> HTTP {status}: {payload}")
    return payload["data"]


def main() -> None:
    if not TOKEN:
        fail("TRACKIO_WRITE_TOKEN is not set")

    import trackio

    # 1. health + version
    status, info = http("GET", "/version")
    if status != 200:
        fail(f"GET /version -> HTTP {status}")
    client_version = getattr(trackio, "__version__", None)
    ok(f"server {SERVER} is up, trackio {info.get('version')} (api v{info.get('api_version')})")
    if client_version and info.get("version") != client_version:
        fail(f"server is {info.get('version')} but client is {client_version}; keep them equal")
    if info.get("writes_paused"):
        fail("server reports writes_paused")

    # 2. writes need the token. An empty bulk_log is a no-op write, so it tests
    #    the token alone. (The client only *warns* on a bad token and buffers
    #    locally, so this explicit check is what catches a mismatched .env.)
    noop = {"kwargs": {"logs": [], "hf_token": None}}
    status, payload = http("POST", "/api/bulk_log", noop)
    if status == 200 or "write_token" not in json.dumps(payload):
        fail(f"write without token was not rejected for lack of a token: HTTP {status} {payload}")
    ok("write without token rejected")
    status, payload = http("POST", "/api/bulk_log", noop, token=TOKEN)
    if status != 200:
        fail(f"write with TRACKIO_WRITE_TOKEN rejected (HTTP {status}: {payload}); "
             "the server and client tokens differ")
    ok("write token accepted")

    # 3. log a run with the real client
    run_name = f"smoke-{time.strftime('%Y%m%d-%H%M%S')}-{uuid.uuid4().hex[:6]}"
    trackio.init(project=PROJECT, name=run_name, server_url=SERVER,
                 config={"purpose": "smoke test"}, embed=False)
    for step in range(5):
        trackio.log({"smoke/loss": 1.0 / (step + 1), "smoke/step_seen": step}, step=step)
    import numpy as np  # a trackio dependency; pandas is not, so the table uses columns/data

    trackio.log({
        "smoke/table": trackio.Table(
            columns=["episode", "return", "replay"],
            data=[[0, 10.0, "[open](http://localhost:9090/)"], [1, 20.0, ""]]),
        "smoke/image": trackio.Image(np.zeros((32, 48, 3), dtype=np.uint8), caption="black"),
    }, step=5)
    trackio.finish()
    ok(f"logged run {PROJECT}/{run_name}")

    # 4. read it back from the server (ingest is asynchronous, so poll briefly)
    deadline = time.time() + 30
    metrics: list = []
    while time.time() < deadline:
        runs = api("get_runs_for_project", project=PROJECT)
        names = [r.get("name") if isinstance(r, dict) else r for r in runs or []]
        if run_name in names:
            metrics = api("get_metrics_for_run", project=PROJECT, run=run_name)
            if "smoke/loss" in metrics:
                break
        time.sleep(1)
    else:
        fail(f"run {run_name} or its metrics did not appear on the server within 30 s")
    ok(f"server has the run with metrics: {', '.join(sorted(metrics))}")
    print(f"\nPASS  open {os.environ.get('TRACKIO_UI_URL', 'http://127.0.0.1:7860')}"
          f"/?project={PROJECT} to see it; delete the {PROJECT} project when done.")


if __name__ == "__main__":
    main()
