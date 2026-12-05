"""Opt-in live free-router check. Never print credentials or provider content."""
from app.openrouter_client import OpenRouterClient, OpenRouterError


def main():
    try:
        result = OpenRouterClient().complete(
            [{"role": "user", "content": "Reply with the word OK."}], max_tokens=32
        )
    except OpenRouterError as error:
        print("OPENROUTER_CHECK_FAILED:", error.code)
        return 1
    print("OPENROUTER_CHECK_OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
