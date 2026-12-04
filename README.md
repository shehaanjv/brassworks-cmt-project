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
**Not yet filled in.** The files in `output/` were produced with `--offline` because no model endpoint was available
when this was prepared. Run the pipeline and evaluation with your endpoint, commit the new `output/`, and write here:
model name, parameters, quantisation, runtime and version, hardware, seconds per draft, and the comparison of the
hosted and local `eval.md` numbers.

## Screen recording
Add the link or file here (max 3 minutes).
