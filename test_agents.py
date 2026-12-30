import unittest
from unittest.mock import patch
import httpx

from test_app import client, headers


class AgentTests(unittest.TestCase):
    def test_agent_dispatch(self):
        def handler(req):
            self.assertEqual(req.url.host, "api.openai.com")
            self.assertEqual(req.headers["authorization"], "Bearer example")
            self.assertIn(b'"store":false', req.content.replace(b" ", b""))
            part = {"type": "output_text", "text": "A story"}
            return httpx.Response(200, json={"output": [{"content": [part]}]})

        for role in ("writer", "producer", "director"):
            fake = httpx.AsyncClient(transport=httpx.MockTransport(handler))
            with patch("agents.httpx.AsyncClient", return_value=fake):
                response = client.post(
                    "/agent",
                    headers=headers,
                    json={"role": role, "key": "example", "prompt": "a train"},
                )
                self.assertEqual(response.json(), {"text": "A story"})

    def test_invalid_assignment(self):
        job = {"role": "unknown", "prompt": "hello"}
        self.assertEqual(client.post("/agent", json=job).status_code, 403)
        self.assertEqual(
            client.post("/agent", headers=headers, json=job).status_code, 422
        )
