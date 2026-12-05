"""Sit the exam: one designer makes several attempts at each task. One JSON line per attempt.

  python scripts/run_exam.py random-search --attempts 5 > results/exam/random-search.jsonl
  python scripts/run_exam.py gemini-3.8-flash --attempts 5 > results/exam/gemini-3.8-flash.jsonl

Hosted models are reached over their OpenAI-style chat endpoints. Their keys are read from the environment
and never written anywhere.
"""
import argparse
import json
import os
import sys
import time
from pathlib import Path

import numpy as np
import warp as wp

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from tunnel_taught import designers, exam, tasks  # noqa: E402
from tunnel_taught.tasks import Task  # noqa: E402

wp.config.log_level = wp.LOG_WARNING
# Endpoint: address, name of its key in the environment, answer length to ask for (None: the endpoint's own).
GEMINI = ("https://generativelanguage.googleapis.com/v1beta/openai/chat/completions", "GEMINI_API_KEY", None)
COHERE = ("https://api.cohere.ai/compatibility/v1/chat/completions", "COHERE_API_KEY", None)
NVIDIA = ("https://integrate.api.nvidia.com/v1/chat/completions", "NVIDIA_API_KEY", None)
HUGGING_FACE = ("https://router.huggingface.co/v1/chat/completions", "HF_TOKEN", None)
# Workers AI stops an answer after 256 tokens unless a length is asked for.
CLOUDFLARE = ("https://api.cloudflare.com/client/v4/accounts/{account}/ai/v1/chat/completions", "CLOUDFLARE_AI_TOKEN",
              4096)
# Name on the board: endpoint and the model's name there. Only models that answered the paper within two
# minutes on a free allowance are listed.
HOSTED = {
    "gemini-3.8-flash": (GEMINI, "gemini-3.8-flash"),
    "command-a-plus": (COHERE, "command-a-plus-05-2026"),
    "nemotron-3-ultra": (NVIDIA, "nvidia/nemotron-3-ultra-550b-a55b"),
    "deepseek-v4-pro": (HUGGING_FACE, "deepseek-ai/DeepSeek-V4-Pro"),
    "gpt-oss-120b": (CLOUDFLARE, "@cf/openai/gpt-oss-120b"),
    "llama-4-scout": (CLOUDFLARE, "@cf/meta/llama-4-scout-17b-16e-instruct"),
    "llama-3.3-70b": (CLOUDFLARE, "@cf/meta/llama-3.3-70b-instruct-fp8-fast"),
    "mistral-small-3.1": (CLOUDFLARE, "@cf/mistralai/mistral-small-3.1-24b-instruct"),
}


def exam_tasks(count: int) -> list[Task]:
    """The standard tunnel first, then tasks drawn with a fixed seed, so every designer gets the same set."""
    rng = np.random.default_rng(2026)
    return [Task()] + [tasks.sample(rng) for _ in range(count - 1)]


def designer(name: str, attempt: int) -> exam.Designer:
    if name == "random-search":
        return designers.random_search(seed=attempt)
    (url, key, length), model = HOSTED[name]
    url = url.format(account=os.environ.get("CLOUDFLARE_ACCOUNT_ID", ""))
    return designers.chat_model(url, model, os.environ[key], max_tokens=length)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("designer", choices=["random-search", *HOSTED])
    parser.add_argument("--attempts", type=int, default=3)
    parser.add_argument("--tasks", type=int, default=1)
    args = parser.parse_args()
    for number, task in enumerate(exam_tasks(args.tasks)):
        for attempt in range(args.attempts):
            start = time.perf_counter()
            try:
                result = exam.sit(task, designer(args.designer, attempt))
            except (OSError, KeyError, ValueError) as error:  # the endpoint failed or answered in another shape
                result = {"ok": False, "error": f"{type(error).__name__}: {error}"}
            print(json.dumps({"designer": args.designer, "task": number, "attempt": attempt,
                              "seconds": round(time.perf_counter() - start, 1), **result}), flush=True)
