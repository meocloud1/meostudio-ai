import base64
import unittest
from unittest.mock import patch

import httpx
from fastapi.testclient import TestClient

import app

PNG = "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+iB9kAAAAASUVORK5CYII="
job = dict(prompt="moon", provider="local", ratio="3:2", checkpoint="test.safetensors")
client = TestClient(app.app)
headers = {"x-meo": "studio"}


class StudioTests(unittest.TestCase):
    def render(self, handler, **updates):
        transport = httpx.MockTransport(handler)
        with patch("app.httpx.AsyncClient", return_value=httpx.AsyncClient(transport=transport)):
            result = client.post("/generate", json=job | updates, headers=headers)
        self.assertEqual(result.json(), {"png": PNG})

    def test_local(self):
        def handler(req):
            self.assertNotIn("authorization", req.headers)
            if req.url.path == "/prompt":
                self.assertIn(b"test.safetensors", req.content)
                return httpx.Response(200, json={"prompt_id": "abc"})
            if req.url.path == "/history/abc":
                output = {"images": [{"filename": "demo.png"}]}
                return httpx.Response(200, json={"abc": {"outputs": {"7": output}}})
            self.assertEqual(req.url.path, "/view")
            return httpx.Response(200, content=base64.b64decode(PNG))
        self.render(handler)

    def test_cloud(self):
        def handler(req):
            self.assertEqual(req.url.host, "api.openai.com")
            self.assertEqual(req.headers["authorization"], "Bearer example")
            self.assertIn(b"1536x1024", req.content)
            return httpx.Response(200, json={"data": [{"b64_json": PNG}]})
        self.render(handler, provider="cloud", key="example")

    def test_validation(self):
        self.assertEqual(client.post("/generate", json=job).status_code, 403)
        for prompt in [" ", ""]:
            res = client.post("/generate", json=job | dict(prompt=prompt), headers=headers)
            self.assertIn(res.status_code, (400, 422))
