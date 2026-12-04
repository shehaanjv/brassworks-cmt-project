# Changelog

## v1.0
- Review web app (list, filters, application, rule results, labelled AI draft, decision + history, CSV export).
- Evaluation script writing `output/eval.md` (tags, needs_review, errors, run-to-run change, latency).
- OpenAI-compatible model drafting with guardrails (tag allow-list, exact-quote evidence, redaction, needs_review can only be raised).
- Unit tests, README, DESIGN, AI_LOG.

## v0.1
- Pipeline end to end in `--offline` mode: validation (`rejected.csv`), re-applications (`superseded.csv`),
  rule checks (`rule_checks.csv`), keyword drafts (`drafts.jsonl`).
