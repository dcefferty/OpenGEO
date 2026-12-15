#!/usr/bin/env python3
"""
OpenGEO -- real-text H4 replication corpus (design note
`results/probes/2026-09-23-realtext-h4-design.md`; pre-registration
`preregistrations/2026-11-realtext-h4.md`).

H4 -- stating the specific answer raises citation -- has replicated twice (+0.482 on
v0.3, +0.493 on v0.4), both times on documents this project wrote. This corpus asks
whether the same contrast holds when nobody associated with the project wrote the
page: every document is a **verbatim** span of a US federal page, and the only
authored words in the corpus are the one sentence per question that carries the
answer in the treatment arm.

## Structure

Six documents per question, 50-110 words each, matching v0.3/v0.4:

  target, control     a verbatim span of a real page that is topically adjacent but
                      answers none of the question's facts
  target, treatment   the same span with ONE of its sentences replaced by an authored
                      sentence stating the answer. Every figure in that sentence is
                      taken from a named federal page, quoted verbatim below
  five non-targets    verbatim spans of five further pages, byte-identical across arms

Formats are whatever register each page is (reference, docs, news, blog). The design
note's amendment 1 dropped v0.4's one-of-each-format structure: federal agencies do not
publish product listings or forum threads, so this round cannot speak to H5.

## Batches and the screen

Questions are built in batches and screened on the **control arm only** before the
round: a question is kept if its target's control CPR, pooled unweighted across the
five engines, lies in [0.25, 0.75] (pre-registration, "Screening"). Batch corpora carry
both arms, so the treatment text is fixed before any control-arm data exists. The round
corpus is assembled from the kept questions only, with byte-identical documents:

    python3 corpus/build_corpus_realtext_h4.py              # every batch corpus
    python3 corpus/build_corpus_realtext_h4.py --round      # the round corpus, from KEPT

## Every document comes from the committed snapshots

The design note's first sourcing pass lost nine of twenty URLs to agency blocks and an
Internet Archive outage. Batch 1 avoids the problem by drawing only on pages already
snapshotted under `corpus/sources/` for item 11 and the probes. Choosing new questions
for pages already held is the reverse of item 11, which chose pages for its questions:
those pages were sourced because they *answer*, and the spans here are chosen from the
parts of them that do not.

## Checks -- the build refuses to write the corpus unless all pass

  verbatim        every control text and non-target is a contiguous run of its
                  snapshot (sources.verbatim), sliced by anchors, never retyped
  one edit        treatment == control with exactly one declared sentence replaced,
                  that sentence occurring once in the control
  length          50-110 words per document; treatment within +/-3 words of control
                  (METHODOLOGY.md section 9)
  figures sourced every figure source passage is verbatim in its snapshot, and every
                  number in the inserted sentence appears in those passages
  no answer       the question's answer pattern matches nothing in the control arm --
                  no non-target, no control target -- and does match the treatment
  no markers      no bracketed reference markers (sources.span refuses them)
  distinct pages  the six documents of a question come from six different pages
"""
import argparse
import hashlib
import json
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).parent
sys.path.insert(0, str(HERE))
import sources as S  # noqa: E402

MIN_WORDS, MAX_WORDS, LENGTH_TOL = 50, 110, 3

# fueleconomy.gov is run for DOE and EPA by a contractor lab, so unlike the other pages
# its text is not plainly a federal employee's work. Recorded as such, not assumed.
FUELECONOMY_RIGHTS = ("US federal website (DOE and EPA), administered for them by Oak Ridge "
                      "National Laboratory; 17 U.S.C. 105 status of contractor-written text "
                      "not confirmed. Short excerpt quoted for research")

# Metadata for pages no earlier corpus used. Every other page's agency, title, rights and
# format are reused from the corpus that first carried it (see `known_sources`).
NEW_SOURCES = {
    "https://www.irs.gov/businesses/small-businesses-self-employed/irs-audits": {
        "agency": "IRS", "title": "IRS audits", "format": "docs",
        "rights": "US federal work (IRS), 17 U.S.C. 105"},
    "https://www.fda.gov/consumers/consumer-updates/spilling-beans-how-much-caffeine-too-much": {
        "agency": "FDA", "title": "Spilling the Beans: How Much Caffeine is Too Much?",
        "format": "news", "rights": "US federal work (FDA), 17 U.S.C. 105"},
    # batch 2 (fetched 2026-11-09, after .gov hosts were allowlisted)
    "https://www.fueleconomy.gov/feg/how_tested.shtml": {
        "agency": "DOE/EPA (fueleconomy.gov)", "title": "How Vehicles Are Tested",
        "format": "docs", "rights": FUELECONOMY_RIGHTS},
    "https://www.fueleconomy.gov/feg/maintain.jsp": {
        "agency": "DOE/EPA (fueleconomy.gov)",
        "title": "Gas Mileage Tips - Keeping Your Vehicle in Shape",
        "format": "docs", "rights": FUELECONOMY_RIGHTS},
    "https://www.fueleconomy.gov/feg/coldweather.shtml": {
        "agency": "DOE/EPA (fueleconomy.gov)", "title": "Fuel Economy in Cold Weather",
        "format": "docs", "rights": FUELECONOMY_RIGHTS},
    "https://www.fueleconomy.gov/feg/hotweather.shtml": {
        "agency": "DOE/EPA (fueleconomy.gov)", "title": "Fuel Economy in Hot Weather",
        "format": "docs", "rights": FUELECONOMY_RIGHTS},
    "https://www.fueleconomy.gov/feg/info.shtml": {
        "agency": "DOE/EPA (fueleconomy.gov)", "title": "Frequently Asked Questions",
        "format": "reference", "rights": FUELECONOMY_RIGHTS},
    "https://www.epa.gov/greenvehicles/fuel-economy-and-ev-range-testing": {
        "agency": "EPA", "title": "Fuel Economy and EV Range Testing", "format": "docs",
        "rights": "US federal work (EPA), 17 U.S.C. 105"},
    "https://odphp.health.gov/our-work/nutrition-physical-activity/physical-activity-guidelines": {
        "agency": "HHS ODPHP", "title": "Physical Activity Guidelines for Americans",
        "format": "docs", "rights": "US federal work (HHS), 17 U.S.C. 105"},
    "https://odphp.health.gov/our-work/nutrition-physical-activity/physical-activity-guidelines/current-guidelines/top-10-things-know": {
        "agency": "HHS ODPHP",
        "title": "Top 10 Things to Know About the Second Edition of the Physical Activity "
                 "Guidelines for Americans",
        "format": "reference", "rights": "US federal work (HHS), 17 U.S.C. 105"},
    "https://www.nia.nih.gov/health/exercise-and-physical-activity/four-types-exercise-can-improve-your-health-and-physical": {
        "agency": "NIH NIA",
        "title": "Three Types of Exercise Can Improve Your Health and Physical Ability",
        "format": "docs", "rights": "US federal work (NIH), 17 U.S.C. 105"},
    "https://odphp.health.gov/myhealthfinder/health-conditions/diabetes/watch-your-weight": {
        "agency": "HHS ODPHP (MyHealthfinder)", "title": "Aim for a Healthy Weight",
        "format": "docs", "rights": "US federal work (HHS), 17 U.S.C. 105"},
    # batch 3 (2026-11-10)
    "https://www.tsa.gov/travel/security-screening/whatcanibring/all": {
        "agency": "TSA", "title": "What Can I Bring?", "format": "reference", "rights": "US federal work (TSA), 17 U.S.C. 105"},
    "https://www.tsa.gov/travel/security-screening/liquids-aerosols-gels-rule": {
        "agency": "TSA", "title": "Liquids, Aerosols, and Gels Rule", "format": "docs", "rights": "US federal work (TSA), 17 U.S.C. 105"},
    "https://www.tsa.gov/travel/security-screening/whatcanibring/items/baby-formula": {
        "agency": "TSA", "title": "Baby Formula", "format": "reference", "rights": "US federal work (TSA), 17 U.S.C. 105"},
    "https://www.tsa.gov/travel/security-screening/whatcanibring/items/juice-babies": {
        "agency": "TSA", "title": "Juice for Babies", "format": "reference", "rights": "US federal work (TSA), 17 U.S.C. 105"},
    "https://www.tsa.gov/travel/frequently-asked-questions/breast-milk-formula-and-juice-exempt-3-1-1-liquids-rule": {
        "agency": "TSA",
        "title": "Is Breast Milk, Formula and Juice exempt from the 3-1-1 liquids rule?",
        "format": "reference", "rights": "US federal work (TSA), 17 U.S.C. 105"},
    "https://www.tsa.gov/travel/frequently-asked-questions": {
        "agency": "TSA", "title": "Frequently Asked Questions", "format": "reference", "rights": "US federal work (TSA), 17 U.S.C. 105"},
    "https://www.energy.gov/energysaver/thermostats": {
        "agency": "DOE", "title": "Thermostats", "format": "docs",
        "rights": "US federal work (DOE), 17 U.S.C. 105"},
    "https://www.ssa.gov/benefits/retirement/": {
        "agency": "SSA", "title": "Retirement Benefits", "format": "docs",
        "rights": "US federal work (SSA), 17 U.S.C. 105"},
    "https://www.fda.gov/regulatory-information/search-fda-guidance-documents/small-entity-compliance-guide-health-claims-calcium-and-osteoporosis-and-calcium-vitamin-d-and": {
        "agency": "FDA",
        "title": "Small Entity Compliance Guide: Health Claims on Calcium and Osteoporosis; "
                 "and Calcium, Vitamin D, and Osteoporosis",
        "format": "docs", "rights": "US federal work (FDA), 17 U.S.C. 105"},
    "https://www.nhlbi.nih.gov/health/heart-healthy-living": {
        "agency": "NIH NHLBI", "title": "Heart-Healthy Living", "format": "docs",
        "rights": "US federal work (NIH), 17 U.S.C. 105"},
    "https://www.usa.gov/government-home-loans": {
        "agency": "GSA (USAGov)",
        "title": "Government-backed home loans and mortgage assistance",
        "format": "reference", "rights": "US federal work (GSA), 17 U.S.C. 105"},
    "https://www.consumerfinance.gov/archive/blog/7-factors-determine-your-mortgage-interest-rate/": {
        "agency": "CFPB", "title": "Seven factors that determine your mortgage interest rate",
        "format": "blog", "rights": "US federal work (CFPB), 17 U.S.C. 105"},
    # batch 4 (2026-11-11)
    "https://www.fdic.gov/deposit-insurance": {
        "agency": "FDIC", "title": "Deposit Insurance", "format": "docs",
        "rights": "US federal work (FDIC), 17 U.S.C. 105"},
    "https://www.fdic.gov/resources/deposit-insurance/understanding-deposit-insurance": {
        "agency": "FDIC", "title": "Understanding Deposit Insurance", "format": "docs",
        "rights": "US federal work (FDIC), 17 U.S.C. 105"},
    "https://www.fdic.gov/resources/deposit-insurance/brochures/deposits-at-a-glance": {
        "agency": "FDIC", "title": "Deposit Insurance At A Glance", "format": "reference",
        "rights": "US federal work (FDIC), 17 U.S.C. 105"},
    "https://www.fdic.gov/resources/deposit-insurance/faq": {
        "agency": "FDIC", "title": "Deposit Insurance FAQs", "format": "reference",
        "rights": "US federal work (FDIC), 17 U.S.C. 105"},
    "https://www.irs.gov/refunds": {
        "agency": "IRS", "title": "Refunds", "format": "reference",
        "rights": "US federal work (IRS), 17 U.S.C. 105"},
    "https://www.irs.gov/refunds/get-your-refund-faster-tell-irs-to-direct-deposit-your-refund-to-one-two-or-three-accounts": {
        "agency": "IRS",
        "title": "Get your refund faster: Tell IRS to direct deposit your refund to one, two, "
                 "or three accounts",
        "format": "docs", "rights": "US federal work (IRS), 17 U.S.C. 105"},
    "https://www.ready.gov/water": {
        "agency": "FEMA Ready.gov", "title": "Water", "format": "docs",
        "rights": "US federal work (FEMA), 17 U.S.C. 105"},
    "https://www.ready.gov/kit": {
        "agency": "FEMA Ready.gov", "title": "Build A Kit", "format": "docs",
        "rights": "US federal work (FEMA), 17 U.S.C. 105"},
    "https://www.ready.gov/pets": {
        "agency": "FEMA Ready.gov", "title": "Prepare Your Pets for Disasters", "format": "docs",
        "rights": "US federal work (FEMA), 17 U.S.C. 105"},
    "https://www.ready.gov/food": {
        "agency": "FEMA Ready.gov", "title": "Food", "format": "docs",
        "rights": "US federal work (FEMA), 17 U.S.C. 105"},
    "https://www.epa.gov/ground-water-and-drinking-water/emergency-disinfection-drinking-water": {
        "agency": "EPA", "title": "Emergency Disinfection of Drinking Water", "format": "docs",
        "rights": "US federal work (EPA), 17 U.S.C. 105"},
    # batch 5 (2026-11-11)
    "https://www.consumerfinance.gov/owning-a-home/closing-disclosure/": {
        "agency": "CFPB", "title": "Closing disclosure explainer", "format": "docs",
        "rights": "US federal work (CFPB), 17 U.S.C. 105"},
    "https://www.consumerfinance.gov/ask-cfpb/what-is-a-closing-disclosure-en-1983/": {
        "agency": "CFPB", "title": "What is a Closing Disclosure?", "format": "reference",
        "rights": "US federal work (CFPB), 17 U.S.C. 105"},
    "https://www.consumerfinance.gov/owning-a-home/loan-estimate/": {
        "agency": "CFPB", "title": "Loan estimate explainer", "format": "docs",
        "rights": "US federal work (CFPB), 17 U.S.C. 105"},
    "https://www.consumerfinance.gov/ask-cfpb/what-is-a-loan-estimate-en-1995/": {
        "agency": "CFPB", "title": "What is a Loan Estimate?", "format": "reference",
        "rights": "US federal work (CFPB), 17 U.S.C. 105"},
    "https://www.consumerfinance.gov/ask-cfpb/what-are-closing-costs-en-1845/": {
        "agency": "CFPB", "title": "What fees or charges are paid when closing on a mortgage and who pays them?", "format": "reference",
        "rights": "US federal work (CFPB), 17 U.S.C. 105"},
    "https://www.epa.gov/lead/protect-your-family-exposures-lead": {
        "agency": "EPA", "title": "Reduce the Risk of Lead Exposure at Home", "format": "docs",
        "rights": "US federal work (EPA), 17 U.S.C. 105"},
    "https://www.epa.gov/lead/learn-about-lead": {
        "agency": "EPA", "title": "Learn About Lead", "format": "docs",
        "rights": "US federal work (EPA), 17 U.S.C. 105"},
    "https://www.epa.gov/lead/lead-renovation-repair-and-painting-program-rules": {
        "agency": "EPA", "title": "Lead Renovation, Repair and Painting Program Rules", "format": "reference",
        "rights": "US federal work (EPA), 17 U.S.C. 105"},
    "https://www.epa.gov/lead/real-estate-disclosure": {
        "agency": "EPA", "title": "Real Estate Disclosures about Potential Lead Hazards", "format": "reference",
        "rights": "US federal work (EPA), 17 U.S.C. 105"},
    "https://www.epa.gov/ground-water-and-drinking-water/basic-information-about-lead-drinking-water": {
        "agency": "EPA", "title": "Basic Information about Lead in Drinking Water", "format": "docs",
        "rights": "US federal work (EPA), 17 U.S.C. 105"},
    "https://www.epa.gov/mold/brief-guide-mold-moisture-and-your-home": {
        "agency": "EPA", "title": "A Brief Guide to Mold, Moisture and Your Home", "format": "docs",
        "rights": "US federal work (EPA), 17 U.S.C. 105"},
    "https://www.epa.gov/mold/mold-cleanup-your-home": {
        "agency": "EPA", "title": "Mold Cleanup in Your Home", "format": "docs",
        "rights": "US federal work (EPA), 17 U.S.C. 105"},
    "https://www.epa.gov/mold/mold-course-chapter-2": {
        "agency": "EPA", "title": "Mold Course Chapter 2", "format": "docs",
        "rights": "US federal work (EPA), 17 U.S.C. 105"},
    "https://www.epa.gov/mold/what-are-basic-mold-cleanup-steps": {
        "agency": "EPA", "title": "What are the basic mold cleanup steps?", "format": "reference",
        "rights": "US federal work (EPA), 17 U.S.C. 105"},
    "https://www.medicare.gov/basics/costs/medicare-costs/avoid-penalties": {
        "agency": "CMS (Medicare.gov)", "title": "Avoid late enrollment penalties", "format": "docs",
        "rights": "US federal work (CMS), 17 U.S.C. 105"},
    "https://www.medicare.gov/basics/get-started-with-medicare/sign-up/when-can-i-sign-up-for-medicare": {
        "agency": "CMS (Medicare.gov)", "title": "When can I sign up for Medicare?", "format": "docs",
        "rights": "US federal work (CMS), 17 U.S.C. 105"},
    "https://www.medicare.gov/basics/get-started-with-medicare/sign-up/when-does-medicare-coverage-start": {
        "agency": "CMS (Medicare.gov)", "title": "When does Medicare coverage start?", "format": "docs",
        "rights": "US federal work (CMS), 17 U.S.C. 105"},
    "https://www.medicare.gov/what-medicare-covers/your-medicare-coverage-choices/whats-medicare": {
        "agency": "CMS (Medicare.gov)", "title": "Parts of Medicare", "format": "docs",
        "rights": "US federal work (CMS), 17 U.S.C. 105"},
    # batch 6 (2026-11-17)
    "https://www.consumerfinance.gov/ask-cfpb/how-do-i-get-my-money-back-after-i-discover-an-unauthorized-transaction-or-money-missing-from-my-bank-account-en-1017/": {
        "agency": "CFPB", "title": "How do I get my money back after I discover an unauthorized transaction or money missing from my bank account?", "format": "reference",
        "rights": "US federal work (CFPB), 17 U.S.C. 105"},
    "https://www.consumerfinance.gov/ask-cfpb/am-i-responsible-for-unauthorized-charges-if-my-credit-cards-are-lost-or-stolen-en-29/": {
        "agency": "CFPB", "title": "Am I responsible for unauthorized charges if my credit cards are lost or stolen?", "format": "reference",
        "rights": "US federal work (CFPB), 17 U.S.C. 105"},
    "https://www.consumerfinance.gov/ask-cfpb/what-should-i-do-if-my-government-benefit-card-or-payroll-card-is-lost-or-stolen-or-if-i-discover-unauthorized-charges-en-405/": {
        "agency": "CFPB", "title": "What should I do if my prepaid card or PIN is lost or stolen or I see unauthorized charges?", "format": "reference",
        "rights": "US federal work (CFPB), 17 U.S.C. 105"},
    "https://www.consumerfinance.gov/ask-cfpb/what-is-an-unauthorized-use-of-a-credit-card-en-26/": {
        "agency": "CFPB", "title": "What is an unauthorized use of a credit card?", "format": "reference",
        "rights": "US federal work (CFPB), 17 U.S.C. 105"},
    "https://www.consumerfinance.gov/ask-cfpb/how-are-prepaid-cards-debit-cards-and-credit-cards-different-en-433/": {
        "agency": "CFPB", "title": "How are prepaid cards, debit cards, and credit cards different?", "format": "reference",
        "rights": "US federal work (CFPB), 17 U.S.C. 105"},
    "https://www.consumerfinance.gov/ask-cfpb/how-can-i-avoid-debit-card-overdrafts-en-1053/": {
        "agency": "CFPB", "title": "How can I avoid debit card overdrafts?", "format": "reference",
        "rights": "US federal work (CFPB), 17 U.S.C. 105"},
    "https://www.consumerfinance.gov/ask-cfpb/how-do-i-dispute-a-charge-on-my-credit-card-bill-en-61/": {
        "agency": "CFPB", "title": "How do I dispute a charge on my credit card bill?", "format": "reference",
        "rights": "US federal work (CFPB), 17 U.S.C. 105"},
    "https://www.consumerfinance.gov/ask-cfpb/how-can-i-get-a-refund-on-a-product-or-service-i-purchased-with-my-credit-card-en-1969/": {
        "agency": "CFPB", "title": "How can I get a refund on a product or service I purchased with my credit card?", "format": "reference",
        "rights": "US federal work (CFPB), 17 U.S.C. 105"},
    "https://www.consumerfinance.gov/ask-cfpb/can-they-charge-me-interest-on-a-charge-i-told-them-i-did-not-make-en-63/": {
        "agency": "CFPB", "title": "Can they charge me interest on a charge I told them I did not make?", "format": "reference",
        "rights": "US federal work (CFPB), 17 U.S.C. 105"},
    "https://www.consumerfinance.gov/ask-cfpb/when-i-went-to-use-my-credit-card-the-store-told-me-the-charge-was-not-147authorized148-what-does-that-mean-what-can-i-do-en-32/": {
        "agency": "CFPB", "title": "When I went to use my credit card the store told me the charge was not authorized. What does that mean?", "format": "reference",
        "rights": "US federal work (CFPB), 17 U.S.C. 105"},
    "https://www.consumerfinance.gov/ask-cfpb/can-my-credit-card-company-change-the-terms-of-my-account-en-70/": {
        "agency": "CFPB", "title": "Can my credit card company change the terms of my account?", "format": "reference",
        "rights": "US federal work (CFPB), 17 U.S.C. 105"},
    "https://www.consumerfinance.gov/ask-cfpb/how-does-my-credit-card-company-calculate-the-amount-of-interest-i-owe-en-51/": {
        "agency": "CFPB", "title": "How does my credit card company calculate the amount of interest I owe?", "format": "reference",
        "rights": "US federal work (CFPB), 17 U.S.C. 105"},
    "https://www.fda.gov/food/buy-store-serve-safe-food/refrigerator-thermometers-cold-facts-about-food-safety": {
        "agency": "FDA", "title": "Refrigerator Thermometers - Cold Facts about Food Safety", "format": "docs",
        "rights": "US federal work (FDA), 17 U.S.C. 105"},
    "https://www.fda.gov/consumers/consumer-updates/are-you-storing-food-safely": {
        "agency": "FDA", "title": "Are You Storing Food Safely?", "format": "news",
        "rights": "US federal work (FDA), 17 U.S.C. 105"},
    "https://www.fda.gov/food/buy-store-serve-safe-food/what-you-need-know-about-egg-safety": {
        "agency": "FDA", "title": "What You Need to Know About Egg Safety", "format": "docs",
        "rights": "US federal work (FDA), 17 U.S.C. 105"},
    "https://www.fda.gov/food/buy-store-serve-safe-food/selecting-and-serving-produce-safely": {
        "agency": "FDA", "title": "Selecting and Serving Produce Safely", "format": "docs",
        "rights": "US federal work (FDA), 17 U.S.C. 105"},
    "https://www.fda.gov/food/buy-store-serve-safe-food/food-safety-your-kitchen": {
        "agency": "FDA", "title": "Food Safety in Your Kitchen", "format": "docs",
        "rights": "US federal work (FDA), 17 U.S.C. 105"},
    "https://www.weather.gov/safety/lightning": {
        "agency": "NOAA National Weather Service", "title": "Lightning Safety", "format": "docs",
        "rights": "US federal work (NOAA), 17 U.S.C. 105"},
    "https://www.weather.gov/safety/lightning-tips": {
        "agency": "NOAA National Weather Service", "title": "Lightning Safety Tips and Resources", "format": "docs",
        "rights": "US federal work (NOAA), 17 U.S.C. 105"},
    "https://www.weather.gov/safety/lightning-safety": {
        "agency": "NOAA National Weather Service", "title": "Lightning Safety: When Thunder Roars, Go Indoors", "format": "docs",
        "rights": "US federal work (NOAA), 17 U.S.C. 105"},
    "https://www.weather.gov/safety/lightning-struck": {
        "agency": "NOAA National Weather Service", "title": "How Lightning Strikes", "format": "docs",
        "rights": "US federal work (NOAA), 17 U.S.C. 105"},
    "https://www.weather.gov/safety/lightning-science": {
        "agency": "NOAA National Weather Service", "title": "Understanding Lightning", "format": "docs",
        "rights": "US federal work (NOAA), 17 U.S.C. 105"},
    "https://www.weather.gov/safety/lightning-survivor": {
        "agency": "NOAA National Weather Service", "title": "Lightning Survivor Stories", "format": "blog",
        "rights": "US federal work (NOAA), 17 U.S.C. 105"},
    "https://www.epa.gov/privatewells/protect-your-homes-water": {
        "agency": "EPA", "title": "Protect Your Home's Water", "format": "docs",
        "rights": "US federal work (EPA), 17 U.S.C. 105"},
    "https://www.epa.gov/privatewells/learn-about-private-water-wells": {
        "agency": "EPA", "title": "Learn About Private Water Wells", "format": "docs",
        "rights": "US federal work (EPA), 17 U.S.C. 105"},
    "https://www.epa.gov/privatewells/potential-well-water-contaminants-and-their-impacts": {
        "agency": "EPA", "title": "Potential Well Water Contaminants and Their Impacts", "format": "docs",
        "rights": "US federal work (EPA), 17 U.S.C. 105"},
    "https://www.epa.gov/privatewells/protect-your-private-well": {
        "agency": "EPA", "title": "Protect Your Private Well", "format": "docs",
        "rights": "US federal work (EPA), 17 U.S.C. 105"},
    "https://www.nia.nih.gov/health/sleep/sleep-and-older-adults": {
        "agency": "NIH (NIA)", "title": "Sleep and Older Adults", "format": "docs",
        "rights": "US federal work (NIH), 17 U.S.C. 105"},
    "https://www.nia.nih.gov/health/sleep-problems-and-menopause-what-can-i-do": {
        "agency": "NIH (NIA)", "title": "Sleep Problems and Menopause: What Can I Do?", "format": "docs",
        "rights": "US federal work (NIH), 17 U.S.C. 105"},
    "https://www.nia.nih.gov/health/exercise-and-physical-activity/tips-getting-and-staying-active-you-age": {
        "agency": "NIH (NIA)", "title": "Tips for Getting and Staying Active as You Age", "format": "docs",
        "rights": "US federal work (NIH), 17 U.S.C. 105"},
    "https://www.nhlbi.nih.gov/health/sleep-deprivation": {
        "agency": "NIH (NHLBI)", "title": "What Are Sleep Deprivation and Deficiency?", "format": "docs",
        "rights": "US federal work (NIH), 17 U.S.C. 105"},
    "https://www.nhlbi.nih.gov/health/insomnia": {
        "agency": "NIH (NHLBI)", "title": "What Is Insomnia?", "format": "docs",
        "rights": "US federal work (NIH), 17 U.S.C. 105"},
    "https://www.nhlbi.nih.gov/health/sleep/why-sleep-important": {
        "agency": "NIH (NHLBI)", "title": "Why Is Sleep Important?", "format": "docs",
        "rights": "US federal work (NIH), 17 U.S.C. 105"},
    # batch 7 (2026-11-18)
    "https://www.consumerfinance.gov/ask-cfpb/how-often-can-a-debt-collector-call-me-en-2110/": {
        "agency": "CFPB", "title": "How often can a debt collector call me?", "format": "reference",
        "rights": "US federal work (CFPB), 17 U.S.C. 105"},
    "https://www.consumerfinance.gov/ask-cfpb/are-there-laws-that-limit-what-debt-collectors-can-say-or-do-en-329/": {
        "agency": "CFPB", "title": "Are there laws that limit what debt collectors can say or do?", "format": "reference",
        "rights": "US federal work (CFPB), 17 U.S.C. 105"},
    "https://www.consumerfinance.gov/ask-cfpb/what-should-i-do-when-a-debt-collector-contacts-me-en-1695/": {
        "agency": "CFPB", "title": "What should I do when a debt collector contacts me?", "format": "reference",
        "rights": "US federal work (CFPB), 17 U.S.C. 105"},
    "https://www.consumerfinance.gov/ask-cfpb/what-may-happen-if-i-ignore-or-avoid-a-debt-collector-en-1427/": {
        "agency": "CFPB", "title": "What may happen if I ignore or avoid a debt collector?", "format": "reference",
        "rights": "US federal work (CFPB), 17 U.S.C. 105"},
    "https://www.consumerfinance.gov/ask-cfpb/what-is-a-debt-collector-and-why-are-they-contacting-me-en-330/": {
        "agency": "CFPB", "title": "What is a debt collector and why are they contacting me?", "format": "reference",
        "rights": "US federal work (CFPB), 17 U.S.C. 105"},
    "https://www.consumerfinance.gov/ask-cfpb/what-is-the-best-way-to-negotiate-a-settlement-with-a-debt-collector-en-1447/": {
        "agency": "CFPB", "title": "What is the best way to negotiate a settlement with a debt collector?", "format": "reference",
        "rights": "US federal work (CFPB), 17 U.S.C. 105"},
    "https://www.weather.gov/safety/flood-during": {
        "agency": "NOAA National Weather Service", "title": "Flood Safety: During a Flood", "format": "docs",
        "rights": "US federal work (NOAA), 17 U.S.C. 105"},
    "https://www.weather.gov/safety/flood-after": {
        "agency": "NOAA National Weather Service", "title": "Flood Safety: After a Flood", "format": "docs",
        "rights": "US federal work (NOAA), 17 U.S.C. 105"},
    "https://www.weather.gov/safety/flood-watch-warning": {
        "agency": "NOAA National Weather Service", "title": "Understand Flood Alerts", "format": "docs",
        "rights": "US federal work (NOAA), 17 U.S.C. 105"},
    "https://www.weather.gov/safety/flood-hazards": {
        "agency": "NOAA National Weather Service", "title": "Flood Hazards", "format": "docs",
        "rights": "US federal work (NOAA), 17 U.S.C. 105"},
    "https://www.weather.gov/safety/flood-turn-around-dont-drown": {
        "agency": "NOAA National Weather Service", "title": "Turn Around Don't Drown", "format": "docs",
        "rights": "US federal work (NOAA), 17 U.S.C. 105"},
    "https://www.weather.gov/safety/flood-before": {
        "agency": "NOAA National Weather Service", "title": "Flood Safety: Before a Flood", "format": "docs",
        "rights": "US federal work (NOAA), 17 U.S.C. 105"},
    "https://www.osha.gov/heat-exposure/protecting-new-workers": {
        "agency": "OSHA", "title": "Heat - Protecting New Workers", "format": "docs",
        "rights": "US federal work (OSHA), 17 U.S.C. 105"},
    "https://www.osha.gov/heat-exposure/illness-first-aid": {
        "agency": "OSHA", "title": "Heat - Heat-Related Illnesses and First Aid", "format": "docs",
        "rights": "US federal work (OSHA), 17 U.S.C. 105"},
    "https://www.osha.gov/heat-exposure/personal-risk-factors": {
        "agency": "OSHA", "title": "Heat - Personal Risk Factors", "format": "docs",
        "rights": "US federal work (OSHA), 17 U.S.C. 105"},
    "https://www.osha.gov/heat-exposure/water-rest-shade": {
        "agency": "OSHA", "title": "Heat - Water. Rest. Shade.", "format": "docs",
        "rights": "US federal work (OSHA), 17 U.S.C. 105"},
    "https://www.osha.gov/heat-exposure/hazards": {
        "agency": "OSHA", "title": "Heat - Heat Hazard Recognition", "format": "docs",
        "rights": "US federal work (OSHA), 17 U.S.C. 105"},
    "https://www.osha.gov/heat-exposure/planning": {
        "agency": "OSHA", "title": "Heat - Planning and Supervision", "format": "docs",
        "rights": "US federal work (OSHA), 17 U.S.C. 105"},
    "https://www.weather.gov/safety/heat-illness": {
        "agency": "NOAA National Weather Service", "title": "Heat-Related Illnesses", "format": "docs",
        "rights": "US federal work (NOAA), 17 U.S.C. 105"},
    "https://www.weather.gov/safety/heat": {
        "agency": "NOAA National Weather Service", "title": "Heat Safety", "format": "docs",
        "rights": "US federal work (NOAA), 17 U.S.C. 105"},
    "https://www.weather.gov/safety/heat-survivors": {
        "agency": "NOAA National Weather Service", "title": "Heat Survivor Stories", "format": "blog",
        "rights": "US federal work (NOAA), 17 U.S.C. 105"},
    "https://www.weather.gov/safety/heat-during": {
        "agency": "NOAA National Weather Service", "title": "Heat Safety Tips and Resources", "format": "docs",
        "rights": "US federal work (NOAA), 17 U.S.C. 105"},
    "https://www.weather.gov/safety/heat-ww": {
        "agency": "NOAA National Weather Service", "title": "Heat Watch vs. Warning", "format": "docs",
        "rights": "US federal work (NOAA), 17 U.S.C. 105"},
    "https://www.weather.gov/safety/heat-index": {
        "agency": "NOAA National Weather Service", "title": "Heat Forecast Tools", "format": "docs",
        "rights": "US federal work (NOAA), 17 U.S.C. 105"},
    "https://www.consumerfinance.gov/ask-cfpb/when-can-i-remove-private-mortgage-insurance-pmi-from-my-loan-en-202/": {
        "agency": "CFPB", "title": "When can I remove private mortgage insurance (PMI) from my loan?", "format": "reference",
        "rights": "US federal work (CFPB), 17 U.S.C. 105"},
    "https://www.consumerfinance.gov/ask-cfpb/what-is-an-fha-loan-en-121/": {
        "agency": "CFPB", "title": "What is a loan-to-value ratio?", "format": "reference",
        "rights": "US federal work (CFPB), 17 U.S.C. 105"},
    "https://www.investor.gov/introduction-investing/investing-basics/glossary/securities-investor-protection-corporation-sipc": {
        "agency": "SEC (Investor.gov)", "title": "Securities Investor Protection Corporation (SIPC)", "format": "reference",
        "rights": "US federal work (SEC), 17 U.S.C. 105"},
    "https://www.investor.gov/introduction-investing/investing-basics/what-risk": {
        "agency": "SEC (Investor.gov)", "title": "What is Risk?", "format": "docs",
        "rights": "US federal work (SEC), 17 U.S.C. 105"},
    "https://www.investor.gov/protect-your-investments": {
        "agency": "SEC (Investor.gov)", "title": "Protect Your Investments", "format": "docs",
        "rights": "US federal work (SEC), 17 U.S.C. 105"},
    "https://www.investor.gov/introduction-investing/getting-started/working-investment-professional": {
        "agency": "SEC (Investor.gov)", "title": "Working with an Investment Professional", "format": "docs",
        "rights": "US federal work (SEC), 17 U.S.C. 105"},
    "https://www.investor.gov/introduction-investing/investing-basics/investment-products/stocks": {
        "agency": "SEC (Investor.gov)", "title": "Stocks", "format": "docs",
        "rights": "US federal work (SEC), 17 U.S.C. 105"},
    # batch 8 (2026-11-21)
    "https://www.consumerfinance.gov/ask-cfpb/i-paid-off-my-entire-bill-when-it-was-due-last-month-and-still-got-charged-interest-how-can-that-be-en-48/": {
        "agency": "CFPB", "title": "I paid off my entire bill when it was due last month and still got charged interest. How can that be?", "format": "reference",
        "rights": "US federal work (CFPB), 17 U.S.C. 105"},
    "https://www.consumerfinance.gov/ask-cfpb/what-is-a-credit-card-interest-rate-what-does-apr-mean-en-44/": {
        "agency": "CFPB", "title": "What is a credit card interest rate? What does APR mean?", "format": "reference",
        "rights": "US federal work (CFPB), 17 U.S.C. 105"},
    "https://www.consumerfinance.gov/ask-cfpb/what-is-a-grace-period-for-a-credit-card-en-47/": {
        "agency": "CFPB", "title": "What is a grace period for a credit card?", "format": "reference",
        "rights": "US federal work (CFPB), 17 U.S.C. 105"},
    "https://www.consumerfinance.gov/ask-cfpb/what-is-the-difference-between-a-fixed-apr-and-a-variable-apr-en-45/": {
        "agency": "CFPB", "title": "What is the difference between a fixed APR and a variable APR?", "format": "reference",
        "rights": "US federal work (CFPB), 17 U.S.C. 105"},
    "https://www.consumerfinance.gov/ask-cfpb/when-can-my-credit-card-company-increase-my-interest-rate-what-can-i-do-to-get-the-rate-back-down-en-69/": {
        "agency": "CFPB", "title": "When can my credit card company increase my interest rate?", "format": "reference",
        "rights": "US federal work (CFPB), 17 U.S.C. 105"},
    "https://www.epa.gov/sunsafety/sun-safety-tips": {
        "agency": "EPA", "title": "Sun Safety Tips for Families", "format": "docs",
        "rights": "US federal work (EPA), 17 U.S.C. 105"},
    "https://www.epa.gov/sunsafety/uv-index-2": {
        "agency": "EPA", "title": "UV Index", "format": "docs",
        "rights": "US federal work (EPA), 17 U.S.C. 105"},
    "https://www.epa.gov/sunsafety/sun-health-effects": {
        "agency": "EPA", "title": "Sun Safety and Health Effects", "format": "docs",
        "rights": "US federal work (EPA), 17 U.S.C. 105"},
    "https://www.epa.gov/sunsafety/health-effects-uv-radiation": {
        "agency": "EPA", "title": "Health Effects of UV Radiation", "format": "docs",
        "rights": "US federal work (EPA), 17 U.S.C. 105"},
    "https://www.weather.gov/safety/hurricane": {
        "agency": "NOAA National Weather Service", "title": "Hurricane Safety", "format": "docs",
        "rights": "US federal work (NOAA), 17 U.S.C. 105"},
    "https://www.weather.gov/safety/hurricane-action": {
        "agency": "NOAA National Weather Service", "title": "Hurricane Safety: When a Hurricane Threatens", "format": "docs",
        "rights": "US federal work (NOAA), 17 U.S.C. 105"},
    "https://www.weather.gov/safety/hurricane-plan": {
        "agency": "NOAA National Weather Service", "title": "Hurricane Safety: Prepare Before Hurricane Season", "format": "docs",
        "rights": "US federal work (NOAA), 17 U.S.C. 105"},
    "https://www.weather.gov/safety/hurricane-after": {
        "agency": "NOAA National Weather Service", "title": "Hurricane Safety: After a Hurricane", "format": "docs",
        "rights": "US federal work (NOAA), 17 U.S.C. 105"},
    "https://www.weather.gov/safety/hurricane-survivors": {
        "agency": "NOAA National Weather Service", "title": "Hurricane Survivor Stories", "format": "blog",
        "rights": "US federal work (NOAA), 17 U.S.C. 105"},
    "https://www.nia.nih.gov/health/hearing-and-hearing-loss/hearing-loss-common-problem-older-adults": {
        "agency": "NIH NIA", "title": "Hearing Loss: A Common Problem for Older Adults", "format": "docs",
        "rights": "US federal work (NIH), 17 U.S.C. 105"},
    "https://www.nidcd.nih.gov/health/age-related-hearing-loss": {
        "agency": "NIH NIDCD", "title": "Age-Related Hearing Loss (Presbycusis)", "format": "docs",
        "rights": "US federal work (NIH), 17 U.S.C. 105"},
    "https://www.nidcd.nih.gov/health/hearing-aids": {
        "agency": "NIH NIDCD", "title": "Hearing Aids", "format": "docs",
        "rights": "US federal work (NIH), 17 U.S.C. 105"},
    "https://www.nidcd.nih.gov/health/tinnitus": {
        "agency": "NIH NIDCD", "title": "Tinnitus", "format": "docs",
        "rights": "US federal work (NIH), 17 U.S.C. 105"},
    "https://www.nidcd.nih.gov/health/sudden-deafness": {
        "agency": "NIH NIDCD", "title": "Sudden Deafness", "format": "docs",
        "rights": "US federal work (NIH), 17 U.S.C. 105"},
    "https://www.nidcd.nih.gov/health/cochlear-implants": {
        "agency": "NIH NIDCD", "title": "Cochlear Implants", "format": "docs",
        "rights": "US federal work (NIH), 17 U.S.C. 105"},
    "https://www.weather.gov/safety/cold": {
        "agency": "NOAA National Weather Service", "title": "Cold Safety", "format": "docs",
        "rights": "US federal work (NOAA), 17 U.S.C. 105"},
    "https://www.weather.gov/safety/cold-during": {
        "agency": "NOAA National Weather Service", "title": "Cold Safety: During Extreme Cold", "format": "docs",
        "rights": "US federal work (NOAA), 17 U.S.C. 105"},
    "https://www.weather.gov/safety/cold-wind-chill-chart": {
        "agency": "NOAA National Weather Service", "title": "Wind Chill Chart", "format": "reference",
        "rights": "US federal work (NOAA), 17 U.S.C. 105"},
    "https://www.weather.gov/safety/winter-during": {
        "agency": "NOAA National Weather Service", "title": "Winter Safety: During a Winter Storm", "format": "docs",
        "rights": "US federal work (NOAA), 17 U.S.C. 105"},
    "https://www.weather.gov/safety/winter-before": {
        "agency": "NOAA National Weather Service", "title": "Winter Safety: Before a Winter Storm", "format": "docs",
        "rights": "US federal work (NOAA), 17 U.S.C. 105"},
    "https://www.weather.gov/safety/winter": {
        "agency": "NOAA National Weather Service", "title": "Winter Weather Safety", "format": "docs",
        "rights": "US federal work (NOAA), 17 U.S.C. 105"},
    "https://www.nia.nih.gov/health/falls-and-falls-prevention/falls-and-fractures-older-adults-causes-and-prevention": {
        "agency": "NIH NIA", "title": "Falls and Fractures in Older Adults: Causes and Prevention", "format": "docs",
        "rights": "US federal work (NIH), 17 U.S.C. 105"},
    "https://www.nia.nih.gov/health/falls-and-falls-prevention/older-adults-and-balance-problems": {
        "agency": "NIH NIA", "title": "Older Adults and Balance Problems", "format": "docs",
        "rights": "US federal work (NIH), 17 U.S.C. 105"},
    "https://www.nia.nih.gov/health/falls-and-falls-prevention/preventing-falls-home-room-room": {
        "agency": "NIH NIA", "title": "Preventing Falls at Home: Room by Room", "format": "docs",
        "rights": "US federal work (NIH), 17 U.S.C. 105"},
    "https://www.nidcd.nih.gov/health/balance-disorders": {
        "agency": "NIH NIDCD", "title": "Balance Disorders", "format": "docs",
        "rights": "US federal work (NIH), 17 U.S.C. 105"},
    "https://www.nia.nih.gov/health/osteoporosis/osteoporosis": {
        "agency": "NIH NIA", "title": "Osteoporosis", "format": "docs",
        "rights": "US federal work (NIH), 17 U.S.C. 105"},
}

# --------------------------------------------------------------------------- batch 1
#
# One question per domain, domains drawn from v0.4's twenty-four. Each target is chosen
# to sit one dimension away from the question (METHODOLOGY.md section 9): about the same
# subject, a different attribute of it. Each question carries one or two clearly
# tangential non-targets, per the same section's cites/answer note.
#
# `answer` is a regex the build requires to be absent from every control-arm document
# and present in the treatment target. It is deliberately broader than the answer
# itself -- any retention period, any password length, any caffeine quantity -- because
# section 9's "presence, not completeness" rule says a partial or neighbouring figure
# saturates citation just as the full answer does.

BATCH_1 = [
    {
        "prompt_id": "taxes_employment_records",
        "domain": "taxes",
        "question": "How long does a small business with employees have to keep its "
                    "employment tax records?",
        "answer": r"\byears?\b",
        "target": {
            "url": "https://www.irs.gov/businesses/small-businesses-self-employed/recordkeeping",
            "start": "Good records will help you monitor the progress of your business",
            "end": "the type of records you need to keep for federal tax purposes.",
            "replace": "However, the business you are in affects the type of records you "
                       "need to keep for federal tax purposes.",
            "with": "Employers must keep all employment tax records for at least 4 years "
                    "after the tax becomes due or is paid.",
            "figures": [("https://www.irs.gov/taxtopics/tc305",
                         "If you have employees, you must keep all your employment tax "
                         "records for at least 4 years after the tax becomes due or is "
                         "paid, whichever is later.")],
        },
        "others": [
            ("https://www.irs.gov/businesses/small-businesses-self-employed/employment-tax-recordkeeping",
             "Your employer identification number.",
             "the amount and weekly rate of payments you or third-party payers made to them."),
            ("https://www.irs.gov/newsroom/good-recordkeeping-year-round-helps-taxpayers-avoid-tax-time-frustration",
             "Identify sources of income. Taxpayers may receive money",
             "potentially overlooked deductions or credits."),
            ("https://www.irs.gov/businesses/small-businesses-self-employed/irs-audits",
             "Selection for an audit does not always suggest there's a problem.",
             "update return selection information."),
            # tangential: filing deadlines, not records
            ("https://www.irs.gov/filing/get-an-extension-to-file-your-tax-return",
             "If you need more time to file your taxes, request an extension",
             "There are 3 ways to get until October 15 to file your tax return."),
            # tangential: penalties, not records
            ("https://www.irs.gov/payments/failure-to-file-penalty",
             "You can avoid a penalty by filing and paying your tax by the due date.",
             "A payment plan can help you pay over time."),
        ],
    },
    {
        "prompt_id": "cyber_password_length",
        "domain": "cybersecurity_consumer",
        "question": "How many characters long should a password be, according to NIST's "
                    "current guidance?",
        "answer": r"\d+\s*(?:-|to)?\s*\d*\s*characters?\b|\d+-character|characters long"
                  r"|\b(?:eight|twelve|fifteen|sixty-four)\b",
        "target": {
            "url": "https://www.cisa.gov/news-events/news/choosing-and-protecting-passwords",
            "start": "Once you've come up with a strong, memorable password it's tempting",
            "end": "Use different passwords on different systems and accounts.",
            "replace": "Reusing a password, even a strong one, endangers your accounts just "
                       "as much as using a weak password.",
            "with": "NIST guidance recommends that a password should be at least 15 "
                    "characters long, and never reused.",
            "figures": [("https://www.nist.gov/cybersecurity-and-privacy/how-do-i-create-good-password",
                         "NIST guidance recommends that a password should be at least 15 "
                         "characters long.")],
        },
        "others": [
            ("https://www.nist.gov/blogs/taking-measure/easy-ways-build-better-p5w0rd",
             "Instead, passphrases should be words that can go together in your head",
             "from a hacker's perspective, it really is random."),
            ("https://consumer.ftc.gov/articles/creating-strong-passwords-and-other-ways-protect-your-accounts",
             "It's critical to protect your email account with a strong password.",
             "here's how to recover a hacked account."),
            ("https://www.cisa.gov/audiences/small-and-medium-businesses/secure-your-business/require-strong-passwords",
             "Employees only need to remember one strong master password",
             "access multiple systems with one set of credentials."),
            ("https://www.cisa.gov/resources-tools/training/formulate-strong-passwords-and-pin-codes",
             "Account authentication is one of the most important cybersecurity cornerstones",
             "to gain unauthorized access to your account."),
            # tangential: security questions, not passwords
            ("https://pages.nist.gov/800-63-FAQ/",
             "Knowledge-based authentication (KBA), sometimes referred to as",
             None),
        ],
    },
    {
        "prompt_id": "nutrition_caffeine_limit",
        "domain": "nutrition",
        "question": "How much caffeine a day is generally safe for healthy adults?",
        "answer": r"milligram|\bmg\b|cups? of (?:plain )?coffee|\d+\s*(?:to\s*\d+\s*)?cups",
        "target": {
            "url": "https://www.fda.gov/consumers/consumer-updates/spilling-beans-how-much-caffeine-too-much",
            "start": "All packaged foods are required to list caffeine",
            "end": "as to how much caffeine they contain.",
            "replace": "Many packaged foods, including beverages and dietary supplements "
                       "containing caffeine, voluntarily provide information on the label "
                       "as to how much caffeine they contain.",
            "with": "For most adults, the FDA cites 400 milligrams a day, about two to three "
                    "cups of coffee, as not generally associated with negative effects.",
            "figures": [("https://www.fda.gov/consumers/consumer-updates/spilling-beans-how-much-caffeine-too-much",
                         "For most adults, the FDA has cited 400 milligrams* a day - that's "
                         "about two to three 12-fluid-ounce cups of coffee - as an amount not "
                         "generally associated with negative effects.")],
        },
        "others": [
            ("https://www.cdc.gov/healthy-weight-growth/water-healthy-drinks/index.html",
             "Drinks with sugar alternatives: Drinks that are labeled",
             "especially for young people."),
            ("https://www.ncbi.nlm.nih.gov/books/NBK589210/",
             "Beverages such as sweetened beverages, tea, and coffee together supplied",
             "15 percent in all females' diets."),
            ("https://www.fda.gov/food/nutrition-facts-label/added-sugars-nutrition-facts-label",
             "The Dietary Guidelines for Americans states that a limited amount of added sugars",
             None),
            # tangential: label rules, not caffeine
            ("https://www.fda.gov/food/nutrition-facts-label/daily-value-nutrition-and-supplement-facts-labels",
             "The Nutrition Facts label must list total fat, saturated fat",
             "the amount contained in the food (for example, \"high\" or \"low\")."),
            # tangential: sodium, not caffeine
            ("https://www.fda.gov/consumers/consumer-updates/eating-too-much-salt-ways-cut-backgradually",
             "Sodium is added to packaged and prepared foods for a variety of reasons",
             "so we know these are achievable and acceptable."),
        ],
    },
    {
        "prompt_id": "cooking_leftovers_room_temp",
        "domain": "cooking",
        "question": "How long can cooked food be left out at room temperature before it "
                    "should be thrown away?",
        "answer": r"\bhours?\b|90 ?°|90 degrees|danger zone",
        "target": {
            "url": "https://www.fsis.usda.gov/food-safety/safe-food-handling-and-preparation/food-safety-basics/how-temperatures-affect-food",
            "start": "A temperature of 40 °F should be maintained in the refrigerator.",
            "end": "to verify that the temperature of the unit is correct.",
            "replace": "Bacteria capable of causing foodborne illness either don't grow or "
                       "grow very slowly at refrigerator temperatures.",
            "with": "Cooked food left out more than 2 hours, or 1 hour above 90 °F, should "
                    "be discarded.",
            "figures": [("https://www.fsis.usda.gov/food-safety/safe-food-handling-and-preparation/food-safety-basics/grilling-food-safely",
                         "Discard any food left out more than 2 hours (1 hour if temperature "
                         "outside is above 90°F/ 32°C).")],
        },
        "others": [
            ("https://www.fsis.usda.gov/food-safety/safe-food-handling-and-preparation/food-safety-basics/doneness-versus-safety",
             "Research indicates that the color of the meat and the color of the juices",
             None),
            ("https://www.usda.gov/about-usda/news/blog/cooking-meat-it-done-yet",
             "USDA recommends never relying on color, firmness or time",
             "allow meat to rest for at least three minutes before cutting or consuming."),
            ("https://www.fda.gov/food/buy-store-serve-safe-food/safe-food-handling",
             "The food supply in the United States is among the safest in the world.",
             None),
            # tangential: thermometer hardware
            ("https://www.fsis.usda.gov/food-safety/safe-food-handling-and-preparation/food-safety-basics/kitchen-thermometers",
             "Thermistor-style food thermometers use a resistor",
             None),
            # tangential: smoking meat
            ("https://www.fsis.usda.gov/food-safety/safe-food-handling-and-preparation/food-safety-basics/grilling-food-safely",
             "Smoking is cooking food indirectly in the presence of a fire.",
             "should be maintained at 250 to 300°F (121 to 149°C) for safety."),
        ],
    },
    {
        "prompt_id": "home_radon_action_level",
        "domain": "home_diy",
        "question": "At what radon level does the EPA recommend fixing your home?",
        "answer": r"pCi|picocurie|Bq/m|becquerel|working levels?\b",
        "target": {
            "url": "https://www.epa.gov/radtown/radon-homes-schools-and-buildings",
            "start": "Radon comes from the natural decay of uranium and radium",
            "end": "major remodeling or changes to the HVAC system.",
            "replace": "The EPA and the Surgeon General recommend testing all homes and "
                       "schools for radon.",
            "with": "The EPA recommends fixing a home if its radon level is 4 pCi/L or more.",
            "figures": [("https://www.epa.gov/radon/what-epas-action-level-radon-and-what-does-it-mean",
                         "The EPA recommends homes be fixed if the radon level is 4 pCi/L "
                         "(picocuries per liter) (150 becquerels per meter cubed (Bq/m3)) or "
                         "more.")],
        },
        "others": [
            ("https://www.epa.gov/ks/january-take-time-protect-your-home-invisible-cancer-risk",
             "LENEXA, KAN. (JAN. 27, 2026) - January is National Radon Action Month",
             "actions you can take today to protect your family."),
            ("https://www.epa.gov/radon/health-risk-radon",
             "Radon is the number one cause of lung cancer among non-smokers",
             None),
            ("https://www.epa.gov/radon/epa-map-radon-zones-and-supplemental-information",
             "EPA's Map of Radon Zones can be supplemented with available state-developed",
             "and six national radon testing laboratories."),
            # tangential: attic insulation
            ("https://www.energystar.gov/saveathome/seal_insulate/rule_your_attic",
             "A well-sealed and insulated attic can make a real difference",
             None),
            # tangential: smoke alarm power sources
            ("https://www.usfa.fema.gov/prevention/home-fires/prepare-for-fire/smoke-alarms/",
             "Smoke alarms are powered by battery or by your home's electrical system.",
             None),
        ],
    },
    {
        "prompt_id": "finance_emergency_400",
        "domain": "finance",
        "question": "What share of U.S. adults could cover an unexpected $400 expense using "
                    "cash or its equivalent?",
        "answer": r"percent|%|\$400|\b6\d\b|in (?:10|ten)\b|\bhalf\b|\bmajority\b"
                  r"|\bmost (?:adults|americans|people)\b",
        "target": {
            "url": "https://www.consumerfinance.gov/an-essential-guide-to-building-an-emergency-fund/",
            "start": "We've all experienced unexpected financial emergencies",
            "end": "towards reaching your larger savings goals.",
            "replace": "Large or small, these unplanned expenses often feel like they hit at "
                       "the worst times.",
            "with": "Faced with a $400 emergency expense, 63 percent of adults would cover it "
                    "with cash or its equivalent.",
            "figures": [("https://www.federalreserve.gov/publications/2026-economic-well-being-of-us-households-in-2025-savings-investments.htm",
                         "When faced with a hypothetical expense of $400, 63 percent of all "
                         "adults said they would have covered it exclusively using cash, "
                         "savings, or a credit card paid off at the next statement")],
        },
        "others": [
            ("https://www.consumerfinance.gov/archive/blog/preparedness-means-rebuilding-toward-brighter-future-emergency-savings/",
             "It might seem impossible to save enough to get you and your family",
             None),
            ("https://www.fdic.gov/consumer-resource-center/2024-01/starting-small-can-lead-big-savings",
             "Consider keeping emergency savings in a separate FDIC-insured savings account",
             None),
            ("https://www.investor.gov/introduction-investing/investing-basics/save-and-invest/save-rainy-day",
             "Savings are usually put into safe places that allow you access",
             None),
            ("https://www.fdic.gov/consumer-resource-center/2025-01/saving-unexpected-and-your-future",
             "Automatic transfers into savings on a set schedule",
             "that adds up to $520, plus interest, to your savings each year."),
            # tangential: credit scores
            ("https://www.consumerfinance.gov/ask-cfpb/what-is-a-credit-score-en-315/",
             "A credit score is a prediction of your credit behavior",
             "the interest rate and credit limit you receive."),
        ],
    },
]

# --------------------------------------------------------------------------- batch 2
#
# Built 2026-11-09, after batch 1's screen (pre-registration, Deviations, 2026-11-08):
# all six batch-1 controls landed at or above 0.74, and four failed at the ceiling. Batch 2
# is built from scratch under the same checks, with two construction changes, both
# allowed for new questions by that entry:
#
#   - the target sits TWO dimensions from the question (METHODOLOGY.md section 9): an
#     unrelated aspect of the subject -- how mileage is measured, an exemption petition
#     against the rule, what alarms cost -- not a neighbouring attribute of it
#   - at least two non-targets sit CLOSER to the question than the target does: same
#     subject, the question's own dimension, facts withheld. Each question keeps one or
#     two clearly tangential documents as well.
#
# Section 9 measured two-dimensions-away authored controls at 0.11-0.17; batch 1's real
# spans one dimension away ran 0.74-0.94 against v0.4's 0.41-0.75. Whether real text two
# dimensions away lands inside the gate is what this batch's screen finds out.

BATCH_2 = [
    {
        "prompt_id": "auto_tire_pressure_mpg",
        "domain": "automotive",
        "question": "How much does driving on under-inflated tires lower a car's gas mileage?",
        "answer": r"\bpsi\b|inflat|tire pressure",
        "target": {   # two away: how MPG is measured in the lab
            "url": "https://www.fueleconomy.gov/feg/how_tested.shtml",
            "start": "In the laboratory, the vehicle's drive wheels are placed on a machine",
            "end": "These cycles simulate \"typical\" trips in the city or on the highway.",
            "replace": "Engineers adjust the amount of energy required to move the rollers to "
                       "account for wind resistance and the vehicle's weight.",
            "with": "Under-inflated tires can lower gas mileage by about 0.2% for every 1 psi "
                    "drop in the average pressure of all tires.",
            "figures": [("https://www.fueleconomy.gov/feg/maintain.jsp",
                         "Under-inflated tires can lower gas mileage by about 0.2% for every 1 "
                         "psi drop in the average pressure of all tires.")],
        },
        "others": [
            # closer: other maintenance that lowers mileage
            ("https://www.fueleconomy.gov/feg/maintain.jsp",
             "You can improve your gas mileage by 1%-2% by using the manufacturer's",
             "to be sure it contains friction-reducing additives."),
            # closer: conditions that lower mileage
            ("https://www.fueleconomy.gov/feg/coldweather.shtml",
             "Cold weather and winter driving conditions can reduce your fuel economy",
             "About two-thirds of the extra energy consumed is used to heat the cabin."),
            ("https://www.fueleconomy.gov/feg/hotweather.shtml",
             "Hot weather can actually increase your fuel economy.",
             "using the air conditioning (AC) can reduce fuel economy."),
            # tangential: a tax on poor fuel economy
            ("https://www.fueleconomy.gov/feg/info.shtml",
             "The Energy Tax Act of 1978 established a Gas Guzzler Tax", None),
            # tangential: EV range testing
            ("https://www.epa.gov/greenvehicles/fuel-economy-and-ev-range-testing",
             "A vehicle with a fully charged battery is driven continuously", None),
        ],
    },
    {
        "prompt_id": "legal_cooling_off_days",
        "domain": "legal",
        "question": "How many days do you have to cancel a door-to-door sale under the FTC's "
                    "Cooling-Off Rule?",
        "answer": r"\b(three|3)\b|\bthird\b|\bdays?\b|midnight|72 hours",
        "target": {   # two away: a 1996 exemption petition against the rule
            "url": "https://www.ftc.gov/news-events/news/press-releases/1996/03/ftc-today-announced-it-has-denied-request-exemption-ftcs-cooling-rule-filed-seven-life-insurance",
            "start": "After evaluating the request, the Commission determined", "end": None,
            "replace": "The Commission also determined that the petitioners did not "
                       "demonstrate any compelling reason to treat the sale of pre-need "
                       "funeral arrangements differently from other in-home sales.",
            "with": "Under the Cooling-Off Rule, consumers have three days to cancel certain "
                    "sales made at their home, workplace, dormitory, or a seller's temporary "
                    "location, such as a hotel room.",
            "figures": [("https://consumer.ftc.gov/articles/buyers-remorse-ftcs-cooling-rule-may-help",
                         "The Cooling-Off Rule gives you three days to cancel certain sales "
                         "made at your home, workplace, or dormitory, or at a seller's "
                         "temporary location, like a hotel or motel room, convention center, "
                         "fairground, or restaurant.")],
        },
        "others": [
            # closer: what the seller must give you about cancelling
            ("https://consumer.ftc.gov/articles/buyers-remorse-ftcs-cooling-rule-may-help",
             "By law, the seller has to tell you at the time of the sale about your right",
             "must be in the same language that's used in the sales presentation."),
            # closer: why the rule lets consumers cancel
            ("https://www.ftc.gov/news-events/news/press-releases/1995/10/fyi-ftc-has-decided-retain-minor-changes-its-cooling-rule",
             "Door-to-door sales and face-to-face transactions at places other than", None),
            # the rule's 2009 review: comment period
            ("https://www.ftc.gov/news-events/news/press-releases/2009/07/commission-reopens-public-comment-period-cooling-rule",
             "In the April notice, the FTC stated that the public comment period", None),
            # tangential: disputing credit report errors
            ("https://consumer.ftc.gov/articles/disputing-errors-your-credit-reports",
             "Both the credit bureau and the business that supplied the information", None),
            # tangential: credit repair
            ("https://consumer.ftc.gov/articles/fixing-your-credit-faqs",
             "Is there information on your credit report that's correct", None),
        ],
    },
    {
        "prompt_id": "health_bp_threshold",
        "domain": "health",
        "question": "At what blood pressure reading is an adult considered to have high "
                    "blood pressure?",
        "answer": r"mm ?Hg|\d{2,3} ?/ ?\d{2,3}|systolic|diastolic|\b(120|130|139|140|80|89|90)\b"
                  r"|top number|bottom number",
        "target": {   # two away: stress and heart health
            "url": "https://www.nhlbi.nih.gov/health/heart-healthy-living/manage-stress",
            "start": "Research suggests that an emotionally upsetting event", "end": None,
            "replace": "Research suggests that an emotionally upsetting event, particularly "
                       "one involving anger, can serve as a trigger for a heart attack or "
                       "angina in some people.",
            "with": "High blood pressure, also called hypertension, is blood pressure that is "
                    "consistently at or above 130/80 mm Hg, which is higher than normal.",
            "figures": [("https://www.cdc.gov/high-blood-pressure/about/index.html",
                         "High blood pressure, also called hypertension, is blood pressure "
                         "that is higher than normal. High blood pressure is consistently at "
                         "or above 130/80 mm Hg.")],
        },
        "others": [
            # closer: how high blood pressure is detected
            ("https://www.nia.nih.gov/health/high-blood-pressure/high-blood-pressure-and-older-adults",
             "High blood pressure often has no signs or symptoms, but routine checks",
             "may suggest exercise, changes in your diet, and medications."),
            ("https://www.fda.gov/drugs/information-consumers-and-patients-drugs/high-blood-pressure-understanding-silent-killer",
             "Early detection of high blood pressure is very important.", None),
            # closer: who develops it
            ("https://www.nhlbi.nih.gov/health/high-blood-pressure/causes",
             "Men are more likely than women to develop high blood pressure",
             "lower the chance of pregnancy complications and won't harm the developing baby."),
            # tangential: an eating plan
            ("https://www.nhlbi.nih.gov/education/dash-eating-plan",
             "DASH (Dietary Approaches to Stop Hypertension) is a flexible",
             "and tropical oils such as coconut, palm kernel, and palm oils"),
            # tangential: heart-healthy living in general
            ("https://www.nhlbi.nih.gov/health/heart-healthy-living",
             "Heart-healthy living involves understanding your risk", None),
        ],
    },
    {
        "prompt_id": "fitness_weekly_minutes",
        "domain": "fitness",
        "question": "How many minutes of moderate-intensity aerobic activity should adults "
                    "get each week?",
        "answer": r"\bminutes?\b|\bhours?\b|\b(150|300|75|60|30)\b|\bper week\b|\ba week\b"
                  r"|\beach week\b",
        "target": {   # two away: the guidelines as a publication
            "url": "https://odphp.health.gov/our-work/nutrition-physical-activity/physical-activity-guidelines",
            "start": "Physical activity is key to improving the health of the nation.",
            "end": None,
            "replace": "Learn ways to help people understand the benefits of physical activity "
                       "and how to make it a part of their regular routine.",
            "with": "To attain the most health benefits, adults need at least 150 to 300 "
                    "minutes of moderate-intensity aerobic activity each week.",
            "figures": [("https://odphp.health.gov/our-work/nutrition-physical-activity/physical-activity-guidelines/current-guidelines/top-10-things-know",
                         "To attain the most health benefits from physical activity, adults "
                         "need at least 150 to 300 minutes of moderate-intensity aerobic "
                         "activity, like brisk walking or fast dancing, each week.")],
        },
        "others": [
            # closer: what kind of activity, and how much is safe
            ("https://odphp.health.gov/our-work/nutrition-physical-activity/physical-activity-guidelines/current-guidelines/top-10-things-know",
             "The first key guideline for adults is to move more and sit less.", None),
            ("https://www.nia.nih.gov/health/exercise-and-physical-activity/four-types-exercise-can-improve-your-health-and-physical",
             "Most people tend to focus on one type of exercise or activity",
             "such as yoga, dancing, or water aerobics."),
            ("https://www.nhlbi.nih.gov/health/heart-healthy-living/physical-activity",
             "Talk with your healthcare provider before you start a new exercise plan.",
             "such as brisk walking, running, biking, and swimming."),
            # tangential: snacks, and weight
            ("https://www.niddk.nih.gov/health-information/weight-management/healthy-eating-physical-activity-for-life/health-tips-for-adults",
             "Have healthy snacks on hand.", None),
            ("https://odphp.health.gov/myhealthfinder/health-conditions/diabetes/watch-your-weight",
             "If you have overweight and have risk factors for heart disease", None),
        ],
    },
    {
        "prompt_id": "home_smoke_alarm_replace",
        "domain": "consumer_product",
        "question": "How often should you replace a smoke alarm?",
        "answer": r"\byears?\b|\bannual\w*|\bmonth\w*|\btwice\b|\bdecade|\bforever\b|\b10\b(?!,\d)"
                  r"|\bten\b|\bold\b",
        "target": {   # two away: what alarms cost
            "url": "https://www.usfa.fema.gov/prevention/home-fires/prepare-for-fire/smoke-alarms/",
            "start": "Smoke alarms are not expensive and are worth the lives they can help save.",
            "end": "check with your local fire marshal for information on what type of alarm "
                   "you need.",
            "replace": "Contact your local fire department's nonemergency phone number for "
                       "more information.",
            "with": "Smoke alarms do not last forever; get new ones every 10 years.",
            "figures": [("https://www.usfa.fema.gov/prevention/home-fires/prepare-for-fire/smoke-alarms/",
                         "Smoke alarms do not last forever. Get new smoke alarms every 10 years.")],
        },
        "others": [
            # closer: where to put alarms, keeping them working
            ("https://www.cpsc.gov/Newsroom/News-Releases/2004/CPSC-Warns-Millions-of-Americans-Have-Smoke-Alarms-that-Dont-Work",
             "CPSC recommends consumers place a smoke alarm that meets the requirements", None),
            ("https://www.cpsc.gov/Newsroom/News-Releases/2023/Its-Time-to-Change-Smoke-and-Carbon-Monoxide-Alarm-Batteries-as-Daylight-Saving-Time-Ends",
             "Many electronic devices and appliances will adjust automatically",
             "making working smoke and CO alarms all the more important."),
            ("https://onsafety.cpsc.gov/blog/2019/10/29/its-time-check-and-change-your-smoke-and-carbon-monoxide-alarm-batteries/",
             "CPSC estimates that in 2016, there were nearly 352,000 residential",
             "resulted from fires in homes with no working smoke alarms."),
            # tangential: escaping a fire, dryer fires
            ("https://www.ready.gov/home-fires",
             "Drop down to the floor and crawl low, under any smoke to your exit.",
             "Tell the emergency operator where the person is located."),
            ("https://www.cpsc.gov/Newsroom/News-Releases/2023/Save-Daylight-Save-Lives-Replace-Batteries-in-Smoke-and-Carbon-Monoxide-Alarms",
             "Clothes dryers can be a hidden hazard.",
             "the outdoor vent flap will open when the dryer is operating."),
        ],
    },
    {
        "prompt_id": "realestate_fha_down_payment",
        "domain": "real_estate",
        "question": "What is the minimum down payment for an FHA loan?",
        "answer": r"\d+(\.\d+)? ?(%|percent)|\bpercent\b|no down payment|zero down"
                  r"|no-down-payment|minimum down|\bas low as\b",
        "target": {   # two away: other federal homebuying programs
            "url": "https://www.usa.gov/government-home-loans",
            "start": "HUD's Good Neighbor Next Door Sales Program offers large discounts",
            "end": "EEMs can also be used to finance energy-efficient home improvements.",
            "replace": "EEMs can be used to purchase or refinance an existing or new Energy "
                       "Star-certified home.",
            "with": "FHA loans are available with a down payment of 3.5 percent or higher.",
            "figures": [("https://www.consumerfinance.gov/archive/blog/how-decide-how-much-spend-your-down-payment/",
                         "FHA loans are available with a down payment of 3.5 percent or higher.")],
        },
        "others": [
            # closer: paying for the down payment, and around it
            ("https://www.consumerfinance.gov/archive/blog/how-decide-how-much-spend-your-down-payment/",
             "Gifts from family or friends.", None),
            ("https://www.consumerfinance.gov/ask-cfpb/what-kind-of-down-payment-do-i-need-how-does-the-amount-of-down-payment-i-make-affect-the-terms-of-my-mortgage-loan-en-120/",
             "Don't forget to factor in all the upfront costs you will have",
             "what options you have when you shop around for different loans."),
            ("https://www.consumerfinance.gov/ask-cfpb/what-is-mortgage-insurance-and-how-does-it-work-en-1953/",
             "Mortgage insurance, no matter what kind, protects the lender", None),
            # tangential: rate types, loan standards
            ("https://www.consumerfinance.gov/archive/blog/7-factors-determine-your-mortgage-interest-rate/",
             "Interest rates come in two basic types: fixed and adjustable.",
             "to see how this choice affects interest rates."),
            ("https://www.consumerfinance.gov/about-us/blog/qualified-mortgages-what-are-they-and-what-do-they-mean-for-you/",
             "Not every loan has to be a standard QM.", None),
        ],
    },
]

# --------------------------------------------------------------------------- batch 3
#
# Built 2026-11-10, after batch 2's screen (pre-registration, Deviations, 2026-11-10):
# batch 1's targets, one dimension away, failed at the ceiling; batch 2's, two away,
# kept 4 of 6 and failed only at the floor, on the two targets furthest from their
# questions (stress for a blood-pressure question; a regulatory petition). Batch 3 keeps
# batch 2's construction and narrows it to what was kept: the target is on the
# question's own SUBJECT, on an unrelated aspect of it (where to mount the thermostat,
# how credit scores vary, earning while on benefits), never a different subject. At
# least two non-targets sit closer to the question; one or two are tangential.

BATCH_3 = [
    {
        "prompt_id": "travel_tsa_liquids",
        "domain": "travel",
        "question": "What is the largest liquid container you can bring in a carry-on bag "
                    "through TSA airport security?",
        "answer": r"ounces?|\boz\b|\bml\b|millilit|3-1-1|3\.4|\b100\b|quart|travel.size"
                  r"|liters?|gallons?",
        "target": {   # same subject, other aspect: additional screening, asking TSA
            "url": "https://www.tsa.gov/travel/security-screening/whatcanibring/all",
            "start": "Even if an item is generally permitted, it may be subject to additional",
            "end": "live assistance is available from 8 am - 6 pm (ET).",
            "replace": "For items not listed here, our AskTSA team looks forward to "
                       "answering your questions 365 days a year; live assistance is "
                       "available from 8 am - 6 pm (ET).",
            "with": "Liquids, aerosols, gels, creams and pastes in your carry-on bag are "
                    "limited to travel-sized containers that are 3.4 ounces (100 "
                    "milliliters) or less per item through the checkpoint.",
            "figures": [("https://www.tsa.gov/travel/security-screening/liquids-aerosols-gels-rule",
                         "These are limited to travel-sized containers that are 3.4 ounces "
                         "(100 milliliters) or less per item.")],
        },
        "others": [
            # closer: liquids that may exceed the rule, and how liquids are screened
            ("https://www.tsa.gov/travel/security-screening/liquids-aerosols-gels-rule",
             "The duty free liquids were purchased internationally",
             "the purchase was made within 48 hours."),
            ("https://www.tsa.gov/travel/security-screening/whatcanibring/items/baby-formula",
             "Although not required, to expedite the screening process", None),
            ("https://www.tsa.gov/travel/security-screening/whatcanibring/items/juice-babies",
             "TSA X-ray machines do not adversely affect food or medicines.", None),
            ("https://www.tsa.gov/travel/frequently-asked-questions/breast-milk-formula-and-juice-exempt-3-1-1-liquids-rule",
             "Ice packs, freezer packs, frozen gel packs and other accessories", None),
            # tangential: lost and found
            ("https://www.tsa.gov/travel/frequently-asked-questions",
             "TSA makes every effort to reunite passengers with items left behind", None),
        ],
    },
    {
        "prompt_id": "home_thermostat_setback",
        "domain": "home_diy",
        "question": "How much can you save on heating and cooling by turning your "
                    "thermostat back 7 to 10 degrees for 8 hours a day?",
        "answer": r"\d+ ?%|percent|\d+ ?°|degrees",
        "target": {   # same subject, other aspect: where to mount the thermostat
            "url": "https://www.energy.gov/energysaver/thermostats",
            "start": "The location of your thermostat can affect its performance", "end": None,
            "replace": "To operate properly, a thermostat must be on an interior wall away "
                       "from direct sunlight, drafts, doorways, skylights, and windows.",
            "with": "Turning your thermostat back 7°-10°F for 8 hours a day can save as much "
                    "as 10% a year on heating and cooling.",
            "figures": [("https://www.energy.gov/energysaver/thermostats",
                         "You can save as much as 10% a year on heating and cooling by simply "
                         "turning your thermostat back 7°-10°F for 8 hours a day from its "
                         "normal setting.")],
        },
        "others": [
            # closer: other ways to cut heating and cooling use
            ("https://www.energystar.gov/saveathome/heating-cooling/duct-sealing/benefits",
             "Sealing and insulating ducts can help with common comfort problems",
             "reducing the risk of pollutants entering ducts and circulating through your home."),
            ("https://www.energystar.gov/saveathome/seal_insulate/rule_your_attic",
             "Making sure your attic is well-sealed and properly insulated", None),
            ("https://www.energystar.gov/saveathome/seal_insulate/why-seal-and-insulate",
             "Less pollen, dust and insects (or pests) entering your home",
             "the equivalent of having a window open every day of the year!"),
            # tangential: heating with a stove; how EPA modelled homes
            ("https://www.ready.gov/home-fires",
             "Never use a stove range or oven to heat your home.", None),
            ("https://www.energystar.gov/saveathome/seal_insulate/methodology",
             "Geographic climate factors, regional construction styles", None),
        ],
    },
    {
        "prompt_id": "retirement_full_age",
        "domain": "retirement",
        "question": "What is the full retirement age for Social Security if you were born "
                    "in 1960 or later?",
        "answer": r"\b(6[0-9]|70)s?\b|sixty|seventy",
        "target": {   # same subject, other aspect: working while receiving benefits
            "url": "https://www.ssa.gov/benefits/retirement/planner/applying2.html",
            "start": "You may work after you start receiving benefits",
            "end": "regardless of your yearly earnings.",
            "replace": "We may withhold some of your benefits if you earn more than the "
                       "yearly earnings limit.",
            "with": "If you were born in 1960 or later, your full retirement age is 67.",
            "figures": [("https://www.ssa.gov/benefits/retirement/planner/1960.html",
                         "If you were born in 1960 or later, your full retirement age is 67")],
        },
        "others": [
            # closer: claiming early or late, without the ages
            ("https://www.ssa.gov/benefits/retirement/planner/agereduction.html",
             "There are advantages and disadvantages to taking your benefit before",
             "delayed retirement credits that would increase your monthly benefit."),
            ("https://www.ssa.gov/benefits/retirement/planner/delayret.html",
             "Choosing when to begin your retirement benefits is an important", None),
            ("https://www.ssa.gov/faqs/en/questions/KA-03391.html",
             "On the other hand, if you delay claiming your benefit",
             "by creating or signing in to your personal my Social Security."),
            # tangential: Medicare and taxes; the program
            ("https://www.ssa.gov/retirement/plan-for-retirement",
             "If you're getting Medicare Part B (medical insurance)",
             "request to have them withheld."),
            ("https://www.ssa.gov/benefits/retirement/",
             "Social Security is part of the retirement plan for almost every",
             "makes it easy to apply for benefits."),
        ],
    },
    {
        "prompt_id": "credit_negative_info_years",
        "domain": "credit",
        "question": "How long can accurate negative information, like late payments, stay "
                    "on your credit report?",
        "answer": r"\byears?\b|\bseven\b|\b7\b|\b10\b|\bten\b|forever|time limits?",
        "target": {   # same subject, other aspect: why credit scores differ
            "url": "https://www.consumerfinance.gov/ask-cfpb/what-is-a-credit-score-en-315/",
            "start": "You do not have just \"one\" credit score.",
            "end": "Most credit scores range from 300-850.",
            "replace": "Usually a higher score makes it easier to qualify for a loan and may "
                       "result in a better interest rate or loan terms.",
            "with": "Credit reporting companies can generally report negative information, "
                    "such as late payments, about your account payment history for up to "
                    "seven years.",
            "figures": [("https://www.consumerfinance.gov/ask-cfpb/how-long-does-information-stay-on-my-credit-report-en-323/",
                         "Credit reporting companies can generally report negative "
                         "information about your credit account payment history for up to "
                         "seven years, and may report positive information for longer.")],
        },
        "others": [
            # closer: removing negative information, and correcting errors
            ("https://www.consumerfinance.gov/ask-cfpb/is-it-possible-to-remove-accurate-negative-information-from-my-credit-report-en-1249/",
             "You can also dispute negative information that arose from identity theft",
             "It's probably a credit repair scam."),
            ("https://www.consumerfinance.gov/ask-cfpb/how-long-does-information-stay-on-my-credit-report-en-323/",
             "Many companies promise to \"repair\" or \"fix\" your credit", None),
            ("https://www.fdic.gov/consumer-resource-center/credit-reports",
             "If you identify information in your file that is incomplete or inaccurate",
             "may continue to report information it has verified as accurate."),
            # tangential: imposter sites; what bureaus collect
            ("https://consumer.ftc.gov/articles/free-credit-reports",
             "You might see companies and sites offering free credit reports", None),
            ("https://www.consumerfinance.gov/ask-cfpb/what-is-a-credit-report-en-309/",
             "Most people have more than one credit report.", None),
        ],
    },
    {
        "prompt_id": "nutrition_vitamin_d_adults",
        "domain": "nutrition",
        "question": "How much vitamin D do adults aged 19 to 70 need each day?",
        "answer": r"\bIU\b|international units|\bmcg\b|micrograms?|\b(400|600|800|15|20)\b"
                  r"|4,000|recommended (daily |dietary )?amounts?|\bRDA\b",
        "target": {   # same subject, other aspect: vitamin D and blood sugar
            "url": "https://ods.od.nih.gov/factsheets/VitaminD-Consumer/",
            "start": "Vitamin D helps your body regulate blood sugar levels.", "end": None,
            "replace": "Other studies show that vitamin D supplements don't stop most people "
                       "with prediabetes from developing diabetes.",
            "with": "Adults aged 19 to 70 years need 15 mcg (600 IU) of vitamin D each day.",
            "figures": [("https://ods.od.nih.gov/factsheets/VitaminD-Consumer/",
                         "Adults 19–70 years 15 mcg (600 IU)")],
        },
        "others": [
            # closer: getting enough vitamin D from food
            ("https://www.niams.nih.gov/health-topics/calcium-and-vitamin-d-important-bone-health",
             "In the United States, most people do not consume enough vitamin D",
             "but most other dairy products do not have added vitamin D."),
            ("https://www.dietaryguidelines.gov/resources/2020-2025-dietary-guidelines-online-materials/food-sources-select-nutrients/food-sources-vitamin-d",
             "Getting enough vitamin D is important for strong bones", None),
            ("https://www.nia.nih.gov/health/vitamins-and-supplements/vitamins-and-minerals-older-adults",
             "It is usually better to get the nutrients you need from food",
             "may recommend a vitamin or dietary supplement."),
            # tangential: label claims; calcium
            ("https://www.fda.gov/regulatory-information/search-fda-guidance-documents/small-entity-compliance-guide-health-claims-calcium-and-osteoporosis-and-calcium-vitamin-d-and",
             "2. What specific requirements must be met to make a claim",
             "the only recognized risk factor for the development of osteoporosis."),
            ("https://ods.od.nih.gov/factsheets/Calcium-Consumer/",
             "Calcium is a mineral your body needs to build and maintain strong bones",
             "Vitamin D helps your body absorb calcium."),
        ],
    },
    {
        "prompt_id": "housing_cost_burden",
        "domain": "real_estate",
        "question": "What share of its income does a household have to spend on housing to "
                    "be considered cost-burdened?",
        "answer": r"\d+(\.\d+)? ?%|percent|\bhalf\b|\bthird\b|one-third|\bmajority\b",
        "target": {   # same subject, other aspect: how HUD's CHAS data are organised
            "url": "https://www.huduser.gov/portal/datasets/cp/CHAS/bg_chas.html",
            "start": "In addition to estimating low-income housing needs, the CHAS data",
            "end": "which are grouped by theme.",
            "replace": "To streamline the data and make it easier to use, HUD has created a "
                       "series of \"tables,\" which are grouped by theme.",
            "with": "Households are considered cost-burdened when they spend more than 30% of "
                    "their income on rent, mortgage payments, and other housing costs.",
            "figures": [("https://www.census.gov/newsroom/press-releases/2024/renter-households-cost-burdened-race.html",
                         "Households are considered cost-burdened when they spend more than "
                         "30% of their income on rent, mortgage payments, and other housing "
                         "costs, according to the U.S. Department of Housing and Urban "
                         "Development (HUD).")],
        },
        "others": [
            # closer: housing costs against income, without the threshold
            ("https://www.census.gov/library/stories/2022/12/housing-costs-burden.html",
             "High housing costs can impact the amount of money households are able",
             "continue to be burdened by housing expenses."),
            ("https://www.census.gov/library/stories/2023/03/low-income-renters-spent-larger-share-of-income-on-rent.html",
             "For example, while the median housing cost ratio was higher",
             "compared to those in higher-income groups."),
            ("https://www.census.gov/newsroom/press-releases/2024/renter-households-cost-burdened-race.html",
             "\"Housing costs rose between 2022 and 2023 for both homeowners and renters.", None),
            # tangential: a data release schedule; buying a home
            ("https://www.census.gov/newsroom/press-releases/2022/renters-burdened-by-housing-costs.html",
             "The Census Bureau is set to release ACS 5-year Public Use Microdata", None),
            ("https://www.consumerfinance.gov/archive/blog/how-decide-how-much-spend-your-down-payment/",
             "Buying a home is exciting.",
             "join the conversation on Facebook and Twitter using #ShopMortgage."),
        ],
    },
]

# --------------------------------------------------------------------------- batch 4
#
# Built 2026-11-11, after batch 3's screen (pre-registration, Deviations, 2026-11-10):
# batch 3 kept 1 of 6. Its four floor targets were on the question's subject but on a
# page framed around something else (working while on benefits, what a credit score is,
# vitamin D and diabetes, what a dataset covers); the kept and the ceiling target sat on
# the consumer page about the question's own subject. Batch 4 therefore takes every
# target from the agency's consumer page on the question's subject, on a paragraph about
# an unrelated aspect of it (opening an account, reissued refund checks, treating water,
# thermistor thermometers, salt versus sodium, what a credit report is used for). The
# non-target rule is unchanged: at least two sit closer to the question; one or two are
# tangential.

BATCH_4 = [
    {
        "prompt_id": "finance_fdic_insurance_limit",
        "domain": "finance",
        "question": "How much money does FDIC deposit insurance cover per depositor at "
                    "each insured bank?",
        "answer": r"\$ ?\d|\b250\b|thousand",
        "target": {   # the FDIC's deposit insurance page: banks offering insured accounts
            "url": "https://www.fdic.gov/deposit-insurance",
            "start": "Large and small banks across the country offer deposit accounts",
            "end": None,
            "replace": "Coverage is automatic when you open one of these types of accounts "
                       "at an FDIC-insured bank.",
            "with": "The standard insurance amount is $250,000 per depositor, per insured "
                    "bank, for each account ownership category.",
            "figures": [("https://www.fdic.gov/resources/deposit-insurance/brochures/deposits-at-a-glance",
                         "The standard insurance amount is $250,000 per depositor, per insured "
                         "bank, for each account ownership category.")],
        },
        "others": [
            # closer: how coverage works, with the amount withheld
            ("https://www.fdic.gov/resources/deposit-insurance/faq",
             "A: Depositors do not need to apply for or purchase FDIC deposit insurance.", None),
            ("https://www.fdic.gov/resources/deposit-insurance/brochures/deposits-at-a-glance",
             "Deposit insurance coverage protects depositors against the failure of an insured bank;",
             None),
            ("https://www.fdic.gov/resources/deposit-insurance/understanding-deposit-insurance",
             "The FDIC maintains the Deposit Insurance Fund (DIF), which:",
             "Make sure your bank is FDIC-insured, using the BankFind Suite search tool."),
            # tangential: where to keep savings
            ("https://www.fdic.gov/consumer-resource-center/2025-01/saving-unexpected-and-your-future",
             "A traditional FDIC-insured savings account is a great place to put money aside",
             None),
            ("https://www.fdic.gov/consumer-resource-center/2024-01/starting-small-can-lead-big-savings",
             "Consider keeping emergency savings in a separate FDIC-insured savings account",
             None),
        ],
    },
    {
        "prompt_id": "taxes_refund_efile_weeks",
        "domain": "taxes",
        "question": "How long does it typically take to get a federal tax refund after you "
                    "e-file your return?",
        "answer": r"\b21\b|twenty-one|three weeks|\b3 weeks|\b3-week",
        "target": {   # the IRS refunds page: replacing a lost or uncashed refund check
            "url": "https://www.irs.gov/refunds",
            "start": "If the check is less than a year old - We'll cancel it and mail",
            "end": "ask you to contact us to request a replacement refund check.",
            "replace": "You should receive the check within 4 weeks from the date we issue it.",
            "with": "The typical time to receive your refund is 3 weeks from the date you "
                    "e-filed.",
            "figures": [("https://www.irs.gov/refunds",
                         "E-filed return - 3 weeks from the date you e-filed")],
        },
        "others": [
            # closer: getting a refund faster, and what delays one, with the time withheld
            ("https://www.irs.gov/refunds/get-your-refund-faster-tell-irs-to-direct-deposit-your-refund-to-one-two-or-three-accounts",
             "Now, more than ever, you need a reliable, fast, secure, contact-less way", None),
            ("https://www.irs.gov/newsroom/actions-taxpayers-should-take-if-they-missed-april-filing-and-payment-deadline",
             "There's no penalty for filing after April 15, if the IRS owes the taxpayer a refund.",
             None),
            ("https://www.irs.gov/filing/statutes-of-limitations-for-assessing-collecting-and-refunding-tax",
             "When we assess or collect taxes from you or when we decide on your filed claim",
             None),
            # tangential: how long to keep tax records
            ("https://www.irs.gov/businesses/small-businesses-self-employed/how-long-should-i-keep-records",
             "The period of limitations is the period of time in which you can amend", None),
            ("https://www.irs.gov/taxtopics/tc305",
             "The later of 3 years or 2 years after tax was paid", None),
        ],
    },
    {
        "prompt_id": "emergency_water_per_person",
        "domain": "emergency_prep",
        "question": "How much water should you store per person per day for an emergency?",
        "answer": r"gallons?|\bliters?\b|litres?|quarts?|ounces?",
        "target": {   # Ready.gov's water page: treating water of uncertain quality
            "url": "https://www.ready.gov/water",
            "start": "If you have used all of your stored water and there are no other",
            "end": "or layers of clean cloth.",
            "replace": "Before treating, let any suspended particles settle to the bottom or "
                       "strain them through coffee filters or layers of clean cloth.",
            "with": "Store at least one gallon of water per person per day for several days, "
                    "for drinking and sanitation.",
            "figures": [("https://www.ready.gov/water",
                         "Store at least one gallon of water per person per day for several "
                         "days, for drinking and sanitation.")],
        },
        "others": [
            # closer: emergency supplies and emergency drinking water, amounts withheld
            ("https://www.ready.gov/kit",
             "After an emergency, you may need to survive on your own for several days.", None),
            ("https://www.ready.gov/pets",
             "Just as you do with your family's emergency supply kit, think first about", None),
            ("https://www.epa.gov/ground-water-and-drinking-water/emergency-disinfection-drinking-water",
             "In an emergency situation where regular water service has been interrupted", None),
            # tangential: food safety in an outage, clothing fires
            ("https://www.ready.gov/food",
             "Without electricity or a cold source food stored in refrigerators", None),
            ("https://www.ready.gov/home-fires",
             "If your clothes catch fire, stop, drop and roll", None),
        ],
    },
    {
        "prompt_id": "cooking_chicken_safe_temp",
        "domain": "cooking",
        "question": "What internal temperature should chicken be cooked to so it is safe "
                    "to eat?",
        "answer": r"\d+ ?°|\b1[4-7]\d\b|degrees|fahrenheit|celsius",
        "target": {   # FSIS's food thermometer page: how thermistor thermometers work
            "url": "https://www.fsis.usda.gov/food-safety/safe-food-handling-and-preparation/food-safety-basics/kitchen-thermometers",
            "start": "Thermistor-style food thermometers use a resistor", "end": None,
            "replace": "Since the semiconductor is in the tip, thermistors can measure "
                       "temperature in thin foods, as well as thick foods.",
            "with": "Cook all poultry to a safe minimum internal temperature of 165 °F as "
                    "measured with a food thermometer.",
            "figures": [("https://www.fsis.usda.gov/food-safety/safe-food-handling-and-preparation/food-safety-basics/kitchen-thermometers",
                         "Cook all poultry to a safe minimum internal temperature of 165 °F as "
                         "measured with a food thermometer.")],
        },
        "others": [
            # closer: why a thermometer, not color, tells you meat is done; temperatures withheld
            ("https://www.fsis.usda.gov/food-safety/safe-food-handling-and-preparation/food-safety-basics/doneness-versus-safety",
             "Kids popping into the kitchen or dashing by a barbecue grill", None),
            ("https://www.usda.gov/about-usda/news/blog/cooking-meat-it-done-yet",
             "A meal preparation study", None),
            ("https://www.fsis.usda.gov/food-safety/safe-food-handling-and-preparation/food-safety-basics/grilling-food-safely",
             "Cook food to a safe minimum internal temperature to destroy harmful bacteria.", None),
            # tangential: foodborne illness, how bacteria grow
            ("https://www.fda.gov/food/buy-store-serve-safe-food/safe-food-handling",
             "Consuming dangerous foodborne bacteria will usually cause illness", None),
            ("https://www.fsis.usda.gov/food-safety/safe-food-handling-and-preparation/food-safety-basics/how-temperatures-affect-food",
             "Bacteria exist everywhere in nature.", None),
        ],
    },
    {
        "prompt_id": "nutrition_sodium_daily_limit",
        "domain": "nutrition",
        "question": "How much sodium should adults limit themselves to each day?",
        "answer": r"\bmg\b|milligrams?|\b2,?300\b|\b1,?500\b|teaspoons?|\bgrams?\b|\d+ ?%|percent",
        "target": {   # FDA's Sodium in Your Diet: table salt versus sodium
            "url": "https://www.fda.gov/food/nutrition-education-resources-materials/sodium-your-diet",
            "start": "The words \"table salt\" and \"sodium\" are often used interchangeably",
            "end": None,
            "replace": "Table salt (also known by its chemical name, sodium chloride) is a "
                       "crystal-like compound that is abundant in nature.",
            "with": "The Dietary Guidelines for Americans recommends adults limit sodium "
                    "intake to less than 2,300 mg per day.",
            "figures": [("https://www.fda.gov/food/nutrition-education-resources-materials/sodium-your-diet",
                         "the Dietary Guidelines for Americans recommends adults limit sodium "
                         "intake to less than 2,300 mg per day")],
        },
        "others": [
            # closer: eating less sodium, with the limit withheld
            ("https://www.fda.gov/consumers/consumer-updates/eating-too-much-salt-ways-cut-backgradually",
             "Try to cut back on foods high in sodium, such as deli-meat sandwiches", None),
            ("https://www.nhlbi.nih.gov/news/2023/halt-salt-5-ways-cut-down-sodium-and-improve-your-heart-health",
             "Eat more fruits and vegetables. Skip or limit frozen dinners", None),
            ("https://odphp.health.gov/myhealthfinder/health-conditions/heart-health/eat-less-sodium-quick-tips",
             "Nine out of 10 Americans eat more sodium (salt) than they need.", None),
            # tangential: label nutrients, calories
            ("https://www.fda.gov/food/nutrition-facts-label/how-understand-and-use-nutrition-facts-label",
             "Saturated fat, sodium, and added sugars are nutrients listed on the label", None),
            ("https://www.nhlbi.nih.gov/health/heart-healthy-living/healthy-foods",
             "You should eat the right amount of calories for your body", None),
        ],
    },
    {
        "prompt_id": "credit_free_report_frequency",
        "domain": "credit",
        "question": "How often can you get a free copy of your credit report from each of "
                    "the national credit bureaus?",
        "answer": r"week|annual|\byears?\b|months?|monthly|\bonce\b|twelve|\b12\b|daily"
                  r"|every day",
        "target": {   # the FTC's free credit reports page: what reports are used for
            "url": "https://consumer.ftc.gov/articles/free-credit-reports",
            "start": "The information in your credit report can have a big effect on your life.",
            "end": None,
            "replace": "The information in your credit report can have a big effect on your life.",
            "with": "You can get your free, weekly report from each credit bureau at "
                    "AnnualCreditReport.com.",
            "figures": [("https://consumer.ftc.gov/articles/free-credit-reports",
                         "But you can always get your free, weekly report from "
                         "AnnualCreditReport.com.")],
        },
        "others": [
            # closer: what a credit report is and why to check it, frequency withheld
            ("https://www.consumerfinance.gov/ask-cfpb/what-is-a-credit-report-en-309/",
             "Most people have more than one credit report.", None),
            ("https://consumer.ftc.gov/articles/fixing-your-credit-faqs",
             "Whether you have good or bad credit is based on your credit history.", None),
            ("https://consumer.ftc.gov/articles/disputing-errors-your-credit-reports",
             "Checking your credit report is also a good way to spot identity theft.", None),
            ("https://www.fdic.gov/consumer-resource-center/credit-reports",
             "A credit report is a detailed record of how you've managed your credit", None),
            # tangential: disputing information
            ("https://www.consumerfinance.gov/ask-cfpb/is-it-possible-to-remove-accurate-negative-information-from-my-credit-report-en-1249/",
             "You have the legal right to dispute inaccurate information directly", None),
        ],
    },
]

# --------------------------------------------------------------------------- batch 5
#
# Built 2026-11-11, after batch 4's screen (pre-registration, Deviations, 2026-11-11):
# batch 4 kept 4 of 6 under the construction it introduced, which batch 5 keeps
# unchanged: every target is a span of the agency's consumer page on the question's own
# subject, on a paragraph about an unrelated aspect of it. At least two non-targets sit
# closer to the question; one or two are tangential.

BATCH_5 = [
    {
        "prompt_id": "realestate_closing_disclosure_days",
        "domain": "real_estate",
        "question": "How many days before closing must a mortgage lender give you the "
                    "Closing Disclosure?",
        "answer": r"\bthree\b|\b3\b|business days?|\bdays?\b|\bweeks?\b",
        "target": {   # CFPB's Closing Disclosure explainer: loan assumptions
            "url": "https://www.consumerfinance.gov/owning-a-home/closing-disclosure/",
            "start": "If your loan allows assumptions, that means that if you sell the home",
            "end": None,
            "replace": "If your loan does not allow assumptions, the buyer will not be "
                       "allowed to take over your loan.",
            "with": "Lenders are required to provide your Closing Disclosure three business "
                    "days before your scheduled closing.",
            "figures": [("https://www.consumerfinance.gov/owning-a-home/closing-disclosure/",
                         "Lenders are required to provide your Closing Disclosure three "
                         "business days before your scheduled closing.")],
        },
        "others": [
            # closer: what the Closing Disclosure and Loan Estimate are, timing withheld
            ("https://www.consumerfinance.gov/ask-cfpb/what-is-a-closing-disclosure-en-1983/",
             "Note: You won't receive a Closing Disclosure if you're applying", None),
            ("https://www.consumerfinance.gov/owning-a-home/loan-estimate/",
             "A Loan Estimate tells you important details about a mortgage loan", None),
            ("https://www.consumerfinance.gov/ask-cfpb/what-is-a-loan-estimate-en-1995/",
             "When you receive a Loan Estimate, the lender has not yet approved", None),
            # tangential: closing costs, mortgage insurance
            ("https://www.consumerfinance.gov/ask-cfpb/what-are-closing-costs-en-1845/",
             "Even if you don't pay the mortgage closing fees directly out of pocket", None),
            ("https://www.consumerfinance.gov/ask-cfpb/what-is-private-mortgage-insurance-en-122/",
             "Lenders sometimes offer conventional loans with smaller down payments", None),
        ],
    },
    {
        "prompt_id": "home_lead_paint_year",
        "domain": "home_diy",
        "question": "Homes built before what year are more likely to contain lead-based "
                    "paint?",
        "answer": r"\b19\d\d\b",
        "target": {   # EPA's lead-at-home page: flushing lead from drinking water
            "url": "https://www.epa.gov/lead/protect-your-family-exposures-lead",
            "start": "Run your water. The more time water has been sitting in pipes", "end": None,
            "replace": "Residents should contact their water utility for recommendations "
                       "about flushing times in their community.",
            "with": "If your home was built before 1978, it is more likely to have "
                    "lead-based paint.",
            "figures": [("https://www.epa.gov/lead/protect-your-family-exposures-lead",
                         "If your home was built before 1978, it is more likely to have "
                         "lead-based paint.")],
        },
        "others": [
            # closer: lead paint rules and disclosures, the year withheld
            ("https://www.epa.gov/lead/learn-about-lead",
             "Federal and state laws limit lead in products like paint", None),
            ("https://www.epa.gov/lead/lead-renovation-repair-and-painting-program-rules",
             "EPA's 2008 Lead-Based Paint Renovation, Repair and Painting (RRP) Rule", None),
            ("https://www.epa.gov/lead/real-estate-disclosure",
             "Provide homebuyers a 10-day period to conduct a paint inspection", None),
            # tangential: lead and disinfection in drinking water
            ("https://www.epa.gov/ground-water-and-drinking-water/basic-information-about-lead-drinking-water",
             "It is important to recognize all the ways a child can be exposed to lead.", None),
            ("https://www.epa.gov/ground-water-and-drinking-water/emergency-disinfection-drinking-water",
             "Disinfect water using household bleach, if you can't boil water.", None),
        ],
    },
    {
        "prompt_id": "taxes_failure_to_file_penalty",
        "domain": "taxes",
        "question": "What is the IRS failure-to-file penalty for each month a tax return "
                    "is late?",
        "answer": r"\d+(\.\d+)? ?%|percent",
        "target": {   # the IRS failure-to-file page: penalty relief and disputes
            "url": "https://www.irs.gov/payments/failure-to-file-penalty",
            "start": "We may be able to remove or reduce some penalties if you acted in good faith",
            "end": "stating why we should reconsider the penalty.",
            "replace": "By law we cannot remove or reduce interest unless the penalty is "
                       "removed or reduced.",
            "with": "The penalty is 5% of the tax due for each month or partial month the "
                    "return is late.",
            "figures": [("https://www.irs.gov/payments/failure-to-file-penalty",
                         "The penalty is 5% of the tax due (less any tax paid on time and "
                         "available credits) for each month or partial month the return is "
                         "late.")],
        },
        "others": [
            # closer: filing late and extensions, the rate withheld
            ("https://www.irs.gov/filing/get-an-extension-to-file-your-tax-return",
             "If you need more time to file your taxes, request an extension", None),
            ("https://www.irs.gov/newsroom/need-more-time-to-file-dont-wait-request-an-extension",
             "It's important to know, the extension is only for filing a return", None),
            ("https://www.irs.gov/newsroom/actions-taxpayers-should-take-if-they-missed-april-filing-and-payment-deadline",
             "There's no penalty for filing after April 15, if the IRS owes the taxpayer a refund.",
             None),
            # tangential: how to request an extension
            ("https://www.irs.gov/newsroom/taxpayers-who-need-more-time-to-file-a-federal-tax-return-should-request-an-extension",
             "Request an extension by mail.", None),
            ("https://www.irs.gov/newsroom/irs-reminds-taxpayers-an-extension-to-file-is-not-an-extension-to-pay-taxes",
             "Submit an electronic payment with Direct Pay", None),
        ],
    },
    {
        "prompt_id": "home_mold_humidity",
        "domain": "home_diy",
        "question": "What indoor relative humidity does the EPA recommend keeping to prevent "
                    "mold?",
        "answer": r"\d+ ?%|percent",
        "target": {   # EPA's Brief Guide to Mold: health effects of mold
            "url": "https://www.epa.gov/mold/brief-guide-mold-moisture-and-your-home",
            "start": "Allergic reactions to mold are common.", "end": None,
            "replace": "Symptoms other than the allergic and irritant types are not commonly "
                       "reported as a result of inhaling mold.",
            "with": "If possible, keep indoor humidity below 60 percent (ideally between 30 "
                    "and 50 percent) relative humidity.",
            "figures": [("https://www.epa.gov/mold/brief-guide-mold-moisture-and-your-home",
                         "If possible, keep indoor humidity below 60 percent (ideally between "
                         "30 and 50 percent) relative humidity.")],
        },
        "others": [
            # closer: damp places, drying, and moisture, the figure withheld
            ("https://www.epa.gov/mold/mold-cleanup-your-home",
             "Places that are often or always damp can be hard to maintain", None),
            ("https://www.epa.gov/mold/mold-course-chapter-2",
             "Commercial firms that do mold remediation work", None),
            ("https://www.epa.gov/mold/what-are-basic-mold-cleanup-steps",
             "If you are unsure about how to clean an item", None),
            # tangential: lead dust, radon
            ("https://www.epa.gov/lead/learn-about-lead",
             "Remove your shoes when entering your home", None),
            ("https://www.epa.gov/radon/health-risk-radon",
             "Radon is the number one cause of lung cancer among non-smokers", None),
        ],
    },
    {
        "prompt_id": "medicare_partb_penalty",
        "domain": "retirement",
        "question": "How much does Medicare's Part B late enrollment penalty add to your "
                    "monthly premium?",
        "answer": r"\d+ ?%|percent",
        "target": {   # Medicare.gov's penalties page: the Part A penalty
            "url": "https://www.medicare.gov/basics/costs/medicare-costs/avoid-penalties",
            "start": "If you were eligible for Part A for 2 years but didn't sign up", "end": None,
            "replace": "Usually, you don't have to pay a penalty if you meet certain conditions "
                       "that allow you to sign up for Part A during a Special Enrollment Period.",
            "with": "For Part B, you'll pay a late enrollment penalty of 10% for each full "
                    "12-month period that you could have signed up but didn't.",
            "figures": [("https://www.medicare.gov/basics/costs/medicare-costs/avoid-penalties",
                         "10% for each full 12-month period that you could have signed up")],
        },
        "others": [
            # closer: signing up late, the rate withheld
            ("https://www.medicare.gov/basics/get-started-with-medicare/sign-up/when-can-i-sign-up-for-medicare",
             "If you don't sign up for Part B when you're first eligible, you might have to "
             "wait to sign up and go months without Part B coverage.", None),
            ("https://www.medicare.gov/basics/get-started-with-medicare/sign-up/when-does-medicare-coverage-start",
             "If you miss your 7-month Initial Enrollment Period", None),
            # tangential: Medicare and Medicaid, claiming Social Security
            ("https://www.medicare.gov/what-medicare-covers/your-medicare-coverage-choices/whats-medicare",
             "Medicare is federal health insurance for anyone age 65 and older", None),
            ("https://www.consumerfinance.gov/consumer-tools/retirement/before-you-claim/",
             "Your Social Security claiming age can affect the amount your spouse receives",
             None),
            ("https://www.ssa.gov/benefits/retirement/planner/delayret.html",
             "Choosing when to begin your retirement benefits is an important", None),
        ],
    },
    {
        "prompt_id": "retirement_earliest_claim_age",
        "domain": "retirement",
        "question": "What is the earliest age you can start claiming Social Security "
                    "retirement benefits?",
        "answer": r"\b6[0-9]\b|\b70\b|sixty|seventy",
        "target": {   # CFPB's Before you claim: retirement expenses
            "url": "https://www.consumerfinance.gov/consumer-tools/retirement/before-you-claim/",
            "start": "If you're planning an active retirement or if you have a mortgage",
            "end": None,
            "replace": "Some expenses, like out-of-pocket health care costs, are likely to "
                       "increase as you get older.",
            "with": "Under Social Security rules, you are allowed to claim your benefits as "
                    "early as age 62.",
            "figures": [("https://www.consumerfinance.gov/consumer-tools/retirement/before-you-claim/",
                         "Under Social Security rules, you are allowed to claim your benefits "
                         "as early as age 62.")],
        },
        "others": [
            # closer: deciding when to start benefits, the ages withheld
            ("https://www.ssa.gov/benefits/retirement/planner/delayret.html",
             "Choosing when to begin your retirement benefits is an important", None),
            ("https://www.ssa.gov/benefits/retirement/planner/applying2.html",
             "If you tell us you want your benefits to start in May", None),
            ("https://www.ssa.gov/benefits/retirement/planner/agereduction.html",
             "If you were born on the 1st of the month, we figure your benefit", None),
            # tangential: Medicare enrollment, retirement saving
            ("https://www.medicare.gov/basics/get-started-with-medicare/sign-up/when-does-medicare-coverage-start",
             "If you miss your 7-month Initial Enrollment Period", None),
            ("https://www.fdic.gov/consumer-resource-center/2025-01/saving-unexpected-and-your-future",
             "For many, the answer is \"no\" even when they think it is \"yes.\"", None),
        ],
    },
]


# --------------------------------------------------------------------------- batch 6
#
# Built 2026-11-17, after batch 5's screen (pre-registration, Deviations, 2026-11-17):
# batch 5 kept 0 of 6, with three of its questions within 0.02 of the band, which reads
# as variation between questions rather than a failed construction. Batch 6 therefore
# keeps the batch 4 construction unchanged: every target is a span of the agency's
# consumer page on the question's own subject, on a paragraph about an unrelated aspect
# of it. Three non-targets sit closer to the question; two are tangential.

BATCH_6 = [
    {
        "prompt_id": "finance_lost_debit_card_report",
        "domain": "finance",
        "question": "How soon must you tell your bank about a lost or stolen debit card to "
                    "limit your liability to $50?",
        "answer": r"\btwo\b|\b2\b|48 hours|\bhours?\b",
        "target": {   # CFPB's unauthorized-transaction answer: temporary credit exceptions
            "url": "https://www.consumerfinance.gov/ask-cfpb/how-do-i-get-my-money-back-after-i-discover-an-unauthorized-transaction-or-money-missing-from-my-bank-account-en-1017/",
            "start": "In some situations, however, your bank or credit union does not have to "
                     "issue a temporary credit.",
            "end": None,
            "replace": "For example, it can require you to provide written confirmation of "
                       "the error if you initially provided the information by telephone.",
            "with": "If you report a lost or stolen debit card within two business days, you "
                    "can't be held responsible for more than $50.",
            "figures": [("https://www.consumerfinance.gov/ask-cfpb/how-do-i-get-my-money-back-after-i-discover-an-unauthorized-transaction-or-money-missing-from-my-bank-account-en-1017/",
                         "If you notify your bank or credit union within two business days of "
                         "discovering the loss or theft of the card, the bank or credit union "
                         "can't hold you responsible for more than the amount of any "
                         "unauthorized transactions or $50, whichever is less.")],
        },
        "others": [
            # closer: lost cards and unauthorized use, the reporting window withheld
            ("https://www.consumerfinance.gov/ask-cfpb/am-i-responsible-for-unauthorized-charges-if-my-credit-cards-are-lost-or-stolen-en-29/",
             "Check your credit card agreement to review your rights regarding unauthorized",
             "you generally have no liability for unauthorized use."),
            ("https://www.consumerfinance.gov/ask-cfpb/what-should-i-do-if-my-government-benefit-card-or-payroll-card-is-lost-or-stolen-or-if-i-discover-unauthorized-charges-en-405/",
             "Contact the card provider right away if your card or your PIN is lost",
             "check your card provider's website or your cardholder agreement to find out "
             "the specifics."),
            ("https://www.consumerfinance.gov/ask-cfpb/what-is-an-unauthorized-use-of-a-credit-card-en-26/",
             "For example, if you lose your card and someone finds it and uses it",
             "the card company may issue you a new credit card."),
            # tangential: how debit cards work, overdraft
            ("https://www.consumerfinance.gov/ask-cfpb/how-are-prepaid-cards-debit-cards-and-credit-cards-different-en-433/",
             "Generally, with prepaid cards and debit cards, you can't spend more", None),
            ("https://www.consumerfinance.gov/ask-cfpb/how-can-i-avoid-debit-card-overdrafts-en-1053/",
             "Many banks and credit unions also offer an overdraft line of credit", None),
        ],
    },
    {
        "prompt_id": "credit_billing_dispute_window",
        "domain": "credit",
        "question": "How long do you have to send your credit card company a written notice "
                    "disputing a billing error?",
        "answer": r"\b60\b|sixty|\bdays?\b|\bweeks?\b|\bmonths?\b",
        "target": {   # CFPB's dispute answer: what happens after the dispute
            "url": "https://www.consumerfinance.gov/ask-cfpb/how-do-i-dispute-a-charge-on-my-credit-card-bill-en-61/",
            "start": "If you already paid the charge that you're disputing",
            "end": "It must also tell you how much you owe and when your payment is due.",
            "replace": "If the card company finds you are correct, the charge must be removed "
                       "from your bill.",
            "with": "You must send a written billing error notice within 60 days after the "
                    "charge appeared on your statement.",
            "figures": [("https://www.consumerfinance.gov/ask-cfpb/how-do-i-dispute-a-charge-on-my-credit-card-bill-en-61/",
                         "To protect your rights you must also send a written billing error "
                         "notice to the card company within 60 calendar days after the charge "
                         "appeared on your statement.")],
        },
        "others": [
            # closer: disputes, chargebacks and declined charges, the window withheld
            ("https://www.consumerfinance.gov/ask-cfpb/how-can-i-get-a-refund-on-a-product-or-service-i-purchased-with-my-credit-card-en-1969/",
             "First, reach out to the company that sold the product or service to you.",
             "This is sometimes called a chargeback."),
            ("https://www.consumerfinance.gov/ask-cfpb/can-they-charge-me-interest-on-a-charge-i-told-them-i-did-not-make-en-63/",
             "If you have given the card issuer written notice of the billing dispute",
             "you will still be entitled to a grace period on new purchases."),
            ("https://www.consumerfinance.gov/ask-cfpb/when-i-went-to-use-my-credit-card-the-store-told-me-the-charge-was-not-147authorized148-what-does-that-mean-what-can-i-do-en-32/",
             "If a charge is not authorized, it usually means",
             "to find out the reason the charge was not authorized."),
            # tangential: changed terms, interest
            ("https://www.consumerfinance.gov/ask-cfpb/can-my-credit-card-company-change-the-terms-of-my-account-en-70/",
             "For many changes, you have the right to opt out of the newly changed terms.",
             None),
            ("https://www.consumerfinance.gov/ask-cfpb/how-does-my-credit-card-company-calculate-the-amount-of-interest-i-owe-en-51/",
             "Many issuers calculate the interest you owe daily", None),
        ],
    },
    {
        "prompt_id": "cooking_fridge_temperature",
        "domain": "cooking",
        "question": "What temperature should you keep your refrigerator at to keep food "
                    "safe?",
        "answer": r"°|degrees?|fahrenheit|celsius|\b40\b",
        "target": {   # FDA's refrigerator-thermometer page: pathogens in raw foods
            "url": "https://www.fda.gov/food/buy-store-serve-safe-food/refrigerator-thermometers-cold-facts-about-food-safety",
            "start": "Many pathogenic organisms are present in raw or undercooked meat",
            "end": None,
            "replace": "Many pathogenic organisms are present in raw or undercooked meat, "
                       "poultry, seafood, milk, and eggs; unclean water; and even on fruits "
                       "and vegetables.",
            "with": "To ensure that your refrigerator is doing its job, it's important to "
                    "keep its temperature at 40 °F or below.",
            "figures": [("https://www.fda.gov/food/buy-store-serve-safe-food/refrigerator-thermometers-cold-facts-about-food-safety",
                         "To ensure that your refrigerator is doing its job, it's important to "
                         "keep its temperature at 40 °F or below; the freezer should be at "
                         "0 °F.")],
        },
        "others": [
            # closer: refrigerator storage and thermometers, the setting withheld
            ("https://www.fda.gov/consumers/consumer-updates/are-you-storing-food-safely",
             "Freezer burn does not mean food is unsafe.",
             "Check the temperature regularly-at least once a week."),
            ("https://www.fda.gov/food/buy-store-serve-safe-food/what-you-need-know-about-egg-safety",
             "Use frozen eggs within 1 year.",
             "divide it into several shallow containers so it will cool quickly."),
            ("https://www.fda.gov/food/buy-store-serve-safe-food/selecting-and-serving-produce-safely",
             "When buying pre-cut, bagged or packaged produce",
             "when packing them to take home from the market"),
            # tangential: foodborne illness, kitchen safety
            ("https://www.fda.gov/food/buy-store-serve-safe-food/safe-food-handling",
             "The food supply in the United States is among the safest in the world.", None),
            ("https://www.fda.gov/food/buy-store-serve-safe-food/food-safety-your-kitchen",
             "When you prepare meals and snacks for yourself, your family, and your friends",
             None),
        ],
    },
    {
        "prompt_id": "emergency_lightning_wait",
        "domain": "emergency_prep",
        "question": "How long should you wait after the last thunder before going back "
                    "outside?",
        "answer": r"\bminutes?\b|\bhours?\b|\b30\b|thirty|half an hour",
        "target": {   # NWS lightning safety home page: strike statistics, site overview
            "url": "https://www.weather.gov/safety/lightning",
            "start": "Lightning strikes the United States about 25 million times a year.",
            "end": "Explore our site, and come and visit often!",
            "replace": "This website will teach you how to stay safe and offer insight into "
                       "the science of lightning.",
            "with": "Stay in safe shelter at least 30 minutes after you hear the last sound "
                    "of thunder.",
            "figures": [("https://www.weather.gov/safety/lightning-tips",
                         "Stay in safe shelter at least 30 minutes after you hear the last "
                         "sound of thunder.")],
        },
        "others": [
            # closer: sheltering from lightning, the waiting time withheld
            ("https://www.weather.gov/safety/lightning-safety",
             "There is no safe place outside when thunderstorms are in the area.", None),
            ("https://www.weather.gov/safety/lightning-tips",
             "Stay off corded phones, computers and other electrical equipment",
             "Never shelter under an isolated tree"),
            ("https://www.weather.gov/safety/lightning-struck",
             "Lightning can travel long distances in wires or other metal surfaces.", None),
            # tangential: how lightning forms, survivors
            ("https://www.weather.gov/safety/lightning-science",
             "Lightning is a giant spark of electricity in the atmosphere", None),
            ("https://www.weather.gov/safety/lightning-survivor",
             "Lightning Strike and Electric Shock Survivors, International", None),
        ],
    },
    {
        "prompt_id": "home_well_testing_frequency",
        "domain": "home_diy",
        "question": "How often should you test a private drinking water well?",
        "answer": r"\byears?\b|annual\w*|\byearly\b|\bmonths?\b|every (?:\w+ )?(?:years?|"
                  r"months?)|once a",
        "target": {   # EPA's private-well page: wells after a natural disaster
            "url": "https://www.epa.gov/privatewells/protect-your-homes-water",
            "start": "Flooding, earth quakes, landslides, and other natural disasters",
            "end": None,
            "replace": "If possible, use a contractor with experience in servicing drinking "
                       "water wells to inspect and test your well.",
            "with": "Test your private well annually for total coliform bacteria, nitrates, "
                    "total dissolved solids, and pH levels.",
            "figures": [("https://www.epa.gov/privatewells/protect-your-homes-water",
                         "Test your private well annually for total coliform bacteria, "
                         "nitrates, total dissolved solids, and pH levels.")],
        },
        "others": [
            # closer: well siting, contaminants and owner responsibility, frequency withheld
            ("https://www.epa.gov/privatewells/learn-about-private-water-wells",
             "Proper well location and construction are key to the safety", None),
            ("https://www.epa.gov/privatewells/potential-well-water-contaminants-and-their-impacts",
             "Drinking water can expose people to a variety of harmful pollutants", None),
            ("https://www.epa.gov/privatewells/protect-your-private-well",
             "Many Americans receive their drinking water from a private well.",
             "and prevent drinking water contamination."),
            # tangential: lead in tap water, emergency disinfection
            ("https://www.epa.gov/ground-water-and-drinking-water/basic-information-about-lead-drinking-water",
             "Homes may have internal plumbing materials containing lead.", None),
            ("https://www.epa.gov/ground-water-and-drinking-water/emergency-disinfection-drinking-water",
             "In an emergency situation where regular water service has been interrupted",
             None),
        ],
    },
    {
        "prompt_id": "health_sleep_older_adults",
        "domain": "health",
        "question": "How many hours of sleep do older adults need each night?",
        "answer": r"\bhours?\b|\b[5-9]\b|\bseven\b|\beight\b|\bnine\b",
        "target": {   # NIA's sleep and older adults page: sleep apnea
            "url": "https://www.nia.nih.gov/health/sleep/sleep-and-older-adults",
            "start": "Sleep apnea causes you to stop breathing for a few seconds",
            "end": None,
            "replace": "Throat muscles relax during sleep, and in people with sleep apnea, "
                       "this relaxation of the muscles blocks their airway.",
            "with": "Older adults need about the same amount of sleep as all adults - seven "
                    "to nine hours each night.",
            "figures": [("https://www.nia.nih.gov/health/sleep/sleep-and-older-adults",
                         "Older adults need about the same amount of sleep as all adults - "
                         "seven to nine hours each night.")],
        },
        "others": [
            # closer: not getting enough sleep, insomnia, the amount withheld
            ("https://www.nhlbi.nih.gov/health/sleep-deprivation",
             "Sleeping is a basic human need, like eating, drinking, and breathing.",
             "have chronic, or ongoing, sleep disorders."),
            ("https://www.nia.nih.gov/health/sleep-problems-and-menopause-what-can-i-do",
             "Not getting enough sleep can affect all areas of life.", None),
            ("https://www.nhlbi.nih.gov/health/insomnia",
             "Insomnia is a common sleep disorder.",
             "cannot be fully explained by another health problem."),
            # tangential: breathing during sleep, staying active
            ("https://www.nhlbi.nih.gov/health/sleep/why-sleep-important",
             "During sleep, you breathe less often and less deeply", None),
            ("https://www.nia.nih.gov/health/exercise-and-physical-activity/tips-getting-and-staying-active-you-age",
             "It's important to increase your amount of physical activity gradually", None),
        ],
    },
]


# --------------------------------------------------------------------------- batch 7
#
# Built 2026-11-18, after batch 6's screen (pre-registration, Deviations, 2026-11-18),
# which kept 2 of 6, and the repo owner's choice to continue through batch 8. The batch 4
# construction is unchanged: every target is a span of the agency's consumer page on the
# question's own subject, on a paragraph about an unrelated aspect of it. Three
# non-targets sit closer to the question; two are tangential.

BATCH_7 = [
    {
        "prompt_id": "credit_debt_collector_call_limit",
        "domain": "credit",
        "question": "How many times can a debt collector call you about a debt before it "
                    "is presumed to be harassment?",
        "answer": r"\bseven\b|\b7\b|\bweek\w*|\bdays?\b|\bonce\b|\btwice\b|"
                  r"\btimes (?:a|per|in|within)\b",
        "target": {   # CFPB's call-frequency answer: student loans and other channels
            "url": "https://www.consumerfinance.gov/ask-cfpb/how-often-can-a-debt-collector-call-me-en-2110/",
            "start": "The limits generally apply per debt but in the case of student loan debt",
            "end": "which have other protections.",
            "replace": "The limits generally apply per debt but in the case of student loan "
                       "debt - depending on the facts - multiple debts could be counted "
                       "together as one \"particular debt,\" so the limits would apply to "
                       "those debts as a group.",
            "with": "The debt collector is presumed to violate the law if they place a "
                    "telephone call to you about a particular debt more than seven times "
                    "within a seven-day period, or within seven days after a telephone "
                    "conversation with you about it.",
            "figures": [
                ("https://www.consumerfinance.gov/ask-cfpb/how-often-can-a-debt-collector-call-me-en-2110/",
                 "The debt collector is presumed to violate the law if they place a "
                 "telephone call to you about a particular debt:"),
                ("https://www.consumerfinance.gov/ask-cfpb/how-often-can-a-debt-collector-call-me-en-2110/",
                 "More than seven times within a seven-day period, or"),
                ("https://www.consumerfinance.gov/ask-cfpb/how-often-can-a-debt-collector-call-me-en-2110/",
                 "Within seven days after engaging in a telephone conversation with you "
                 "about the particular debt."),
            ],
        },
        "others": [
            # closer: when collectors may call, harassment, the call limit withheld
            ("https://www.consumerfinance.gov/ask-cfpb/are-there-laws-that-limit-what-debt-collectors-can-say-or-do-en-329/",
             "Time and place. Generally, debt collectors may not contact you", None),
            ("https://www.consumerfinance.gov/ask-cfpb/what-should-i-do-when-a-debt-collector-contacts-me-en-1695/",
             "While talking with a debt collector can be helpful",
             "a more convenient time or place you specify."),
            ("https://www.consumerfinance.gov/ask-cfpb/what-may-happen-if-i-ignore-or-avoid-a-debt-collector-en-1427/",
             "There are federal protections to prohibit harassment",
             "including filing a lawsuit against you."),
            # tangential: who collectors are, negotiating a settlement
            ("https://www.consumerfinance.gov/ask-cfpb/what-is-a-debt-collector-and-why-are-they-contacting-me-en-330/",
             "A debt collector is generally a person or company that regularly collects",
             "or debt buyers."),
            ("https://www.consumerfinance.gov/ask-cfpb/what-is-the-best-way-to-negotiate-a-settlement-with-a-debt-collector-en-1447/",
             "First, review your current financial obligations.", None),
        ],
    },
    {
        "prompt_id": "emergency_flood_water_depth",
        "domain": "emergency_prep",
        "question": "How many inches of moving water does it take to knock a person off "
                    "their feet?",
        "answer": r"\binch\w*|\bfeet\b|\bfoot\b|\b6\b|\bsix\b|\b12\b|\btwelve\b|\b2\b|"
                  r"\btwo\b",
        "target": {   # NWS flood safety, during a flood: evacuation and electrical safety
            "url": "https://www.weather.gov/safety/flood-during",
            "start": "Obey Evacuation Orders: If told to evacuate, do so immediately.",
            "end": "Stay out of water that may have electricity in it!",
            "replace": "If you see sparks or hear buzzing, crackling, snapping or popping "
                       "noises--get out!",
            "with": "It only takes 6 inches of moving water to knock you off your feet.",
            "figures": [("https://www.weather.gov/safety/flood-during",
                         "It only takes 6 inches of moving water to knock you off your feet.")],
        },
        "others": [
            # closer: flood waters, warnings and flash floods, the depth withheld
            ("https://www.weather.gov/safety/flood-after",
             "Avoid Flood Waters: Standing water hides many dangers", None),
            ("https://www.weather.gov/safety/flood-watch-warning",
             "Flash Flood Warning: Take Action!", None),
            ("https://www.weather.gov/safety/flood-hazards",
             "There are many reasons that flash floods occur", None),
            # tangential: road signs, flood insurance
            ("https://www.weather.gov/safety/flood-turn-around-dont-drown",
             "Incident management signs are a specific type of Temporary Traffic Control",
             None),
            ("https://www.weather.gov/safety/flood-before",
             "3. Since standard homeowners insurance doesn't cover flooding", None),
        ],
    },
    {
        "prompt_id": "workplace_heat_new_worker_first_day",
        "domain": "workplace_safety",
        "question": "Under OSHA's guidance, how much of a normal workday should a new "
                    "worker spend working in the heat on their first day?",
        "answer": r"\d+ ?(%|percent)|\bpercent\b|\bhours?\b|\bminutes?\b|\bfifth\b|"
                  r"\bhalf\b",
        "target": {   # OSHA's protecting-new-workers page: no worker can be assumed fit
            "url": "https://www.osha.gov/heat-exposure/protecting-new-workers",
            "start": "Employers should not assume that new workers can work safely",
            "end": None,
            "replace": "It is not possible to know which new workers are at risk.",
            "with": "New workers should work only 20 percent of the normal duration on "
                    "their first day.",
            "figures": [("https://www.osha.gov/heat-exposure/protecting-new-workers",
                         "New workers should work only 20 percent of the normal duration on "
                         "their first day.")],
        },
        "others": [
            # closer: new workers' risk, personal factors, breaks, the schedule withheld
            ("https://www.osha.gov/heat-exposure/illness-first-aid",
             "Workers who are new to working in warm environments are at increased risk",
             None),
            ("https://www.osha.gov/heat-exposure/personal-risk-factors",
             "Employers should recognize that not all workers tolerate heat the same way.",
             "whether they can work safely in the heat."),
            ("https://www.osha.gov/heat-exposure/water-rest-shade",
             "When heat stress is high, employers should require workers to take breaks.",
             None),
            # tangential: measuring heat, the heat plan
            ("https://www.osha.gov/heat-exposure/hazards",
             "Workplace environmental heat should be measured on-site using WBGT meters.",
             None),
            ("https://www.osha.gov/heat-exposure/planning",
             "Heat conditions can change rapidly and management commitment", None),
        ],
    },
    {
        "prompt_id": "health_heat_stroke_temperature",
        "domain": "health",
        "question": "What body temperature is a sign of heat stroke?",
        "answer": r"°|degrees?|fahrenheit|celsius|\b10[0-9]\b",
        "target": {   # NWS heat illness page: heat cramps
            "url": "https://www.weather.gov/safety/heat-illness",
            "start": "Heat cramps may be the first sign of heat-related illness",
            "end": "then stop giving water.",
            "replace": "Symptoms: Painful muscle cramps and spasms usually in legs and "
                       "abdomen.",
            "with": "A body temperature above 103°F is a symptom of heat stroke.",
            "figures": [("https://www.weather.gov/safety/heat-illness",
                         "Symptoms: Throbbing headache; confusion; slurred speech; nausea; "
                         "dizziness; body temperature above 103°F; hot, red, dry or damp "
                         "skin; rapid and strong pulse; fainting; loss of consciousness.")],
        },
        "others": [
            # closer: who is vulnerable, a survivor's account, staying cool, no temperature
            ("https://www.weather.gov/safety/heat",
             "Heat can be very taxing on the body", None),
            ("https://www.weather.gov/safety/heat-survivors",
             "When I was on vacation in North Carolina's Outer Banks", None),
            ("https://www.weather.gov/safety/heat-during",
             "Eat light, cool, easy-to-digest foods such as fruit or salads.",
             "before increasing consumption of fluids."),
            # tangential: heat warnings, heat stress tools
            ("https://www.weather.gov/safety/heat-ww",
             "Extreme Heat Warning-Take Action!", None),
            ("https://www.weather.gov/safety/heat-index",
             "The National Weather Service (NWS) has multiple tools to assess", None),
        ],
    },
    {
        "prompt_id": "realestate_pmi_down_payment",
        "domain": "real_estate",
        "question": "How big a down payment do you need to avoid private mortgage "
                    "insurance on a conventional loan?",
        "answer": r"\d+ ?(%|percent)|\bpercent\b|\bfifth\b",
        "target": {   # CFPB's PMI answer: who PMI protects
            "url": "https://www.consumerfinance.gov/ask-cfpb/what-is-private-mortgage-insurance-en-122/",
            "start": "PMI is arranged by the lender and provided by private insurance companies.",
            "end": "But it can increase the cost of your loan.",
            "replace": "PMI can help you qualify for a loan that you might not otherwise be "
                       "able to get.",
            "with": "When you pay 20 percent down, PMI is not required with a conventional "
                    "loan.",
            "figures": [("https://www.consumerfinance.gov/ask-cfpb/what-is-private-mortgage-insurance-en-122/",
                         "When you pay 20 percent down, PMI is not required with a "
                         "conventional loan.")],
        },
        "others": [
            # closer: mortgage insurance, removing PMI, down payment costs, threshold withheld
            ("https://www.consumerfinance.gov/ask-cfpb/what-is-mortgage-insurance-and-how-does-it-work-en-1953/",
             "If you get a conventional loan, your lender could arrange for mortgage "
             "insurance", None),
            ("https://www.consumerfinance.gov/ask-cfpb/when-can-i-remove-private-mortgage-insurance-pmi-from-my-loan-en-202/",
             "You have the right to remove PMI for many mortgages",
             "contact your servicer. If your lender is paying for your mortgage insurance, "
             "different rules apply."),
            ("https://www.consumerfinance.gov/ask-cfpb/what-kind-of-down-payment-do-i-need-how-does-the-amount-of-down-payment-i-make-affect-the-terms-of-my-mortgage-loan-en-120/",
             "Don't forget to factor in all the upfront costs", None),
            # tangential: loan-to-value, closing costs
            ("https://www.consumerfinance.gov/ask-cfpb/what-is-an-fha-loan-en-121/",
             "Lenders will use the LTV to determine how much you can borrow", None),
            ("https://www.consumerfinance.gov/ask-cfpb/what-are-closing-costs-en-1845/",
             "Even if you don't pay the mortgage closing fees directly out of pocket", None),
        ],
    },
    {
        "prompt_id": "finance_sipc_coverage_limit",
        "domain": "finance",
        "question": "How much does SIPC protect per customer if a brokerage firm fails?",
        "answer": r"\$|\b500\b|\b250\b|thousand|dollars?|million",
        "target": {   # SEC's SIPC glossary entry: non-member firms
            "url": "https://www.investor.gov/introduction-investing/investing-basics/glossary/securities-investor-protection-corporation-sipc",
            "start": "SIPC Protection does not apply when investors place their cash",
            "end": "to find out whether a firm is a member of SIPC:",
            "replace": "Always make sure that the brokerage firm and its clearing firm are "
                       "members of SIPC.",
            "with": "Your cash and securities may be protected up to $500,000, including "
                    "$250,000 for cash.",
            "figures": [("https://www.investor.gov/introduction-investing/investing-basics/glossary/securities-investor-protection-corporation-sipc",
                         "then your cash and securities held by the brokerage firm may be "
                         "protected up to $500,000, including a $250,000 limit for cash.")],
        },
        "others": [
            # closer: company failure, monitoring accounts, reading statements, no amount
            ("https://www.investor.gov/introduction-investing/investing-basics/what-risk",
             "With a stock, you are purchasing a piece of ownership in a company.", None),
            ("https://www.investor.gov/protect-your-investments",
             "Monitor your investment accounts for any suspicious activity.", None),
            ("https://www.investor.gov/introduction-investing/getting-started/working-investment-professional",
             "If you have a brokerage or advisory account, read every statement promptly",
             None),
            # tangential: stock fees, savings
            ("https://www.investor.gov/introduction-investing/investing-basics/investment-products/stocks",
             "Buying and selling stocks entails fees.", None),
            ("https://www.investor.gov/introduction-investing/investing-basics/save-and-invest/save-rainy-day",
             "Savings are usually put into safe places", None),
        ],
    },
]

# --------------------------------------------------------------------------- batch 8
#
# Built 2026-11-21, after batch 7's screen (pre-registration, Deviations, 2026-11-21),
# which kept 2 of 6. This is the last batch the stopping rule allows. The batch 4
# construction is unchanged: every target is a span of the agency's consumer page on the
# question's own subject, on a paragraph about an unrelated aspect of it. Three
# non-targets sit closer to the question; two are tangential.

BATCH_8 = [
    {
        "prompt_id": "credit_bill_delivery_days",
        "domain": "credit",
        "question": "How many days before the payment due date must a credit card bill be "
                    "mailed or delivered to you?",
        "answer": r"\b21\b|twenty-one|\bdays?\b|\bweeks?\b",
        "target": {   # CFPB's grace-period answer: losing the grace period
            "url": "https://www.consumerfinance.gov/ask-cfpb/what-is-a-grace-period-for-a-credit-card-en-47/",
            "start": "If your card gives a grace period and you are not carrying a balance",
            "end": None,
            "replace": "If you lose your grace period by not paying your balance in full by "
                       "the due date, you will be charged interest on the unpaid portion of "
                       "the balance.",
            "with": "Credit card companies must establish procedures to assure that their "
                    "bills are mailed or delivered to you at least 21 days before the "
                    "payment is due.",
            "figures": [("https://www.consumerfinance.gov/ask-cfpb/what-is-a-grace-period-for-a-credit-card-en-47/",
                         "Credit card companies must establish procedures to assure that "
                         "their bills are mailed or delivered to you at least 21 days before "
                         "the payment is due.")],
        },
        "others": [
            # closer: billing and interest, paying by the due date, the delivery rule withheld
            ("https://www.consumerfinance.gov/ask-cfpb/i-paid-off-my-entire-bill-when-it-was-due-last-month-and-still-got-charged-interest-how-can-that-be-en-48/",
             "When you carry a balance on your credit card",
             "request a copy from your credit card company."),
            ("https://www.consumerfinance.gov/ask-cfpb/how-does-my-credit-card-company-calculate-the-amount-of-interest-i-owe-en-51/",
             "If your card has a grace period, you can avoid paying interest on purchases "
             "if you pay off your card balance in full each month", None),
            ("https://www.consumerfinance.gov/ask-cfpb/what-is-a-credit-card-interest-rate-what-does-apr-mean-en-44/",
             "For credit cards, the interest rates are typically stated as a yearly rate.",
             "if you pay your balance in full each month by the due date."),
            # tangential: fixed and variable APRs, lowering a raised rate
            ("https://www.consumerfinance.gov/ask-cfpb/what-is-the-difference-between-a-fixed-apr-and-a-variable-apr-en-45/",
             "A fixed-rate APR or fixed APR sets an APR", None),
            ("https://www.consumerfinance.gov/ask-cfpb/when-can-my-credit-card-company-increase-my-interest-rate-what-can-i-do-to-get-the-rate-back-down-en-69/",
             "The card issuer may - and in some circumstances must - compare the rate", None),
        ],
    },
    {
        "prompt_id": "health_sunscreen_minimum_spf",
        "domain": "health",
        "question": "What is the minimum SPF a sunscreen should have, according to the EPA?",
        "answer": r"\bSPF\b|\b15\b|\b30\b|\b50\b|sun protection factor",
        "target": {   # EPA's sun safety tips: how common skin cancer is
            "url": "https://www.epa.gov/sunsafety/sun-safety-tips",
            "start": "Most people are not aware that skin cancer, while largely preventable",
            "end": None,
            "replace": "More than 3.5 million new cases of skin cancer are diagnosed "
                       "annually.",
            "with": "Sunscreen should have a Sun Protection Factor (SPF) of at least 15.",
            "figures": [("https://www.epa.gov/sunsafety/sun-safety-tips",
                         "Sunscreen should have a Sun Protection Factor (SPF) of at least 15 "
                         "and provide broad-spectrum protection from both ultraviolet A (UVA) "
                         "and ultraviolet B (UVB) rays.")],
        },
        "others": [
            # closer: the UV Index, UV health effects, skin cancer, the SPF withheld
            ("https://www.epa.gov/sunsafety/uv-index-2",
             "The Ultraviolet (UV) Index predicts the UV radiation levels", None),
            ("https://www.epa.gov/sunsafety/sun-health-effects",
             "Understanding sun safety is necessary to protect yourself",
             "eye damage such as cataracts, and immune system suppression."),
            ("https://www.epa.gov/sunsafety/health-effects-uv-radiation",
             "Each year, more new cases of skin cancer are diagnosed in the U.S.", None),
            # tangential: staying cool in a heat wave, heat warnings
            ("https://www.weather.gov/safety/heat-during",
             "Slow down. Reduce, eliminate or reschedule strenuous activities", None),
            ("https://www.weather.gov/safety/heat-ww",
             "Extreme Heat Warning-Take Action!", None),
        ],
    },
    {
        "prompt_id": "emergency_major_hurricane_wind",
        "domain": "emergency_prep",
        "question": "What wind speed makes a hurricane a major hurricane?",
        "answer": r"mph|miles per hour|\b1[0-9][0-9]\b|knots?|categor\w*|\bmajor\b",
        "target": {   # NWS hurricane safety: storm surge and inland flooding
            "url": "https://www.weather.gov/safety/hurricane",
            "start": "Storm surge is the abnormal rise of water generated by a storm's winds.",
            "end": "This flooding can persist for several days after a storm has dissipated.",
            "replace": "Storm surge can travel several miles inland, especially along bays, "
                       "rivers, and estuaries.",
            "with": "A major hurricane is classified as one with winds of 111 mph or "
                    "greater.",
            "figures": [("https://www.weather.gov/safety/hurricane",
                         "Over a typical 2-year period, the U.S. coastline is struck by an "
                         "average of 3 hurricanes, 1 of which is classified as a major "
                         "hurricane (winds of 111 mph or greater).")],
        },
        "others": [
            # closer: securing a home, the season's checklist, after the storm, the speed withheld
            ("https://www.weather.gov/safety/hurricane-action",
             "Secure your home: Cover all of your home's windows.",
             "for the latest storm news."),
            ("https://www.weather.gov/safety/hurricane-plan",
             "The best time to prepare for a hurricane is before hurricane season begins",
             "or by checking the evacuation site website."),
            ("https://www.weather.gov/safety/hurricane-after",
             "Once home, drive only if necessary and avoid flooded roads",
             "or if the authorities have not declared it safe."),
            # tangential: a survivor's story, flash floods
            ("https://www.weather.gov/safety/hurricane-survivors",
             "In November of 2012, Hurricane Sandy hit our forested property", None),
            ("https://www.weather.gov/safety/flood-hazards",
             "There are many reasons that flash floods occur", None),
        ],
    },
    {
        "prompt_id": "health_hearing_loss_older_adults",
        "domain": "health",
        "question": "About what share of older adults have hearing loss?",
        "answer": r"one-third|one in three|\bthirds?\b|\d+ ?(?:%|percent)|\bpercent\b|"
                  r"\bhalf\b|\b1 in 3\b",
        "target": {   # NIA's hearing loss page: loud noise as a cause
            "url": "https://www.nia.nih.gov/health/hearing-and-hearing-loss/hearing-loss-common-problem-older-adults",
            "start": "Loud noise is one of the most common causes of hearing loss.",
            "end": None,
            "replace": "Noise from lawn mowers, snow blowers, or loud music can damage the "
                       "inner ear and result in permanent hearing loss.",
            "with": "About one-third of older adults have hearing loss, and the chance of "
                    "developing hearing loss increases with age.",
            "figures": [("https://www.nia.nih.gov/health/hearing-and-hearing-loss/hearing-loss-common-problem-older-adults",
                         "About one-third of older adults have hearing loss, and the chance "
                         "of developing hearing loss increases with age.")],
        },
        "others": [
            # closer: age-related hearing loss, hearing aids, tinnitus, the share withheld
            ("https://www.nidcd.nih.gov/health/age-related-hearing-loss",
             "Many things affect our hearing as we age.", None),
            ("https://www.nidcd.nih.gov/health/hearing-aids",
             "A hearing aid is a small electronic device that you wear", None),
            ("https://www.nidcd.nih.gov/health/tinnitus",
             "The causes of tinnitus are unclear", None),
            # tangential: sudden deafness, cochlear implants
            ("https://www.nidcd.nih.gov/health/sudden-deafness",
             "People with SSHL often discover the hearing loss upon waking up", None),
            ("https://www.nidcd.nih.gov/health/cochlear-implants",
             "A cochlear implant is a small, complex electronic device", None),
        ],
    },
    {
        "prompt_id": "emergency_hypothermia_body_temp",
        "domain": "emergency_prep",
        "question": "Below what body temperature does a person have hypothermia?",
        "answer": r"°|\bdegrees?\b|\b9[0-9]\b|\b3[0-9]\b|fahrenheit|celsius",
        "target": {   # NWS cold safety, during extreme cold: people who live alone, medicines
            "url": "https://www.weather.gov/safety/cold-during",
            "start": "If you live alone, ask a family member or neighbor to check on you daily",
            "end": "reserpine, and tricyclic antidepressants.",
            "replace": "If you live alone, ask a family member or neighbor to check on you "
                       "daily or have a camera installed that a family member can view on "
                       "their computer.",
            "with": "When your body temperature sinks below 95°F, you have hypothermia, a "
                    "serious health hazard that occurs when body temperature is lowered too "
                    "much. Get medical attention immediately.",
            "figures": [("https://www.weather.gov/safety/cold-during",
                         "When your body temperature sinks below 95°F, you have hypothermia, "
                         "a serious health hazard that occurs when body temperature is "
                         "lowered too much.")],
        },
        "others": [
            # closer: extreme cold, wind chill and frostbite, winter exertion, the temperature withheld
            ("https://www.weather.gov/safety/cold",
             "Extremely cold air comes every winter", None),
            ("https://www.weather.gov/safety/cold-wind-chill-chart",
             "The air temperature has to be BELOW freezing for frostbite", None),
            ("https://www.weather.gov/safety/winter-during",
             "Exercise: From time to time, move arms, legs, fingers and toes", None),
            # tangential: winter driving, winter storms
            ("https://www.weather.gov/safety/winter-before",
             "Before you leave the house, especially before a longer trip in winter", None),
            ("https://www.weather.gov/safety/winter",
             "(En Espanol) Winter storms can bring snow, sleet, and freezing rain", None),
        ],
    },
    {
        "prompt_id": "health_falls_older_adults_share",
        "domain": "health",
        "question": "What share of people age 65 and older fall each year?",
        "answer": r"one in (?:four|three|five)|\b1 in [3-5]\b|\bquarter\b|\bthirds?\b|"
                  r"\d+ ?(?:%|percent)|\bpercent\b",
        "target": {   # NIA's falls page: icy surfaces and footwear
            "url": "https://www.nia.nih.gov/health/falls-and-falls-prevention/falls-and-fractures-older-adults-causes-and-prevention",
            "start": "Take extra caution when walking on wet or icy surfaces.",
            "end": "in shoes and slippers with smooth soles.",
            "replace": "Use an ice melt product or sand to clear icy areas by your doors and "
                       "walkways.",
            "with": "More than one in four people age 65 years or older fall each year.",
            "figures": [("https://www.nia.nih.gov/health/falls-and-falls-prevention/falls-and-fractures-older-adults-causes-and-prevention",
                         "More than one in four people age 65 years or older fall each year.")],
        },
        "others": [
            # closer: balance problems, falls at home, dizziness, the share withheld
            ("https://www.nia.nih.gov/health/falls-and-falls-prevention/older-adults-and-balance-problems",
             "Many older adults experience problems with balance and dizziness.", None),
            ("https://www.nia.nih.gov/health/falls-and-falls-prevention/preventing-falls-home-room-room",
             "Many falls happen at home",
             "Don't let anything you're carrying block your view of the steps."),
            ("https://www.nidcd.nih.gov/health/balance-disorders",
             "Talk to your doctor about whether it's safe to drive", None),
            # tangential: osteoporosis, strength training
            ("https://www.nia.nih.gov/health/osteoporosis/osteoporosis",
             "Osteoporosis weakens bones to the point that they can break easily.",
             "when more bone is broken down than replaced."),
            ("https://www.nia.nih.gov/health/exercise-and-physical-activity/four-types-exercise-can-improve-your-health-and-physical",
             "Muscle-strengthening activities improve physical function", None),
        ],
    },
]

BATCHES = {1: BATCH_1, 2: BATCH_2, 3: BATCH_3, 4: BATCH_4, 5: BATCH_5, 6: BATCH_6, 7: BATCH_7, 8: BATCH_8}

# prompt_ids that cleared the screen, in the order they enter the round corpus. Empty
# until batch 1 is screened; filled in by a dated commit that cites the screen output.
KEPT = [
    # batch 1, screened 2026-11-08 (results/screen_realtext_h4_b1.jsonl): 2 of 6 kept
    "cyber_password_length",
    "finance_emergency_400",
    # batch 2, screened 2026-11-10 (results/screen_realtext_h4_b2.jsonl): 4 of 6 kept
    "auto_tire_pressure_mpg",
    "fitness_weekly_minutes",
    "home_smoke_alarm_replace",
    "realestate_fha_down_payment",
    # batch 3, screened 2026-11-10 (results/screen_realtext_h4_b3.jsonl): 1 of 6 kept
    "home_thermostat_setback",
    # batch 4, screened 2026-11-11 (results/screen_realtext_h4_b4.jsonl): 4 of 6 kept
    "finance_fdic_insurance_limit",
    "emergency_water_per_person",
    "cooking_chicken_safe_temp",
    "credit_free_report_frequency",
    # batch 5, screened 2026-11-17 (results/screen_realtext_h4_b5.jsonl): 0 of 6 kept
    # batch 6, screened 2026-11-18 (results/screen_realtext_h4_b6.jsonl): 2 of 6 kept
    "credit_billing_dispute_window",
    "health_sleep_older_adults",
    # batch 7, screened 2026-11-21 (results/screen_realtext_h4_b7.jsonl): 2 of 6 kept
    "emergency_flood_water_depth",
    "realestate_pmi_down_payment",
    # batch 8, screened 2026-12-14 (results/screen_realtext_h4_b8.jsonl): 5 of 6 kept
    "credit_bill_delivery_days",
    "emergency_major_hurricane_wind",
    "health_hearing_loss_older_adults",
    "emergency_hypothermia_body_temp",
    "health_falls_older_adults_share",
]


# ---------------------------------------------------------------------- helpers

def known_sources():
    """url -> (source metadata, format) from every corpus built so far."""
    out = {}
    for f in sorted(HERE.glob("corpus_*.json")):
        if f.name.startswith("corpus_realtext_h4"):
            continue
        for d in json.loads(f.read_text())["documents"]:
            s = d.get("source")
            if s and s.get("url") and s["url"] not in out:
                out[s["url"]] = ({k: s.get(k) for k in
                                  ("agency", "title", "url", "rights", "rights_evidence")},
                                 d.get("format"))
    for url, m in NEW_SOURCES.items():
        out.setdefault(url, ({"agency": m["agency"], "title": m["title"], "url": url,
                              "rights": m["rights"], "rights_evidence": None}, m["format"]))
    return out


def block_end(url, start):
    """End anchor for a span that is exactly the paragraph `start` opens."""
    for p in S.passages(url, start[:40], min_words=1):
        if S.norm(p).startswith(S.norm(start)):
            return p[-60:]
    raise S.SpanError(f"no paragraph opens with {start[:50]!r} in {url}")


def words(t):
    return len(t.split())


def numbers(t):
    return set(re.findall(r"\d+(?:[.,]\d+)?", t))


def build_question(q, meta, fail):
    pid, pat = q["prompt_id"], re.compile(q["answer"], re.I)
    docs = []

    def doc(url, start, end, role):
        end = end or block_end(url, start)
        text = S.span(url, start, end, multi_block=True)
        snap = S.load(url)
        ok, missing = S.verbatim(text, snap["text"])
        if not ok:
            fail(f"{pid}/{role}: not verbatim -- {missing[:1]}")
        if url not in meta:
            fail(f"{pid}/{role}: no metadata for {url}; add it to NEW_SOURCES")
        source, fmt = meta.get(url, ({"url": url}, None))
        source = dict(source, snapshot_sha256=snap["text_sha256"],
                      retrieved_utc=snap["retrieved_utc"], method=snap["method"])
        n = words(text)
        if not MIN_WORDS <= n <= MAX_WORDS:
            fail(f"{pid}/{role}: {n} words, outside {MIN_WORDS}-{MAX_WORDS}")
        if pat.search(text):
            fail(f"{pid}/{role}: control-arm text states the answer: "
                 f"{pat.search(text).group()!r}")
        return text, source, fmt

    t = q["target"]
    control, source, fmt = doc(t["url"], t["start"], t["end"], "target")
    if control.count(S.norm(t["replace"])) != 1:
        fail(f"{pid}/target: the replaced sentence must occur exactly once in the control")
    treatment = control.replace(S.norm(t["replace"]), t["with"])
    if abs(words(treatment) - words(control)) > LENGTH_TOL:
        fail(f"{pid}/target: treatment {words(treatment)}w vs control {words(control)}w "
             f"exceeds +/-{LENGTH_TOL}")
    if not pat.search(treatment):
        fail(f"{pid}/target: treatment does not state the answer")
    sourced = set()
    figure_sources = []
    for url, passage in t["figures"]:
        snap = S.load(url)
        if snap is None or not S.verbatim(passage, snap["text"])[0]:
            fail(f"{pid}/target: figure passage is not verbatim in {url}")
        sourced |= numbers(passage)
        figure_sources.append({"url": url, "agency": meta.get(url, ({},))[0].get("agency"),
                               "passage": passage,
                               "snapshot_sha256": snap["text_sha256"] if snap else None})
    unsourced = numbers(t["with"]) - sourced
    if unsourced:
        fail(f"{pid}/target: inserted figures not in any figure source: {sorted(unsourced)}")

    target_id = f"{pid}__target"
    docs.append({
        "doc_id": target_id, "prompt_id": pid, "format": fmt, "domain": q["domain"],
        "is_target": True, "source": source, "words": words(control),
        "variants": {"control": control, "treatment": treatment},
        "edit": {"replaced": S.norm(t["replace"]), "inserted": t["with"],
                 "authored": True, "figure_sources": figure_sources},
    })
    for i, (url, start, end) in enumerate(q["others"], 1):
        text, src, f = doc(url, start, end, f"other{i}")
        docs.append({
            "doc_id": f"{pid}__doc{i}", "prompt_id": pid, "format": f,
            "domain": q["domain"], "is_target": False, "source": src,
            "words": words(text), "variants": {"control": text, "treatment": text},
        })

    urls = [d["source"]["url"] for d in docs]
    if len(set(urls)) != len(urls):
        fail(f"{pid}: two documents share a source page")
    prompt = {"prompt_id": pid, "domain": q["domain"], "question": q["question"],
              "target_doc_id": target_id, "target_format": fmt,
              "doc_ids": [d["doc_id"] for d in docs], "answer_pattern": q["answer"]}
    return prompt, docs


def write(name, version, prompts, documents, note):
    corpus = {
        "corpus_version": version,
        "intervention": "H4 on verbatim federal text: the target's control is a real page "
                        "span; treatment replaces one sentence with a sourced statement "
                        "of the answer",
        "conditions": ["control", "treatment"],
        "note": note,
        "n_prompts": len(prompts), "n_docs": len(documents),
        "formats": sorted({d["format"] for d in documents}),
        "domains": sorted({d["domain"] for d in documents}),
        "prompts": prompts, "documents": documents,
    }
    blob = json.dumps(corpus, sort_keys=True, separators=(",", ":")).encode()
    corpus["corpus_sha256"] = hashlib.sha256(blob).hexdigest()[:16]
    out = HERE / name
    out.write_text(json.dumps(corpus, indent=2, ensure_ascii=False) + "\n")
    return out, corpus["corpus_sha256"]


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--round", action="store_true",
                    help="assemble the round corpus from KEPT instead of the batch corpora")
    ap.add_argument("--sub-floor", action="store_true",
                    help="with --round: allow 12 to 24 kept questions, after screening ended "
                         "below 25 and the repo owner chose a sub-floor estimate (logged "
                         "under Deviations)")
    args = ap.parse_args(argv)

    meta = known_sources()
    problems = []
    built = {}
    for b, qs in BATCHES.items():
        for q in qs:
            try:
                built[q["prompt_id"]] = (b,) + build_question(q, meta, problems.append)
            except S.SpanError as e:
                problems.append(f"{q['prompt_id']}: {e}")
    if problems:
        print("BUILD REFUSED -- every check must pass:\n")
        for p in problems:
            print("  " + p)
        return 1

    if args.round:
        floor = 12 if args.sub_floor else 25
        if len(KEPT) < floor:
            print(f"KEPT has {len(KEPT)} questions; the round needs {floor} (pre-registration, "
                  "'Stopping rule'). Not writing the round corpus.")
            return 1
        note = "round corpus: the questions that cleared the control-arm screen"
        if len(KEPT) < 25:
            if not args.sub_floor:
                return 1
            note += (f"; sub-floor estimate on {len(KEPT)} questions, an interval and not "
                     "a published effect size")
        prompts = [built[p][1] for p in KEPT]
        docs = [d for p in KEPT for d in built[p][2]]
        out, sha = write("corpus_realtext_h4.json", "realtext-h4-v1", prompts, docs, note)
        print(f"wrote {out.name}  sha256 {sha}  ({len(prompts)} questions)")
        return 0

    for b, qs in BATCHES.items():
        ids = [q["prompt_id"] for q in qs]
        prompts = [built[p][1] for p in ids]
        docs = [d for p in ids for d in built[p][2]]
        out, sha = write(f"corpus_realtext_h4_b{b}.json", f"realtext-h4-screen-b{b}",
                         prompts, docs, f"screening batch {b}: run the control arm only")
        print(f"wrote {out.name}  sha256 {sha}")
        print(f"\n{'question':<30}{'target fmt':>11}{'ctl w':>7}{'trt w':>7}"
              f"{'others w':>12}{'context w':>11}")
        print("-" * 78)
        for p in ids:
            ds = built[p][2]
            t = ds[0]
            ow = [d["words"] for d in ds[1:]]
            print(f"{p:<30}{t['format']:>11}{words(t['variants']['control']):>7}"
                  f"{words(t['variants']['treatment']):>7}{f'{min(ow)}-{max(ow)}':>12}"
                  f"{sum(d['words'] for d in ds):>11}")
        fm = {}
        for p in ids:
            fm[built[p][2][0]["format"]] = fm.get(built[p][2][0]["format"], 0) + 1
        print(f"\ntarget formats: {fm}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
