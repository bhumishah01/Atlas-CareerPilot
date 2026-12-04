# Atlas CareerPilot Development Log

This log records the implementation checkpoints for the practical exam project.

| Phase | Scope | Evidence | Git checkpoint |
|---|---|---|---|
| 0 | Repository baseline | Local repository, `.gitignore`, initial project structure | `e36b9ab` |
| 1 | Data contract | 14 documents loaded, 7 tool schemas discovered, CLI verified | `phase-1-data-contract` |
| 2 | Policy prompt | Full-context prompt and strict `final_answer` schema tested | `phase-2-policy-prompt` |
| 3 | Tool safety | ID grounding, required arguments, idempotence, errors, output validation | `phase-3-tool-safety` |
| 4 | Agent loop | Plain-text nudge and eight-step cap tested | `phase-4-agent-loop` |
| 5 | Grounding/output | Source filtering, clarification/no-answer source rules tested | `phase-5-grounding-output` |
| 6 | Evaluation | Source match, tool match, latency, per-type failures added to `eval.py` | `phase-6-evaluation` |
| 7 | Hardening | Fresh-directory CLI, compilation, unit tests, and repository checks | pending |
| 8 | Final submission | Final acceptance checklist and GitHub push | pending |

## Current verified checks

- 14 policy files load from the project-relative `docs/` directory.
- Seven supplied backend tools are discovered dynamically.
- Fourteen offline unit tests pass.
- The exact examiner CLI produces a JSON list with the required four keys.
- The repository working tree is kept clean.
- API-key tests require the examiner/provider key and are not fabricated locally.

## Known environment limitation

The local machine does not currently have an exam API key. Without a key, the application intentionally returns a safe `source: none` fallback rather than inventing answers. With the examiner's key, run `eval.py` and record the real practice-set metrics before submission.
