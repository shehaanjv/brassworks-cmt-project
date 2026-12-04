"""python -m brasswork.pipeline --input data --output output [--offline]"""
import argparse, csv, json, os, sys
from concurrent.futures import ThreadPoolExecutor

from .drafting import build_draft, llm_config
from .envfile import load_dotenv
from .rules import check_application, load_areas
from .validate import load_applications


def write_csv(path, header, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Brasswork application pipeline")
    ap.add_argument("--input", required=True, help="folder with applications.jsonl and areas.json")
    ap.add_argument("--output", required=True, help="folder for results")
    ap.add_argument("--offline", action="store_true", help="no network calls, no key; keyword drafter")
    ap.add_argument("--workers", type=int, default=4, help="parallel model calls")
    args = ap.parse_args(argv)
    load_dotenv()
    apps_path, areas_path = os.path.join(args.input, "applications.jsonl"), os.path.join(args.input, "areas.json")
    for p in (apps_path, areas_path):
        if not os.path.exists(p):
            sys.exit(f"missing input file: {p}")
    os.makedirs(args.output, exist_ok=True)
    areas, meta = load_areas(areas_path)
    current, rejected, superseded = load_applications(apps_path)

    write_csv(os.path.join(args.output, "rejected.csv"), ["line_number", "application_id", "reason"], rejected)
    write_csv(os.path.join(args.output, "superseded.csv"), ["application_id", "replaced_by"], superseded)
    checks = {a["application_id"]: check_application(a, areas, meta) for a in current}
    write_csv(os.path.join(args.output, "rule_checks.csv"),
              ["application_id", "area_id", "check", "result", "detail"],
              [r for a in current for r in checks[a["application_id"]]])

    cfg = llm_config()
    offline = args.offline
    if not offline and not (cfg["base"] and cfg["model"]):
        print("LLM_BASE_URL / LLM_MODEL not set: using the offline drafter.", file=sys.stderr)
        offline = True

    def work(a):
        try:
            return build_draft(a, checks[a["application_id"]], areas, cfg, offline)[0]
        except Exception as e:  # one bad application must not stop the run
            return {"application_id": a["application_id"], "tags": [], "summary": "Draft failed.", "suggested_areas": [],
                    "evidence": [], "questions_for_staff": [], "needs_review": True,
                    "review_reasons": [f"Drafting error: {type(e).__name__}"], "drafted_by": "offline", "model": ""}

    if offline:
        drafts = [work(a) for a in current]
    else:
        with ThreadPoolExecutor(max(1, args.workers)) as ex:
            drafts = list(ex.map(work, current))
    with open(os.path.join(args.output, "drafts.jsonl"), "w", encoding="utf-8") as f:
        for d in drafts:
            f.write(json.dumps(d, ensure_ascii=False) + "\n")
    # input for the review app: the current, cleaned applications
    with open(os.path.join(args.output, "applications_current.jsonl"), "w", encoding="utf-8") as f:
        for a in current:
            f.write(json.dumps({k: v for k, v in a.items() if k != "_line"}, ensure_ascii=False) + "\n")
    by = {}
    for d in drafts:
        by[d["drafted_by"]] = by.get(d["drafted_by"], 0) + 1
    print(f"{len(current)} current, {len(rejected)} rejected, {len(superseded)} superseded; drafts by: {by}; "
          f"{sum(d['needs_review'] for d in drafts)} flagged for a closer read")


if __name__ == "__main__":
    main()
