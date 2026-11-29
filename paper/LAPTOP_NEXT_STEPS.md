# Two data jobs left from the 29 Nov reviews (need the raw data on the laptop)

1. Reopened-issue audit: DONE 29 Nov 2026 for TAWOS (all 27,765 committed pairs) and for a 300-issue Red Hat sample.
   - TAWOS export: run data_export/03_resolution_log.sql in MySQL Workbench, copy
     C:\ProgramData\MySQL\MySQL Server 8.0\Uploads\tawos_resolution_log.csv to data/raw/tawos_all/,
     then python -m jr.reopen_audit_tawos, python -m jr.reopen_relabel_tawos, python -m jr.reopen_numbers.
   - Time-valid and transfer reruns on replayed labels: DONE (python -m jr.reopen_relabel_tv).
   - Still open: replay Red Hat in full
     (needs a re-pull of the resolution field for all cohort issues).

2. Time-valid protocol as the main analysis (both reviews)
   - Rerun all 22 hypothesis comparisons with jr.timevalid's rolling-origin training and report them in the main
     table, with the per-project split as a labelled diagnostic and the sample exclusions shown.
