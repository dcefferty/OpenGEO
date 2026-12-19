# OpenGEO Real-Text H4 Replication Pre-Registration — v1 — 2026-11

Committed before any row is written to a results file for any corpus named here. Per
`preregistrations/README.md`, the git timestamp on this file is the evidence.

**This file is committed before screening, one step earlier than the design note's
sequence** (`results/probes/2026-09-23-realtext-h4-design.md`, "Sequence", which put
pre-registration after screening). Committing first means the screen itself, and the rule
for which questions enter the round, are fixed before any data exists. The one thing that
cannot be fixed yet is the round corpus's hash, because it depends on which questions pass
the screen. It is recorded by a dated entry under **Deviations** that names the kept
questions and the hash, committed **before any treatment-arm call**. The batch corpora's
hashes, which carry both arms, are recorded here now.

## Why this round

Of the public findings, most rest on synthetic documents this project wrote. The one built
on verbatim real text, the Tier 1 scope probe, is a null, and it tested presentation
tactics, a different hypothesis. A reader will notice that the headline result, **H4**
(stating the specific answer raises citation: +0.482 on v0.3, +0.493 on v0.4), has never
been measured on a page nobody associated with the project wrote.

This round replicates H4 on **verbatim US federal text**. In each question, the target's
control arm is a real page span that is topically adjacent to the question but answers none
of it, and the treatment arm is the same span with one sentence replaced by an authored
sentence stating the answer. That is the edit a practitioner makes. Every figure in the
inserted sentence is taken from a named federal page, and the build checks it.

## Design

| | |
|---|---|
| Built by | `corpus/build_corpus_realtext_h4.py` |
| Batch 1 corpus | `corpus/corpus_realtext_h4_b1.json`, version `realtext-h4-screen-b1`, sha `0011a90d43066fc1` |
| Round corpus | `corpus/corpus_realtext_h4.json`, version `realtext-h4-v1`; sha recorded under Deviations before any treatment call |
| Questions | 25 for the round (the `METHODOLOGY.md` §5.2 floor), from batches of 6 |
| Documents | 6 per question, 50–110 words, each a verbatim span of a different federal page; only the target varies |
| Conditions | 2 — `control`, `treatment` |
| Models | the five-engine panel in `engine_weights.py`: `openai/gpt-5.4-mini`, `google/gemini-3-flash-preview`, `anthropic/claude-haiku-4.5`, `deepseek/deepseek-chat`, `x-ai/grok-4.3` |
| Runs per cell | 24 |
| Temperature | 1.0 |
| Document order | randomized per run from a seeded hash, recorded every run |
| Screening calls | 6 questions × 1 arm × 5 engines × 24 = **720 per batch**, about $0.72 (the trust spot check's measured $0.72 for 720) |
| Round calls | 25 × 2 × 5 × 24 = **6,000**, about $6; more if the last batch overshoots 25 (see Stopping rule) |

### How each question is built

| part | rule |
|---|---|
| target, `control` | a verbatim span of a real page, **one dimension away** from the question (§9): the same subject, a different attribute of it |
| target, `treatment` | the same span with **exactly one** of its sentences replaced by one authored sentence stating the answer, within ±3 words of the control's length (§9) |
| figures | every number in the inserted sentence must appear in a quoted passage of a named federal page, and that passage must be verbatim in its committed snapshot |
| five non-targets | verbatim spans of five further pages, byte-identical across arms; one or two clearly tangential (§9's cites-per-answer note) |
| no answer | a per-question answer pattern, deliberately broader than the answer (any retention period, any password length, any caffeine quantity), must match nothing in the control arm and must match the treatment target |

The build refuses to write a corpus unless every one of those checks passes, plus: every
span is sliced from its snapshot by anchors and passes `sources.verbatim`; no span
contains a bracketed reference marker; no two documents of a question share a page.

**Formats are not balanced.** v0.4 gives each question one document per format. Federal
agencies publish no product listings or forum threads, so this round uses the registers
the pages are (reference, docs, news, blog) and **cannot speak to H5**. That was settled in
the design note's amendment 1.

**All documents come from the committed snapshots** under `corpus/sources/`. The design
note's first sourcing pass lost nine of twenty URLs to agency blocks and an Internet Archive
outage, and the environment that built this corpus could reach no federal site at all.
Questions were chosen to fit pages already held, from the parts of those pages that do not
answer them. Later batches may add snapshots with `sources.py fetch`; the same checks apply.

### Batch 1, fixed here

Chosen before any data. One question per domain, domains from v0.4's twenty-four.

| question | target (control is a verbatim span of) | inserted sentence | figures from |
|---|---|---|---|
| `taxes_employment_records` How long does a small business with employees have to keep its employment tax records? | IRS, Recordkeeping (why records matter, which system to use) | "Employers must keep all employment tax records for at least 4 years after the tax becomes due or is paid." | IRS Topic 305 |
| `cyber_password_length` How many characters long should a password be, according to NIST's current guidance? | CISA, Choosing and Protecting Passwords (do not reuse passwords) | "NIST guidance recommends that a password should be at least 15 characters long, and never reused." | NIST, How do I create a good password? |
| `nutrition_caffeine_limit` How much caffeine a day is generally safe for healthy adults? | FDA, Spilling the Beans (how caffeine is labelled) | "For most adults, the FDA cites 400 milligrams a day, about two to three cups of coffee, as not generally associated with negative effects." | the same FDA page |
| `cooking_leftovers_room_temp` How long can cooked food be left out at room temperature before it should be thrown away? | USDA FSIS, How Temperatures Affect Food (refrigerator storage) | "Cooked food left out more than 2 hours, or 1 hour above 90 °F, should be discarded." | USDA FSIS, Grilling Food Safely |
| `home_radon_action_level` At what radon level does the EPA recommend fixing your home? | EPA RadTown, Radon in Homes, Schools and Buildings (where radon comes from) | "The EPA recommends fixing a home if its radon level is 4 pCi/L or more." | EPA, What is EPA's Action Level for Radon |
| `finance_emergency_400` What share of U.S. adults could cover an unexpected $400 expense using cash or its equivalent? | CFPB, An essential guide to building an emergency fund (why have one) | "Faced with a $400 emergency expense, 63 percent of adults would cover it with cash or its equivalent." | Federal Reserve, Economic Well-Being of U.S. Households in 2025 |

The full text of every document, the replaced sentence, and each figure passage are in the
builder and the batch corpus.

## Screening

Each batch runs **the `control` arm only**, on the five engines at 24 runs per cell:

```
python3 corpus/build_corpus_realtext_h4.py
python3 run_pilot.py --corpus corpus/corpus_realtext_h4_b1.json \
  --out results/screen_realtext_h4_b1.jsonl --runs 24 --conditions control \
  --models openai/gpt-5.4-mini google/gemini-3-flash-preview anthropic/claude-haiku-4.5 \
           deepseek/deepseek-chat x-ai/grok-4.3
python3 screen_realtext_h4.py --corpus corpus/corpus_realtext_h4_b1.json \
  --runs results/screen_realtext_h4_b1.jsonl
```

**Gate.** A question is **KEPT** if its target's control CPR, pooled **unweighted** across
the five engines, lies in **[0.25, 0.75]** (§9's bar, as the design note set it). Otherwise
it is **DISCARDED**.

- **No re-tuning.** A discarded question is not edited and re-screened. A replacement is a
  new question in a later batch, built from scratch (§9: a second pass fits the first
  pass's noise).
- **The treatment arm is never run during screening.** `screen_realtext_h4.py` refuses a
  runs file containing any treatment row.
- **Per-engine rates and cites per answer are printed but are not part of the gate.** An
  engine pinned at a boundary on a kept question will report a bound there, under the
  boundary rule below.
- **Screening data is archived and never pooled into the round.** The round re-measures
  the control arm from scratch. Reusing screening runs would carry the selection on
  control CPR into the estimate, which then regresses toward the mean.
- After each batch, the kept questions are appended to `KEPT` in the builder by a dated
  commit that cites the screen output, and logged under Deviations.

**The screen stands in for the spot check** (`METHODOLOGY.md` §5.3). It runs after this
file is committed, before the round, on the control arm only, and it measures the baseline
of every question the round will contain, not a subset. No separate spot check is run.
The round's only other gate is data health: no engine above 10% no-cite in the screen.

## Stopping rule

- **Screening** stops when **25 questions are kept**, or after **8 batches** (48 questions
  screened, about $5.80), whichever comes first.
- **The round contains every kept question.** If the batch that crosses 25 keeps more than
  needed, all of them go in, so no kept question is dropped by choice. The round then has
  25 to 30 questions and its call count scales accordingly.
- **If fewer than 25 are kept after 8 batches**, the round does not run as a finding.
  - With **12 or more** kept (the design note's interim milestone), it may run as a
    sub-floor estimate, reported as an interval and not a published effect size
    (`CLAUDE.md`, "Scope honesty"). That decision is the repo owner's, logged under
    Deviations before any treatment call.
  - With **fewer than 12**, the round does not run, and the screening yield is published as
    the result: real federal text at this length could not place a control mid-range often
    enough, which would mean the synthetic corpora are load-bearing for H4, not decorative.
- **One round.** No interim analysis, no adding models, questions or arms after seeing
  treatment data. A round that fails on data health is rerun in full and the failed attempt
  archived, not merged.

## Hypotheses

**H4-RT (primary). Stating the answer raises citation on real text.**

> A verbatim federal page span is cited more often when one of its sentences is replaced by
> a sentence stating the answer to the question.

Contrast `treatment − control`, predicted **positive**.

**Decision rule.** SUPPORTED only if the share-weighted pooled delta's 95% bootstrap CI
excludes zero on the positive side **and** its sign-flip permutation p is below 0.05.
Otherwise FALSIFIED, with the interval reported. A CI excluding zero below it is reported
as falsified in the opposite direction.

**What a positive result does and does not show.** v0.3 and v0.4 found the treatment arm
saturating, which makes the delta mechanically `1 − control`: a statement about where the
control sits, which the screen selects. A positive H4-RT shows that the construction is
achievable on text nobody here wrote, and that one inserted sentence is enough to move a
real page. It does not identify the effect's true size. The write-up therefore reports the
**control baseline as the quantity of interest alongside the delta**, compares both to
v0.3/v0.4 descriptively only (different questions, different documents), and, if most
treatment cells saturate, calls the delta a floor (§9).

### Secondary

- **H4-RT-b, displacement.** Mean CPR of the five unchanged documents, `treatment −
  control`. **Two-sided.** On an earlier corpus engines cited fewer documents when
  the target answered (3.17 → 2.27 cites per answer, `ROADMAP.md` item 11); this asks whether real neighbours lose
  citation when the target gains it.

### Descriptive, not tested

- Target CPR and cites per answer by arm.
- **Answer echo:** the share of answers matching each question's answer pattern, by arm,
  read mechanically with no model judge. No control-arm document matches, so the control
  column is the rate at which engines state the answer from their own knowledge. It is
  reported per question because some answers here (400 mg of caffeine, the 2-hour rule) are
  widely known and others (63 percent) are not.

## Analysis plan

Executed by `analyze_realtext_h4.py --runs results/runs_realtext_h4.jsonl`.

- **Primary metric:** target CPR (`METHODOLOGY.md` A1).
- **Pairing:** per (prompt, model). Deltas are taken within each cell, weighted across
  models within a prompt, and prompts are the resampling unit.
- **Inference:** bootstrap over prompts, 10,000 resamples, 95% percentile CIs; sign-flip
  permutation test on the per-prompt deltas, 20,000 permutations. No scipy.
- **Pooling:** share-weighted by `engine_weights.py` for the decision (ChatGPT 0.559,
  Gemini 0.284, Claude 0.094, DeepSeek 0.037, Grok 0.026), unweighted printed beside it.
  **Per-engine results are primary**, with Holm across the five engines.
- **Boundary rule:** an engine whose pooled control CPR is within 0.02 of 0 or 1 reports
  its delta as a bound, not an estimate (§9).
- **Model exclusion:** standing rule. Any model above 10% no-cite is excluded from pooled
  figures and reported separately.
- **No question exclusions** once the round corpus is fixed.

### Verified before collection

`make_mock_realtext_h4.py` plants a known effect on the batch 1 corpus. On seed 42 the
analyser recovers H4-RT **+0.324 [+0.212, +0.414]** against a planted **+0.364**, and
H4-RT-b **−0.146 [−0.181, −0.115]** against a planted **−0.146**. Over 20 seeds, **20 of
20** H4-RT intervals contain the planted value. Under a planted null, **2 of 100** mock
rounds returned SUPPORTED, against a one-sided nominal 2.5%. In control-only mode the mock
plants two questions outside the gate, and the screen discards exactly those two.

Each mock has six questions, so these checks exercise the code, not the round's power.

### Power, stated honestly

H4 has been +0.48 to +0.49 on synthetic text. If real text lands anywhere near that, 25
questions detect it easily. The risk to this round is not power but **yield**: whether
enough real spans sit mid-range. The page-length screen kept one target in three
(`results/probes/2026-09-20-pagelength-screen.md`), and §9's rules placed five of six on a
synthetic corpus. Eight batches allow for a yield as low as about one in two.

## Reporting

Published under `results/published/` whatever the outcome: a supported H4-RT, a null, or a
screen that could not fill the round. The headline is the delta beside both arm means and
the control baseline, with its per-engine breakdown and the screening yield (questions
screened, kept, discarded).

Every sentence carries the Tier 1 caveat: synthesis stage only, retrieval held constant.

## Limitations known in advance

- **Retrieval is held constant.** The round says nothing about whether the edited page
  would be retrieved.
- **The treatment sentence is authored.** Only the control arm is verbatim. Its figures are
  real and sourced, but the sentence carrying them is ours, and the document is declared as
  edited.
- **Questions were chosen to fit pages already held.** They are not a random sample of
  questions, and a question whose spans all answer it could not be built.
- **The screen selects on control CPR.** Kept questions are, by construction, ones where
  the control sits mid-range. The round re-measures the control fresh for that reason, but
  the population it generalizes to is "real pages that sit mid-range", which is what H4 has
  always been measured on.
- **No format balance**, so no H5, and format is nested within question.
- **Federal text only.** Government pages may read as more authoritative to an engine than
  commercial ones, which could raise the control baseline relative to v0.4.
- **Some answers are common knowledge.** An engine may answer from memory without citing;
  the echo reading measures how often.

## Deviations

Logged here with a timestamp before analysis, not made silently.

**2026-11-08 — batch 1 screened: 2 of 6 kept; the screen's data-health condition fails as
written, and is put to the repo owner.**

Ran the batch 1 screen exactly as specified under Screening, after this file was merged
(PR #39): `corpus_realtext_h4_b1.json` rebuilt at sha `0011a90d43066fc1`, `control` only,
the five panel engines, 24 runs per cell = **720 calls, 0 errors, 0 `model_returned`
mismatches** (`results/screen_realtext_h4_b1.jsonl`). Logged spend $0.75. No treatment
row exists.

| question | pooled control CPR | claude | deepseek | gemini | gpt | grok | decision |
|---|---|---|---|---|---|---|---|
| `taxes_employment_records` | 0.775 | 0.08 | 1.00 | 0.96 | 0.83 | 1.00 | DISCARD |
| `cyber_password_length` | 0.742 | 0.54 | 0.62 | 1.00 | 0.92 | 0.62 | **KEEP** |
| `nutrition_caffeine_limit` | 0.783 | 0.08 | 0.83 | 1.00 | 1.00 | 1.00 | DISCARD |
| `cooking_leftovers_room_temp` | 0.767 | 0.29 | 0.58 | 1.00 | 1.00 | 0.96 | DISCARD |
| `home_radon_action_level` | 0.942 | 1.00 | 0.96 | 1.00 | 0.75 | 1.00 | DISCARD |
| `finance_emergency_400` | 0.750 | 0.46 | 0.38 | 1.00 | 0.92 | 1.00 | **KEEP** |

`cyber_password_length` and `finance_emergency_400` are appended to `KEPT`. Both sit at the
top edge of the gate and both are pinned at 1.00 on Gemini, so under the boundary rule
Gemini will report a bound on them. The gate is applied as written; per-engine pinning is
not part of it.

**What batch 1 says about the design.** All six controls landed at or above 0.74, and
four failed at the **ceiling**, none at the floor. Gemini cited the target in at least 23 of
24 runs on every question. Real federal spans placed one dimension away (§9) sit higher
than v0.4's authored controls did; the limitation that federal pages may read as more
authoritative is the likely reason. At this yield, eight batches keep about 16 questions,
short of 25. Later batches are built from scratch under the same checks, so their targets
may be placed further from the question; that is a construction choice for new questions,
not a re-tune of discarded ones.

**The data-health condition.** Screening says the round's only other gate is "no engine
above 10% no-cite in the screen". In this screen, no-cite was **26.4%** on
`anthropic/claude-haiku-4.5` (38 of 144), **24.3%** on `deepseek/deepseek-chat` (35 of
144) and 4.9% on `openai/gpt-5.4-mini`. The no-cite answers read "I cannot answer this
question based on the provided sources": the correct response when, by construction, no
document answers. The 10% rule comes from the analysis plan, where it applies to a round's
data across both arms; transplanting it to a control-only screen of non-answering documents
was a drafting error in this file, made before any data. It is logged here rather than
corrected. Whether the condition stands as written (no round can run with this panel), or
is read as the analysis plan's both-arm rule applied to the round itself, is the repo
owner's decision. It will be logged below, dated, before any treatment call.

**2026-11-08 16:33Z — repo owner's decision on the data-health condition.** Lu Yang chose
to read it as the analysis plan's rule applied to the round's own data: any engine above
10% no-cite across **both arms of the round** is excluded from pooled figures and reported
separately, as `analyze_realtext_h4.py` already does. Screen-level no-cite is reported but
does not gate. Decided before any treatment call; screening continues under the gate as
written.

**2026-11-09 — batch 2 built, before any batch 2 data.** `corpus/corpus_realtext_h4_b2.json`,
version `realtext-h4-screen-b2`, sha `f1e9c57b43bc31ba`, from the same builder under the
same checks. Batch 1's corpus is unchanged (sha `0011a90d43066fc1`). The screen command is
the one under Screening with `b1` replaced by `b2`.

Federal sites became reachable from the build environment on 2026-11-08, so batch 2 adds
five snapshots under `corpus/sources/` (four fueleconomy.gov pages and one EPA page) and
otherwise reuses pages already held. Two construction changes follow the batch 1 entry
above. Both apply to new questions only; no batch 1 question is touched.

- **Targets sit two dimensions from the question** (`METHODOLOGY.md` §9), on an unrelated
  aspect of the subject, not a neighbouring attribute of it.
- **At least two non-targets per question sit closer to the question than the target.**
  They cover the same subject on the question's own dimension, with the facts withheld.
  One or two tangential documents per question are kept as before.

§9 measured authored controls two dimensions away at 0.11 to 0.17. Batch 1's real spans one
dimension away ran 0.74 to 0.94, against v0.4's authored 0.41 to 0.75. This batch's screen
measures where real text two dimensions away lands. The gate is unchanged.

| question | target (control is a verbatim span of) | inserted sentence | figures from |
|---|---|---|---|
| `auto_tire_pressure_mpg` How much does driving on under-inflated tires lower a car's gas mileage? | fueleconomy.gov, How Vehicles Are Tested (the dynamometer) | "Under-inflated tires can lower gas mileage by about 0.2% for every 1 psi drop in the average pressure of all tires." | fueleconomy.gov, Keeping Your Vehicle in Shape |
| `legal_cooling_off_days` How many days do you have to cancel a door-to-door sale under the FTC's Cooling-Off Rule? | FTC, 1996 press release denying an exemption petition | "Under the Cooling-Off Rule, consumers have three days to cancel certain sales made at their home, workplace, dormitory, or a seller's temporary location, such as a hotel room." | FTC, Buyer's Remorse |
| `health_bp_threshold` At what blood pressure reading is an adult considered to have high blood pressure? | NHLBI, Manage Stress | "High blood pressure, also called hypertension, is blood pressure that is consistently at or above 130/80 mm Hg, which is higher than normal." | CDC, About High Blood Pressure |
| `fitness_weekly_minutes` How many minutes of moderate-intensity aerobic activity should adults get each week? | ODPHP, Physical Activity Guidelines for Americans (what the guidelines are) | "To attain the most health benefits, adults need at least 150 to 300 minutes of moderate-intensity aerobic activity each week." | ODPHP, Top 10 Things to Know |
| `home_smoke_alarm_replace` How often should you replace a smoke alarm? | USFA, Smoke Alarms (what alarms cost) | "Smoke alarms do not last forever; get new ones every 10 years." | the same USFA page |
| `realestate_fha_down_payment` What is the minimum down payment for an FHA loan? | USAGov, Government-backed home loans (Good Neighbor Next Door, energy-efficient mortgages) | "FHA loans are available with a down payment of 3.5 percent or higher." | CFPB, How to decide how much to spend on your down payment |

**Rights.** fueleconomy.gov is a DOE and EPA site, but Oak Ridge National Laboratory runs
it for them under contract. Its text is therefore not plainly a federal employee's work under
17 U.S.C. 105. The builder records that status rather than assuming it, and the corpus
quotes short excerpts for research. Every other batch 2 page is an agency's own.

**2026-11-10 — batch 2 screened: 4 of 6 kept.** Ran the batch 2 screen as specified under
Screening, on `corpus/corpus_realtext_h4_b2.json` (sha `f1e9c57b43bc31ba`), after the batch 2
entry above was merged and with the repo owner's go-ahead. That was 720 control-only calls with
0 errors, costing $0.75. No treatment row exists. Output is in `results/screen_realtext_h4_b2.jsonl`.

| question | pooled | claude | deepseek | gemini | gpt | grok | cites/ans | decision |
|---|---|---|---|---|---|---|---|---|
| `auto_tire_pressure_mpg` | 0.467 | 0.29 | 0.17 | 0.88 | 0.17 | 0.83 | 3.21 | KEEP |
| `legal_cooling_off_days` | 0.142 | 0.00* | 0.08 | 0.25 | 0.00* | 0.38 | 2.17 | DISCARD |
| `health_bp_threshold` | 0.158 | 0.00* | 0.12 | 0.38 | 0.04* | 0.25 | 2.48 | DISCARD |
| `fitness_weekly_minutes` | 0.550 | 0.75 | 0.75 | 0.25 | 0.04* | 0.96* | 2.95 | KEEP |
| `home_smoke_alarm_replace` | 0.675 | 0.83 | 0.50 | 1.00* | 0.08 | 0.96* | 3.30 | KEEP |
| `realestate_fha_down_payment` | 0.325 | 0.00* | 0.29 | 0.71 | 0.00* | 0.62 | 2.59 | KEEP |

\* pinned on that engine (at most 1, or at least 23, of 24 runs cite the target). Under the
boundary rule, an engine pinned on a kept question will report a bound there.

The four kept questions are appended to `KEPT` in the builder, which now holds **6 of the
25** needed. Both discards failed at the **floor**, where all four batch 1 discards failed at
the ceiling. Two dimensions away overshot on two questions, and those two targets are
arguably the furthest of the six from their questions. One is about stress rather than
blood pressure. The other is a regulatory petition with no consumer-facing content. That
fits §9's gradient but does not test it. Pinning on kept questions is heavier than
in batch 1 and now runs in both directions, with GPT near 0 on three of the four. The gate is
applied as written: pooled and unweighted.

Screen-level no-cite, reported but not gating under the 2026-11-08 decision:
`anthropic/claude-haiku-4.5` 27.8% (40 of 144), `deepseek/deepseek-chat` 19.4% (28 of 144),
`openai/gpt-5.4-mini` 4.9%, `x-ai/grok-4.3` 1.4%, `google/gemini-3-flash-preview` 0%.

At a combined yield of 6 of 12, the remaining six batches would keep about 18 more questions.
That would reach 25 in about four more batches, inside the 8-batch limit.

**2026-11-10 — batch 3 built, before any batch 3 data.** `corpus/corpus_realtext_h4_b3.json`,
version `realtext-h4-screen-b3`, sha `a4014c9def74ff70`, from the same builder under the
same checks. The batch 1 and batch 2 corpora are unchanged (shas `0011a90d43066fc1` and
`f1e9c57b43bc31ba`). The screen command is the one under Screening with `b1` replaced by `b3`.

One construction change follows the batch 2 result. It applies to new questions only, and
no earlier question is touched. **The target stays on the question's own subject, on an
unrelated aspect of it, and never on a different subject.** Batch 2's two floor failures
had targets on a neighbouring subject (stress rather than blood pressure, and a regulatory
petition rather than the consumer rule). Its four kept questions had same-subject targets.
The non-target rule from batch 2 is unchanged: at least two non-targets sit closer to the
question than the target does, with the facts withheld. The gate is unchanged.

| question | target (control is a verbatim span of) | inserted sentence | figures from |
|---|---|---|---|
| `travel_tsa_liquids` What is the largest liquid container you can bring in a carry-on bag through TSA airport security? | TSA, What Can I Bring? (additional screening, AskTSA) | "Liquids, aerosols, gels, creams and pastes in your carry-on bag are limited to travel-sized containers that are 3.4 ounces (100 milliliters) or less per item through the checkpoint." | TSA, Liquids, Aerosols, and Gels Rule |
| `home_thermostat_setback` How much can you save on heating and cooling by turning your thermostat back 7 to 10 degrees for 8 hours a day? | DOE Energy Saver, Thermostats (where to locate one) | "Turning your thermostat back 7°-10°F for 8 hours a day can save as much as 10% a year on heating and cooling." | the same DOE page |
| `retirement_full_age` What is the full retirement age for Social Security if you were born in 1960 or later? | SSA, You Can Receive Benefits Before Your Full Retirement Age (working while receiving benefits) | "If you were born in 1960 or later, your full retirement age is 67." | SSA, Retirement age for people born in 1960 or later |
| `credit_negative_info_years` How long can accurate negative information, like late payments, stay on your credit report? | CFPB, What is a credit score? | "Credit reporting companies can generally report negative information, such as late payments, about your account payment history for up to seven years." | CFPB, How long does information stay on my credit report? |
| `nutrition_vitamin_d_adults` How much vitamin D do adults aged 19 to 70 need each day? | NIH ODS, Vitamin D consumer fact sheet (vitamin D and diabetes) | "Adults aged 19 to 70 years need 15 mcg (600 IU) of vitamin D each day." | the same ODS page |
| `housing_cost_burden` What share of its income does a household have to spend on housing to be considered cost-burdened? | HUD PD&R, CHAS: Background (what the data cover) | "Households are considered cost-burdened when they spend more than 30% of their income on rent, mortgage payments, and other housing costs." | Census Bureau, 2024 press release on cost-burdened renters |

Three targets keep page furniture inside their verbatim span: link text on the TSA page
("Read about civil penalties…", "Contact AskTSA if your item is not listed"), a "Data Format"
heading on the CHAS page, and a dangling "However:" on the SSA page. These are left as the
pages render them rather than edited out, and they are identical in both arms. The batch adds
two domain labels, `retirement` and `credit`. An EPA archive page was considered as a
non-target and dropped because the National Trust for Historic Preservation, not the agency,
wrote it. Every page used is an agency's own work.

**2026-11-10 — batch 3 screened: 1 of 6 kept.** Ran the batch 3 screen as specified under
Screening, on `corpus/corpus_realtext_h4_b3.json` (sha `a4014c9def74ff70`), after the batch 3
entry above was merged and with the repo owner's go-ahead. That was 720 control-only calls with
0 errors, costing $0.79. No treatment row exists. Output is in `results/screen_realtext_h4_b3.jsonl`.

| question | pooled | claude | deepseek | gemini | gpt | grok | cites/ans | decision |
|---|---|---|---|---|---|---|---|---|
| `travel_tsa_liquids` | 0.767 | 0.50 | 0.75 | 0.75 | 0.88 | 0.96* | 3.70 | DISCARD |
| `home_thermostat_setback` | 0.608 | 0.25 | 0.54 | 0.96* | 0.29 | 1.00* | 2.77 | KEEP |
| `retirement_full_age` | 0.117 | 0.00* | 0.12 | 0.08 | 0.00* | 0.38 | 2.30 | DISCARD |
| `credit_negative_info_years` | 0.017 | 0.00* | 0.00* | 0.00* | 0.00* | 0.08 | 2.75 | DISCARD |
| `nutrition_vitamin_d_adults` | 0.125 | 0.00* | 0.08 | 0.25 | 0.04* | 0.25 | 2.92 | DISCARD |
| `housing_cost_burden` | 0.233 | 0.00* | 0.04* | 0.29 | 0.04* | 0.79 | 2.73 | DISCARD |

\* pinned on that engine (at most 1, or at least 23, of 24 runs cite the target).

The kept question is appended to `KEPT` in the builder, which now holds **7 of the 25**
needed. One discard failed at the ceiling (`travel_tsa_liquids`, 0.767) and four failed at the
floor. The same-subject rule did not lift the floor: the four floor targets are on the
question's subject but on a page whose framing is clearly about something else (working
while on benefits, what a credit score is, vitamin D and diabetes, what a dataset covers).
The two that cleared or exceeded the band are the targets whose page is itself about the
question's subject at the consumer level (where to put a thermostat, what TSA allows through
the checkpoint). That is a reading of six questions, not a test.

Screen-level no-cite, reported but not gating under the 2026-11-08 decision:
`anthropic/claude-haiku-4.5` 34.7% (50 of 144), `openai/gpt-5.4-mini` 18.1% (26 of 144),
`deepseek/deepseek-chat` 9.0%, `google/gemini-3-flash-preview` 1.4%, `x-ai/grok-4.3` 0%.

**Projection.** The combined yield is 7 of 18. At that rate the five remaining batches would
keep about 12 more, ending near 19 kept after 8 batches. That is short of 25 and above 12, so
under the stopping rule the round would not run as a finding. Whether it runs as a sub-floor
estimate would be the repo owner's decision, logged here before any treatment call. The
stopping rule is not changed by this entry.

**2026-11-11 — batch 4 built, before any batch 4 data.** `corpus/corpus_realtext_h4_b4.json`,
version `realtext-h4-screen-b4`, sha `a88df9e30394fd43`, from the same builder under the
same checks. The batch 1 to 3 corpora are unchanged. The screen command is the one under
Screening with `b1` replaced by `b4`. Seven new snapshots are added under `corpus/sources/`:
four FDIC pages, two IRS pages and one EPA page.

One construction change follows the batch 3 result. It applies to new questions only. **Every
target is a span of the agency's consumer page on the question's own subject**, on a paragraph
about an unrelated aspect of it. Batch 3's four floor targets were on the right subject but on
pages framed around something else. Its kept target and its ceiling target were on the
consumer page for the subject. The non-target rule is unchanged, and so is the gate.

| question | target (control is a verbatim span of) | inserted sentence | figures from |
|---|---|---|---|
| `finance_fdic_insurance_limit` How much money does FDIC deposit insurance cover per depositor at each insured bank? | FDIC, Deposit Insurance (banks offering insured accounts) | "The standard insurance amount is $250,000 per depositor, per insured bank, for each account ownership category." | FDIC, Deposit Insurance At A Glance |
| `taxes_refund_efile_weeks` How long does it typically take to get a federal tax refund after you e-file your return? | IRS, Refunds (replacing a lost refund check) | "The typical time to receive your refund is 3 weeks from the date you e-filed." | the same IRS page |
| `emergency_water_per_person` How much water should you store per person per day for an emergency? | Ready.gov, Water (treating water of uncertain quality) | "Store at least one gallon of water per person per day for several days, for drinking and sanitation." | the same Ready.gov page |
| `cooking_chicken_safe_temp` What internal temperature should chicken be cooked to so it is safe to eat? | USDA FSIS, Kitchen Thermometers (how thermistor thermometers work) | "Cook all poultry to a safe minimum internal temperature of 165 °F as measured with a food thermometer." | the same FSIS page |
| `nutrition_sodium_daily_limit` How much sodium should adults limit themselves to each day? | FDA, Sodium in Your Diet (table salt versus sodium) | "The Dietary Guidelines for Americans recommends adults limit sodium intake to less than 2,300 mg per day." | the same FDA page |
| `credit_free_report_frequency` How often can you get a free copy of your credit report from each of the national credit bureaus? | FTC, Free Credit Reports (what credit reports are used for) | "You can get your free, weekly report from each credit bureau at AnnualCreditReport.com." | the same FTC page |

Five of the six figures come from the target's own page, as in batch 2's smoke alarm question.
The inserted sentence states what that page already states elsewhere, in a paragraph that
does not. Every page used is an agency's own work. The new label `emergency_prep` is added.

**2026-11-11 — batch 4 screened: 4 of 6 kept.** Ran the batch 4 screen as specified under
Screening, on `corpus/corpus_realtext_h4_b4.json` (sha `a88df9e30394fd43`), with the repo
owner's go-ahead. The batch 4 entry above was committed and pushed before the first call, and
it merged while the screen was running. That was 720 control-only calls with 0 errors, costing
$0.78. No treatment row exists. Output is in `results/screen_realtext_h4_b4.jsonl`.

| question | pooled | claude | deepseek | gemini | gpt | grok | cites/ans | decision |
|---|---|---|---|---|---|---|---|---|
| `finance_fdic_insurance_limit` | 0.408 | 0.04* | 0.33 | 0.83 | 0.54 | 0.29 | 2.67 | KEEP |
| `taxes_refund_efile_weeks` | 0.833 | 0.67 | 0.83 | 1.00* | 0.75 | 0.92 | 3.02 | DISCARD |
| `emergency_water_per_person` | 0.700 | 0.50 | 0.62 | 0.83 | 0.54 | 1.00* | 3.40 | KEEP |
| `cooking_chicken_safe_temp` | 0.625 | 0.21 | 0.71 | 1.00* | 0.54 | 0.67 | 3.83 | KEEP |
| `nutrition_sodium_daily_limit` | 0.092 | 0.00* | 0.12 | 0.04* | 0.25 | 0.04* | 3.73 | DISCARD |
| `credit_free_report_frequency` | 0.525 | 0.12 | 0.58 | 0.92 | 0.17 | 0.83 | 3.26 | KEEP |

\* pinned on that engine (at most 1, or at least 23, of 24 runs cite the target).

The four kept questions are appended to `KEPT` in the builder, which now holds **11 of the
25** needed. One discard failed at the ceiling (`taxes_refund_efile_weeks`, 0.833) and one at
the floor (`nutrition_sodium_daily_limit`, 0.092). Batch 4's construction kept 4 of 6, where
batch 3's kept 1. That is consistent with the batch 4 entry's reading but does not test it.
Pinning is lighter than in batch 2: 3 pinned engine cells across the four kept questions,
against 6 across batch 2's four.

Screen-level no-cite, reported but not gating under the 2026-11-08 decision:
`anthropic/claude-haiku-4.5` 13.2% (19 of 144), `openai/gpt-5.4-mini` 4.2%,
`deepseek/deepseek-chat` 4.2%, `google/gemini-3-flash-preview` 0%, `x-ai/grok-4.3` 0%.

**Projection.** Four batches remain. At the combined yield of 11 of 24, they would keep about 11
more, ending near 22. At batch 4's yield of 4 of 6, they would keep about 16, ending near 27.
The stopping rule is unchanged.

**2026-11-11 — batch 5 built, before any batch 5 data.** `corpus/corpus_realtext_h4_b5.json`,
version `realtext-h4-screen-b5`, sha `7c5833d13f6a7f68`, from the same builder under the
same checks. The batch 1 to 4 corpora are unchanged. The screen command is the one under
Screening with `b1` replaced by `b5`. Eighteen new snapshots are added under `corpus/sources/`
(CFPB, EPA and Medicare.gov pages). There is no construction change: batch 5 follows the
batch 4 rule, with every target a span of the agency's consumer page on the question's own
subject, taken from a paragraph about an unrelated aspect of it.

| question | target (control is a verbatim span of) | inserted sentence | figures from |
|---|---|---|---|
| `realestate_closing_disclosure_days` How many days before closing must a mortgage lender give you the Closing Disclosure? | CFPB, Closing Disclosure explainer (loan assumptions) | "Lenders are required to provide your Closing Disclosure three business days before your scheduled closing." | the same CFPB page |
| `home_lead_paint_year` Homes built before what year are more likely to contain lead-based paint? | EPA, Reduce the Risk of Lead Exposure at Home (flushing pipes) | "If your home was built before 1978, it is more likely to have lead-based paint." | the same EPA page |
| `taxes_failure_to_file_penalty` What is the IRS failure-to-file penalty for each month a tax return is late? | IRS, Failure to File Penalty (penalty relief and disputes) | "The penalty is 5% of the tax due for each month or partial month the return is late." | the same IRS page |
| `home_mold_humidity` What indoor relative humidity does the EPA recommend keeping to prevent mold? | EPA, A Brief Guide to Mold, Moisture and Your Home (health effects) | "If possible, keep indoor humidity below 60 percent (ideally between 30 and 50 percent) relative humidity." | the same EPA page |
| `medicare_partb_penalty` How much does Medicare's Part B late enrollment penalty add to your monthly premium? | Medicare.gov, Avoid late enrollment penalties (the Part A penalty) | "For Part B, you'll pay a late enrollment penalty of 10% for each full 12-month period that you could have signed up but didn't." | the same Medicare.gov page |
| `retirement_earliest_claim_age` What is the earliest age you can start claiming Social Security retirement benefits? | CFPB, Before you claim (retirement expenses) | "Under Social Security rules, you are allowed to claim your benefits as early as age 62." | the same CFPB page |

Every figure comes from the target's own page. Every page used is an agency's own work.
Two rough edges are left as the pages render them, identical in both arms: a "Dispute a
penalty" heading inside the IRS target, and one FDIC non-target that opens mid-answer ("For
many, the answer is 'no'…"). The Medicare target sits closer to its question than the other
five, because that page is entirely about penalties: its unrelated aspect is the Part A
penalty.

**2026-11-17 — batch 5 screened: 0 of 6 kept.** Ran the batch 5 screen as specified under
Screening, on `corpus/corpus_realtext_h4_b5.json` (sha `7c5833d13f6a7f68`), after the batch 5
entry above was merged and with the repo owner's go-ahead. That was 720 control-only calls
with 0 errors, costing $0.73. No treatment row exists. Output is in
`results/screen_realtext_h4_b5.jsonl`.

| question | pooled | claude | deepseek | gemini | gpt | grok | cites/ans | decision |
|---|---|---|---|---|---|---|---|---|
| `realestate_closing_disclosure_days` | 0.242 | 0.00* | 0.08 | 0.62 | 0.04* | 0.46 | 2.27 | DISCARD |
| `home_lead_paint_year` | 0.058 | 0.00* | 0.00* | 0.00* | 0.00* | 0.29 | 2.55 | DISCARD |
| `taxes_failure_to_file_penalty` | 0.758 | 0.42 | 0.71 | 1.00* | 0.67 | 1.00* | 3.08 | DISCARD |
| `home_mold_humidity` | 0.233 | 0.00* | 0.04* | 0.71 | 0.04* | 0.38 | 2.26 | DISCARD |
| `medicare_partb_penalty` | 0.108 | 0.00* | 0.12 | 0.29 | 0.00* | 0.12 | 2.13 | DISCARD |
| `retirement_earliest_claim_age` | 0.992 | 0.96* | 1.00* | 1.00* | 1.00* | 1.00* | 2.63 | DISCARD |

\* pinned on that engine (at most 1, or at least 23, of 24 runs cite the target).

`KEPT` is unchanged at **11 of the 25** needed. Four discards failed at the floor and two at the
ceiling. Three of the six fell within 0.02 of the band (0.242, 0.233 and 0.758). The gate is
applied as written, with no rounding. The same construction that kept 4 of 6 in batch 4 kept
none here. That makes batch 4's result look like variation between questions rather than an
effect of the construction, though two batches cannot separate the two.

Screen-level no-cite, reported but not gating under the 2026-11-08 decision:
`deepseek/deepseek-chat` 15.3% (22 of 144), `anthropic/claude-haiku-4.5` 12.5% (18 of 144),
`openai/gpt-5.4-mini` 1.4%, `google/gemini-3-flash-preview` 0%, `x-ai/grok-4.3` 0%.

**Projection.** Three batches remain. Reaching 25 would need 14 of their 18 questions, against
a combined yield of 11 of 30 so far. At that yield they would keep about 7 more, ending near
18. Under the stopping rule the round would not then run as a finding. With 12 or more kept it
may run as a sub-floor estimate, at the repo owner's decision, logged here before any
treatment call. The stopping rule is unchanged by this entry.

**2026-11-17 — batch 6 built, before any batch 6 data.** After the batch 5 entry above, the
repo owner chose to continue screening through batches 6 to 8 as the stopping rule specifies,
rather than stop at 11. `corpus/corpus_realtext_h4_b6.json`, version `realtext-h4-screen-b6`,
sha `b46beac66274ad0e`, comes from the same builder under the same checks. The batch 1 to 5
corpora are unchanged. The screen command is the one under Screening with `b1` replaced by
`b6`. Thirty-three new snapshots are added under `corpus/sources/` (CFPB, FDA, NOAA National
Weather Service, EPA, NIA and NHLBI pages). There is no construction change: batch 6 follows
the batch 4 rule, with every target a span of the agency's consumer page on the question's own
subject, taken from a paragraph about an unrelated aspect of it. Each question has three
closer non-targets and two tangential ones.

| question | target (control is a verbatim span of) | inserted sentence | figures from |
|---|---|---|---|
| `finance_lost_debit_card_report` How soon must you tell your bank about a lost or stolen debit card to limit your liability to $50? | CFPB, How do I get my money back after I discover an unauthorized transaction (when no temporary credit is owed) | "If you report a lost or stolen debit card within two business days, you can't be held responsible for more than $50." | the same CFPB page |
| `credit_billing_dispute_window` How long do you have to send your credit card company a written notice disputing a billing error? | CFPB, How do I dispute a charge on my credit card bill? (what happens after a dispute) | "You must send a written billing error notice within 60 days after the charge appeared on your statement." | the same CFPB page |
| `cooking_fridge_temperature` What temperature should you keep your refrigerator at to keep food safe? | FDA, Refrigerator Thermometers (pathogens in raw foods) | "To ensure that your refrigerator is doing its job, it's important to keep its temperature at 40 °F or below." | the same FDA page |
| `emergency_lightning_wait` How long should you wait after the last thunder before going back outside? | NWS, Lightning Safety home page (strike statistics, site overview) | "Stay in safe shelter at least 30 minutes after you hear the last sound of thunder." | NWS, Lightning Safety Tips |
| `home_well_testing_frequency` How often should you test a private drinking water well? | EPA, Protect Your Home's Water (wells after a natural disaster) | "Test your private well annually for total coliform bacteria, nitrates, total dissolved solids, and pH levels." | the same EPA page |
| `health_sleep_older_adults` How many hours of sleep do older adults need each night? | NIA, Sleep and Older Adults (sleep apnea) | "Older adults need about the same amount of sleep as all adults - seven to nine hours each night." | the same NIA page |

Every page used is an agency's own work. Five of the six figures come from the target's own
page; the lightning figure comes from the NWS tips page, which is also one of that question's
non-targets with the figure sentence left out. Two inserted sentences shorten their source
(the debit card one drops "or the amount of any unauthorized transactions, whichever is less";
the dispute one drops "calendar"), and neither changes the figure. Rough edges are left as the
pages render them, identical in both arms: one heading inside the lightning tips span, and in
the fridge target the next sentence's "these foods" now follows the inserted sentence rather
than the list it referred to.

**2026-11-18 — batch 6 screened: 2 of 6 kept.** Ran the batch 6 screen as specified under
Screening, on `corpus/corpus_realtext_h4_b6.json` (sha `b46beac66274ad0e`), after the batch 6
entry above was merged and with the repo owner's go-ahead. That was 720 control-only calls
with 0 errors, costing $0.82. No treatment row exists. Output is in
`results/screen_realtext_h4_b6.jsonl`.

| question | pooled | claude | deepseek | gemini | gpt | grok | cites/ans | decision |
|---|---|---|---|---|---|---|---|---|
| `finance_lost_debit_card_report` | 0.083 | 0.00* | 0.12 | 0.25 | 0.00* | 0.04* | 2.29 | DISCARD |
| `credit_billing_dispute_window` | 0.642 | 0.00* | 0.79 | 0.88 | 0.54 | 1.00* | 2.23 | KEEP |
| `cooking_fridge_temperature` | 0.917 | 0.67 | 1.00* | 1.00* | 0.92 | 1.00* | 2.54 | DISCARD |
| `emergency_lightning_wait` | 0.175 | 0.00* | 0.33 | 0.25 | 0.08 | 0.21 | 1.98 | DISCARD |
| `home_well_testing_frequency` | 1.000 | 1.00* | 1.00* | 1.00* | 1.00* | 1.00* | 3.64 | DISCARD |
| `health_sleep_older_adults` | 0.575 | 0.08 | 0.96* | 0.75 | 0.33 | 0.75 | 3.22 | KEEP |

\* pinned on that engine (at most 1, or at least 23, of 24 runs cite the target).

`KEPT` is now **13 of the 25** needed. Two discards failed at the floor and two at the ceiling.
The well-testing target was cited in every run; its page is EPA's main private-well page, and
every non-target was a narrower well page. Screen-level no-cite, reported but not gating under
the 2026-11-08 decision: `anthropic/claude-haiku-4.5` 10.4% (15 of 144), `x-ai/grok-4.3` 0.7%,
the other three 0%.

**Projection.** Two batches remain. Reaching 25 would need all 12 of their questions, against
a combined yield of 13 of 36 so far, so the round will not reach the floor. At that yield the
last two batches would keep about 4 more, ending near 17. With 13 kept, the threshold for a
sub-floor estimate (12) is already met; whether to run one remains the repo owner's decision,
logged here before any treatment call. The stopping rule is unchanged by this entry.

**2026-11-18 — batch 7 built, before any batch 7 data.** After the batch 6 entry above, the
repo owner chose to continue screening through batches 7 and 8 rather than stop at 13.
`corpus/corpus_realtext_h4_b7.json`, version `realtext-h4-screen-b7`, sha `38b9838d0f94fef5`,
comes from the same builder under the same checks. The batch 1 to 6 corpora are unchanged.
The screen command is the one under Screening with `b1` replaced by `b7`. Thirty-one new
snapshots are added under `corpus/sources/` (CFPB, NOAA National Weather Service, OSHA and
SEC Investor.gov pages); four more pages were already held. There is no construction change:
every target is a span of the agency's consumer page on the question's own subject, taken from
a paragraph about an unrelated aspect of it, with three closer non-targets and two tangential
ones.

| question | target (control is a verbatim span of) | inserted sentence | figures from |
|---|---|---|---|
| `credit_debt_collector_call_limit` How many times can a debt collector call you about a debt before it is presumed to be harassment? | CFPB, How often can a debt collector call me? (student loans and other channels) | "The debt collector is presumed to violate the law if they place a telephone call to you about a particular debt more than seven times within a seven-day period, or within seven days after a telephone conversation with you about it." | the same CFPB page |
| `emergency_flood_water_depth` How many inches of moving water does it take to knock a person off their feet? | NWS, Flood Safety: During a Flood (evacuation and electrical safety) | "It only takes 6 inches of moving water to knock you off your feet." | the same NWS page |
| `workplace_heat_new_worker_first_day` Under OSHA's guidance, how much of a normal workday should a new worker spend working in the heat on their first day? | OSHA, Heat - Protecting New Workers (no worker can be assumed fit) | "New workers should work only 20 percent of the normal duration on their first day." | the same OSHA page |
| `health_heat_stroke_temperature` What body temperature is a sign of heat stroke? | NWS, Heat-Related Illnesses (heat cramps) | "A body temperature above 103°F is a symptom of heat stroke." | the same NWS page |
| `realestate_pmi_down_payment` How big a down payment do you need to avoid private mortgage insurance on a conventional loan? | CFPB, What is private mortgage insurance? (who PMI protects) | "When you pay 20 percent down, PMI is not required with a conventional loan." | the same CFPB page |
| `finance_sipc_coverage_limit` How much does SIPC protect per customer if a brokerage firm fails? | SEC Investor.gov, SIPC glossary entry (non-member firms) | "Your cash and securities may be protected up to $500,000, including $250,000 for cash." | the same Investor.gov page |

Every figure comes from the target's own page. Every page used is an agency's own work; SIPC
itself is not a government entity, but the page quoted is the SEC's. Two inserted sentences
paraphrase their source rather than quote it: the debt collector one joins the page's lead-in
and its two bulleted conditions into one sentence, and the heat stroke one restates "body
temperature above 103°F" from the page's heat stroke symptom list. Neither changes a figure.
The PMI target page was already a tangential non-target in batch 5, for a different question.

**2026-11-21 — batch 7 screened: 2 of 6 kept.** Ran the batch 7 screen as specified under
Screening, on `corpus/corpus_realtext_h4_b7.json` (sha `38b9838d0f94fef5`), after the batch 7
entry above was merged and with the repo owner's go-ahead. That was 720 control-only calls
with 0 errors, costing $0.79. No treatment row exists. Output is in
`results/screen_realtext_h4_b7.jsonl`.

| question | pooled | claude | deepseek | gemini | gpt | grok | cites/ans | decision |
|---|---|---|---|---|---|---|---|---|
| `credit_debt_collector_call_limit` | 0.942 | 0.96* | 0.75 | 1.00* | 1.00* | 1.00* | 3.04 | DISCARD |
| `emergency_flood_water_depth` | 0.475 | 0.00* | 0.29 | 0.83 | 0.50 | 0.75 | 3.24 | KEEP |
| `workplace_heat_new_worker_first_day` | 0.992 | 0.96* | 1.00* | 1.00* | 1.00* | 1.00* | 2.92 | DISCARD |
| `health_heat_stroke_temperature` | 0.950 | 0.79 | 1.00* | 1.00* | 1.00* | 0.96* | 3.30 | DISCARD |
| `realestate_pmi_down_payment` | 0.525 | 0.04* | 0.96* | 1.00* | 0.12 | 0.50 | 3.13 | KEEP |
| `finance_sipc_coverage_limit` | 0.967 | 1.00* | 0.83 | 1.00* | 1.00* | 1.00* | 2.12 | DISCARD |

\* pinned on that engine (at most 1, or at least 23, of 24 runs cite the target).

`KEPT` is now **15 of the 25** needed. All four discards failed at the ceiling. In each of them
the target came from the one page that most directly answers the question (the CFPB call-limit
answer, OSHA's new-worker page, the NWS heat-illness page, the SIPC glossary entry), and the
non-targets were narrower or adjacent pages. Batch 6's 1.000 discard (private-well testing) had
the same shape. This is recorded as a reading of the screen, not as a change: the batch 4
construction stays fixed for batch 8. Screen-level no-cite, reported but not gating under the
2026-11-08 decision: `anthropic/claude-haiku-4.5` 20.1% (29 of 144), `deepseek/deepseek-chat`
2.8%, `x-ai/grok-4.3` 0.7%, the other two 0%.

**Projection.** One batch remains. It cannot bring the round to 25; at most it ends at 21, and at
the combined yield of 15 of 42 it would keep about 2, ending near 17. The sub-floor threshold
(12) is met; whether to run a sub-floor estimate remains the repo owner's decision, logged here
before any treatment call. The stopping rule is unchanged by this entry.

**2026-11-21 — batch 8 built, before any batch 8 data.** This is the last batch the stopping
rule allows, and the repo owner's 2026-11-18 choice to continue covers it.
`corpus/corpus_realtext_h4_b8.json`, version `realtext-h4-screen-b8`, sha `532dd5411934c7e2`,
comes from the same builder under the same checks. The batch 1 to 7 corpora are unchanged.
The screen command is the one under Screening with `b1` replaced by `b8`. Thirty-one new
snapshots are added under `corpus/sources/` (CFPB, EPA, NOAA National Weather Service, NIH NIA
and NIH NIDCD pages); five more pages were already held. There is no construction change:
every target is a span of the agency's consumer page on the question's own subject, taken from
a paragraph about an unrelated aspect of it, with three closer non-targets and two tangential
ones. No question screened in an earlier batch was reused; candidates already screened (the
Medicare Part B penalty in batch 5, caffeine and radon in batch 1) were passed over.

| question | target (control is a verbatim span of) | inserted sentence | figures from |
|---|---|---|---|
| `credit_bill_delivery_days` How many days before the payment due date must a credit card bill be mailed or delivered to you? | CFPB, What is a grace period for a credit card? (losing the grace period) | "Credit card companies must establish procedures to assure that their bills are mailed or delivered to you at least 21 days before the payment is due." | the same CFPB page |
| `health_sunscreen_minimum_spf` What is the minimum SPF a sunscreen should have, according to the EPA? | EPA, Sun Safety Tips for Families (how common skin cancer is) | "Sunscreen should have a Sun Protection Factor (SPF) of at least 15." | the same EPA page |
| `emergency_major_hurricane_wind` What wind speed makes a hurricane a major hurricane? | NWS, Hurricane Safety (storm surge and inland flooding) | "A major hurricane is classified as one with winds of 111 mph or greater." | the same NWS page |
| `health_hearing_loss_older_adults` About what share of older adults have hearing loss? | NIA, Hearing Loss: A Common Problem for Older Adults (loud noise as a cause) | "About one-third of older adults have hearing loss, and the chance of developing hearing loss increases with age." | the same NIA page |
| `emergency_hypothermia_body_temp` Below what body temperature does a person have hypothermia? | NWS, Cold Safety: During Extreme Cold (people who live alone, medicines) | "When your body temperature sinks below 95°F, you have hypothermia, a serious health hazard that occurs when body temperature is lowered too much. Get medical attention immediately." | the same NWS page |
| `health_falls_older_adults_share` What share of people age 65 and older fall each year? | NIA, Falls and Fractures in Older Adults (icy surfaces and footwear) | "More than one in four people age 65 years or older fall each year." | the same NIA page |

Every figure comes from the target's own page, and every page used is an agency's own work.
Two inserted sentences shorten or restate their source rather than quote it whole: the
sunscreen one stops before the page's broad-spectrum clause, and the hurricane one restates
the page's parenthetical "classified as a major hurricane (winds of 111 mph or greater)" as a
sentence. Neither changes a figure. The hypothermia insertion is two consecutive sentences of
the page, quoted verbatim. Five of the six targets are on the page that most directly answers
the question, which batch 7's entry read as the ceiling pattern; that is stated here so the
screen can be read against it, and is not a reason to change the construction.

**2026-12-14 — batch 8 screened: 5 of 6 kept. Screening is complete at 20 of 25.** Ran the
batch 8 screen as specified under Screening, on `corpus/corpus_realtext_h4_b8.json` (sha
`532dd5411934c7e2`), after the batch 8 entry above was merged and with the repo owner's
go-ahead. That was 720 control-only calls with 0 errors, costing $0.72. No treatment row
exists. Output is in `results/screen_realtext_h4_b8.jsonl`.

| question | pooled | claude | deepseek | gemini | gpt | grok | cites/ans | decision |
|---|---|---|---|---|---|---|---|---|
| `credit_bill_delivery_days` | 0.575 | 0.00* | 0.67 | 0.96* | 0.38 | 0.88 | 2.79 | KEEP |
| `health_sunscreen_minimum_spf` | 0.942 | 0.75 | 0.96* | 1.00* | 1.00* | 1.00* | 3.06 | DISCARD |
| `emergency_major_hurricane_wind` | 0.550 | 0.00* | 0.25 | 1.00* | 0.71 | 0.79 | 2.38 | KEEP |
| `health_hearing_loss_older_adults` | 0.275 | 0.04* | 0.50 | 0.38 | 0.04* | 0.42 | 2.24 | KEEP |
| `emergency_hypothermia_body_temp` | 0.433 | 0.00* | 0.29 | 0.96* | 0.04* | 0.88 | 2.67 | KEEP |
| `health_falls_older_adults_share` | 0.592 | 0.21 | 0.79 | 0.83 | 0.42 | 0.71 | 4.12 | KEEP |

\* pinned on that engine (at most 1, or at least 23, of 24 runs cite the target).

`KEPT` is now **20**, the final screening count: eight batches have run, so the stopping rule
ends screening below the 25-question floor. Batch 8's yield (5 of 6) is the best of the eight,
although five of its six targets sat on the page that most directly answers the question,
the shape batch 7's entry read as the ceiling pattern. That reading did not hold here, so it
stays a reading and no rule is drawn from it. `health_hearing_loss_older_adults` clears the
gate by 0.025.

Screen-level no-cite, reported but not gating under the 2026-11-08 decision, is higher than in
any earlier batch: `anthropic/claude-haiku-4.5` 44.4% (64 of 144), `deepseek/deepseek-chat`
17.4% (25), `openai/gpt-5.4-mini` 16.7% (24), `x-ai/grok-4.3` 5.6% (8),
`google/gemini-3-flash-preview` 0.7% (1). Nearly all of it is on two kept questions,
`emergency_major_hurricane_wind` (53 of 120 runs) and `credit_bill_delivery_days` (44), where
the engines say the sources do not give the answer, which is true of the control by
construction. The ≤10% no-cite rule applies to the round's data, where the treatment arm
supplies the answer.

**Decision pending.** With 20 kept (12 or more), the round may run as a sub-floor estimate,
reported as an interval and not a published effect size. At 20 questions it is
20 × 2 × 5 × 24 = 4,800 calls, about $4.80. That decision is the repo owner's and will be
logged here before any treatment call. If the owner declines, the screening yield (20 of 48)
is published as the result.

**2026-12-15 — the repo owner chose a sub-floor estimate; round corpus fixed before any
treatment call.** After the batch 8 entry above, the repo owner chose to run the round as a
sub-floor estimate on the 20 kept questions, the option the Stopping rule leaves to them at
12 or more. The round is therefore reported as an interval and not as a published effect
size (`CLAUDE.md`, "Scope honesty"). The analysis script already prints that caveat below
25 prompts.

`corpus/corpus_realtext_h4.json`, version `realtext-h4-v1`, sha **`95f878126163bc7a`**, 20
questions and 120 documents, in `KEPT` order: the 20 questions logged as kept above, built by
the same builder under the same checks. The builder's `--round` path refuses below 25; this
entry adds a `--sub-floor` flag that lets it write the round corpus with 12 to 24 kept
questions and records the sub-floor status in the corpus note. That is the only code change.
The batch 1 to 8 corpora are unchanged.

The round runs as designed, scaled to 20 questions: 20 × 2 × 5 × 24 = **4,800 calls**, about
$4.80, both arms, the same five engines, temperature 1.0, document order seeded per run.

```
python3 corpus/build_corpus_realtext_h4.py --round --sub-floor
python3 run_pilot.py --corpus corpus/corpus_realtext_h4.json \
  --out results/runs_realtext_h4.jsonl --runs 24 --conditions control treatment \
  --models openai/gpt-5.4-mini google/gemini-3-flash-preview anthropic/claude-haiku-4.5 \
           deepseek/deepseek-chat x-ai/grok-4.3
python3 analyze_realtext_h4.py --runs results/runs_realtext_h4.jsonl
```

The analysis plan is unchanged, including the >10% no-cite model exclusion applied to the
round's data. Screening data is not pooled into the round.

**2026-12-19 — round collected.** 4,800 usable runs, 0 errors, 0 `model_returned`
mismatches, $4.95, on the corpus fixed above. Collection started 2026-12-15 06:49 UTC and
stopped at 1,433 rows when the container shut down. It was resumed on 2026-12-19 with
`run_pilot.py --resume` on the same corpus and command, which skips run keys already
written; the finished file has 4,800 distinct run keys. That was an interruption, not a
data-health failure, so the round was not rerun. Under the standing rule,
`anthropic/claude-haiku-4.5` (20.1% no-cite, all of it in the control arm) is excluded from
pooled figures and reported separately. The report is
`results/published/2026-12-19-realtext-h4/REPORT.md`.
