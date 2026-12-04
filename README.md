# Atlas Placement Assistant

## Run

```bash
python -m pip install -r requirements.txt
export OPENAI_API_KEY="..."
python run.py --queries queries.json --out results.json
```

Optional model override:

```bash
export MODEL_NAME="gpt-4o-mini"
```

The project must be run from its own folder, which contains `docs/` and the examiner-provided `tools_stub.py`.
