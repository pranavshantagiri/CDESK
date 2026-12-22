import json
import os
from unittest import TestCase
from unittest.mock import patch

from scripts.check_provider import probe


class ProviderProbeTests(TestCase):
    def setUp(self):
        self.enterContext(patch.dict(os.environ, {
            "FREELLMAPI_API_KEY": "synthetic-router",
            "NEON_AI_GATEWAY_BASE_URL": "https://test.ai.neon.tech",
            "NEON_AI_GATEWAY_TOKEN": "synthetic-neon",
        }))
        self.http = self.enterContext(patch("http.client.HTTPConnection"))
        self.https = self.enterContext(patch("http.client.HTTPSConnection"))

    def test_both_presets(self):
        for provider, factory, host, port, credential in [
            ("FreeLLMAPI", self.http, "localhost", 3001, "synthetic-router"),
            ("Neon AI Gateway", self.https, "test.ai.neon.tech", None, "synthetic-neon"),
        ]:
            conn = factory.return_value
            response = conn.getresponse.return_value
            response.status = 200
            response.read.return_value = b'{"choices":[{"message":{"content":"OK"}}]}'
            self.assertEqual(probe(provider, "vendor/example"), "Received a chat reply")
            factory.assert_called_once_with(host, port, timeout=30)
            method, path, data, headers = conn.request.call_args.args
            self.assertEqual((method, path), ("POST", "/v1/chat/completions"))
            self.assertEqual(headers["Authorization"], "Bearer " + credential)
            self.assertEqual(json.loads(data)["model"], "vendor/example")
            self.assertEqual(conn.request.call_count, 1)
            conn.close.assert_called_once()

    def test_rejection_no_fallback_or_redirect(self):
        conn = self.https.return_value
        for status in (302, 401, 403, 404, 429, 500):
            conn.reset_mock()
            conn.getresponse.return_value.status = status
            self.assertEqual(probe("Neon AI Gateway", "example"), f"HTTP {status}")
            conn.getresponse.return_value.read.assert_not_called()
            self.assertEqual(conn.request.call_count, 1)
        self.http.assert_not_called()

    def test_fail_closed(self):
        os.environ["NEON_AI_GATEWAY_BASE_URL"] = "https://example.org"
        os.environ["FREELLMAPI_API_KEY"] = ""
        self.assertIn("Expected", probe("Neon AI Gateway", "example"))
        self.assertIn("Missing", probe("FreeLLMAPI", "example"))
        self.http.assert_not_called()
        self.https.assert_not_called()

    def test_offline_and_malformed(self):
        conn = self.http.return_value
        conn.request.side_effect = ConnectionRefusedError()
        self.assertEqual(probe("FreeLLMAPI", "example"), "Connection failed")
        conn.request.side_effect = None
        conn.getresponse.return_value.status = 200
        conn.getresponse.return_value.read.return_value = b"not json"
        self.assertIn("Invalid", probe("FreeLLMAPI", "example"))
