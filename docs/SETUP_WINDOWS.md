# Setup on Windows (step by step)

Do everything in **VS Code's terminal** — no separate command window
needed. The pattern for every step is the same as Project 1: **folder
first, then venv, then the command.**

## 1. Install Python 3.12

Download it from https://www.python.org/downloads/ and install it.
Tick **"Add python.exe to PATH"** during install if it is offered.

Check it in VS Code's terminal (`Terminal` menu → `New Terminal`):

```powershell
python --version
```

You should see `Python 3.12.x`.

## 2. Install Ollama

1. Go to https://ollama.com and click **Download**, then **Windows**.
2. Run the installer. When it finishes, Ollama starts automatically
   and sits in the system tray (bottom-right, near the clock).
3. Check it:

   ```powershell
   ollama --version
   ```

If that says "not recognised", close VS Code completely and open it
again (the PATH change needs a fresh terminal), then try again.

## 3. Pull the three models (one at a time)

Each pull downloads a few GB, so do them one at a time and wait for
each to finish. Total is about 5 GB; on a slow connection this takes
a while — that is normal, it only happens once.

```powershell
ollama pull llama3.2:1b
ollama pull gemma2:2b
ollama pull qwen2.5:3b
```

Check what you have:

```powershell
ollama list
```

You should see all three models listed. Do **not** pull a 7B/8B
model (for example `llama3.1:8b`) — it is too big for 8 GB RAM.

## 4. Open the project folder in VS Code

```powershell
git clone https://github.com/AimenDro/Offline-AI-Assistant-Model-Benchmark.git
```

Then in VS Code: `File` → `Open Folder` → choose the
`Offline-AI-Assistant-Model-Benchmark` folder.

## 5. Create the venv and install dependencies

In VS Code's terminal, from the project folder (check the prompt
shows the project folder name first):

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

Your prompt should now start with `(.venv)`. If it does not, the
venv is not active — run `.venv\Scripts\activate` again.

## 6. Run the tests (no Ollama needed)

```powershell
pytest
```

You should see `23 passed`. The tests use the fake Ollama client,
so they pass even if Ollama is not running.

## 7. Chat with a real model

```powershell
python cli.py
```

Type a question, get an answer. Type `exit` to quit. If you see
`Error: Ollama is not running`, start Ollama from the system tray
(or re-run the installer), then try again.

Try the other models:

```powershell
python cli.py --model qwen2.5:3b
python cli.py --model gemma2:2b
```

## 8. Run the benchmark (real models)

```powershell
python eval/run_benchmark.py
```

This asks all three models the same 30 questions and writes
`results/benchmark_results.json` and `results/benchmark_results.md`.
It takes a few minutes — the 3b model is the slowest. Paste the
table from `results/benchmark_results.md` into the README's
"Live results" section.

To prove the harness works without Ollama:

```powershell
python eval/run_benchmark.py --stub
```

## 9. Run the API (optional)

```powershell
uvicorn app:app --reload
```

Open http://127.0.0.1:8000/docs in the browser to try the endpoints.

## If something goes wrong

| Problem | Fix |
|---|---|
| `python` not recognised | Close and reopen VS Code; reinstall Python with "Add to PATH" ticked |
| `ollama` not recognised | Close and reopen VS Code; check Ollama is in the system tray |
| `Ollama is not running` | Start Ollama from the system tray, then retry |
| Model not found / 404 from Ollama | Run `ollama pull <model>` for that exact model name |
| Answers are very slow | Close extra apps/browser tabs; the 3b model is the slowest — try the 1b model first |
| `pytest` fails | Check the prompt shows `(.venv)` and the folder is the project folder, then re-run `pip install -r requirements.txt` |
