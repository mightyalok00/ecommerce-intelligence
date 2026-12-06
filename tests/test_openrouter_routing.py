import json
import unittest
from unittest.mock import patch

import httpx

from app.openrouter_client import CATALOG, ENDPOINT, MODEL, OpenRouterClient, eligible_models, select_model


def entry(model, price="0"):
    return {
        "id": model,
        "pricing": {"prompt": price, "completion": "0", "request": "0"},
        "architecture": {"input_modalities": ["text"], "output_modalities": ["text"]},
    }


class FreeRoutingTests(unittest.TestCase):
    def test_catalog_fails_closed(self):
        missing = entry("qwen/missing:free")
        del missing["pricing"]["completion"]
        extra = entry("qwen/extra:free")
        extra["pricing"]["request"] = "0.01"
        self.assertEqual(eligible_models({"data": [
            entry("qwen/test:free"), entry("qwen/paid"), entry("deepseek/paid:free", "0.1"),
            missing, extra, None,
        ]}), ("qwen/test:free",))

    def test_malformed_modalities(self):
        invalid = entry("qwen/broken:free")
        invalid["architecture"]["input_modalities"] = 7
        self.assertEqual(eligible_models({"data": [invalid]}), ())

    def test_provider_key_echo_is_rejected(self):
        from app.openrouter_client import OpenRouterError
        def handler(request):
            return httpx.Response(200, json={"model": "example/test:free",
                "choices": [{"message": {"content": "fake-key"}}]})
        client = OpenRouterClient("fake-key", transport=httpx.MockTransport(handler))
        with self.assertRaises(OpenRouterError) as error:
            client.complete([{"role": "user", "content": "test"}])
        self.assertNotIn("fake-key", str(error.exception))

    @patch("app.openrouter_client.time.sleep")
    def test_fallback_honors_long_retry_after(self, sleep):
        from app.openrouter_client import OpenRouterError
        def handler(request):
            if str(request.url) == CATALOG:
                return httpx.Response(200, json={"data": [entry("qwen/test:free")]})
            return httpx.Response(503, headers={"Retry-After": "60"})
        client = OpenRouterClient("fake-key", transport=httpx.MockTransport(handler))
        with self.assertRaises(OpenRouterError):
            client.complete([{"role": "user", "content": "test"}], task="analytics")
        sleep.assert_not_called()

    def test_preferences(self):
        models = ("qwen/test:free", "deepseek/test:free", "google/test:free")
        self.assertEqual(select_model(models, "analytics"), models[0])
        self.assertEqual(select_model(models, "reasoning"), models[1])
        self.assertEqual(select_model(models, "conversation"), models[2])
        self.assertEqual(select_model((), "analytics"), MODEL)

    @patch("app.openrouter_client.time.sleep")
    def test_catalog_and_fallback(self, sleep):
        calls = []

        def handler(request):
            if str(request.url) == CATALOG:
                self.assertNotIn("authorization", request.headers)
                return httpx.Response(200, json={"data": [entry("qwen/test:free")]})
            self.assertEqual(str(request.url), ENDPOINT)
            model = json.loads(request.content)["model"]
            calls.append(model)
            if len(calls) == 1:
                return httpx.Response(404)
            return httpx.Response(200, json={"model": "example/test:free",
                "choices": [{"message": {"content": "OK"}}]})

        client = OpenRouterClient("fake-key", transport=httpx.MockTransport(handler))
        self.assertEqual(client.complete([{"role": "user", "content": "test"}], task="analytics").text, "OK")
        self.assertEqual(calls, ["qwen/test:free", MODEL])

    @patch("app.openrouter_client.time.sleep")
    def test_rate_limit_rotates_to_different_catalog_family(self, sleep):
        calls = []

        def handler(request):
            if str(request.url) == CATALOG:
                return httpx.Response(200, json={"data": [
                    entry("google/gemma:free"), entry("google/other:free"),
                    entry("nvidia/alternate:free"), entry("qwen/paid:free", "0.01"),
                ]})
            model = json.loads(request.content)["model"]
            calls.append(model)
            if len(calls) == 1:
                return httpx.Response(429, headers={"Retry-After": "2"})
            return httpx.Response(200, json={"model": model,
                "choices": [{"message": {"content": "OK"}}]})

        client = OpenRouterClient("fake-key", transport=httpx.MockTransport(handler))
        result = client.complete([{"role": "user", "content": "test"}], task="analytics")
        self.assertEqual(result.model, "nvidia/alternate:free")
        self.assertEqual(calls, ["google/gemma:free", "nvidia/alternate:free"])
        sleep.assert_called_once_with(2)

    def test_catalog_error_uses_router(self):
        def handler(request):
            if str(request.url) == CATALOG:
                return httpx.Response(503)
            self.assertEqual(json.loads(request.content)["model"], MODEL)
            return httpx.Response(200, json={"model": "example/test:free",
                "choices": [{"message": {"content": "OK"}}]})
        client = OpenRouterClient("fake-key", transport=httpx.MockTransport(handler))
        self.assertEqual(client.complete([{"role": "user", "content": "test"}], task="conversation").text, "OK")


if __name__ == "__main__":
    unittest.main()
