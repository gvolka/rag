import contextlib
import unittest
from unittest import mock

from fastapi.testclient import TestClient

from lawrag import server


class VoiceTests(unittest.TestCase):
    def setUp(self):
        patch = mock.patch.object(server.index, "connect", lambda: contextlib.nullcontext())
        patch.start()
        self.addCleanup(patch.stop)
        client = TestClient(server.app)
        self.http = client.__enter__()
        self.addCleanup(client.__exit__, None, None, None)

    def post(self, path, **form):
        return self.http.post(path, data={"CallSid": "CA1", **form})

    def test_greets_the_caller(self):
        self.assertIn("automated", self.post("/voice").text)
