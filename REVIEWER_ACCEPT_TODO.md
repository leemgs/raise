# REVIEWER_ACCEPT_TODO — IEEE THMS submission

Everything the repository can settle by itself has been done and is reproducible
(see `REPRODUCE.md`). The items below need the author, additional data, or
participants. Priority is about what blocks acceptance, not about effort.

## P0 — required before the manuscript can be submitted

1. **ORCID iD.** THMS requires a registered ORCID for the submitting author and
   for co-authors. Add it to the manuscript and to the submission record.
2. **Six suggested reviewers.** The journal asks for six, excluding current
   associate editors. Prepare names, affiliations, and institutional e-mails.
3. **Cover letter with prior-publication and preprint disclosure.** The
   manuscript and its code are public at `https://github.com/leemgs/raise`.
   State this explicitly, describe what differs from the repository snapshot,
   and confirm the work is not under review elsewhere.
4. **IEEE preprint statement on the public repository.** While the paper is
   under review the repository README must carry: “This work has been submitted
   to the IEEE for possible publication. Copyright may be transferred without
   notice, after which this version may no longer be accessible.”
5. **Confirm the page budget.** The build is exactly 10 Transactions pages, the
   free allowance for a regular paper. If the proof runs longer, IEEE bills
   USD 175 per extra page; trim before submission instead (candidates: §VI-A
   *Tasks and Data*, §VI-B *Metrics*, the fifth item of the *Research Agenda*).
6. **Author affiliation and contact.** Confirm “Samsung Electronics, Suwon,
   Republic of Korea” and the corresponding e-mail, and decide whether any
   internal approval is needed before submission.

## P1 — the substance reviewers will ask for

7. **Signals from a real LLM instead of a stipulated generator.** The single
   largest threat to validity is that the error process and the router use the
   same signal family. Extract atomic claims from a real generation corpus
   (FActScore-style biography or long-form QA), score support with an entailment
   model, elicit impact from a small expert panel, and rerun the same four
   policies at the same review budget. Keep the synthetic study as the mechanism
   check, not as the only evidence.
8. **Calibrate the risk estimate on deployment-like data.** The paper reports
   ECE = .071 and states that the estimator is usable for ranking but not as a
   probability. Report reliability curves before and after temperature scaling
   or isotonic regression, and show that the routing order is unchanged.
9. **A small human study.** 10–20 participants × 100–150 claims, within-subject,
   counterbalanced across the evidence-first and answer-first interfaces;
   measure review time, catch rate on planted high-impact errors, inter-rater
   agreement, and overreliance under time pressure. This is what turns RQ2 and
   RQ5 from “requires participants” into results, and it is the item most likely
   to decide the review outcome.
10. **Queue-capacity ablation.** The framework routes per claim under a fixed
    budget; reviewers arrive and leave, so add a time-varying capacity model and
    report performance under constrained availability (design requirement “queue
    control” is currently untested). This needs a simulator extension, then a
    table in §VII.

## P2 — improves the submission without changing its claims

11. Graphical abstract (THMS accepts one; optional).
12. Language editing pass or IEEE author-services certificate, mainly for
    article usage in §II–§IV.
13. Correlated-claim experiment: real claims inside one document are dependent,
    whereas the study treats them as independent. A block-level routing variant
    (review the document if any claim in it exceeds the risk threshold) would
    quantify the difference.
14. Cost elicitation: replace the stipulated human-cost units with times
    measured on the study in item 9, so the Lagrange multiplier has a physical
    interpretation (seconds of reviewer time per claim).
15. Fallback plan if THMS declines on scope or evidence grounds, in order:
    *International Journal of Human-Computer Studies* (Elsevier, subscription
    route USD 0), then *Decision Support Systems* (Elsevier, subscription route
    USD 0). Both need the Abstract/title to be re-tuned to their readership and
    Elsevier's `elsarticle` format; the science does not change.
