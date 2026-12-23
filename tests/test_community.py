import io
import json
import socket
import unittest
from unittest.mock import patch

from hermes_community.__main__ import LocalModel, handler
from hermes_community.state import Demo

ORIGIN = "http://127.0.0.1:9999"
CODE = "test-only"


class Request:
    def __init__(self, data):
        self.input = io.BytesIO(data)
        self.output = io.BytesIO()

    def settimeout(self, _value):
        pass

    def makefile(self, _mode, _size):
        return self.input

    def sendall(self, value):
        self.output.write(value)


class CommunityTest(unittest.TestCase):
    def setUp(self):
        self.addCleanup(patch.stopall)
        patch.object(socket, "socket", side_effect=AssertionError("Network denied in tests")).start()
        patch.object(socket, "getaddrinfo", side_effect=AssertionError("DNS denied in tests")).start()
        self.demo = Demo()
        self.handle = handler(self.demo, CODE, ORIGIN)

    def request(self, path, body=None, *, auth=CODE, origin=ORIGIN, host="127.0.0.1:9999"):
        method = "GET" if body is None else "POST"
        headers = [f"{method} {path} HTTP/1.1", f"Host: {host}"]
        raw = b"" if body is None else json.dumps(body).encode()
        if auth:
            headers.append("Authorization: Bearer " + auth)
        if method == "POST":
            headers += [f"Origin: {origin}", "Content-Type: application/json", f"Content-Length: {len(raw)}"]
        req = Request(("\r\n".join(headers) + "\r\n\r\n").encode() + raw)
        self.handle(req, ("synthetic", 1), object())
        head, payload = req.output.getvalue().split(b"\r\n\r\n", 1)
        return int(head.split(b" ")[1]), head, payload

    def api(self, action, content=None, expected=200, **kwargs):
        code, _, raw = self.request("/api/" + action, content, **kwargs)
        self.assertEqual(code, expected)
        return json.loads(raw)

    def test_dashboard_assets_and_csp(self):
        code, head, raw = self.request("/", auth=None)
        self.assertEqual(code, 200)
        for label in (b"Calendar", b"Knowledge", b"Beauty Center", b"HealthBridge"):
            self.assertIn(label, raw)
        self.assertIn(b"connect-src 'self'", head)
        self.assertEqual(self.request("/demo/fixtures.json")[0], 404)
        self.assertEqual(self.request("/.git/config")[0], 404)

    def test_authentication_host_and_origin(self):
        self.api("state", expected=404, auth=None)
        self.api("memory/add", {"text": "demo"}, expected=403, origin="http://example.invalid")
        self.api("memory/add", {"text": "demo"}, expected=403, auth="bad")
        self.assertEqual(self.request("/", host="example.invalid")[0], 403)
        self.assertEqual(self.api("state")["memory"], {})

    def test_calendar_preview_decline_replay_and_expiry(self):
        event = {"operation": "create", "id": "", "title": "Demo item",
                 "start": "2030-01-02T12:00", "end": "2030-01-02T13:00"}
        proposal = self.api("calendar/propose", event)
        self.assertEqual(len(self.api("state")["events"]), 1)
        self.api("calendar/decide", {"approval": proposal["approval"], "approve": False})
        self.api("calendar/decide", {"approval": proposal["approval"], "approve": True}, expected=400)
        now = [0]
        self.demo.clock = lambda: now[0]
        proposal = self.api("calendar/propose", event)
        now[0] = 300
        self.api("calendar/decide", {"approval": proposal["approval"], "approve": True}, expected=400)
        self.assertEqual(len(self.api("state")["events"]), 1)

    def test_calendar_edit_and_cancel(self):
        event = {"operation": "edit", "id": "demo-reading", "title": "New reading",
                 "start": "2030-01-02T12:00", "end": "2030-01-02T13:00"}
        result = self.api("calendar/propose", event)
        self.assertEqual(result["before"]["title"], "Reading session")
        self.api("calendar/decide", {"approval": result["approval"], "approve": True})
        self.assertEqual(self.api("state")["events"][0]["title"], "New reading")
        result = self.api("calendar/propose", {**event, "operation": "cancel"})
        self.api("calendar/decide", {"approval": result["approval"], "approve": True})
        self.assertEqual(self.api("state")["events"], [])

    def test_health_consent_duplicate_purge_and_rescope(self):
        self.api("health/import", {}, expected=400)
        self.api("health/consent", {"allow": True})
        self.assertEqual(self.api("health/import", {})["added"], 2)
        self.assertEqual(self.api("health/import", {})["added"], 0)
        self.assertEqual(self.api("state")["health"][1]["unit"], "kg")
        self.api("health/consent", {"allow": False})
        self.assertEqual(self.api("state")["health"], [])
        self.api("health/consent", {"allow": True})
        self.assertEqual(self.api("state")["health"], [])

    def test_memory_and_mock_assistant(self):
        self.api("memory/add", {"text": "Demo catalog note"})
        state = self.api("state")
        self.assertEqual(
            self.api("assistant", {"prompt": "find memory catalog", "local": False})["answer"],
            "Demo catalog note",
        )
        self.api("memory/delete", {"id": next(iter(state["memory"]))})
        self.assertEqual(self.api("state")["memory"], {})
        self.api("assistant", {"prompt": "test", "local": True}, expected=400)

    def test_model_payload_no_memory_health_or_tools(self):
        self.demo.memory["fixture"] = "Private demo note"
        self.handle = handler(self.demo, CODE, ORIGIN, LocalModel("sample:1b"))
        with patch("http.client.HTTPConnection") as client:
            connection = client.return_value
            connection.getresponse.return_value.status = 200
            connection.getresponse.return_value.read.return_value = b'{"message":{"content":"Sample"}}'
            self.assertEqual(self.api("assistant", {"prompt": "Explicit question", "local": True}), {"answer": "Sample"})
            client.assert_called_once_with("127.0.0.1", 11434, timeout=12)
            method, path, body, _headers = connection.request.call_args.args
            self.assertEqual((method, path), ("POST", "/api/chat"))
            self.assertEqual(json.loads(body), {"model": "sample:1b", "stream": False,
                                                "messages": [{"role": "user", "content": "Explicit question"}]})
            connection.getresponse.return_value.read.return_value = b'{"message":{"content":[]}}'
            self.api("assistant", {"prompt": "Explicit question", "local": True}, expected=400)
        with self.assertRaises(ValueError):
            LocalModel("sample-cloud")

    def test_reset(self):
        self.api("memory/add", {"text": "Demo note"})
        self.api("health/consent", {"allow": True})
        self.api("health/import", {})
        self.api("reset", {})
        self.assertEqual(self.api("state")["memory"], {})
        self.assertFalse(self.api("state")["consent"])
        self.assertEqual(self.api("state")["health"], [])


if __name__ == "__main__":
    unittest.main()
