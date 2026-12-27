# Last Raise v1.2.2 — Synchronization refinement

This is a stability-focused patch for v1.2.1. It does not introduce a new
database schema, hosting service, frontend dependency or gameplay rule.
Existing accounts, rooms, histories, sessions, configuration and visual
features are preserved. The earlier production freeze has not been
reproduced reliably, so these are targeted improvements, not a guarantee
that every cause of disconnection has been eliminated.

## Changes

- PostgreSQL full room reads now use consistent, read-only transactions
  rather than taking the per-room advisory write lock. A normal sync
  hydrates the new revision in the same transaction as authentication and
  the version check. Only expired cloud auctions acquire a writer lock;
  the deadline is rechecked under that lock before settling a winner.
- The four-connection pool remains bounded. Pool wait is 5 seconds,
  idle retention 60 seconds; lock/statement timeouts are bounded.
  Recognized pool, lock and query-timeout errors return a retryable HTTP
  503 without exposing credentials or raw SQL errors.
- Playing and paused rooms use approximately 950 ms start-to-start HTTP
  polling plus small jitter, with a 350 ms minimum gap. Local WebSocket
  delivery stays available, with independent HTTP reconciliation.
  Inactive-room polling is slower. The periodic full repair interval is
  45 seconds; changes, room entry, failures and foreground resume still
  trigger authoritative state reads immediately or on the next scheduled
  request. One poll is in flight at a time.
- One independent presence heartbeat is attempted apart from state
  polling, even if a response is delayed. Foreground resume requests a
  full snapshot; results of aborted/background requests and obsolete
  revisions are discarded.
- Millisecond timer samples are anchored to the browser monotonic clock.
  The backend remains the final authority for the bidding deadline.
- The 5-second freshness watchdog disables bid/pass while stale. HTTP
  reads time out at 7 seconds and retry with short bounded backoff;
  Retry-After is respected for busy/rate-limited sync reads. Mutations
  are never automatically replayed.
- Successful sync requests return a Server-Timing measurement (backend
  room-sync processing, not end-to-end network or platform cold start).
  A developer can run `window.lastRaiseSyncDiagnostics()` in the browser
  console to see transport, revision, last client/server latency, last
  successful update age and failures. It does not include credentials.

## Validate

Use the previous local setup and disposable DB or isolated Neon preview
branch. Never run load smoke scripts against a live database with real
players.

```powershell
npm run build
python -m pytest -q
python -m py_compile main.py security.py cloud_db.py scripts/smoke_sync_load.py
```

Start a test server in one terminal:
```powershell
$env:BIDMATE_TESTING="1"
$env:BIDMATE_DB="$env:TEMP\last-raise-v122-$([guid]::NewGuid().ToString('N')).db"
python -m uvicorn main:app --host 0.0.0.0 --port 8000 --no-access-log --log-level warning
```

From a second terminal with the virtual environment active:
```powershell
Invoke-RestMethod http://127.0.0.1:8000/healthz
python scripts/smoke_sync.py http://127.0.0.1:8000
python scripts/smoke_sync_load.py http://127.0.0.1:8000 --players 8
python scripts/smoke_concurrency.py http://127.0.0.1:8000
```

The expected backend suite count from the supplied source is 30.
The 8-player smoke test measures convergence on start, bid, pause,
resume and results, along with p50/p95/max request latency. It checks
final balances and purchases. Record preview latency separately from
local latency. Real PostgreSQL performance and Android behavior cannot
be inferred from local SQLite results.

## Preview and rollout

1. Apply on a fresh branch from current main, not directly to production.
2. Test locally, including on the Android browser; test switching apps,
   locking/unlocking the screen, a temporary network interruption,
   simultaneous bids, pause/resume, reactions and rematch.
3. Push the branch and open a PR. Set the Vercel Preview DATABASE_URL to
   an isolated Neon branch, retaining HTTPS/public security settings.
   Never use production credentials for synthetic load tests.
4. Run the same smoke commands against the authorized preview URL.
   Preview protection may require testing from an authorized browser;
   do not disable deployment protection just to run a script.
5. Play multiple 3- and 8-player games on separate devices and networks.
   If a player stalls, collect its diagnostic snapshot and matched
   Vercel request timing; do not include tokens or screen credentials.
6. Merge only after CI and preview performance are satisfactory. Confirm
   production /healthz returns 1.2.2, test a real game, then tag/release.
   If the patch regresses production, revert its merge via GitHub;
   no schema rollback is required for this patch.

Free hosting cold starts, resource limits, database wake-ups, and mobile
browser background suspension can still introduce latency. The auction
continues on the authoritative server; returning players recover the
current state rather than replaying past bids. No global auto-pause is
added because connectivity of one player must not allow repeated stalls
of the room, and no bidding fairness rules are changed.
