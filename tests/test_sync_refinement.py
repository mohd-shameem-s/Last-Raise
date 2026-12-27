"""Concurrency and transaction-mode regressions; no production database access."""
import os
import sqlite3
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from datetime import timedelta
from pathlib import Path
from threading import Lock
from unittest.mock import patch

os.environ["BIDMATE_TESTING"] = "1"
from fastapi.testclient import TestClient
import main


class SyncRefinementTests(unittest.TestCase):
    def test_readonly_polling_and_concurrent_expiry(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(main, "DB", Path(folder)/"sync.db"):
            main.init_db()
            with sqlite3.connect(main.DB) as c:
                c.execute("PRAGMA journal_mode=WAL")
            transactions = []
            guard = Lock()

            @contextmanager
            def fixture_db(room=None, *, readonly=False, changed=False):
                c = sqlite3.connect(main.DB, timeout=10)
                c.row_factory = sqlite3.Row
                c.execute("BEGIN" if readonly else "BEGIN IMMEDIATE")
                with guard:
                    transactions.append((readonly, room))
                try:
                    yield c
                    if changed:
                        c.execute("UPDATE rooms SET revision=revision+1 WHERE code=?", (room,))
                    c.commit()
                except Exception:
                    c.rollback()
                    raise
                finally:
                    c.close()

            # Exercise the cloud deadline branch using disposable SQLite.
            # PostgreSQL isolation/latency need independent, real Neon testing.
            with patch.object(main, "db", fixture_db), patch.object(main, "DATABASE_URL", "fixture"), patch.object(main, "START_DELAY_SECONDS", 0):
                with TestClient(main.app) as client:
                    host = client.post("/api/rooms", json={"name":"Host", "duration":30}).json()
                    code = host["code"]
                    api = "/api/rooms/" + code
                    members = [host]
                    for i in range(7):
                        reply = client.post(api+"/join", json={"name":f"Player{i}"})
                        self.assertEqual(reply.status_code, 200, reply.text)
                        members.append(reply.json())
                    def auth(member):
                        return {"Authorization":"Bearer "+member["token"]}
                    for name in ["Test A", "Test B"]:
                        self.assertEqual(client.post(api+"/items",headers=auth(host),json={"name":name,"min_bid":100}).status_code,200)
                    for member in members:
                        self.assertEqual(client.post(api+"/ready?value=true",headers=auth(member)).status_code,200)
                    state = client.post(api+"/start",headers=auth(host)).json()["state"]
                    revision = state["room"]["revision"]
                    first = next(i for i in state["items"] if i["status"]=="live")
                    transactions.clear()
                    # Unchanged and changed snapshots each use a single
                    # read transaction, never an advisory/writer transaction.
                    timer = client.get(api+"/sync",params={"revision":revision},headers=auth(host))
                    self.assertEqual(timer.json()["type"], "timer")
                    self.assertIn("room-sync;dur=", timer.headers["server-timing"])
                    self.assertGreater(timer.json()["remaining_ms"],0)
                    self.assertEqual(transactions, [(True,None)])
                    transactions.clear()
                    self.assertEqual(client.get(api+"/sync",headers=auth(members[1])).json()["type"],"state")
                    self.assertEqual(transactions, [(True,None)])
                    bid = client.post(api+"/bid",headers=auth(host),params={"item_id":first["id"],"round_no":1,"amount":100})
                    self.assertEqual(bid.status_code,200,bid.text)
                    after_bid = bid.json()["state"]
                    self.assertGreater(after_bid["auction_remaining_ms"],0)
                    with fixture_db(code) as c:
                        c.execute("UPDATE rooms SET auction_ends_at=? WHERE code=?",(main.iso(main.now_utc()-timedelta(seconds=1)),code))
                    def poll(member):
                        return main.cloud_room_update(code,member["token"],after_bid["room"]["revision"])[0]
                    with ThreadPoolExecutor(max_workers=8) as executor:
                        updates = list(executor.map(poll,members))
                    for update in updates:
                        self.assertEqual(update["type"],"state")
                        snapshot = update["data"]
                        self.assertEqual(snapshot["room"]["revision"],after_bid["room"]["revision"]+1)
                        self.assertEqual(len(snapshot["purchases"]),1)
                        self.assertEqual(snapshot["purchases"][0]["final_price"],100)
                        winner = next(p for p in snapshot["players"] if p["id"]==host["player_id"])
                        self.assertEqual(winner["balance"],state["room"]["starting_coins"]-100)
                    # A revocation may not be bypassed by the read-only path.
                    self.assertEqual(main.cloud_room_update(code,"invalid",revision),(None,None))

if __name__ == "__main__":
    unittest.main()
