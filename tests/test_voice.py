import contextlib
import os
import unittest
from unittest import mock

from fastapi.testclient import TestClient
from twilio.request_validator import RequestValidator

from lawrag import server

URL = "https://phone.example"


class VoiceTests(unittest.TestCase):
    def setUp(self):
        for patch in (mock.patch.object(server.index, "connect", lambda: contextlib.nullcontext()),
                      mock.patch.dict(os.environ, {"PUBLIC_URL": URL + "/", "TWILIO_AUTH_TOKEN": "secret"})):
            patch.start()
            self.addCleanup(patch.stop)
        client = TestClient(server.app)
        self.http = client.__enter__()
        self.addCleanup(client.__exit__, None, None, None)

    def post(self, path, token="secret", **form):
        """What Twilio sends, through the public address."""
        form = {"CallSid": "CA1", **form}
        signature = RequestValidator(token).compute_signature(URL + path, form)
        return self.http.post(path, data=form, headers={"X-Twilio-Signature": signature, "Host": "phone.example"})

    def test_greets_the_caller(self):
        said = self.post("/voice").text
        self.assertIn("automated", said)
        self.assertIn('action="/voice/question"', said)

    def test_only_twilio_can_call(self):
        self.assertEqual(self.post("/voice", token="wrong").status_code, 403)
        self.assertEqual(self.http.post("/voice", data={"CallSid": "CA1"}).status_code, 403)

    def test_off_until_it_is_set_up(self):
        with mock.patch.dict(os.environ, {"TWILIO_AUTH_TOKEN": ""}):
            self.assertEqual(self.post("/voice").status_code, 404)

    def test_the_web_app_stays_private(self):
        for path in ("/", "/api/documents", "/voicemail", "/docs"):
            with self.subTest(path):
                self.assertEqual(self.http.get(path, headers={"Host": "phone.example"}).status_code, 400)
