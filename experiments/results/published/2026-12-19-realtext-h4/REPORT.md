# OpenGEO — Real-Text H4 Replication, Round realtext-h4-v1 (sub-floor estimate)

**Published 2026-12-19. PRE-REGISTERED before collection** —
`preregistrations/2026-11-realtext-h4.md`, merged 2026-11-08 (PR #39). The round corpus and
the repo owner's choice to run below the floor were logged under its Deviations
(2026-12-15) and pushed before any treatment call.

**This is a sub-floor estimate.** Screening ended at 20 of the 25 questions the floor
requires (`METHODOLOGY.md` §5.2). It is reported as an interval, not as a published effect
size (`CLAUDE.md`, "Scope honesty").

**Tier 1 caveat:** synthesis stage only. Documents are supplied in context and retrieval is
held constant. Nothing here says whether an edited page would be retrieved.

## What this tests

H4, stating the specific answer raises citation, is the project's headline result: +0.482
on corpus v0.3 and +0.493 on v0.4. Both were measured on synthetic documents this project
wrote. This round asks whether it holds on **verbatim US federal text**.

In each question the target's control arm is a real page span on the question's subject
that answers none of it. The treatment arm is the same span with one sentence replaced by
an authored sentence stating the answer, within ±3 words, with every figure taken from a
named federal page and checked by the build. The five other documents are verbatim spans
of five other federal pages, byte-identical across arms.

**Pre-registered:** H4-RT, `treatment − control` > 0, SUPPORTED only if the share-weighted
95% bootstrap CI excludes zero on the positive side and the sign-flip permutation p < 0.05.

## Design

| | |
|---|---|
| Corpus | `corpus/corpus_realtext_h4.json`, version `realtext-h4-v1`, sha `95f878126163bc7a` |
| Questions | 20 (sub-floor), 120 documents, all from committed snapshots of agency pages |
| Conditions | 2 — `control`, `treatment` |
| Engines | 5 collected; 4 in the pooled figures (Claude excluded, below) |
| Runs per cell | 24 |
| Temperature | 1.0 |
| Total calls | 4,800 usable runs, 0 errors, 0 `model_returned` mismatches |
| Collected | 2026-12-15 06:49 – 2026-12-19 02:37 UTC (stopped once by a container shutdown at 1,433 rows and resumed; see Deviations) |
| Spend | $4.95 logged for the round; $6.13 for the eight screening batches |

### Screening yield

48 questions screened in 8 batches of 6, control arm only, 720 calls each. **20 kept, 28
discarded** by the pre-registered gate (pooled control CPR in [0.25, 0.75]).

| batch | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | total |
|---|---|---|---|---|---|---|---|---|---|
| kept | 2 | 4 | 1 | 4 | 0 | 2 | 2 | 5 | **20 of 48** |

Most discards failed at the ceiling: the engines already cited the unedited page nearly
every time. Real federal text placed a control mid-range about two times in five, below the
"one in two" the pre-registration planned for, which is why the round is sub-floor.

### Data health

| engine | no-cite | status |
|---|---|---|
| Claude Haiku 4.5 | 20.1% | **excluded (>10%)** |
| DeepSeek | 7.4% | included |
| ChatGPT (gpt-5.4-mini) | 4.6% | included |
| Grok 4.3 | 0.9% | included |
| Gemini 3 Flash | 0.1% | included |

Claude's no-cite is all in the control arm (193 of 480 runs, 40%; 0 of 480 in treatment).
Without the answer in the sources it often says so and cites nothing. The standing rule
excludes it from pooled figures anyway, and it is reported separately below. The four
included engines cover 89.6% of measured gen-AI traffic.

## Headline — H4-RT supported, as a floor

| pool | control | treatment | delta | 95% CI | perm p |
|---|---|---|---|---|---|
| share-weighted (decision) | 0.573 | 1.000 | **+0.427** | [+0.336, +0.516] | <0.0001 |
| unweighted | 0.671 | 1.000 | +0.329 | [+0.272, +0.386] | <0.0001 |

**H4-RT is SUPPORTED**: one inserted sentence stating the answer raised citation of a real
federal page span on every included engine. Under the sub-floor rule this is an interval:
on these 20 questions, the share-weighted effect lies between about **+0.34 and +0.52**.

**The delta is a floor, not an estimate of the effect's size.** All 80 (question, engine)
treatment cells saturated: the treatment arm was cited in 1,920 of 1,920 runs. When the
treatment always wins, the delta is just `1 − control`. That says where the control sits,
and the screen chose questions to sit mid-range, as the pre-registration warned. The
quantity of interest is therefore the control baseline beside the delta: 0.573
share-weighted, 0.671 unweighted.

**Compared with synthetic text, descriptively only** (different questions and documents):
the share-weighted delta of +0.427 is close to v0.3's +0.482 and v0.4's +0.493, and in all
three the treatment saturates. Real text reproduces the pattern. The control baselines
differ, so the deltas are not a like-for-like comparison of effect size.

### Per engine (primary), Holm across the four included engines

| engine | weight | control | treatment | delta | 95% CI | Holm p |
|---|---|---|---|---|---|---|
| ChatGPT (gpt-5.4-mini) | 55.9% | 0.415 | 1.000 | **+0.585** | [+0.458, +0.708] | <0.0001 |
| Gemini 3 Flash | 28.4% | 0.860 | 1.000 | **+0.140** | [+0.069, +0.225] | 0.0001 |
| DeepSeek | 3.7% | 0.617 | 1.000 | **+0.383** | [+0.306, +0.462] | <0.0001 |
| Grok 4.3 | 2.6% | 0.794 | 1.000 | **+0.206** | [+0.137, +0.281] | <0.0001 |
| *Claude Haiku 4.5, excluded* | *9.4%* | *0.227* | *1.000* | *+0.773* | *not tested* | |

Every engine's delta excludes zero after Holm. The sizes track where each engine's control
sat, not how strongly it responds: Gemini already cited the unedited page 86% of the time,
so it had only 14 points to gain. 9 of the 80 control cells were pinned at a boundary, and
on those engines the per-question result is a bound.

## Secondary — the neighbours lose citation

H4-RT-b, mean CPR of the five unchanged documents, `treatment − control`, two-sided:
share-weighted **−0.291 [−0.347, −0.232]**, perm p < 0.0001. Cites per answer fell from
3.54 to 2.36. When the target states the answer, engines cite fewer of the other pages,
which matches the drop seen on an earlier synthetic corpus (3.17 → 2.27, `ROADMAP.md`
item 11).

## Answer echo (descriptive)

Read mechanically from the answer text with each question's answer pattern, no model judge.
No control-arm document matches, so the control column is the engines answering from their
own knowledge.

| condition | echo | 95% Wilson |
|---|---|---|
| control | 0.545 | [0.522, 0.567] |
| treatment | 1.000 | [0.998, 1.000] |

The control echo splits the questions in two. Eight are effectively common knowledge to the
engines (echo ≥ 0.92: the $400 emergency, tire pressure, weekly exercise, FHA down payment,
thermostat setback, sleep for older adults, 6 inches of flood water, the hurricane wind
speed). Others are almost never stated unaided (chicken temperature 0.01, password length
0.04, hypothermia 0.07). The treatment still saturated on both kinds: stating the answer
won the citation whether or not the engine already knew it.

## Limitations

- **Sub-floor.** 20 questions, not 25. An interval, not a published effect size.
- **Saturation.** The delta is a floor set by the control baseline, which the screen
  selected.
- **Selection on control CPR.** The population is "real pages that sit mid-range", which is
  what H4 has always been measured on. The round re-measured the control fresh, and it came
  out higher than in the screen (0.671 unweighted on four engines), which is the expected
  regression after selecting on it.
- **The treatment sentence is authored.** Its figures are real and sourced; the sentence
  carrying them is ours.
- **Federal text only**, chosen to fit pages already held: not a random sample of
  questions, and no format balance, so nothing here bears on H5.
- **Retrieval is held constant.**

## Data and code

- Raw runs: `results/runs_realtext_h4.jsonl` (4,800 rows).
- Screening runs, archived and not pooled: `results/screen_realtext_h4_b1.jsonl` to `_b8.jsonl`.
- Analysis: `python3 analyze_realtext_h4.py --runs results/runs_realtext_h4.jsonl`.
- Corpus builder: `python3 corpus/build_corpus_realtext_h4.py --round --sub-floor`.
