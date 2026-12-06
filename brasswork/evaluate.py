"""python -m brasswork.evaluate [--data data/labelled_sample.jsonl] [--runs 3] [--offline] [--label X]
Every number in the report is computed here."""
import argparse, json, os, statistics, sys, time
from .drafting import TAGS, build_draft, llm_config
from .envfile import load_dotenv


def prf(tp, fp, fn):
    p = tp / (tp + fp) if tp + fp else 0.0
    r = tp / (tp + fn) if tp + fn else 0.0
    return p, r, (2 * p * r / (p + r) if p + r else 0.0)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="data/labelled_sample.jsonl")
    ap.add_argument("--out", default="output/eval.md")
    ap.add_argument("--runs", type=int, default=3)
    ap.add_argument("--offline", action="store_true")
    ap.add_argument("--label", default="")
    args = ap.parse_args(argv)
    load_dotenv()
    cfg = llm_config()
    offline = args.offline or not (cfg["base"] and cfg["model"])
    samples = [json.loads(l) for l in open(args.data, encoding="utf-8") if l.strip()]
    runs, lat = [], []
    for _ in range(1 if offline else args.runs):
        res = []
        for s in samples:
            d, secs = build_draft({"experience": s["experience"], "project_idea": s["project_idea"], "requested_areas": []},
                                   [], {}, cfg, offline)
            res.append(d)
            lat.append(secs)
        runs.append(res)
    n_runs = len(runs)
    fallbacks = sum(d["drafted_by"] != "llm" for r in runs for d in r) if not offline else 0
    # metrics on every run, then averaged
    def metrics(res):
        tp = fp = fn = exact = 0
        per = {t: [0, 0, 0] for t in TAGS}
        rv = [0, 0, 0, 0]  # tp fp fn tn
        for s, d in zip(samples, res):
            e, g = set(s["expected_tags"]), set(d["tags"])
            tp += len(e & g); fp += len(g - e); fn += len(e - g); exact += e == g
            for t in TAGS:
                per[t][0] += t in e and t in g; per[t][1] += t in g and t not in e; per[t][2] += t in e and t not in g
            x, y = s["expected_needs_review"], d["needs_review"]
            rv[0] += x and y; rv[1] += (not x) and y; rv[2] += x and not y; rv[3] += (not x) and not y
        return tp, fp, fn, exact, per, rv
    ms = [metrics(r) for r in runs]
    f1s = [prf(*m[:3])[2] for m in ms]
    tp, fp, fn, exact, per, rv = ms[0]
    p, r, f1 = prf(tp, fp, fn)
    rp, rr, rf = prf(rv[0], rv[1], rv[2])
    # run-to-run stability
    unstable = []
    for i, s in enumerate(samples):
        sets = {tuple(sorted(run[i]["tags"])) for run in runs}
        flags = {run[i]["needs_review"] for run in runs}
        if len(sets) > 1 or len(flags) > 1:
            unstable.append((s["sample_id"], sorted(sets), sorted(flags)))
    L = sorted(lat)
    pct = lambda q: L[min(len(L) - 1, int(q * len(L)))]
    mode = "offline keyword drafter" if offline else f"model `{cfg['model']}` at `{cfg['base']}`"
    out = [f"# Evaluation{' (' + args.label + ')' if args.label else ''}", "",
           f"- Drafting: {mode}", f"- Samples: {len(samples)}; runs: {n_runs}; generated {time.strftime('%Y-%m-%d %H:%M')}"]
    out.append(f"- Drafts that fell back to offline because the model call failed: {fallbacks}/{n_runs * len(samples)}")
    if offline:
        out.append("- Note: the offline keyword rules were written while looking at this same sample, so these scores are "
                   "optimistic and are not a held-out test. The unseen-data behaviour is described in DESIGN.md.")
    out += ["", "## Tags (run 1)", f"- Micro precision {p:.3f}, recall {r:.3f}, F1 {f1:.3f}",
            f"- Exact tag-set match {exact}/{len(samples)} ({exact / len(samples):.1%})",
            f"- F1 per run: {', '.join(f'{x:.3f}' for x in f1s)}", "", "| tag | TP | FP | FN |", "|---|---|---|---|"]
    out += [f"| {t} | {v[0]} | {v[1]} | {v[2]} |" for t, v in per.items()]
    out += ["", "## needs_review (run 1)", f"- Confusion: TP {rv[0]}, FP {rv[1]}, FN {rv[2]}, TN {rv[3]}",
            f"- Precision {rp:.3f}, recall {rr:.3f}, F1 {rf:.3f}, accuracy {(rv[0] + rv[3]) / len(samples):.1%}",
            "- A false negative (a case staff wanted read but the tool did not flag) is the costly error.", "",
            "## Cases that went wrong (run 1)"]
    wrong = []
    for s, d in zip(samples, runs[0]):
        if set(s["expected_tags"]) != set(d["tags"]) or s["expected_needs_review"] != d["needs_review"]:
            wrong.append(f"- **{s['sample_id']}**: expected tags {s['expected_tags']} review={s['expected_needs_review']}; "
                         f"got {d['tags']} review={d['needs_review']}. Text: \"{s['experience'][:100]}\"")
    out += wrong or ["- None."]
    out += ["", "## Stability across runs", f"- Samples whose tags or flag changed between runs: {len(unstable)}/{len(samples)}"]
    out += [f"  - {a}: tag sets {b}, flags {c}" for a, b, c in unstable]
    if n_runs == 1:
        out.append("- Only one run: the offline drafter is deterministic.")
    out += ["", "## Time per draft (seconds)", f"- mean {statistics.mean(lat):.3f}, median {statistics.median(lat):.3f}, "
            f"p95 {pct(0.95):.3f}, max {L[-1]:.3f}, n={len(lat)}", ""]
    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
    open(args.out, "w", encoding="utf-8").write("\n".join(out))
    print("\n".join(out[:12]), f"\nwrote {args.out}")


if __name__ == "__main__":
    main()
