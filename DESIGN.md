# Design

## How it works
`validate.py` reads each line and rejects unusable ones with a reason (bad JSON, no id, no name, no contact, no areas, an id reused by someone else). A person is identified by normalised name + date of birth (NFKC, zero-width characters removed, case-folded); the latest submission wins and earlier ones go to `superseded.csv`. Email is deliberately not the key: two siblings in the data share one family address, while one adult re-applied with an upper-case, zero-width-padded email. An exact duplicate line (same id twice) is listed as superseded by itself.
`rules.py` runs the four checks per requested area with plain code, judged on 1 Dec 2026. Availability converts both sides to the slot time zone and needs 60 minutes of overlap; a missing time zone, empty windows or an unknown area give `unclear`, not a guess. `drafting.py` drafts a note, then applies guardrails. `webapp.py` serves the review UI.

## What goes to the model, and why
Only: the experience text, the project idea, and the names of the requested areas, as JSON inside delimiters with a system prompt that calls it untrusted data. Not sent: name, email, phone, date of birth, guardian, emergency contact, rule results. The draft does not need them, so they cannot leak and there is less to inject through. Each text field is cut at 1,500 characters (a very long repeated text is in the data). Temperature 0.

## Guardrails in code (the model cannot override them)
- Tags are filtered to the allowed list; if the text contains instructions aimed at the AI, tags are also limited to those with keyword support in the text.
- Evidence quotes must be exact substrings of the field, or they are dropped. Suggested areas must be areas the person asked for.
- Phone numbers and emails are stripped from model text.
- `needs_review` is computed by code (empty text, instructions aimed at the reviewer, health/criminal/money disclosures, not English, someone else writing, markup, very long or repeated text, age-rule failures, closed/unknown area, stated age that disagrees with date of birth, failed model call). The model may add reasons but can never remove one.
- If the model call fails, the offline draft is used and marked `offline-fallback`.
- The web app inserts all applicant text with `textContent`, sends a restrictive CSP, and prefixes CSV cells starting with `= + - @`.

## What is left to a person
Every decision. Also: whether sensitive disclosures (health, record, money) change anything, who is really applying, whether a failed availability needs other times, and what to do about under-age or missing-guardian cases. The tool only flags and explains.

## What it does not handle
- Offline keyword rules were tuned while looking at the 30 labelled cases, so the offline score on that sample is optimistic; they will miss phrasing they have not seen and non-English text (which is flagged for a person instead).
- Two different applications by one person with a spelling change in the name or a different date of birth are not merged.
- Availability uses one reference week; holidays and one-off closures are not modelled. A window ending 00:00 is read as end of day.
- The expiry of an induction is its anniversary date (completed 2025-12-10 is valid until 2026-12-10).
- No login: the reviewer name is typed in. The app is meant for one trusted computer.
- No model run is included in this repository yet (see README).
- Free-tier limits: Groq's 8,000 tokens-per-minute cap caused 2 fallbacks in the main run, and one very long
  text produced malformed JSON. Both cases fall back to the offline draft, are marked `offline-fallback`
  and are flagged for a person.
- Model drafting is imperfect: on the labelled sample it sometimes adds tags the applicant did not ask for
  (for example reading a day job as an interest) and missed "fabrication shop" as metalwork. With 30
  samples and only 4 needing review, the review-flag score is not a reliable estimate.
