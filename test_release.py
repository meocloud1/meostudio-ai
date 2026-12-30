import os
import subprocess
import tempfile
import unittest
from unittest.mock import patch, Mock

from test_app import client, headers
import media
import team


class TeamTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.enterContext(patch.dict(os.environ, MEO_DB=folder.name + "/test.db"))
        self.enterContext(
            patch.object(
                team, "USERS", {"a": "alice-test-password", "b": "bravo-test-password"}
            )
        )
        self.a = ("a", team.USERS["a"])
        self.b = ("b", team.USERS["b"])

    def test_access(self):
        for path in ["/", "/team", "/openapi.json", "/acceleration"]:
            self.assertEqual(client.get(path).status_code, 401)
        self.assertEqual(client.get("/team", auth=("a", "wrong")).status_code, 401)
        self.assertEqual(client.post("/team/0", auth=self.a).status_code, 403)
        self.assertEqual(client.get("/team", auth=self.a).json()["user"], "a")

    def test_share(self):
        job = dict(name="Intro", revision=0, nodes=[{"type": "brief", "text": "Scene"}])

        def send(url, account, payload):
            return client.post(url, auth=account, headers=headers, json=payload)

        self.assertEqual(send("/team/0", self.a, job).json(), {"id": 1, "revision": 1})
        job["revision"] = 1
        self.assertEqual(send("/team/1", self.b, job).status_code, 200)
        self.assertEqual(send("/team/1", self.a, job).status_code, 409)
        send("/team/1/comments", self.a, {"text": "Good"})
        result = client.get("/team/1", auth=self.b).json()
        self.assertEqual(result["comments"][0]["author"], "a")
        self.assertEqual(result["revision"], 2)
        job["nodes"][0]["key"] = "disallowed"
        self.assertEqual(send("/team/0", self.a, job).status_code, 422)


class HardwareTests(unittest.TestCase):
    def test_probe(self):
        with (
            patch.dict(os.environ, MEO_ENCODER="auto"),
            patch(
                "media.subprocess.run",
                side_effect=[Mock(returncode=1), Mock(returncode=0)],
            ),
        ):
            self.assertEqual(media.encoder.__wrapped__(), "h264_videotoolbox")

    def test_retry(self):
        calls = []

        def run(args, **opts):
            calls.append(args)
            if len(calls) == 1:
                raise subprocess.CalledProcessError(1, args)
            from pathlib import Path

            Path(args[-1]).write_bytes(bytes(400))

        with (
            patch.object(media, "encoder", return_value="h264_nvenc"),
            patch("media.subprocess.run", side_effect=run),
        ):
            response = media.export(b"sample", "video", 0, 1, 1, False)
        self.assertIn("h264_nvenc", calls[0])
        self.assertIn("libx264", calls[1])
        self.assertEqual(response.headers["X-Meo-Encoder"], "libx264")
