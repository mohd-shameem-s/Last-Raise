"""Completed results expire without forfeiting active auctions or saved history."""
import os
import tempfile
import unittest
from pathlib import Path
from datetime import timedelta
from unittest.mock import patch

os.environ["BIDMATE_TESTING"] = "1"
from fastapi.testclient import TestClient
import main


class RoomLifecycleTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        for fixture in (patch.object(main, "DB", Path(folder.name) / "rooms.db"),
                        patch.object(main, "START_DELAY_SECONDS", 0)):
            fixture.start()
            self.addCleanup(fixture.stop)
        main.init_db()
        self.client = TestClient(main.app)
        self.client.__enter__()
        self.addCleanup(self.client.__exit__, None, None, None)

    def post(self, path, headers=None, data=None):
        response = self.client.post(path, headers=headers, json=data)
        self.assertEqual(response.status_code, 200, response.text)
        return response.json()

    def room(self, count=2, register=False):
        self.accounts, self.account_headers, self.players, self.headers = [], [], [], []
        for index in range(count):
            screen = {"X-Last-Raise-Client": str(index+1)*64}
            data = {"name": f"Player{index}"}
            if register:
                data.update(email=f"player{index}@example.test", password="test-password")
            account = self.post("/api/profile/" + ("signup" if register else "guest"), screen, data)
            account_headers = {**screen, "Authorization": "Bearer " + account["token"]}
            if index == 0:
                player = self.post("/api/rooms", account_headers, {"name": account["name"], "duration": 60})
                self.code = player["code"]
                self.path = "/api/rooms/" + self.code
            else:
                player = self.post(self.path + "/join", account_headers, {"name": account["name"]})
            self.accounts.append(account)
            self.account_headers.append(account_headers)
            self.players.append(player)
            self.headers.append({**screen, "Authorization": "Bearer " + player["token"]})

    def start(self):
        self.post(self.path + "/items", self.headers[0], {"name": "Prize", "min_bid": 100})
        for h in self.headers:
            self.post(self.path + "/ready?value=true", h)
        return self.post(self.path + "/start", self.headers[0])["state"]

    def finish(self):
        self.start()
        self.post(self.path + "/control/end?generation=1", self.headers[0])

    def age(self, indexes, minutes=31, *, finished=True):
        with main.db(self.code) as c:
            past = main.iso(main.now_utc() - timedelta(minutes=minutes))
            for i in indexes:
                c.execute("UPDATE players SET last_seen=? WHERE id=?", (past, self.players[i]["player_id"]))
            if finished:
                c.execute("UPDATE rooms SET finished_at=? WHERE code=?", (past, self.code))

    def test_empty_lobby_closes_and_code_cannot_rejoin(self):
        self.room()
        self.post(self.path + "/leave", self.headers[0])
        self.assertEqual(main.get_room(self.code)["host_id"], self.players[1]["player_id"])
        self.post(self.path + "/leave", self.headers[1])
        self.assertIsNone(main.get_room(self.code))
        self.assertEqual(self.client.post(self.path + "/join", headers=self.account_headers[0], json={"name":"Player0"}).status_code, 404)

    def test_everyone_leaves_live_preserves_valid_bid(self):
        self.room()
        state = self.start()
        item = state["items"][0]["id"]
        self.post(self.path + f"/bid?item_id={item}&round_no=1&amount=100", self.headers[0])
        self.post(self.path + "/leave", self.headers[0])
        self.assertEqual(main.get_room(self.code)["status"], "live")
        self.post(self.path + "/leave", self.headers[1])
        state = main.snapshot(self.code)
        self.assertEqual(state["room"]["status"], "closed")
        self.assertEqual(state["purchases"][0]["final_price"], 100)
        history = self.client.get("/api/dashboard", headers=self.account_headers[0]).json()
        self.assertEqual(history[0]["spent"], 100)
        self.assertEqual(self.client.get(self.path+"/sync", headers=self.headers[1]).status_code, 401)

    def test_reload_under_limit_and_fresh_login_leaves_finished_results(self):
        self.room(register=True)
        self.finish()
        self.age([0], 29)
        self.assertIn("room_session", self.post("/api/session/claim", self.account_headers[0]))
        credentials = {"email":"player0@example.test", "password":"test-password"}
        logged = self.post("/api/profile/login", self.account_headers[0], credentials)
        self.assertNotIn("room_session", logged)
        state = self.client.get(self.path, headers=self.headers[1]).json()
        self.assertEqual(state["room"]["status"], "finished")
        self.assertEqual(state["players"][0]["presence"], "left")
        self.assertEqual(state["room"]["host_id"], self.players[1]["player_id"])
        self.assertEqual(self.client.get(self.path+"/sync", headers=self.headers[0]).status_code, 401)
        self.assertTrue(self.client.get("/api/dashboard", headers={**self.account_headers[0],"Authorization":"Bearer "+logged["token"]}).json())
        self.post(self.path + "/leave", self.headers[1])
        self.assertEqual(main.get_room(self.code)["status"], "closed")

    def test_finished_inactivity_reaped_before_heartbeat_and_claim(self):
        self.room(3)
        self.finish()
        self.age([0, 1])
        self.assertEqual(self.client.post(self.path+"/presence", headers=self.headers[0]).status_code, 401)
        self.assertNotIn("room_session", self.post("/api/session/claim", self.account_headers[1]))
        state = self.client.get(self.path, headers=self.headers[2]).json()
        self.assertEqual([p["presence"] for p in state["players"][:2]], ["left", "left"])
        self.age([2])
        self.assertEqual(self.client.get(self.path+"/sync", headers=self.headers[2]).status_code, 401)
        self.assertEqual(main.get_room(self.code)["status"], "closed")
        self.assertTrue(self.client.get("/api/dashboard", headers=self.account_headers[1]).json())

    def test_live_disconnect_and_recent_completion_are_not_expired(self):
        self.room()
        self.start()
        self.age([1], finished=False)
        self.assertEqual(self.client.get(self.path+"/sync", headers=self.headers[1]).status_code, 200)
        self.post(self.path+"/control/end?generation=1", self.headers[0])
        self.assertEqual(self.client.get(self.path+"/sync", headers=self.headers[1]).status_code, 200)
        self.assertEqual(self.client.post(self.path+"/presence", headers=self.headers[1]).status_code, 200)


if __name__ == "__main__":
    unittest.main()
