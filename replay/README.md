# Recorded Replay

This is an optional, offline oral-exam companion. It replays saved assistant
outputs and never calls Gemini, a backend tool, or the internet.

After running the graded assistant and evaluation:

```bash
python3 run.py --queries queries.json --out results.json --trace-out trace.json
python3 eval.py
python3 replay/build_replay.py
open replay/replay.html
```

Development fixture mode:

```bash
python3 replay/build_replay.py --fixtures --out replay/replay.html
```

The generated page is self-contained and can be opened by double-clicking it.
