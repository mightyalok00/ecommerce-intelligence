# RetailGPT — Step 1: OpenRouter client

The optional client in `app/openrouter_client.py` uses the fixed HTTPS chat completions endpoint and `openrouter/free`. No paid fallback or model override is accepted. Existing application pages do not import or invoke it yet.

Set `OPENROUTER_API_KEY` in the server process environment (or pass it explicitly from a server-side secret manager). The .env.example file is a template, not automatically loaded. Never put real keys in source, prompts, URLs or logs.

```python
from app.openrouter_client import OpenRouterClient, OpenRouterError

try:
    result = OpenRouterClient().complete([
        {"role": "user", "content": "Explain mean absolute error."}
    ])
    print(result.text)
except OpenRouterError as error:
    print(error.code)
```

The client restricts messages to text and bounds conversation size and output tokens. Each request uses explicit connect/read/write/pool timeouts, at most three attempts, and a maximum five-second individual retry delay. Longer Retry-After values cause a safe failure instead of retrying prematurely. Authentication, quota, invalid requests, redirects and malformed responses are not retried. HTTPX phase timeouts are not a strict end-to-end deadline. The async backend in Step 2 must invoke this synchronous client off the event loop with its own request deadline.

Provider response bodies and credentials are not included in public errors. No chat history is stored by this client. OpenRouter and upstream providers receive submitted messages; send only approved non-sensitive information. This client does not itself detect PII or enforce database authorization. Free routing is subject to provider availability and limits; do not configure paid fallbacks or enable paid BYOK routing.

Run offline contract tests with:
```sh
python -m unittest discover -s tests -p test_openrouter_client.py -v
```

The existing smoke workflow discovers these tests automatically. No real API calls or credentials are needed in CI. Live inference requires a configured key and is a separate acceptance check. Chat API, SQL tools, RAG and UI are intentionally deferred to later steps.

Official routing reference: https://openrouter.ai/openrouter/free
