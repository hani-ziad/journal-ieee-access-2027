# Two data jobs left from the 29 Nov reviews (need the raw data on the laptop)

1. Reopened-issue audit (third-party review, major comment 1)
   - TAWOS: from the TAWOS MySQL database export the status and resolution history:
     SELECT Issue_ID, Field, From_String, To_String, Creation_Date FROM Change_Log WHERE Field IN ('status','resolution');
     Save as data/raw/tawos_all/tawos_status_log.csv.
   - Red Hat: re-pull the change log of the cohort issues with the status and resolution fields
     (the current pull kept only Sprint and Story Points).
   - Measure, per source: the share of committed issues that were ever resolved and later reopened;
     and, if the share is not tiny, how often it changes (a) the committed set, (b) the checkpoint counts,
     (c) the spillover label. Then rerun the time-valid and transfer comparisons with the replayed resolution.
   - Until this is done the paper states the limitation (Threats, Internal).

2. Time-valid protocol as the main analysis (both reviews)
   - Rerun all 22 hypothesis comparisons with jr.timevalid's rolling-origin training and report them in the main
     table, with the per-project split as a labelled diagnostic and the sample exclusions shown.
