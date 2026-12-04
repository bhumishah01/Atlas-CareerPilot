# Atlas Placement Assistant

## Run

```bash
python -m pip install -r requirements.txt
export GEMINI_API_KEY="..."
python run.py --queries queries.json --out results.json
```

Gemini is used automatically when `GEMINI_API_KEY` is set. The key is read
only from the environment and must never be committed. OpenAI remains an
optional provider when only `OPENAI_API_KEY` is available.

The tool layer keeps an internal decision trace for development and viva
demonstration. It records tool attempts, blocked calls, cache hits, arguments,
and returned values without changing the examiner-required result schema.

Optional model override:

```bash
export MODEL_NAME="gpt-4o-mini"
```

For Gemini, the default is `gemini-3.5-flash-lite`; override it with
`MODEL_NAME` if required.

The project must be run from its own folder, which contains `docs/` and the examiner-provided `tools_stub.py`.

## Optional browser demo

The exam submission remains the CLI above. For a local visual demonstration,
run the following in the same terminal where the API key is set:

```bash
python3 web_app.py
```

Then open http://127.0.0.1:8000. The browser demo calls the same `answer_query`
agent and does not bypass grounding, tool guards, or output validation.

## Offline oral-exam replay

After generating real outputs, build the deterministic replay page:

```bash
python3 run.py --queries queries.json --out results.json --trace-out trace.json
python3 eval.py
python3 replay/build_replay.py
open replay/replay.html
```

The replay is a self-contained HTML file. It never calls the LLM, tools, or
network and can be opened with Wi-Fi disabled.
