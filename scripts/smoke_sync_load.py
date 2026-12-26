"""Exercise several independent HTTP pollers during bids/pause/resume/results.

Use ONLY a disposable local DB or isolated Neon preview branch. Creates
synthetic players and auction history. Reports measured timings, not SLAs.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
from secrets import token_hex
from statistics import median
from threading import Event, Lock
from time import monotonic, sleep

import httpx

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("url", nargs="?", default="http://127.0.0.1:8000")
parser.add_argument("--players", type=int, choices=range(2, 9), default=8)
parser.add_argument("--max-convergence", type=float, default=12)
args = parser.parse_args()
base = args.url.rstrip("/")
stop = Event()
guard = Lock()
progress, latencies, server_times, failures = {}, [], [], []
screens = [token_hex(32) for _ in range(args.players)]


def request(client, method, path, **kwargs):
    return client.request(method, path, **kwargs).raise_for_status().json()


with httpx.Client(base_url=base, timeout=15, trust_env=False) as admin:
    assert request(admin, "GET", "/healthz")["version"] == "1.2.2"
    host = request(admin, "POST", "/api/rooms", headers={"X-Last-Raise-Client": screens[0]},
                   json={"name": "SyncHost", "duration": 60})
    path = "/api/rooms/" + host["code"]
    people = [host]
    for i in range(1, args.players):
        people.append(request(admin, "POST", path + "/join",
                              headers={"X-Last-Raise-Client": screens[i]}, json={"name": f"SyncPlayer{i}"}))
    headers = [{"Authorization": "Bearer " + p["token"], "X-Last-Raise-Client": screens[i]}
               for i, p in enumerate(people)]
    for name in ("Sync test A", "Sync test B"):
        request(admin, "POST", path + "/items", headers=headers[0], json={"name": name, "min_bid": 100})
    for h in headers:
        request(admin, "POST", path + "/ready", headers=h, params={"value": True})

    def player_poll(i):
        revision = None
        status = None
        last_heartbeat = -float("inf")
        with httpx.Client(base_url=base, headers=headers[i], timeout=7, trust_env=False) as client:
            while not stop.is_set():
                started = monotonic()
                try:
                    params = {} if revision is None else {"revision": revision}
                    response = client.get(path + "/sync", params=params).raise_for_status()
                    elapsed = (monotonic() - started) * 1000
                    data = response.json()
                    if data["type"] == "state":
                        revision = data["data"]["room"]["revision"]
                        status = data["data"]["room"]["status"]
                    else:
                        assert data["type"] == "timer" and data["revision"] == revision
                    with guard:
                        latencies.append(elapsed)
                        timing = response.headers.get("server-timing", "").split("dur=")[-1]
                        try:
                            server_times.append(float(timing))
                        except ValueError:
                            pass
                        progress[i] = (revision, status)
                    if monotonic() - last_heartbeat >= 8:
                        client.post(path + "/presence").raise_for_status()
                        last_heartbeat = monotonic()
                except (httpx.HTTPError, ValueError, KeyError, AssertionError) as exc:
                    # Do not skip valid revisions after a failed read.
                    revision = None
                    with guard:
                        failures.append(type(exc).__name__)
                stop.wait(max(.35, .95 - (monotonic() - started)))

    def converge(revision, status, label):
        began = monotonic()
        while monotonic() - began < args.max_convergence:
            with guard:
                if all(progress.get(i, (-1, None))[0] >= revision and
                       progress.get(i, (-1, None))[1] == status for i in range(args.players)):
                    print(f"PASS: {label} reached all {args.players} players in {(monotonic()-began)*1000:.0f} ms", flush=True)
                    return
            sleep(.05)
        raise AssertionError(f"{label} did not converge within {args.max_convergence}s")

    with ThreadPoolExecutor(max_workers=args.players) as pool:
        futures = [pool.submit(player_poll, i) for i in range(args.players)]
        try:
            # A live auction can change while every player is independently polling.
            started = request(admin, "POST", path + "/start", headers=headers[0])["state"]
            converge(started["room"]["revision"], "live", "start")
            sleep(started.get("start_remaining_ms", 0) / 1000 + .2)
            item = next(i for i in started["items"] if i["status"] == "live")
            bid = request(admin, "POST", path + "/bid", headers=headers[0],
                          params={"item_id": item["id"], "round_no": 1, "amount": 100})["state"]
            converge(bid["room"]["revision"], "live", "bid")
            paused = request(admin, "POST", path + "/control/pause", headers=headers[0])["state"]
            converge(paused["room"]["revision"], "paused", "pause")
            resumed = request(admin, "POST", path + "/control/resume", headers=headers[0])["state"]
            converge(resumed["room"]["revision"], "live", "resume")
            final = request(admin, "POST", path + "/control/end", headers=headers[0],
                            params={"generation": resumed["room"]["generation"]})["state"]
            converge(final["room"]["revision"], "finished", "results")
            for h in headers:
                snapshot = request(admin, "GET", path + "/sync", headers=h)["data"]
                assert snapshot["purchases"] == final["purchases"]
                assert {p["id"]: p["balance"] for p in snapshot["players"]} == {p["id"]: p["balance"] for p in final["players"]}
            print("PASS: every player has identical final purchases and balances")
        finally:
            stop.set()
            for future in futures:
                future.result()
            def describe(values):
                values = sorted(values)
                return f"p50={median(values):.0f} ms, p95={values[max(0, (95*len(values)+99)//100-1)]:.0f} ms, max={max(values):.0f} ms" if values else "no samples"
            print(f"HTTP synchronization: {len(latencies)} successful samples; {describe(latencies)}")
            print(f"Backend room-sync timing: {describe(server_times)}")
            print(f"Transient poll/heartbeat failures: {len(failures)}")
