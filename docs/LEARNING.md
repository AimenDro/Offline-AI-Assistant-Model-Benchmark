# Learning notes

Beginner-friendly notes for building this project. Everything here
uses the code in this repo, so you can run every example yourself:
`pytest` for the tests, `python eval/run_benchmark.py --stub` for the
benchmark, and (once Ollama is installed) `python cli.py` for a real
chat.

## 1. Ollama and local LLMs

An LLM is usually a service on someone else's server — you send a
question over the internet, they send an answer back, and you need an
API key. **Ollama** flips that around: it downloads a model file to
your own laptop and runs it there.

- **No API key.** There is nothing to sign up for and nothing to leak.
- **No internet needed** once the model is downloaded.
- **No 503 errors.** A cloud model can be overloaded; a local model
  is only as busy as your laptop is.
- **Privacy.** Your questions never leave your machine.

Ollama is a small server. It listens on `http://localhost:11434`
(`localhost` = "this machine"). Our code talks to it over HTTP,
exactly like a browser talks to a website — except it is a Python
program talking to a program on the same laptop.

```powershell
ollama pull llama3.2:1b   # download the model (~1.3 GB)
ollama list               # which models you have downloaded
```

The model name has two parts: the family (`llama3.2`) and the size
(`1b` = 1 billion parameters). More parameters usually means better
answers — and more RAM and slower answers. That trade-off is the
whole point of the benchmark.

## 2. Why small models on 8 GB RAM?

A model has to live in RAM while it runs. Roughly:

| Model | Download | RAM while running |
|---|---|---|
| llama3.2:1b | ~1.3 GB | ~2 GB |
| gemma2:2b | ~1.6 GB | ~3 GB |
| qwen2.5:3b | ~1.9 GB | ~4 GB |
| llama3.1:8b | ~4.7 GB | ~8 GB+ |

Windows, VS Code and a browser already use several GB. An 8B model
on an 8 GB laptop has no room left: it crawls (a few tokens per
second) or fails to load. A 1b model, by contrast, answers in well
under a second. So "bigger is better" is only true if the machine
can hold it — measure it, do not assume it.

## 3. FastAPI — the same chat, over HTTP

The CLI (`cli.py`) is a loop in a terminal. The API (`app.py`) is
the same chat, but other programs can use it: a website, a phone
app, or a test script can send an HTTP request and get a reply back.

Three endpoints:

- `GET /health` — "are you up?" (returns `{"status": "ok"}`)
- `GET /models` — the three supported models
- `POST /chat` — send `{"model": ..., "message": ...}`, get back
  `{"model": ..., "text": ..., "latency_ms": ..., "tokens_per_sec": ...}`

FastAPI turns the `ChatRequest` and `ChatResponse` Pydantic models
into the rules for those requests and replies. Send a model name
that is not in the list and you get a 400 error with a clear message
— FastAPI + Pydantic enforce the shape, so the handler code never
has to check "did they send a string?" itself.

Run it with `uvicorn app:app --reload`, then open
http://127.0.0.1:8000/docs — FastAPI builds an interactive page
where you can try every endpoint in the browser.

## 4. Benchmarking: latency, tokens per second, accuracy, RAM

"Which model is best?" has no single answer. Four numbers matter:

- **Latency (ms)** — how long from sending the question to getting
  the reply. Lower is better. This is what a user *feels*.
- **Tokens per second** — how fast the model writes, once it starts.
  A "token" is roughly a word-piece. Ollama reports how many tokens
  it produced (`eval_count`) and how long that took (`eval_duration`),
  so tokens/sec = `eval_count / eval_duration`. Higher is better.
- **Accuracy** — how many of the 30 questions it answered right.
  Here "right" means the answer contained at least one expected
  keyword (see section 5). Higher is better.
- **RAM (MB)** — how much memory the machine was using during the
  run, from `psutil` if it is installed. Lower is better, and it is
  the number that tells you whether a bigger model would even fit.

A model can win on accuracy and lose on speed — that is exactly what
the stub table shows (3b most accurate, 1b fastest). The README's
results table exists so you can compare all four numbers at once,
instead of remembering a feeling about each model.

## 5. Keyword scoring — why not exact match?

To score an answer automatically, you need a rule. The strictest
rule is **exact match**: the answer must equal the answer key
word for word. That fails for chat models, because a correct answer
can be phrased ten ways ("Paris", "The capital is Paris",
"Paris is the capital of France") and exact match marks nine of
them wrong.

So this project uses **keyword scoring** (`score_answer` in
`src/offline_assistant/benchmark.py`): each question lists 2–5
keywords a correct short answer must contain, and the answer scores
1 if *any* keyword appears in it (case-insensitive), else 0.

It is a rough measure, and the README says so honestly: an answer
can mention a keyword without really answering ("Paris is a city
I like" would score 1 for the capital question). But it is
deterministic, cheap, and fair — every model faces the same rule
on the same 30 questions — and that is enough to compare three
small models. A stricter scorer (for example, asking a bigger
model to judge the answers) is a possible next step, not a Phase 1
requirement.

## 6. How the pieces fit (the learning path in this repo)

1. **Config** (`config.py`) — which models, and why only small ones.
2. **Ollama client** (`ollama.py`) — real HTTP client + fake stub.
3. **Chat session** (`chat.py`) — history + one reply.
4. **CLI** (`cli.py`) — the loop a human uses.
5. **API** (`app.py`) — the same chat over HTTP.
6. **Benchmark** (`benchmark.py` + `eval/run_benchmark.py`) — the
   measurement that proves which model is fastest and most accurate.

Work through them in that order, and change one thing at a time —
then re-run `pytest` and `python eval/run_benchmark.py --stub` to
see what moved.
