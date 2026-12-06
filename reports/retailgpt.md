# RetailGPT — Step 1: OpenRouter client

The optional client in `app/openrouter_client.py` uses the fixed HTTPS chat completions endpoint and `openrouter/free`. No paid fallback or caller-supplied model override is accepted. The assistant can select an explicitly free catalog model based on task. Existing application pages do not import or invoke it yet.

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

When a catalog-selected model is rate-limited, RetailGPT prefers an untried verified free model from a different model family. Requests stay within the existing three-attempt budget and honor the provider's retry timing. RetailGPT shows the local report and a rate-limit message if it cannot get a free response.

## Steps 2–8: assistant integration

The bottom-right Doraemon-style launcher opens a Streamlit dialog on every dashboard page. The shared engine uses deterministic intent routing, public report retrieval with TF-IDF, existing forecasting artifacts, aggregate segmentation and recommendation reports, and explicitly enabled read-only MCP reports. It does not execute arbitrary SQL. Customer-specific recommendations and live MySQL results remain local; raw questions and chat history are not sent to OpenRouter. Only selected public historical evidence is summarized remotely. Local evidence is displayed when the provider fails or is disabled. Source data, charts and CSV downloads remain authoritative; generated summaries can be inaccurate.

Configure OPENROUTER_API_KEY in the Streamlit host's Secrets or server environment. Do not commit it. No key is required to use local analytics. For the optional POST /chat endpoint set a separate random RETAILGPT_API_TOKEN and use Authorization: Bearer <token>. Without that token the endpoint is disabled. The Streamlit dialog calls the shared engine in-process, so no separate API host is required. For live MCP reports explicitly set RETAILGPT_LIVE_REPORTS=1 and RETAIL_MCP_ENABLED=1 on a trusted private server. Do not enable sensitive data features on a public unauthenticated deployment. Session history is bounded to 12 messages and not persisted. No paid fallback is configured. Public shared free quotas can be exhausted; per-session limits are not a global rate limiter.

Run all tests with python -m unittest discover -s tests -v. Mocked tests do not prove live inference, hosted styling or browser behavior. The new modules and integration are subject to the next CI run; live API key validation and hosted secret configuration are separate acceptance checks.

## Free model selection

The server fetches the public OpenRouter model catalog with a five-second timeout and a five-minute cache. Only explicit :free identifiers with zero listed prices and text input/output qualify. Analytics prefers Qwen; reasoning prefers DeepSeek; conversation prefers Google. Other preferred families include OpenAI. If no qualifying model is available or the catalog fails, use openrouter/free. A selected model returning 404 or 503 falls back to the free router within the existing three-attempt budget. Family choices are heuristics, not measured model quality rankings. Catalog availability changes; no paid fallback is configured. The API key is used only in the authorization header of the fixed completion endpoint, not on the public catalog request.

Live credential verification: run python -m scripts.check_openrouter with a rotated key stored in the process environment. The script prints only a safe status and model name, never credentials, prompts, response bodies or exceptions. Hosting secrets must be configured in the hosting service; this repository intentionally contains no real key.

## Audit hardening

Reject malformed catalog modality fields, honor Retry-After on preferred-model fallback, reject credential-like provider output and render responses as plain text to avoid provider-controlled remote Markdown images. Compare API authorization tokens as UTF-8 bytes to avoid non-ASCII comparison errors. These are defensive code changes, not proof of live API access or a complete security assessment.

## Four-step NLP upgrade (no model retraining)

Input is normalized with Unicode NFKC, invisible control removal, whitespace normalization, local tokenization and secret detection before routing and session history. The approved report index is bounded and deduplicated; file revisions invalidate its cached TF-IDF and optional semantic vectors. The existing free-only OpenRouter client performs generation. The decoder now accepts only a small JSON evidence-ID selection; unknown or duplicate IDs, malformed responses and nonfinite evidence are rejected. Answers are rendered from server-owned evidence instead of unconstrained generated claims. This intentionally trades fluent summaries for stronger grounding. Existing model artifacts, numeric training preprocessing and dashboard behavior are preserved.

Default free hosting uses lexical retrieval with no additional Torch dependency or downloads. Optional pretrained MiniLM semantic encoding runs on CPU, locally, from a pinned cached model; no customer questions are sent to an embedding API. To activate on a suitable host, install requirements-rag.txt, run python -m scripts.prepare_retailgpt_encoder once, set RETAILGPT_SEMANTIC=1 and run python -m scripts.evaluate_retailgpt_rag --require-semantic. The host must persist the downloaded encoder cache. Semantic loading is disabled by default and fails back to lexical search if unavailable. The optional dependency file is separate to avoid increasing default Streamlit memory and image size. No encoder fine-tuning is performed.

The evaluation uses eight manually authored document-level queries and reports Hit@2, MRR@2 and mean warm query latency. It is a small regression smoke set, not an independent production benchmark. CI checks lexical retrieval and mocked semantic behavior; a real pretrained encoder run, comparison with prior TF-IDF, and hosted memory/latency measurement remain separate acceptance checks. No accuracy gain is asserted.
