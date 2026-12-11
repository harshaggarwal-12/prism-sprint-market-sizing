"""Smoke test for the configured Gemini API connection."""

from ai_helper import generate_text


def main() -> None:
    result = generate_text("In one line: what is Total Addressable Market?")
    if "error" in result:
        print(result["error"])
        raise SystemExit(1)
    print(f"AI model used: {result['model_used']}")
    print(result["text"])


if __name__ == "__main__":
    main()
