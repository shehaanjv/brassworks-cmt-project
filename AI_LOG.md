# AI log

Tool: Claude (chat, with a sandbox) was used to read the brief, inspect the data, and write the first version of the code, tests and docs.
The author must read and be able to explain every line before the interview; edit this file to add your own notes.

## Where the AI was wrong or I changed its output
1. **Matching people by email.** The first plan was to treat the same email as the same applicant. Listing groups that share an email showed two siblings (different names, birth dates) on one family address, which would have wrongly superseded one child's application. Changed to name + date of birth, which also catches the re-applicant whose email had upper case and a zero-width space.
2. **Assumed `jq` exists.** The first inspection command failed (`jq: not found`); switched to Python.
3. **Output flood.** Printing every distinct free-text value dumped a ~10,000-character repeated string into the session. It was useful (it revealed the long-text, injection, markup, non-English and privacy-request cases) but should have been truncated; later checks cut long strings.
4. **`mkdir -p a/{b,c}` in `sh`.** Brace expansion does not work there; it created a literally named folder and the following file writes failed with "Directory nonexistent". Noticed from that error, repaired, and files re-written.
5. **`is_current` in the history export** was first derived by comparing timestamps; two decisions in the same second both matched. Found in a smoke test with two quick POSTs; now compares row ids.
6. **`pkill -f` killed my own shell** because the pattern matched the command line; replaced by a bracket pattern.
7. **Possible over-fitting:** the offline keyword rules scored 30/30 on the labelled sample because they were tuned on it. This is stated in `eval.md` and DESIGN.md rather than presented as a result.
8. 7. **403 error 1010 from Groq.** The AI's HTTP client sent Python's default User-Agent, which Cloudflare
   blocks. I saw `HTTP 403: error code: 1010` only after changing the error handler to print the response
   body. Fixed by sending a custom User-Agent header.
8. **Wrong model name.** The AI suggested `llama-3.3-70b-versatile`, but my Groq account returned 404
   "model_not_found". I used `openai/gpt-oss-120b` from Groq's own example instead.
9. **Rate limits and fallbacks.** The free tier's per-minute token cap made some calls fail and fall back
   to offline. I added a fallback counter to `evaluate.py`, so `eval.md` reports how many drafts really came
   from the model.
10. **Over-fitted offline drafter.** The offline keyword rules scored 30/30 on the labelled sample because
    they were tuned on it. I don't present that as a result, and the hosted model's 0.918 is the real figure.
