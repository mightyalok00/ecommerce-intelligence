import json
import os
import unittest
from unittest.mock import patch

import httpx

from app.openrouter_client import ENDPOINT, MODEL, OpenRouterClient, OpenRouterError


MESSAGES = [{"role": "user", "content": "Summarize the published metrics."}]


def answer():
    return httpx.Response(200, json={
        "model": "example/free-model:free",
        "choices": [{"message": {"content": " Verified answer "}, "finish_reason": "stop"}],
    })


class OpenRouterClientTests(unittest.TestCase):
    def client(self, handler):
        return OpenRouterClient("test-key", transport=httpx.MockTransport(handler))

    def test_free_only_request(self):
        def handler(request):
            self.assertEqual(str(request.url), ENDPOINT)
            self.assertEqual(request.headers["authorization"], "Bearer test-key")
            payload = json.loads(request.content)
            self.assertEqual(payload["model"], MODEL)
            self.assertNotIn("models", payload)
            self.assertFalse(payload["stream"])
            self.assertEqual(payload["messages"], MESSAGES)
            self.assertEqual(payload["max_tokens"], 1024)
            return answer()

        result = self.client(handler).complete(MESSAGES)
        self.assertEqual(result.text, "Verified answer")
        self.assertEqual(result.model, "example/free-model:free")

    def test_missing_key(self):
        with patch.dict(os.environ, {"OPENROUTER_API_KEY": ""}):
            with self.assertRaisesRegex(OpenRouterError, "not configured"):
                OpenRouterClient()

    def test_invalid_key(self):
        with self.assertRaises(OpenRouterError):
            OpenRouterClient("test\nkey")

    def test_invalid_messages_and_token_limit(self):
        client = self.client(lambda request: self.fail("Unexpected network request"))
        for messages in ([], [{"role": "tool", "content": "x"}],
                         [{"role": "user", "content": "x" * 24001}],
                         [{"role": "user", "content": 1}],
                         [{"role": "user", "content": "x", "model": "paid"}]):
            with self.subTest(messages=str(messages)[:60]), self.assertRaises(OpenRouterError):
                client.complete(messages)
        for limit in (0, 2049, True):
            with self.assertRaises(OpenRouterError):
                client.complete(MESSAGES, max_tokens=limit)

    @patch("app.openrouter_client.time.sleep")
    def test_retry_transient_then_success(self, sleep):
        responses = iter([httpx.Response(503), httpx.Response(429, headers={"Retry-After": "3"}), answer()])
        result = self.client(lambda request: next(responses)).complete(MESSAGES)
        self.assertEqual(result.text, "Verified answer")
        self.assertEqual([call.args[0] for call in sleep.call_args_list], [1.0, 3.0])

    @patch("app.openrouter_client.time.sleep")
    def test_retry_limit(self, sleep):
        calls = []
        def handler(request):
            calls.append(request)
            return httpx.Response(503)
        with self.assertRaises(OpenRouterError) as error:
            self.client(handler).complete(MESSAGES)
        self.assertEqual(error.exception.code, "unavailable")
        self.assertEqual(len(calls), 3)
        self.assertEqual(sleep.call_count, 2)

    @patch("app.openrouter_client.time.sleep")
    def test_long_retry_after_returns_immediately(self, sleep):
        with self.assertRaises(OpenRouterError) as error:
            self.client(lambda request: httpx.Response(429, headers={"Retry-After": "60"})).complete(MESSAGES)
        self.assertEqual(error.exception.code, "rate_limited")
        sleep.assert_not_called()

    @patch("app.openrouter_client.time.sleep")
    def test_timeout_retry(self, sleep):
        calls = []
        def handler(request):
            calls.append(request)
            if len(calls) == 1:
                raise httpx.ReadTimeout("secret details", request=request)
            return answer()
        self.assertEqual(self.client(handler).complete(MESSAGES).text, "Verified answer")
        sleep.assert_called_once_with(1.0)

    @patch("app.openrouter_client.time.sleep")
    def test_non_retryable_errors_redacted(self, sleep):
        for status, code in [(401, "authentication"), (403, "authentication"),
                             (402, "quota"), (400, "request_failed"), (302, "request_failed")]:
            with self.subTest(status=status), self.assertRaises(OpenRouterError) as error:
                self.client(lambda request: httpx.Response(status, text="test-key secret prompt",
                            headers={"Location": "https://example.org"})).complete(MESSAGES)
            self.assertEqual(error.exception.code, code)
            self.assertNotIn("test-key", str(error.exception))
        sleep.assert_not_called()

    def test_malformed_response(self):
        for response in (httpx.Response(200, text="invalid"), httpx.Response(200, json={}),
                         httpx.Response(200, json={"choices": []}),
                         httpx.Response(200, json={"error": {"message": "secret"}}),
                         httpx.Response(200, json={"model": "free", "choices": [{"message": {"content": ""}}]})):
            with self.assertRaises(OpenRouterError) as error:
                self.client(lambda request: response).complete(MESSAGES)
            self.assertNotIn("secret", str(error.exception))


if __name__ == "__main__":
    unittest.main()
