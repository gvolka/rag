import contextlib
import os
import unittest
from types import SimpleNamespace
from unittest import mock

from fastapi.testclient import TestClient
from twilio.request_validator import RequestValidator

from lawrag import answer, server
from lawrag.chunks import Chunk
from tests.fake_claude import FakeClaude

URL = "https://phone.example"
HITS = [SimpleNamespace(ranks={}, chunk=Chunk("calm", "Calm / XpresSpa", "contract", 0, "16. Law", 16, [
    {"text": "New York law.", "page": 16}]))]


class VoiceTests(unittest.TestCase):
    def setUp(self):
        for patch in (mock.patch.object(server.index, "connect", lambda: contextlib.nullcontext()),
                      mock.patch.object(server.search, "search", return_value=HITS),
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

    def ask(self, fake, question="Which law?"):
        with fake, mock.patch.object(answer.anthropic, "Anthropic", return_value=fake.client):
            return self.post("/voice/question", SpeechResult=question).text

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

    def test_answers_a_question(self):
        fake = FakeClaude([("New York law applies.", [(0, 0, 1)])])
        said = self.ask(fake)
        self.assertIn("phone call", fake.requests[0]["system"])
        self.assertIn("New York law applies.", said)
        self.assertIn("That is from Calm and XpresSpa, page 16.", said)
        self.assertIn("anything else", said)
