# Cover letter (final text, 4 Dec 2026; submit with the manuscript)

Dear Editor,

We submit "What Predicts Sprint Spillover Without Hindsight? A Two-Source Benchmark of Feature Families on Public Jira Data" for consideration in IEEE Access.

**What the paper does.** Scrum teams want an early warning that a sprint will leave committed work unfinished. Earlier studies are hard to compare, because they differ in their data, their labels and how carefully they keep later information out of the features. We compare feature families from earlier studies, and four new planning-time features, under one protocol that rebuilds each sprint as it stood on its first day, on 3,676 sprints from 26 TAWOS projects and 5,507 sprints from 17 Red Hat projects. The hypotheses and analysis plan were fixed in the public repository before the full run, and all 22 hypothesis tests were rerun unchanged on the second source.

**Main findings.** Three findings hold in both sources. During a sprint, burndown-chart indicators add no clear gain to simple counts of finished and open issues. Team history tells teams apart but does not rank a team's own sprints. A team's own model is never clearly better than one trained on other teams. The four new features improve spillover on one source and serious spillover on the other, and they carry over when a model trained on one source is used on the other; we report these as two partial results, not one replicated effect. We also report what did not work, and we mark every analysis added after the main run.

**Relation to earlier work.** A conference paper by H. AbuSharkh and S. Bouktif, "Predicting sprint outcomes from reconstructed Jira state: Count baselines and a leakage audit", is under review at IEEE CCECE 2027 and is cited as [9]. The two papers share the sprint-start reconstruction code, seven of its eight TAWOS projects (part of the 26-project cohort here) and the ten MariaDB and MongoDB projects used as an outside check. No table or number is reused: every result in this manuscript was computed for it. New here are the second, independent source (17 Red Hat projects), the comparison of feature families under one protocol, the four planning-time features, the within-project and time-valid evaluation, cross-source transfer, model ageing, the label audit from replayed issue histories and the formal setting. The Introduction states this relation as well.

**Supplementary material.** One supplementary PDF goes with the manuscript. It holds, in full, the exploratory feature rounds, the result rows for two further labels, the paired tests across projects and the three-learner table that the paper summarises.

**Data and code.** All data are public. The code, the reconstructed data, the plan and a script that checks the manuscript's statements against the result files are in a public repository named in the Data Availability section.

**AI use.** The first author set the research question, approved the study design and checked all statements, numbers and references. Under his direction, Claude (Anthropic) was used to write and run the analysis code and to draft and edit the text, as stated in the Acknowledgment.

This manuscript has not been published and is not under review elsewhere. All three authors have read and approved it.

Sincerely,
Hani AbuSharkh (corresponding author)
College of Information Technology, United Arab Emirates University, Al Ain, and Higher Colleges of Technology, United Arab Emirates
On behalf of Salah Bouktif and Rafat Damseh
