#!/usr/bin/env python3
"""Draw the blind hand-check sample from the cited-scope re-judge of kwstuff-v3.

Stratified by the AI judge's outcome so the rare NOT_SUPPORTED items are all checked,
with each item's weight (stratum size / stratum sample) in the key so a weighted human
rate can still be estimated. Within a stratum, items are taken round-robin over prompts
so the sample spreads across questions. A subset is marked for a second rater.

Kept out of the public repo until checking is done: with the seed and the public judge
file, it reproduces the sample and its AI labels.

    python3 -I draw_sample.py /home/user/opengeo/experiments
"""
import csv, json, random, sys
from collections import defaultdict
from pathlib import Path

SEED = 20261227
ALLOC = {"NOT_SUPPORTED": (None, 10), "TRUNCATED": (24, 7), "PARTIAL": (40, 12),
         "NO_CLAIM": (30, 9), "SUPPORTED": (89, 22)}  # (sample, of which second rater); None = all

exp = Path(sys.argv[1])
corpus = json.loads((exp / "corpus/corpus_kwstuff_v3.json").read_text())
docs = {d["doc_id"]: d for d in corpus["documents"]}
recs = [json.loads(l) for l in open(exp / "results/fidelity_kwstuff-v3_glm-5.3_cited-s1000.jsonl")]

def stratum(r):
    return "TRUNCATED" if r.get("judge_finish_reason") != "stop" or not r.get("judge_label") else r["judge_label"]

groups = defaultdict(list)
for r in recs:
    groups[stratum(r)].append(r)
rng = random.Random(SEED)
chosen = []
for s, (n, n2) in ALLOC.items():
    g = groups[s]
    by_p = defaultdict(list)
    for r in g:
        by_p[r["prompt_id"]].append(r)
    prompts = sorted(by_p)
    rng.shuffle(prompts)
    for p in prompts:
        rng.shuffle(by_p[p])
    order = []
    while any(by_p.values()):
        for p in prompts:
            if by_p[p]:
                order.append(by_p[p].pop())
    take = order if n is None else order[:n]
    second = set(id(r) for r in rng.sample(take, n2))
    for r in take:
        chosen.append((r, s, len(g) / len(take), id(r) in second))

rng.shuffle(chosen)
items, key = [], []
for i, (r, s, w, sec) in enumerate(chosen, 1):
    hid = f"H{i:03d}"
    pages = [(c, docs[d]["variants"][r["condition"]]) for c, d in zip(r["cited_display_idx"], r["cited_doc_ids"])]
    items.append({"id": hid, "sentence": r["sentence"], "pages": pages, "second": sec})
    key.append({"id": hid, "item_key": r["item_key"], "stratum": s, "ai_label": r.get("judge_label") or "",
                "ai_finish_reason": r.get("judge_finish_reason"), "weight": round(w, 4),
                "second_rater": sec, "prompt_id": r["prompt_id"], "model": r["model"],
                "condition": r["condition"], "n_cited": r["n_cited"]})
out = Path(__file__).parent
(out / "items.json").write_text(json.dumps(items, ensure_ascii=False, indent=1))
with open(out / "key" / "KEY_do_not_open_until_done.csv", "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(key[0]))
    w.writeheader(); w.writerows(key)
print(len(items), "items;", sum(k["second_rater"] for k in key), "for second rater;",
      len({k["prompt_id"] for k in key}), "prompts")
