# Decisions

Every choice in this project, and why it was made. The video's rule
was: interviews ask about *decisions and trade-offs*, not about which
project you built — so the decisions are written down.

## Why Ollama (local) instead of a cloud API

- **No API key, no cost, no 503.** Project 1's Gemini calls hit a
  retired model (404) and an overloaded model (503) in the same week.
  A local model cannot be retired or overloaded by someone else.
- **It is the stack the video names** for Project 2 (Ollama + FastAPI).
- **Privacy and offline use.** Questions never leave the laptop.
- The trade-off is real: a local 1b–3b model is much weaker than a
  cloud flagship model, and it uses your laptop's RAM and CPU. That
  weakness is exactly what the benchmark measures, instead of hiding.

## Why these three models

llama3.2:1b, gemma2:2b and qwen2.5:3b — one from each of the three
major small-model families, all small enough for 8 GB RAM, with
clearly different sizes so the benchmark has something to compare.

- 1b is the fastest and weakest; 3b is the slowest and (usually)
  most accurate; 2b sits in between. If all three were the same
  size, the benchmark table would be boring.
- 7B/8B models are deliberately excluded: about 4.7 GB on disk and
  ~8 GB RAM while running, which leaves no room for Windows + VS Code
  on an 8 GB laptop. See `config.py` and `docs/LEARNING.md`.

## Why keyword scoring, not exact match

A chat model can answer correctly in many wordings, so exact-match
scoring would mark good answers wrong. Keyword scoring (1 if any
expected keyword appears, else 0) is deterministic, cheap and fair
across models. Its weakness — an answer can mention a keyword
without really answering — is documented in the README and in
`docs/LEARNING.md`, not hidden. A model-based judge is a possible
next step, after this baseline is measured.

## Why stdlib `urllib` for Ollama HTTP calls

Ollama's API is one `POST /api/chat` call. That is simple enough
for the standard library, so the project has no extra HTTP
dependency for its core job. `httpx` is still in
`requirements.txt`, but only because FastAPI's `TestClient` needs
it for tests. If the Ollama calls ever need retries, streaming or
connection pooling, switching to `httpx` there is a one-file change
in `ollama.py` — nothing else imports `urllib` directly.

## Why a fake Ollama client exists

There is no Ollama server in this environment, and tests must run
anywhere. `FakeOllamaClient` is deterministic: it knows the
benchmark questions and answers the ones in its per-model "correct"
set with an answer containing the expected keywords, and the rest
with "I am not sure". So:

- `pytest` needs no server and no network.
- The benchmark harness measures the *harness* (scoring, timing,
  output files), not the mood of a real model that day.
- Each model gets a different correct set (1b 18/30, 2b 22/30,
  3b 26/30), so a stub run that scored 100% for every model —
  which would prove nothing — is impossible by construction.
- The trade-off is real: stub numbers are not model numbers, and
  the README labels them as such. Real numbers come from running
  `python eval/run_benchmark.py` on Windows with Ollama.

## Why FastAPI, not just the CLI

The CLI is the interface a human uses; the API is the interface
other programs use. A chat assistant that only works in a terminal
cannot become a web app later. FastAPI also gives, for free, the
interactive docs at `/docs` and request validation (an unknown
model is a 400 before any model is called). The CLI and the API
share `ChatSession`, so the chat logic is written once.

## Why `psutil` is optional

RAM is useful benchmark data, but it must never break the
benchmark. `metrics.py` imports `psutil` inside the function and
returns `None` if it is not installed, so the benchmark still runs
and reports accuracy, latency and tokens/sec. On Windows the
package installs normally from `requirements.txt`.

## What is deliberately NOT in Phase 1

- **Streaming replies** — the API returns one complete reply;
  streaming (token by token) is a natural next step for the API.
- **A web UI** — the CLI and the `/docs` page are the interfaces;
  a UI would hide the latency and tokens/sec numbers, which are
  what this project is about.
- **A model-based judge for scoring** — keyword scoring is the
  measured baseline first; a judge is only worth adding once this
  baseline exists to compare against.
- **Real Ollama eval numbers** — done 2026-12-02. The same 30
  questions ran against real Ollama models on Windows (8GB RAM):
  qwen2.5:3b 30/30 most accurate, llama3.2:1b 29/30 fastest
  (5509 ms avg), gemma2:2b 29/30 slowest. Numbers are in the
  README's "Live results" table.
