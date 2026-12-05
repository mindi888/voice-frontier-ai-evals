"""Send one task to an OpenAI-compatible model and save the answer."""
import argparse
import json
import os
import urllib.request
from pathlib import Path

ANSWER_FILE = Path(os.environ.get("ANSWER_FILE", "/app/answer.txt"))
OUTPUT_DIR = Path(os.environ.get("OUTPUT_DIR", "/logs/agent"))


def ask(base_url, model, prompt):
    request = urllib.request.Request(
        base_url.rstrip("/") + "/chat/completions",
        data=json.dumps({
            "model": model,
            "messages": [{"role": "user", "content": prompt}],
            "max_tokens": 4000,  # one call with a cap keeps the cost small
        }).encode(),
        headers={
            "Authorization": "Bearer " + os.environ["OPENAI_API_KEY"],
            "Content-Type": "application/json",
        },
    )
    with urllib.request.urlopen(request, timeout=300) as response:
        return json.load(response)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("problem_statement_path")
    parser.add_argument("--model", required=True)
    parser.add_argument("--base-url", required=True)
    args = parser.parse_args()

    prompt = Path(args.problem_statement_path).read_text()
    reply = ask(args.base_url, args.model, prompt)
    answer = (reply["choices"][0]["message"].get("content") or "").strip()

    ANSWER_FILE.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    ANSWER_FILE.write_text(answer + "\n")
    (OUTPUT_DIR / "answer.txt").write_text(answer + "\n")
    (OUTPUT_DIR / "response.json").write_text(json.dumps(reply, indent=2))
    print(answer)


if __name__ == "__main__":
    main()
