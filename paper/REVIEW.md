# Review log

## Twenty-first pass (29 Nov 2026, late night): people features (PLAN.md section 15)

Hani asked whether team size or people per issue could improve the predictions. Schema checks showed TAWOS keeps the assignee history (342,509 changes), the author of every change and dated comment authors. Plan, features and success rule were written and pushed (48588b0) before any result. Five features at the sprint start (unassigned share, issues per assignee, busiest assignee's share, median people per issue, new-assignee share) plus team size for the baselines. Result: no gain under the rule for any label (serious spillover within projects +0.023 [-0.000, +0.038] is the closest); 1 of 15 single comparisons cleared zero, about chance, and not under the per-project split; team size adds nothing to strict or choet. Red Hat not pulled, as planned. Added to the Appendix as a fourth round, a row in the planned-vs-later table, one clause in the choet description ("our extracts", not "a public export", lack status and assignee history; team size later tested) and three checks (143 of 143 pass). Strict reading: a clean negative result; it strengthens the paper's claim that history and the committed issues carry the signal, but it is not a new contribution.

## Twentieth pass (29 Nov 2026, night): full TAWOS reopened-issue audit

Applied: the resolution events of all committed TAWOS issues were exported from the TAWOS MySQL database (data_export/03_resolution_log.sql, 310,122 rows) and replayed for all 27,765 committed issue-sprint pairs of the 2,409 nonempty sprints (jr/reopen_audit_tawos.py, results/tawos_all_clean/reopen_audit.json). At the planned end the paper's rule misjudges 856 pairs (3.1%), all in one direction (resolved by then, final resolution date later): 387 reopened, 469 had the resolution set again without being cleared, which moves the recorded date. Resolution_Date equals the last resolution event in 99.6% of issues, so this is not a clock or time-zone artefact. Mid-sprint 2.0%; 198 pairs (0.7%) already resolved at the sprint start. Labels rebuilt from the replayed state change for 21 sprints (0.9%, spillover 90.1% to 89.2%) and 60 sprints (2.5%, serious spillover 82.0% to 79.5%). Rerun of the planned H1 comparison on replayed labels (jr/reopen_relabel_tawos.py; same model, split and resamples; reproduces +0.0373 on the paper's labels): spillover +0.026 [+0.012, +0.042] (was +0.037), serious spillover +0.033 [+0.012, +0.064] (was +0.017, interval on zero). Threats (Internal), abstract, appendix table (two new "After" rows), macros (jr/reopen_numbers.py) and checks updated. By project the share runs from 0 (five projects) to 16% (Apache Mesos, 253 of 1,549 pairs; Mule 8.7%); added to Threats (numbers only) with reopen_by_project.csv. The CCECE paper got one matching sentence for its seven shared projects (3.7%, 0.1% to 16%). Later the same night (jr/reopen_relabel_tv.py, reproduces the published time-valid numbers on the paper's labels): with replayed labels the time-valid H1 gives spillover +0.020 [+0.003, +0.036] pooled, +0.021 [+0.008, +0.038] within (was +0.030, +0.045) and serious spillover +0.029 [+0.002, +0.074] pooled, +0.035 [+0.007, +0.084] within (was +0.028 and 0.000, not clear); TAWOS-to-Red Hat transfer of serious spillover +0.079 [+0.052, +0.109] over 14 projects (was +0.060). Added to Threats; headline kept on the paper's labels. 140 of 140 checks pass; abstract 249 words.

Strict reading: the effect on the labels is small and one-directional, so the main findings stand. The serious-spillover result on TAWOS becoming clear is post hoc, one comparison in one source, with features (team history included) left on the old labels; the paper reports it but does not promote it to a headline. Not done: the time-valid and transfer comparisons on replayed labels; the Red Hat models on replayed labels (only a 300-issue sample has histories).

## Nineteenth pass (29 Nov 2026, evening): second third-party review

Applied: (1) Reopened-issue audit on Red Hat: 300 random committed issues, resolution history replayed from Red Hat's public Jira (results/redhat_clean/reopen_audit). 0 resolved at sprint start; 8/300 (2.7%, 95% 1.4-5.2%) misjudged at the planned end, 7 of them finished in time and reopened later; 5/300 at mid-sprint; simulated label flips about 0.4% (spillover) and 1% (serious spillover). TAWOS not checkable; models not rerun. Stated in the abstract, Threats and the formal setting. (2) Transfer wording: abstract now uses the time-valid transfer (mean gain +0.060 over 14 testable projects); Introduction gives the full transfer as a mean over 16 testable projects, positive in 14 (transfer_per_project.csv). (3) Planned-vs-later table: Proposition 3 no longer listed as planned; audit row added. (4) Abstract leads with the time-valid estimates (TAWOS spillover +0.030, +0.045 within; Red Hat serious spillover +0.068, +0.076 within); the per-project split is the less strict check in the body; "whose outcome was known before" replaced by "whose planned end and closure came before". Minor: threshold explanation marked as plausible, not tested. Template placeholders left as the IEEE Access template has them. 130 of 130 checks pass. Title kept: the measured effect is small; revisit if a TAWOS audit or a rerun shows otherwise.

## Eighteenth pass (29 Nov 2026): third-party review and own review, text fixes

Applied: Proposition 2 restated (a Youden threshold's cost ratio holds on the fitted population; carrying it to new teams is not cost-optimal in general; counterexample from the third-party review accepted). Abstract: AUC differences named as such, "16 of 17 Red Hat projects" (transfer_differences.csv), "no clear transfer". "First test" softened; "every AUC in this literature is pooled" changed to "most". Spillover defined as a Jira record, not validated completion. The last-resolution (reopen) problem stated in Threats. "A model with no learning" renamed "no fitted classifier". Balanced median label reported next to the primary one (0.037 [0.010, 0.061]; LOPO 0.029). Single-feature table added to the Appendix as exploratory (results/perfeature, jr/perfeature.py, jr/perfeature_table.py). Feature rounds 2 and 3 moved to the Appendix. Table of planned and later analyses added. AI statement names the sections. Cover letter draft added. 128 of 128 checks pass. No result changed.

Not done (needs raw data on the laptop, see LAPTOP_NEXT_STEPS.md): the reopened-issue audit and making the time-valid protocol the main analysis.

## Seventeenth pass (29 Nov 2026): strict reviewer pass

Verdict: major revision at IEEE Access; reject at a top SE venue as it stands. Ranked by rejection risk:
1. The main contribution is small and source-dependent: +0.037 spillover on TAWOS but +0.016 (interval on zero) on the held-out subset and +0.016 on Red Hat, which fails the time-valid rerun; serious spillover +0.017 (not clear) on TAWOS, +0.070 on Red Hat. No per-feature ablation in the paper (the 17 Nov analysis, reverted at Hani's request, shows re-estimated share adds nothing alone). The cleanest evidence is the transfer, +0.059 [0.034, 0.081] (checked against results/redhat_clean/transfer_differences.csv).
2. The spillover labels are near-saturated: 90% and 96% positive (serious 82% and 90%); the TAWOS test set has 73 negatives (110 for serious). The balanced median label (49%) is only secondary.
3. The primary protocol is not time-valid across projects (638 of 734 TAWOS and 1,021 of 1,536 Red Hat test sprints start before some training sprint). The time-valid rerun exists but is secondary, in a paper about leakage.
4. Forking paths: many analyses added after the full run (measurability rule, held-out subset, within-project, Red Hat, Holm, choet+ctx, ageing, feature rounds 2 and 3, beta-binomial). Only 8 of 22 TAWOS comparisons hold, 5 after Holm, and 4 of those 8 are H2.
5. H2 compares against a weakened burndown family; the paper itself says the gap means little. FIXED in this pass: the abstract and the Introduction now state the fair result (burndown indicators add no clear gain on top of progress counts) instead of the 0.09-0.22 gap. 124 of 124 checks pass.
6. No text or tuned baseline (Sprint2Vec-style text was left out because it helped there, which argues for including it); gradient boosting with fixed settings only.
7. External validity: open-source TAWOS 2012-2020 plus one company; hidden issues; story-point fallback; transfer fails on MariaDB/MongoDB.
8. Practical value: at p* = 0.5 warning on every sprint is almost as good as the model for serious spillover; the decision tables have no intervals.
9. The formal setting is long for what it delivers (the paper calls the results elementary).
10. Overlap with the CCECE submission must be disclosed in the cover letter; authorship (contributions, approval of bios) must be settled before submission.

## Sixteenth pass (29 Nov 2026, evening): Dr Rafat's structure comments and Hani's three comments

- Introduction cut from about 1,030 to about 550 words. Second-to-last paragraph: what others did and the three gaps (hindsight, measurement, comparability), plus a two-sentence note on the overlap with the CCECE paper. Last paragraph: three contributions inline, (1) the four features as the main contribution, (2) the two-source benchmark with the cross-source transfer, (3) the stricter evaluation (within-project, time-valid rerun, ageing). The eight-item list and the "short answer" paragraph are gone; the formal setting, labels, decision analysis and data-quality checks are named in one supporting sentence.
- Abstract: the vague burndown sentence now says what was compared (counting issues done and still open against eleven burndown-chart indicators from an earlier study). 249 words.
- Section III is now "Methodology": A. Formal Setting, B. Data and Reconstruction, C. Outcomes, Features and Protocol (their old subsections are now sub-subsections). Labels unchanged, so every cross-reference still resolves.
- Later the same evening, at Hani's request: the abstract now opens by saying what is predicted (whether a Scrum sprint will spill over or close late) before the Jira hindsight problem. To stay at 250 words, "partial" and "across and within projects" went from the protocol sentence, and the within-project history sentence was cut (the transfer sentence still says history adds no clear gain; the body keeps the within-project numbers).
- Claim checks: five rephrased to the new text; four dropped because their sentences left with the long contribution list (the label verdicts, the data-quality consequence, the within-project summary, the ageing remainder). The facts are still in the body and its own checks. 124 of 124 pass. No number changed.

## Fifteenth pass (29 Nov 2026, afternoon): four authors

At Hani's request the journal now lists Hani AbuSharkh, Salah Bouktif, Rafat Damseh and Maryam Hanif (UAEU for the last three). The CCECE citation is now "H. AbuSharkh and S. Bouktif". The acknowledgment says "the authors", with the first author setting the question and checking every number; the running head is "AbuSharkh et al.". Still missing before submission: a biography and photo for each new author (IEEE Access requires them), and confirmation from each that they contributed and approve the paper. On 16 Nov Hani said Maryam had not contributed to the research; IEEE authorship rules need that settled. No number changed; 128 of 128 claim checks pass.

## Fourteenth pass (29 Nov 2026): sole author everywhere

At Hani's request every paper now lists only Hani AbuSharkh; he will add co-authors later. In this paper that changes two lines: the CCECE citation is now "H. AbuSharkh" only, and the acknowledgment no longer says the reconstruction code was written "with Rafat Damseh". No number changed; 128 of 128 claim checks pass.

## Thirteenth pass (25 Nov 2026, evening): the four features lead again

At Hani's request the abstract again opens with the four features as the main contribution, but now followed by their strongest evidence, the TAWOS-to-Red Hat transfer (+0.059, team history no clear gain), and the MariaDB/MongoDB null; then the within-project history result, counts against burndown shape, the time-valid rerun and ageing (248 words). The features are contribution 1 again ("our main contribution"), followed by the replication and cross-source test, then the benchmark. No number changed; 128 of 128 claim checks.

## Twelfth pass (25 Nov 2026): abstract and contributions reframed

The abstract opened with the four features, so the paper read as a feature-engineering paper whose first claim was also its weakest. It now opens with the comparability problem and the protocol, then gives the findings in order of strength: progress counts beat burndown shape in both sources and within projects; team history gives no clear within-project gain; a model trained on TAWOS ranks serious spillover better inside each Red Hat project because of the four new features (not team history: +0.012 [-0.020, 0.040]), with the MariaDB and MongoDB null stated; then the per-source feature gains with their caveat; time-valid rerun; ageing. The scenario-analysis sentence was cut to stay within 250 words (248). Contributions reordered the same way (benchmark, replication and cross-source test, features, within-project, ageing, data quality, formal setting, labels and decision analysis). No analysis or number changed. Claim checks: the abstract-only scenario check was removed and one transfer check added; 128 of 128 pass (the measurability check on the ten outside projects was run with the raw MariaDB/MongoDB pull absent, so rerun it on the laptop).

Also: the CCECE citation and the acknowledgment no longer list Maryam Hanif (removed from that paper on 16 Nov), and the biography says Mobeewave (since acquired by Apple) instead of Apple.

## Eleventh pass (15 Nov 2026, night): outside referee report (Elicit, "reject, resubmit")

Nine major points; all checked against the files before acting.
1. Future training sprints (correct, reproduced: 638 of 734 TAWOS and 1,021 of 1,536 Red Hat nonempty test sprints start before a training sprint of another project). New `jr/timevalid.py`: rolling origin by quarter, plan and reading rule written before results. In-sprint findings survive (0.07 to 0.20 AUC, every pooled interval above zero). New features: spillover on TAWOS +0.030 [0.015, 0.047] pooled, +0.045 [0.025, 0.071] within; serious spillover on Red Hat +0.068 [0.038, 0.132] pooled, +0.076 [0.003, 0.131] within. Lost: pooled spillover on Red Hat, +0.016 [0.003, 0.027] becomes +0.007 [-0.024, 0.029]. Transfer on Red Hat sprints after the TAWOS cutoff (4,812 of 5,093): +0.060 [0.034, 0.084]. New section "A time-valid rerun" with its own table; protocol section states the limit.
2. Labels not validated: cannot be fixed without teams. Outcome now named as unresolved at the planned end in the export; convention for open and reopened issues stated; said in Threats.
3. Within-project gains are for different labels: abstract, contributions, within section, discussion and conclusion now say "one gain in each source", not a replication.
4. Null results as proof: "adds nothing" and "close to used up" replaced by "no clear gain" for the features and learners tested.
5. Proposition 2 false as stated (perfect classifier is a counterexample): restated as a statement about the objective a carried threshold optimises.
6. Adapted baselines: abstract says "partial adaptations" and "our burndown-shape features".
7. Hypothesis wording: "holds" defined as a description, Holm as the stricter reading; H4 for serious spillover reported as a wrong prediction.
8. Decision analysis called a scenario analysis; the 0.7 threshold mentioned; ageing described as a difference between training windows.
9. Organisations: TAWOS has 9; organisation-level interval for the spillover gain [0.011, 0.043]; Red Hat is one organisation and the paper says so.
Extra: weekday rule for late closure (from the CCECE thread): on TAWOS the model has no clear edge within projects (-0.014 [-0.053, 0.035]); on Red Hat it does (+0.048 [0.004, 0.097]). First sentence of the abstract reworded (it was the only sentence shared with the CCECE paper; 7-gram overlap now about 0.1%). Abstract 250 words. 128 of 128 claim checks.

Still weak: no label validation; the main tables still use the per-project split (the rerun covers the headline comparisons, not all 22 hypothesis tests, the decision analysis or calibration); net-benefit table has no intervals; calibration figure has no bin counts; Red Hat within-project serious-spillover interval starts at 0.003. Outlook (judgment): back to roughly 40 to 50%, not higher.

## Tenth pass (15 Nov 2026): third feature round, a negative result

Status at sprint start plus twelve further ideas, rule and plans fixed before the runs (PLAN.md section 13). 69 comparisons: 2 cleared zero pooled, none within projects, none in both sources, consistent with chance. SonarSource as a third source was too small to confirm anything (mostly one project, no story points). New subsection "A third round of features" and the conclusion sentence now says two further rounds. Weak points left: the numbers of this round are typed, not macros, and the scripts are scratch copies; the Sonar cohort is inconclusive; many looks at the same data, so any single gain from these rounds would not have been trusted anyway. Overall outlook (my judgment, not computed): borderline, major revision likely, about 40 to 50% eventual acceptance; main risks are the small gains, repeated use of the same data, the unrewritten Introduction and Discussion, and overlap with the CCECE papers.

Later the same day: the Introduction now states exactly what this paper shares with the CCECE paper (the reconstruction code, 7 of its 8 TAWOS projects, the ten MariaDB and MongoDB outside projects) and lists what is new. Checked against the cohort files: Confluence Cloud is the one earlier project not in the cohort here. Dual affiliation (HCT, UAEU) added. Not done: a sentence-level similarity check against the CCECE text.

## Ninth pass (14 Nov 2026, midnight): second feature round, a negative result

Three ideas tried on top of strict+new with a rule fixed beforehand (clear pooled and within projects, in both sources): calendar features, depth and haste, an issue-level model. Nothing met it. Scopus check first: calendar and depth features not found in earlier sprint work; issue-level aggregation is not new (Sprint2Vec's baseline). A first scratch run showed +0.013 for the issue model on TAWOS; it did not survive a change of row order (+0.005 [-0.008, 0.019] in the stored run, 0.001 to 0.008 over five seeds), which the paper states. New subsection "A second round of features" and one conclusion sentence. 114 of 114 claim checks pass.

## Eighth pass (14 Nov 2026, late): two open problems named by Sprint2Vec

1. Cross-project training: the TAWOS to Red Hat transfer test already answers it for tabular features; the transfer paragraph now says so.
2. Effect of time: new analysis `jr/decay.py`, fixed in PLAN.md section 11 before it was run. Red Hat: a three-year-old model loses 0.084 (spillover), 0.058 (serious spillover) and 0.102 (late closure) AUC within project-years, all intervals below zero. TAWOS: same direction, no interval clear; spillover not scorable (2 project-years). So hypothesis H5 (both sources) holds on Red Hat only, and the paper says so. Size-matched control added after the first results (marked as such): spillover -0.067 and late closure -0.053 remain clear, serious spillover -0.027 does not. Weak points left: early Red Hat years hold few projects; 10 project-years for spillover. Scopus query on drift/sliding window for sprint prediction: 3 hits, none on sprint outcomes (titles only). Model ageing and hidden issues are now also named in the abstract (ageing), the contributions (own item) and the conclusion. The new labels and the decision analysis are now in the abstract and the conclusion as well. Abstract 249 words. 104 of 104 claim checks pass.

## Seventh pass (14 Nov 2026): lead with the positive result

The four new planning-time features are the one gain that holds in both sources, within projects and from TAWOS to Red Hat, but the abstract opened with burndown shape. They now lead the abstract, the contributions (new first item) and the conclusion. Literature check: Choetkiertikul et al. (TSE 2018) used iteration counts and issue metadata (priority, description and fix-version changes, readability) but not issue age, carry-in, unestimated or re-estimated shares; Kula et al. (2021, 2022) used team dynamics; Pasuksmit et al. (EMSE 2022) studied story-point changes for single issues, not sprint outcomes, and is now cited. Sprint2Vec (TSE 2025) already uses issue text, so text features would not be new. Abstract 248 words. 84 of 84 claim checks pass.

Sprint2Vec full text read (TSE 51(1), 2025): it predicts at sprint start with a 60:20:20 time-ordered split, reads committed issues from the change log, and its issue-text features beat the same model without text in all ten project and outcome pairs. The Introduction said cited studies suffer from hindsight as a group; it now says Choetkiertikul et al. and Sprint2Vec replay the change log. Related work now states Sprint2Vec's text result and that this paper does not test text. Its feature table (sprint, issue metadata, readability, developer activity) has none of the four new features. Scopus check (Hani's HCT login, five queries) found no study that uses them.

## Sixth pass (14 Nov 2026): independent replication on Red Hat

Weak points from the fifth pass and what was done:
1. Mostly negative results. Fixed by replication: all 22 tests rerun on 17 Red Hat projects (5,507 sprints) chosen by a rule fixed before any label was computed. 15 of 22 hold there (TAWOS 8); 7 hold in both. Paper reframed around what replicates: progress counts beat burndown shape and burndown adds nothing (both sources, within projects too); the four new features help in both sources and transfer TAWOS to Red Hat (serious spillover +0.059 per-project AUC); team history adds nothing within projects in either source.
2. Overlap with CCECE: one paragraph in the Introduction now says what is new. Hani will rework this.
3. "Confirmation set" was not independent: renamed "held-out subset"; Red Hat is the independent test.
4. One data source: Red Hat added as a second source; MariaDB/MongoDB kept as a small outside check, with its limits (4 to 9 testable projects, few story points) stated.
5. AI disclosure: shortened to "write and run the analysis code and draft and edit the text"; add "The author wrote the Introduction and Discussion" once he has.
New threat found and reported for both sources: public Jira hides private issues (missing issue numbers: TAWOS median 23%, Red Hat median 44%; RHEL at 89% excluded). Within table now separates history alone from the new features. 82 claim checks, all pass.

## Fifth pass (8 Nov 2026)

Fixed: (1) pooled AUC hid that the history gain is between teams; new within-project analysis (`jr/within.py`, Section 6.5, Table 8) and the abstract, introduction, H4 text, outside-project reading, discussion and conclusion rewritten around it. (2) Section 5.3 said "1,118 test sprints, 734 of them nonempty", but those come from two different splits; Proposition 1 used the all-sprint split (688 nonempty), which is why its 0.885 differed from Table 4's 0.869. Both now explained. (3) "Before any modelling we checked" was false; the check came after the first full run. (4) Proposition 2's "sensitivity falls with prevalence" is not a consequence of the proposition; moved to the text with the actual mechanism. (5) The plan held H4 (no gain for serious spillover) and the binomial reading (a gain) at once; the paper now says so. (6) Three H3 intervals end within 0.001 of zero and flip between 2,000 and 10,000 resamples; flagged. (7) H3's 0.05 ceiling was exceeded in 5 of 8 comparisons; now said. (8) Confirmation set described as overlapping the full cohort. (9) Data statement claimed the full TAWOS extract is in the repository; it is not. (10) AI disclosure made specific. 67 claim checks, all pass.

Still open: practitioner validation; full extract on Zenodo with a DOI; author's own rewrite of the introduction and discussion; the bio wording (see below).

## Fourth pass (8 Nov 2026)

Fixed: title now leads with spillover; reconstruction consistency check (story points 99.7%, sprint field 99.6% where both name a cohort sprint, 79% of in-sprint issues have sprint history) and the main comparisons on the 15 projects with at least 85% history coverage (results hold; planning context gains more there); TAWOS licence (Apache 2.0, research use) noted and outside Jira data no longer redistributed; the two failed labels reported as negative results; Holm adjustment from 10,000 resamples (5 of 22 survive; H4 serious spillover does not, but replicates on the confirmation set and holds under every other variant, which the paper now says); hair-splitting wording removed; two tables moved to the appendix; a sentence on when the measurability rule was fixed.

Still open: practitioner validation; data only to 2020 and open source; IEEE Access template, bios and authorship.

## Third pass (8 Nov 2026)

Fixed:

1. **Data validity.** In three TAWOS projects most sprint issues are closed without a resolution date, so they counted as never finished. A measurability rule (Definition 2 in the theory section) and a per-project check now exclude them; any cut-off between 1% and 56% gives the same three. The paper's cohort is 26 projects, 3,676 sprints. The change moved the new-features result from serious spillover to spillover, so it is reported as a contribution, with the uncleaned results in the robustness table.
2. **Strawman comparisons.** The fair tests are now the headline: burndown shape added to ours (about zero everywhere), planning context added to the Choetkiertikul counts (choet+ctx, new), and our progress counts beyond theirs given the same context.
3. **Weak primary label.** The 30% serious-spillover threshold is called a poor choice in the paper; the median version is reported as secondary.
4. **Statistics.** Holm-adjusted bootstrap p-values over the 22 hypothesis tests; minority-class average precision; tuned model; single calendar cut; the binomial "no learning" result phrased as "cannot be told apart" and also scored on the confirmation set.
5. **So what.** Warning budgets and net benefit (decision-curve form) at four thresholds, with the break-even rule for waiting until mid-sprint; reliability figure.
6. **Polishing.** New title, named hypotheses, carry-ratio figure, robustness and calibration tables in an appendix, every number in the text generated as a macro from the result files (`jr/macros.py`), 48 verbal claims checked (`jr/paper_checks.py`), 45 references all verified.

What a reviewer can still raise:

- Several analysis choices came after the full run (all logged, all reported both ways).
- The prior feature sets are partial versions; the paper says so.
- No practitioner validation.
- Format: ieeeaccess.cls, author bios and photos, authorship.
- Overlap with the CCECE paper (not addressed here by request).

Effect on the CCECE paper: Confluence Cloud is one of its eight projects. Without it, the headline scope-only spillover AUC (logistic regression, time split) moves from 0.885 to 0.903 on the same models and 0.908 when retrained; no conclusion changes. A one-sentence limitation is worth adding before submission.

## Sync with the CCECE audit (8 Nov 2026, evening)

The CCECE sprint-risk paper was rewritten on 8 Nov as an audit, with a new title, because rebuilding iteration state from the change log is not new (Choetkiertikul et al., TSE 2018). Four edits follow here; no number changed.

- Reference `abusharkh2027` now uses the new title, "Predicting sprint outcomes from reconstructed Jira state: Count baselines and a leakage audit" (`jr/build_paper.py`). The co-authors still have to agree to it.
- Introduction: "Our earlier work rebuilt the board..." now adds "following the change-log reconstruction of iteration state by Choetkiertikul et al. [choet2018]", so the paper no longer reads as if the reconstruction were ours.
- Acknowledgment (`jr/build_access.py`): "first built for" became "code ... was written for", for the same reason.
- `guide/Paper_Explained.html`: one sentence saying the replay idea dates from 2018.
- Related work: the earlier paper's "shuffling added 0.07 AUC" now says part of that gap is drift between time windows, as the CCECE audit found (test windows 27% to 47% late).

`main.tex` and `ieee_access/access_paper.tex` were patched with the same strings instead of rebuilt, so they match what `jr.build_paper` and `jr.build_access` now produce. A stand-in compile of main.tex gives 15 pages with no undefined references. `main_preview.pdf` was not regenerated. The CCECE audit's other findings (within-project scores, count baselines) are already in this paper's Section 6.5 and its burndown and count comparisons, so nothing else needed changing.

## 3 Dec 2026 (night): three authors

At Hani's request Maryam Hanif was removed from the journal. Authors are now Hani AbuSharkh, Salah Bouktif and Rafat Damseh. Changed: author block, affiliation note, her biography, the supplement byline and the cover letter. No text, number or analysis changed. Still 19 pages.

## 4 Dec 2026: outside review (Gemini) and fixes

Applied: in-text citation of Claude (Introduction and Acknowledgment) and a sentence on how numbers are checked; three-learner table (tab:learners, from existing TAWOS results); abstract labels its transfer figure as the time-valid one; the 16 and 14 in the Introduction are now macros (ZKSs, ZPosSs); captions of tab:within and tab:timevalid say strict carries the project feature. New result reported: with logistic regression and random forest the new features give a clear serious-spillover gain on TAWOS, which gradient boosting does not.
Not applied: H2 left as planned; replayed labels stay post hoc; the IEEE Access header and DOI are the template placeholder; Proposition 3 and Fig. 3 checked and correct. Red Hat LR/RF not run (needs the full Red Hat rerun).
161 of 161 claim checks pass.

4 Dec 2026, later: paper back to 19 pages. Three-learner table moved to the supplementary file (summary and the three serious-spillover numbers stay in Robustness), wording shortened in six places, 1.5 lines less space before the second and third biographies. No number or claim removed; 161/161 checks pass.

4 Dec 2026, evening: two checks for the outside review's open points (PLAN 23). Supervised text adds nothing clear, but with it in the model the four features' spillover gain is no longer clear (+0.014 [-0.003, +0.028]); stated in the paper. Points-weighted spillover agrees with the issue-count label (Spearman 0.96, kappa 0.86). Not fixed and not fixable from the data: labels are not validated against any team's own record. Cover letter finalised (paper/Cover_Letter_IEEE_Access.docx).
