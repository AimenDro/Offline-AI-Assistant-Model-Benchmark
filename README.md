# Offline AI Assistant with Model Benchmark

Chat with an AI that runs entirely on your own laptop — no API key,
no internet, no 503 errors. Then measure which small model is
actually fastest and most accurate, instead of guessing.

```text
You: What is the capital of France?
Bot: Paris. (412 ms, 40.0 tokens/s)

You: What is 7 multiplied by 8?
Bot: 56. (398 ms, 40.0 tokens/s)
```

Three local models answer the same 30 questions, and the benchmark
scores them on accuracy, speed (latency + tokens per second) and RAM.
That measured table is what goes on the resume — not "I used Ollama".

## The point of this project (from the video)

Project 2 from Akber Shaikh's *"5 AI Engineer projects that will give
you unfair advantage in 2026"*. The video's own advice for beginners
is to build Project 1 and Project 2. The differentiator here is
**measured**: the eval harness (`eval/run_benchmark.py`) runs the same
30 questions against llama3.2:1b, gemma2:2b and qwen2.5:3b and prints
accuracy, latency and tokens per second for each one.

## Stack

| Piece | Choice |
|---|---|
| Language | Python 3.12 |
| Local LLM server | Ollama (runs on your laptop) |
| Models | llama3.2:1b, gemma2:2b, qwen2.5:3b (small — see below) |
| API | FastAPI + uvicorn |
| Structured data | Pydantic (`ChatResponse`, `BenchmarkQuestion`, ...) |
| Ollama HTTP calls | Python standard library `urllib` only |
| Tests | pytest — no Ollama, no network needed |

Cost: zero. No API key exists in this project at all.

## Why only small models? (8 GB RAM)

| Model | Size | On 8 GB RAM |
|---|---|---|
| llama3.2:1b | ~1.3 GB | Fastest, weakest answers |
| gemma2:2b | ~1.6 GB | Middle of the road |
| qwen2.5:3b | ~1.9 GB | Slowest of the three, usually most accurate |
| llama3.1:8b (NOT used) | ~4.7 GB | Too big/slow — crawls or fails to load once Windows + VS Code are also running |

A model has to fit in RAM, with room left for Windows, VS Code and
the browser. That is why 7B/8B models are deliberately not in
`src/offline_assistant/config.py`.

## What you learn building this

- **Ollama / local LLMs** — how a model runs on your own machine
  (see `docs/LEARNING.md`)
- **FastAPI** — the same chat as a small HTTP API
- **Benchmarking** — latency, tokens per second, accuracy, RAM, and
  why you measure all four instead of just "it felt fast"
- **Keyword scoring** — why exact-match scoring fails for chat models

## Setup (Windows)

Full step-by-step guide: [`docs/SETUP_WINDOWS.md`](docs/SETUP_WINDOWS.md).
Short version, in VS Code's terminal:

1. Install **Ollama** from https://ollama.com, then pull the models
   (about 5 GB total — pull them one at a time):

   ```powershell
   ollama pull llama3.2:1b
   ollama pull gemma2:2b
   ollama pull qwen2.5:3b
   ```

2. Open the project folder in VS Code, then:

   ```powershell
   python -m venv .venv
   .venv\Scripts\activate
   pip install -r requirements.txt
   pytest
   ```

Tests need **no** Ollama and **no** network — they run against the
stub client.

## Usage

```powershell
# Chat in the terminal (default model llama3.2:1b)
python cli.py
python cli.py --model qwen2.5:3b
python cli.py --list-models

# API (open http://127.0.0.1:8000/docs for interactive docs)
uvicorn app:app --reload

# Benchmark — real models (Ollama must be running, models pulled)
python eval/run_benchmark.py

# Benchmark — stub, no Ollama needed (proves the harness works)
python eval/run_benchmark.py --stub
```

## Project structure

```text
src/offline_assistant/
  config.py       the 3 models for 8 GB RAM (+ why 7B/8B are out)
  ollama.py       RealOllamaClient (urllib, POST /api/chat) + FakeOllamaClient
  chat.py         ChatSession: keeps history, returns ChatResponse
  benchmark.py    keyword scoring + run_benchmark + JSON/Markdown output
  metrics.py      RAM readings via psutil if installed, else None
app.py            FastAPI: GET /health, GET /models, POST /chat
cli.py            interactive chat loop
benchmark/
  questions.json  30 questions, 6 per category, with expected keywords
eval/
  run_benchmark.py  --stub (fake) or real Ollama run
tests/            pytest — no Ollama, no network needed
results/          benchmark output (JSON is git-ignored, Markdown is kept)
docs/
  DECISIONS.md    why each choice was made
  LEARNING.md     beginner notes: Ollama, FastAPI, benchmarking
  SETUP_WINDOWS.md  step-by-step Ollama + VS Code setup
```

## Architecture

```mermaid
flowchart LR
    U[User: question] --> C[CLI or FastAPI]
    C --> S[ChatSession:\nkeeps history]
    S --> O[Ollama:\nlocalhost:11434]
    O --> M1[llama3.2:1b]
    O --> M2[gemma2:2b]
    O --> M3[qwen2.5:3b]
    M1 --> A[Answer +\nlatency + tokens/s]
    M2 --> A
    M3 --> A
    B[eval/run_benchmark.py:\nsame 30 questions\n-> keyword score] --> O
    B --> T[results table]
```

## Benchmark results

### Stub results (offline fake client — NOT real model results)

Verified in this repo with `python eval/run_benchmark.py --stub`
(23 pytest tests pass). The stub gives each model a different
"correct" set on purpose — 1b weakest, 3b strongest — so the harness
is proven to score differently per model. These numbers say nothing
about the real models; they only prove the harness runs.

| Model | Correct | Accuracy | Avg latency | Avg tokens/s |
|---|---|---|---|---|
| llama3.2:1b | 18/30 | 60.0% | 434 ms | 40.0 |
| gemma2:2b | 22/30 | 73.3% | 734 ms | 20.0 |
| qwen2.5:3b | 26/30 | 86.7% | 1134 ms | 13.0 |

### Live results (real Ollama, Windows, 8 GB RAM)

Live run on 2026-12-02 in VS Code: all three models pulled with
Ollama, then `python eval/run_benchmark.py` (real mode, 30 questions
per model). The live CLI also answered correctly first:
"What is the capital of Pakistan?" → Islamabad (llama3.2:1b,
7672 ms, 14.7 tokens/s).

| Model | Correct | Accuracy | Avg latency | Avg tokens/s |
|---|---|---|---|---|
| llama3.2:1b | 29/30 | 96.7% | 5509 ms | 13.2 |
| gemma2:2b | 29/30 | 96.7% | 8642 ms | 10.5 |
| qwen2.5:3b | 30/30 | 100.0% | 8006 ms | 8.9 |

On this 30-question set, qwen2.5:3b was the most accurate (30/30)
and llama3.2:1b was the fastest (5509 ms average, 13.2 tokens/s) —
the expected size/speed/accuracy trade-off for small local models.

## Decisions

See [`docs/DECISIONS.md`](docs/DECISIONS.md) — why Ollama, why these
three models, why keyword scoring instead of exact match, why stdlib
HTTP instead of another client library.

## License

MIT
