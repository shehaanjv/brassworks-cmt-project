# Brasswork Makerspace: AI drafts, a person decides

Python 3.9+ standard library only (plus `tzdata`, needed on Windows for time zones).

```bash
pip install -r requirements.txt
cp .env.example .env            # then fill in the three values (only for model drafting)
```

## 1. Run the pipeline
```bash
python -m brasswork.pipeline --input data --output output --offline   # no network, no key
python -m brasswork.pipeline --input data --output output             # uses the model
```
Model settings come from environment variables (or `.env`): `LLM_BASE_URL` (e.g. `https://api.openai.com/v1`,
`http://localhost:11434/v1` for Ollama), `LLM_MODEL`, `LLM_API_KEY` (may be empty for local runtimes).
If they are missing the pipeline says so and falls back to the offline drafter.
Outputs: `rejected.csv`, `superseded.csv`, `rule_checks.csv`, `drafts.jsonl`, plus `applications_current.jsonl` (input for the app).

## 2. Review app
```bash
python -m brasswork.webapp --output output      # http://127.0.0.1:8000
```
Enter your name, open an application, record a decision. **Export decisions.csv** (current decision per
application, also saved to `output/decisions.csv`) or **Export history** (every change). Decisions are stored in
`review_data/decisions.db` (SQLite, append-only).

## 3. Evaluation
```bash
python -m brasswork.evaluate --offline                 # deterministic keyword drafter
python -m brasswork.evaluate --runs 3 --label hosted   # with the model from env; writes output/eval.md
python -m brasswork.evaluate --runs 3 --label local --out output/eval_local.md
```

## 4. Tests
`python -m unittest discover -s tests` (includes a fake OpenAI-compatible server in `tests/fake_llm.py`).

## Model used / bonus
## Model used
Hosted: `openai/gpt-oss-120b` through Groq's OpenAI-compatible API (free tier).
Settings come from `LLM_BASE_URL`, `LLM_MODEL`, `LLM_API_KEY`.

Results on `labelled_sample.jsonl` (2 runs, 0 of 60 drafts fell back to offline), from `output/eval.md`:
- Tags: micro precision 0.907, recall 0.929, F1 0.918; exact match 24/30.
- needs_review: 4 of 4 caught, 0 false alarms (only 4 positive cases, so this is a small sample).
- No change in tags or flags between the two runs.
- Time per draft: mean 3.49 s, median 1.28 s, p95 9.60 s.

The offline drafter scores higher on this sample only because its keywords were tuned on it,
so that score is not a held-out result.

In the full run (`output/drafts.jsonl`), 202 of 205 drafts came from the model and 3 fell back to
the offline draft. Two hit the free tier's 8,000 tokens-per-minute limit and one returned
malformed JSON for a very long text. All three are marked `offline-fallback` and flagged for staff.

Local-model bonus: not done.

## Screen recording
<paste the link here>

## Screen recording
Add the link or file here (max 3 minutes).
