"""Small Responses API example. Parsing tests are offline; main makes a paid request."""
import json
import os
import urllib.error
import urllib.request


def answer_text(payload: dict) -> str:
    if payload.get("status") != "completed":
        raise ValueError("response did not complete")
    texts = []
    for item in payload.get("output", []):
        if item.get("type") != "message":
            continue
        for part in item.get("content", []):
            if part.get("type") == "refusal":
                raise ValueError("model refused the request")
            if part.get("type") == "output_text":
                text = part.get("text")
                if not isinstance(text, str):
                    raise ValueError("unexpected text format")
                texts.append(text)
    result = "".join(texts)
    if not result.strip():
        raise ValueError("no text answer")
    return result


def main() -> None:
    api_key = os.environ.get("OPENAI_API_KEY")
    model = os.environ.get("OPENAI_MODEL")
    if not api_key or not model:
        raise SystemExit("Set OPENAI_API_KEY and OPENAI_MODEL before this paid example.")
    body = json.dumps({
        "model": model,
        "input": "Explain why a timeout does not prove a request was never executed.",
        "max_output_tokens": 512,
        "store": False,
    }).encode("utf-8")
    request = urllib.request.Request(
        "https://api.openai.com/v1/responses",
        data=body,
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
        method="POST",
    )
    try:
        # This socket-operation timeout is NOT a total end-to-end deadline.
        with urllib.request.urlopen(request, timeout=20) as response:
            payload = json.load(response)
        print(answer_text(payload))
    except urllib.error.HTTPError as error:
        raise SystemExit(f"HTTP {error.code}; request failed, no automatic retry.") from None
    except (urllib.error.URLError, TimeoutError):
        raise SystemExit("Transport failed; remote execution status is unknown.") from None
    except ValueError:
        raise SystemExit("Response was incomplete, refused, empty, or could not be parsed.") from None


if __name__ == "__main__":
    main()
