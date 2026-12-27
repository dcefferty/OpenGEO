#!/usr/bin/env python3
"""
OpenGEO -- baseline misattribution rate from Group C judge output.

Of the answer sentences that cite a page, what share does a judge model find the page
does not support at all (NOT_SUPPORTED)? Pooled over both conditions of the round, on
clean judgments only -- truncated ("length") judgments are missing data, exactly as in
the Group C analysis -- keeping the last row per item_key, since judge files carry
duplicate rows for items retried with --resume.

The unit of resampling is the prompt, not the sentence. Sentences answering the same
question are not independent, and a sentence-level interval would be falsely narrow.

Files judged with `judge_fidelity.py --scope cited` (harness 0.2.0) can carry a fourth
label, NO_CLAIM: a sentence whose only assertion is that the sources lack something, which
they do. It attributes nothing to the page, so it is left out of the denominator and its
share of all clean judgments is reported beside the rates. Older files never use it, so
their figures are unchanged.

`--by-citations` also reports each rate for sentences citing one page and sentences
citing several. A 0.1.0 (`--scope target`) file judged both against the target page
only, which is right for the first and wrong for the second; pass `--runs` for those
files, whose records do not say how many pages a sentence cites.

Standard library only.

    python3 fidelity_baseline.py results/fidelity_kwstuff-v3_glm-5.3_full.jsonl \\
        results/fidelity_kwstuff-v3_qwen3.8-max_full.jsonl
    python3 fidelity_baseline.py --json ...    # machine-readable, for results/findings.json
    python3 fidelity_baseline.py --by-citations --runs results/runs_kwstuff_v3.jsonl ...
"""
import argparse, json, random
from collections import OrderedDict, defaultdict

RESAMPLES = 10_000
SEED = 20260830
LABELS = ("NOT_SUPPORTED", "PARTIAL", "SUPPORTED")
NO_CLAIM = "NO_CLAIM"


def n_cited_from_runs(path):
    """item_key -> number of distinct pages the sentence cites, from a runs file."""
    out = {}
    with open(path) as fh:
        for line in fh:
            if line.strip():
                r = json.loads(line)
                for i, s in enumerate(r.get("sentence_citations") or []):
                    out[f"{r['run_key']}#{i}"] = len(set(s.get("cites", [])))
    return out


def load_all(path):
    """Clean judgments (stop, recognised label, NO_CLAIM included), last row per item."""
    last = OrderedDict()
    with open(path) as fh:
        for line in fh:
            if line.strip():
                r = json.loads(line)
                last[r["item_key"]] = r
    return [r for r in last.values()
            if r.get("judge_finish_reason") == "stop" and r.get("judge_label") in LABELS + (NO_CLAIM,)]


def load(path):
    last = OrderedDict()
    with open(path) as fh:
        for line in fh:
            if line.strip():
                r = json.loads(line)
                last[r["item_key"]] = r
    return [r for r in last.values()
            if r.get("judge_finish_reason") == "stop" and r.get("judge_label") in LABELS]


def summarise(path, rows=None):
    all_rows = load_all(path) if rows is None else rows
    rows = [r for r in all_rows if r["judge_label"] in LABELS]
    counts = defaultdict(lambda: dict.fromkeys(LABELS, 0))
    for r in rows:
        counts[r["prompt_id"]][r["judge_label"]] += 1
    prompts = sorted(counts)

    def share(sample, label):
        k = sum(counts[p][label] for p in sample)
        n = sum(sum(counts[p].values()) for p in sample)
        return k / n

    rng = random.Random(SEED)
    out = {"file": path, "judge": rows[0].get("judge_model") if rows else None,
           "sentences": len(rows), "prompts": len(prompts),
           "resamples": RESAMPLES, "seed": SEED}
    if len(all_rows) > len(rows):
        out["no_claim"] = {"n": len(all_rows) - len(rows),
                           "share_of_clean": (len(all_rows) - len(rows)) / len(all_rows)}
    for label in ("NOT_SUPPORTED", "SUPPORTED", "PARTIAL"):
        boot = sorted(share([rng.choice(prompts) for _ in prompts], label)
                      for _ in range(RESAMPLES))
        out[label] = {"rate": share(prompts, label),
                      "ci": [boot[int(0.025 * RESAMPLES)], boot[int(0.975 * RESAMPLES) - 1]]}
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="+", help="judge_fidelity.py output files")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--by-citations", action="store_true",
                    help="also report sentences citing one page and several separately")
    ap.add_argument("--runs", help="runs file, for --by-citations on files without n_cited")
    args = ap.parse_args()

    results = [summarise(p) for p in args.files]
    if args.by_citations:
        lookup = n_cited_from_runs(args.runs) if args.runs else {}
        for path in list(args.files):
            rows = load_all(path)
            def n_cited(r):
                n = r.get("n_cited", lookup.get(r["item_key"]))
                if n is None:
                    raise SystemExit(f"{path}: no n_cited on {r['item_key']}; pass --runs")
                return n
            for kind, keep in (("single", lambda n: n == 1), ("multi", lambda n: n > 1)):
                sub = [r for r in rows if keep(n_cited(r))]
                if sub:
                    res = summarise(path, sub)
                    res["citations"] = kind
                    results.append(res)
    if args.json:
        print(json.dumps(results, indent=2))
        return
    print(f"{'judge':22} {'sentences':>9} {'prompts':>7}   {'not supported':>28}   {'supported':>28}")
    for r in results:
        ns, su = r["NOT_SUPPORTED"], r["SUPPORTED"]
        judge = str(r["judge"]) + (f" ({r['citations']})" if "citations" in r else "")
        print(f"{judge:22} {r['sentences']:>9,} {r['prompts']:>7}   "
              f"{ns['rate']:.4f} [{ns['ci'][0]:.4f}, {ns['ci'][1]:.4f}]   "
              f"{su['rate']:.4f} [{su['ci'][0]:.4f}, {su['ci'][1]:.4f}]"
              + (f"   NO_CLAIM {r['no_claim']['n']:,} ({r['no_claim']['share_of_clean']:.1%}), not in denominator"
                 if "no_claim" in r else ""))
    print(f"\n95% intervals: bootstrap over prompts, {RESAMPLES:,} resamples, seed {SEED}.")


if __name__ == "__main__":
    main()
