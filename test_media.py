import shutil
import subprocess
import unittest
from unittest.mock import patch

import httpx

from test_app import client, headers


class MediaTests(unittest.TestCase):
    def test_providers(self):
        seen = []

        def handler(req):
            seen.append(req)
            if req.url.path.endswith("text_to_video"):
                return httpx.Response(
                    200, json={"id": "12345678-1234-1234-1234-123456789abc"}
                )
            if "/tasks/" in req.url.path:
                return httpx.Response(
                    200,
                    json={
                        "status": "SUCCEEDED",
                        "output": ["https://cdn.example/test"],
                    },
                )
            if req.url.host == "cdn.example":
                self.assertNotIn("authorization", req.headers)
                return httpx.Response(200, content=b"0000ftypmp42")
            if req.url.host == "api.elevenlabs.io":
                self.assertEqual(req.headers["xi-api-key"], "example")
                self.assertIn(b"force_instrumental", req.content)
            else:
                self.assertEqual(req.url.host, "api.openai.com")
                self.assertEqual(req.headers["authorization"], "Bearer example")
            return httpx.Response(200, content=b"ID3test")

        for kind in ("music", "voice", "video"):
            fake = httpx.AsyncClient(transport=httpx.MockTransport(handler))
            with (
                patch("media.httpx.AsyncClient", return_value=fake),
                patch("media.asyncio.sleep"),
            ):
                result = client.post(
                    "/create",
                    headers=headers,
                    json=dict(kind=kind, prompt="test", key="example"),
                )
                self.assertEqual(result.status_code, 200, result.content)
        self.assertEqual(len(seen), 5)

    def test_validation(self):
        self.assertEqual(client.post("/create", json={}).status_code, 403)
        self.assertEqual(
            client.post(
                "/edit?kind=audio&start=-1&duration=1&volume=1", headers=headers
            ).status_code,
            422,
        )

    @unittest.skipUnless(shutil.which("ffmpeg"), "needs FFmpeg")
    def test_exports(self):
        for kind, source, fmt in [
            ("audio", "anullsrc", "wav"),
            ("video", "testsrc2=s=128x96", "matroska"),
        ]:
            data = subprocess.check_output(
                [
                    "ffmpeg",
                    "-loglevel",
                    "error",
                    "-f",
                    "lavfi",
                    "-i",
                    source,
                    "-t",
                    "2",
                    "-f",
                    fmt,
                    "pipe:1",
                ]
            )
            result = client.post(
                f"/edit?kind={kind}&start=0.25&duration=1&volume=0.5&mono=true",
                headers=headers,
                content=data,
            )
            self.assertEqual(result.status_code, 200, result.content[:100])
            self.assertGreater(len(result.content), 500)
            self.assertEqual(result.content[4:8] == b"ftyp", kind == "video")
