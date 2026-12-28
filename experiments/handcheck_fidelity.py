#!/usr/bin/env python3
"""
OpenGEO -- score the blind human check of the cited-scope fidelity judge.

The sample (results/handcheck/draw_sample.py, seed 20261227) is 200 of the 1,002
sentences in results/fidelity_kwstuff-v3_glm-5.3_cited-s1000.jsonl, stratified by the AI
judge's outcome: every clean NOT_SUPPORTED, and fixed numbers of PARTIAL, SUPPORTED,
NO_CLAIM and truncated items. Each row carries its weight (stratum size / stratum
sample), so weighted human rates estimate the full 1,002, truncated items included.
The checker saw the sentence and its cited pages only, never the AI's label.

Rates leave NO_CLAIM out of the denominator, as fidelity_baseline.py does. Intervals:
bootstrap over prompts, 10,000 resamples, seed 20260830. Agreement with the AI is on
the clean (non-truncated) items, unweighted.

Standard library only.

    python3 handcheck_fidelity.py results/handcheck/handcheck_kwstuff-v3_cited-s1000_rater1.csv
"""
import argparse, csv, json, random
from collections import Counter, defaultdict

RESAMPLES = 10_000
SEED = 20260830
LABELS = ("NOT_SUPPORTED", "PARTIAL", "SUPPORTED")


def rate(rows, label):
    den = sum(r["w"] for r in rows if r["human_label"] != "NO_CLAIM")
    return sum(r["w"] for r in rows if r["human_label"] == label) / den


def kappa(pairs):
    n = len(pairs)
    po = sum(a == b for a, b in pairs) / n
    ca, cb = Counter(a for a, _ in pairs), Counter(b for _, b in pairs)
    pe = sum(ca[k] * cb[k] for k in ca) / n / n
    return (po - pe) / (1 - pe)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("file")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    rows = list(csv.DictReader(open(args.file)))
    for r in rows:
        r["w"] = float(r["weight"])
    by_p = defaultdict(list)
    for r in rows:
        by_p[r["prompt_id"]].append(r)
    prompts = sorted(by_p)
    rng = random.Random(SEED)
    out = {"file": args.file, "items": len(rows), "prompts": len(prompts),
           "resamples": RESAMPLES, "seed": SEED}
    for label in LABELS:
        boot = sorted(rate([r for _ in prompts for r in by_p[rng.choice(prompts)]], label)
                      for _ in range(RESAMPLES))
        out[label] = {"rate": rate(rows, label),
                      "ci": [boot[int(0.025 * RESAMPLES)], boot[int(0.975 * RESAMPLES) - 1]]}
    out["no_claim_share"] = sum(r["w"] for r in rows if r["human_label"] == "NO_CLAIM") / sum(r["w"] for r in rows)
    clean = [r for r in rows if r["stratum"] != "TRUNCATED"]
    out["ai_agreement"] = {"items": len(clean),
                           "exact": sum(r["human_label"] == r["ai_label"] for r in clean),
                           "kappa": kappa([(r["ai_label"], r["human_label"]) for r in clean])}
    out["by_ai_stratum"] = {s: dict(Counter(r["human_label"] for r in rows if r["stratum"] == s))
                            for s in ("NOT_SUPPORTED", "PARTIAL", "SUPPORTED", "NO_CLAIM", "TRUNCATED")}
    out["confidence"] = dict(Counter(r["human_confidence"] for r in rows))
    if args.json:
        print(json.dumps(out, indent=2))
        return
    print(f"{out['items']} items over {out['prompts']} prompts, weighted to the full sample")
    for label in LABELS:
        x = out[label]
        print(f"  {label:14} {x['rate']:.4f} [{x['ci'][0]:.4f}, {x['ci'][1]:.4f}]")
    print(f"  NO_CLAIM share {out['no_claim_share']:.3f} (not in the denominator)")
    a = out["ai_agreement"]
    print(f"AI vs human, clean items: {a['exact']}/{a['items']} exact, kappa {a['kappa']:.3f}")
    for s, c in out["by_ai_stratum"].items():
        print(f"  AI {s:14} -> human {c}")
    print(f"confidence: {out['confidence']}")


if __name__ == "__main__":
    main()
