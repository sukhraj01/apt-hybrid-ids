# Results Log

Append-only. **One line per benchmark run. Never edit or delete a line.** A superseded result
stays; the newer line below it is the current one.

This file exists so `PROJECT_STATE.md` never has to carry numbers. It is read *selectively* —
`tail`, or `grep` for a component — never in full.

---

## Format

```
YYYY-MM-DD | <component> | <config> | <metric>=<value> ... | <mode> | run_id | note
```

- `<mode>` is `measured` or `paper_reported`. There is no third value.
- `run_id` matches a file in `results/logs/<run_id>.json` for `measured` rows. `—` for
  `paper_reported`.
- `<note>` is at most one short clause. Reasoning belongs in `docs/PAPER_NOTES.md` /
  `docs/DEVIATIONS.md`, not here.
- Metrics are fractions (0–1), not percentages, matching `eval.metrics`'s return type.

**Rule:** if a number appears anywhere — a report, a figure, a chat message — it must have a line
here first. A number without a line in this file does not exist.

All `paper_reported` rows below are transcribed from Saini et al. (2023), Tables 7–10 and §5.1
prose, dated to the paper's acceptance date (2023-06-26) since no other date applies. See
`docs/EXPERIMENTS.md` for the full tables with paper-figure cross-references, and
`docs/DEVIATIONS.md` for DEV-06/DEV-07's annotations on the flagged rows below.

---

## Detection — CSE-CIC-IDS2018 (Table 7)

```
2023-06-26 | detection/cse-cic-ids2018 | knn                  | acc=0.9840 prec=0.9856 rec=0.9822 f1=0.9839 tnr=0.9858 fpr=0.0142 fnr=0.0178 | paper_reported | — | Table 7
2023-06-26 | detection/cse-cic-ids2018 | decision-tree        | acc=0.9831 prec=0.9856 rec=0.9804 f1=0.9830 tnr=0.9858 fpr=0.0142 fnr=0.0196 | paper_reported | — | Table 7
2023-06-26 | detection/cse-cic-ids2018 | svm                  | acc=0.8870 prec=0.8396 rec=0.9555 f1=0.8938 tnr=0.8191 fpr=0.1809 fnr=0.0445 | paper_reported | — | Table 7
2023-06-26 | detection/cse-cic-ids2018 | random-forest        | acc=0.9866 prec=0.9958 rec=0.9772 f1=0.9864 tnr=0.9960 fpr=0.0040 fnr=0.0228 | paper_reported | — | Table 7; AUC 0.9865 (Fig. 12)
2023-06-26 | detection/cse-cic-ids2018 | xgboost              | acc=0.9829 prec=0.9942 rec=0.9714 f1=0.9827 tnr=0.9944 fpr=0.0056 fnr=0.0286 | paper_reported | — | Table 7
2023-06-26 | detection/cse-cic-ids2018 | gradient-boosting    | acc=0.9738 prec=0.9856 rec=0.9615 f1=0.9734 tnr=0.9861 fpr=0.0139 fnr=0.0385 | paper_reported | — | Table 7
2023-06-26 | detection/cse-cic-ids2018 | kernel-svm           | acc=0.9716 prec=0.9866 rec=0.9559 f1=0.9710 tnr=0.9871 fpr=0.0129 fnr=0.0441 | paper_reported | — | Table 7; AUC 0.9840 (Fig. 14)
2023-06-26 | detection/cse-cic-ids2018 | adaboost             | acc=0.9698 prec=0.9793 rec=0.9595 f1=0.9693 tnr=0.9800 fpr=0.0200 fnr=0.0405 | paper_reported | — | Table 7
2023-06-26 | detection/cse-cic-ids2018 | naive-bayes          | acc=0.8677 prec=0.8145 rec=0.9508 f1=0.8774 tnr=0.7853 fpr=0.2147 fnr=0.0492 | paper_reported | — | Table 7
2023-06-26 | detection/cse-cic-ids2018 | logistic-regression  | acc=0.8504 prec=0.8248 rec=0.8883 f1=0.8554 tnr=0.8129 fpr=0.1871 fnr=0.1117 | paper_reported | — | Table 7
2023-06-26 | detection/cse-cic-ids2018 | hybrid-rf-xgb        | acc=0.9892 prec=0.9947 rec=0.9835 f1=0.9890 tnr=0.9948 fpr=0.0052 fnr=0.0165 auc=0.9891 tp=7631 tn=7783 fp=41 fn=128 | paper_reported | — | Table 7, Alg. 1, Fig. 16/18
2023-06-26 | detection/cse-cic-ids2018 | cnn                  | acc=0.9822 prec=0.9825 rec=0.9821 f1=0.9822 tnr=0.9951 fpr=0.0049 fnr=0.0179 | paper_reported | — | Table 7
2023-06-26 | detection/cse-cic-ids2018 | ann                  | acc=0.9773 prec=0.9779 rec=0.9772 f1=0.9773 tnr=0.9949 fpr=0.0051 fnr=0.0228 | paper_reported | — | Table 7
2023-06-26 | detection/cse-cic-ids2018 | mlp                  | acc=0.9798 prec=0.9803 rec=0.9798 f1=0.9798 tnr=0.9942 fpr=0.0058 fnr=0.0202 | paper_reported | — | Table 7
```

## Detection — CIC-IDS2017 (Table 8)

```
2023-06-26 | detection/cic-ids2017 | knn                  | acc=0.9954 prec=0.9927 rec=0.9982 f1=0.9954 tnr=0.9926 fpr=0.0074 fnr=0.0018 | paper_reported | — | Table 8; DEV-03, subsampling undocumented
2023-06-26 | detection/cic-ids2017 | decision-tree        | acc=0.9979 prec=0.9977 rec=0.9981 f1=0.9979 tnr=0.9977 fpr=0.0023 fnr=0.0019 | paper_reported | — | Table 8; DEV-03
2023-06-26 | detection/cic-ids2017 | svm                  | acc=0.9323 prec=0.9128 rec=0.9565 f1=0.9341 tnr=0.9078 fpr=0.0922 fnr=0.0435 | paper_reported | — | Table 8; DEV-03
2023-06-26 | detection/cic-ids2017 | random-forest        | acc=0.9988 prec=0.9992 rec=0.9984 f1=0.9988 tnr=0.9992 fpr=0.0008 fnr=0.0016 | paper_reported | — | Table 8; DEV-03
2023-06-26 | detection/cic-ids2017 | xgboost              | acc=0.9986 prec=0.9986 rec=0.9986 f1=0.9986 tnr=0.9986 fpr=0.0014 fnr=0.0014 | paper_reported | — | Table 8; DEV-03
2023-06-26 | detection/cic-ids2017 | gradient-boosting    | acc=0.9910 prec=0.9896 rec=0.9925 f1=0.9910 tnr=0.9895 fpr=0.0105 fnr=0.0075 | paper_reported | — | Table 8; DEV-03
2023-06-26 | detection/cic-ids2017 | kernel-svm           | acc=0.9542 prec=0.9344 rec=0.9773 f1=0.9554 tnr=0.9308 fpr=0.0692 fnr=0.0227 | paper_reported | — | Table 8; DEV-03
2023-06-26 | detection/cic-ids2017 | adaboost             | acc=0.9927 prec=0.9912 rec=0.9943 f1=0.9927 tnr=0.9911 fpr=0.0089 fnr=0.0057 | paper_reported | — | Table 8; DEV-03
2023-06-26 | detection/cic-ids2017 | naive-bayes          | acc=0.8506 prec=0.7907 rec=0.9554 f1=0.8653 tnr=0.7449 fpr=0.2551 fnr=0.0446 | paper_reported | — | Table 8; DEV-03
2023-06-26 | detection/cic-ids2017 | logistic-regression  | acc=0.9304 prec=0.9129 rec=0.9523 f1=0.9322 tnr=0.9083 fpr=0.0917 fnr=0.0477 | paper_reported | — | Table 8; DEV-03
2023-06-26 | detection/cic-ids2017 | hybrid-rf-xgb        | acc=0.9991 prec=0.9988 rec=0.9995 f1=0.9991 tnr=0.9988 fpr=0.0012 fnr=0.0005 auc=0.9991 tp=13410 tn=13283 fp=16 fn=7 | paper_reported | — | Table 8, Alg. 1, Fig. 19/20; DEV-03
2023-06-26 | detection/cic-ids2017 | cnn                  | acc=0.9822 prec=0.9825 rec=0.9821 f1=0.9822 tnr=0.9951 fpr=0.0049 fnr=0.0179 | paper_reported | — | Table 8; DEV-06, identical to Table 7/9/10's CNN row
2023-06-26 | detection/cic-ids2017 | ann                  | acc=0.9773 prec=0.9779 rec=0.9772 f1=0.9773 tnr=0.9949 fpr=0.0051 fnr=0.0228 | paper_reported | — | Table 8; DEV-06, identical to Table 7/9/10's ANN row
2023-06-26 | detection/cic-ids2017 | mlp                  | acc=0.9798 prec=0.9803 rec=0.9798 f1=0.9798 tnr=0.9942 fpr=0.0058 fnr=0.0202 | paper_reported | — | Table 8; DEV-06, identical to Table 7/9/10's MLP row
2023-06-26 | detection/cic-ids2017 | cnn-prose            | acc=0.9971 | paper_reported | — | §5.1 prose, "200 epochs" — contradicts Table 8's own CNN row above; DEV-06
2023-06-26 | detection/cic-ids2017 | ann-prose            | acc=0.9851 | paper_reported | — | §5.1 prose — contradicts Table 8's own ANN row above; DEV-06
2023-06-26 | detection/cic-ids2017 | mlp-prose            | acc=0.9929 | paper_reported | — | §5.1 prose — contradicts Table 8's own MLP row above; DEV-06
```

## Detection — NSL-KDD (Table 9)

```
2023-06-26 | detection/nsl-kdd | knn                  | acc=0.9503 prec=0.9415 rec=0.9519 f1=0.9467 tnr=0.9489 fpr=0.0511 fnr=0.0481 | paper_reported | — | Table 9
2023-06-26 | detection/nsl-kdd | decision-tree        | acc=0.9885 prec=0.9867 rec=0.9885 f1=0.9876 tnr=0.9885 fpr=0.0115 fnr=0.0115 | paper_reported | — | Table 9
2023-06-26 | detection/nsl-kdd | svm                  | acc=0.8716 prec=0.8828 rec=0.8335 f1=0.8574 tnr=0.9044 fpr=0.0956 fnr=0.1665 | paper_reported | — | Table 9
2023-06-26 | detection/nsl-kdd | random-forest        | acc=0.9915 prec=0.9914 rec=0.9903 f1=0.9908 tnr=0.9926 fpr=0.0074 fnr=0.0097 | paper_reported | — | Table 9
2023-06-26 | detection/nsl-kdd | xgboost              | acc=0.9890 prec=0.9884 rec=0.9878 f1=0.9881 tnr=0.9900 fpr=0.0100 fnr=0.0122 | paper_reported | — | Table 9
2023-06-26 | detection/nsl-kdd | gradient-boosting    | acc=0.9374 prec=0.9516 rec=0.9112 f1=0.9310 tnr=0.9600 fpr=0.0400 fnr=0.0888 | paper_reported | — | Table 9
2023-06-26 | detection/nsl-kdd | kernel-svm           | acc=0.9000 prec=0.9354 rec=0.8424 f1=0.8865 tnr=0.9498 fpr=0.0502 fnr=0.1576 | paper_reported | — | Table 9
2023-06-26 | detection/nsl-kdd | adaboost             | acc=0.9360 prec=0.9351 rec=0.9262 f1=0.9306 tnr=0.9445 fpr=0.0555 fnr=0.0738 | paper_reported | — | Table 9
2023-06-26 | detection/nsl-kdd | naive-bayes          | acc=0.8566 prec=0.9052 rec=0.7713 f1=0.8329 tnr=0.9302 fpr=0.0698 fnr=0.2287 | paper_reported | — | Table 9
2023-06-26 | detection/nsl-kdd | logistic-regression  | acc=0.8739 prec=0.8892 rec=0.8314 f1=0.8593 tnr=0.9106 fpr=0.0894 fnr=0.1686 | paper_reported | — | Table 9
2023-06-26 | detection/nsl-kdd | hybrid-rf-xgb        | acc=0.9924 prec=0.9928 rec=0.9909 f1=0.9918 tnr=0.9938 fpr=0.0062 fnr=0.0091 auc=0.9923 tp=7958 tn=9243 fp=58 fn=73 | paper_reported | — | Table 9, Alg. 1, Fig. 21/22; no feature-selection/SHAP figures given, DEV-04
2023-06-26 | detection/nsl-kdd | cnn                  | acc=0.9822 prec=0.9825 rec=0.9821 f1=0.9822 tnr=0.9951 fpr=0.0049 fnr=0.0179 | paper_reported | — | Table 9; DEV-06, identical to Table 7/8/10's CNN row
2023-06-26 | detection/nsl-kdd | ann                  | acc=0.9773 prec=0.9779 rec=0.9772 f1=0.9773 tnr=0.9949 fpr=0.0051 fnr=0.0228 | paper_reported | — | Table 9; DEV-06, identical to Table 7/8/10's ANN row
2023-06-26 | detection/nsl-kdd | mlp                  | acc=0.9798 prec=0.9803 rec=0.9798 f1=0.9798 tnr=0.9942 fpr=0.0058 fnr=0.0202 | paper_reported | — | Table 9; DEV-06, identical to Table 7/8/10's MLP row
```

## Detection — UNSW-NB15 (Table 10)

```
2023-06-26 | detection/unsw-nb15 | knn                  | acc=0.9550 prec=0.9630 rec=0.9556 f1=0.9553 tnr=0.9543 fpr=0.0457 fnr=0.0444 | paper_reported | — | Table 10
2023-06-26 | detection/unsw-nb15 | decision-tree        | acc=0.9624 prec=0.9672 rec=0.9649 f1=0.9660 tnr=0.9592 fpr=0.0408 fnr=0.0351 | paper_reported | — | Table 10
2023-06-26 | detection/unsw-nb15 | svm                  | acc=0.9624 prec=0.9386 rec=0.9975 f1=0.9671 tnr=0.9187 fpr=0.0813 fnr=0.0025 | paper_reported | — | Table 10
2023-06-26 | detection/unsw-nb15 | random-forest        | acc=0.9698 prec=0.9632 rec=0.9831 f1=0.9731 tnr=0.9533 fpr=0.0467 fnr=0.0169 | paper_reported | — | Table 10
2023-06-26 | detection/unsw-nb15 | xgboost              | acc=0.9696 prec=0.9632 rec=0.9828 f1=0.9729 tnr=0.9533 fpr=0.0467 fnr=0.0172 | paper_reported | — | Table 10
2023-06-26 | detection/unsw-nb15 | gradient-boosting    | acc=0.9684 prec=0.9552 rec=0.9894 f1=0.9720 tnr=0.9422 fpr=0.0578 fnr=0.0106 | paper_reported | — | Table 10
2023-06-26 | detection/unsw-nb15 | kernel-svm           | acc=0.9639 prec=0.9388 rec=1.0000 f1=0.9684 tnr=0.9188 fpr=0.0812 fnr=0.0000 | paper_reported | — | Table 10
2023-06-26 | detection/unsw-nb15 | adaboost             | acc=0.9653 prec=0.9494 rec=0.9903 f1=0.9694 tnr=0.9343 fpr=0.0657 fnr=0.0097 | paper_reported | — | Table 10
2023-06-26 | detection/unsw-nb15 | naive-bayes          | acc=0.9504 prec=0.9320 rec=0.9822 f1=0.9565 tnr=0.9107 fpr=0.0893 fnr=0.0178 | paper_reported | — | Table 10
2023-06-26 | detection/unsw-nb15 | logistic-regression  | acc=0.9618 prec=0.9384 rec=0.9966 f1=0.9966 tnr=0.9185 fpr=0.0815 fnr=0.0034 | paper_reported | — | Table 10; DEV-07, F1 equals Recall, arithmetic error — Eq. 4 gives F1≈0.9666
2023-06-26 | detection/unsw-nb15 | hybrid-rf-xgb        | acc=0.9711 prec=0.9589 rec=0.9904 f1=0.9744 tnr=0.9471 fpr=0.0529 fnr=0.0096 auc=0.9687 tp=7022 tn=5390 fp=301 fn=68 | paper_reported | — | Table 10, Alg. 1, Fig. 23/24; no feature-selection/SHAP figures given, DEV-04
2023-06-26 | detection/unsw-nb15 | cnn                  | acc=0.9822 prec=0.9825 rec=0.9821 f1=0.9822 tnr=0.9951 fpr=0.0049 fnr=0.0179 | paper_reported | — | Table 10; DEV-06, identical to Table 7/8/9's CNN row
2023-06-26 | detection/unsw-nb15 | ann                  | acc=0.9773 prec=0.9779 rec=0.9772 f1=0.9773 tnr=0.9949 fpr=0.0051 fnr=0.0228 | paper_reported | — | Table 10; DEV-06, identical to Table 7/8/9's ANN row
2023-06-26 | detection/unsw-nb15 | mlp                  | acc=0.9798 prec=0.9803 rec=0.9798 f1=0.9798 tnr=0.9942 fpr=0.0058 fnr=0.0202 | paper_reported | — | Table 10; DEV-06, identical to Table 7/8/9's MLP row
```

---

## Measured (ours)

2026-10-01 | detection/unsw-nb15 | knn | f1=0.9553 | paper_reported | — | DEV-07 second instance; Eq. 4 gives 0.9593
2026-10-01 | data/nsl-kdd | D0 per-category counts Train+/Test+ vs recalled | cells_equal=10/10 | measured | data_nsl_kdd_9a5aae96ebc45771 | DEV-16 recall confirmed; S0 N_c 77054/53385/14077/3749/252
2026-10-01 | data/nsl-kdd | D1 round-half-up(0.4*N_c) vs Table 5 | verdict=NOT-EXACT diff_normal=+1 diff_dos=0 diff_probe=+1 diff_r2l=0 diff_u2r=0 | measured | data_nsl_kdd_9a5aae96ebc45771 | 30822/21354/5631/1500/101 vs 30821/21354/5630/1500/101
2026-10-01 | data/nsl-kdd | D2 H40 grid f in [0.30,0.50] step 0.0001, tol 1 | verdict=SUPPORTED F=[0.4,0.4] exact_f=none | measured | data_nsl_kdd_9a5aae96ebc45771 | F is the single grid point 0.4
2026-10-01 | data/nsl-kdd | D3 V1 dedupe then sample f=0.4, seeds 0-19 | verdict=REFUTED hits=0/20 n=59164 share=0.4796 | measured | data_nsl_kdd_9a5aae96ebc45771 | target n 57771-57773; counts seed-independent
2026-10-01 | data/nsl-kdd | D3 V2 sample f=0.4 then dedupe, seeds 0-19 | verdict=REFUTED hits=0/20 n=59303-59326 share=0.4805-0.4806 | measured | data_nsl_kdd_9a5aae96ebc45771 | target n 57771-57773
2026-10-01 | data/nsl-kdd | E1 per-file rule: sum over Train+/Test+ of round-half-up(0.4*n_file_c) vs Table 5 (POST-HOC) | verdict=EXACT diff_normal=0 diff_dos=0 diff_probe=0 diff_r2l=0 diff_u2r=0 | measured | data_nsl_kdd_perfile_ed44a12351a2742b | 30821/21354/5630/1500/101, total 59406
2026-10-01 | data/nsl-kdd | E2 f grid [0.30,0.50] step 0.0001 x 4 roundings x 2 scopes (POST-HOC) | exact_matches=per-file/half-up f=0.4, per-file/half-even f=0.4, global none | measured | data_nsl_kdd_perfile_ed44a12351a2742b | per-file/half-up/0.4 not the only match (half-even ties never occur at 0.4)
2026-10-01 | data/nsl-kdd | E3 W1 per-file dedupe then per-file sample f=0.4, seeds 0-19 | n=59406 share=0.4812 n_residual=1633 share_residual=+0.0178 | measured | data_nsl_kdd_perfile_ed44a12351a2742b | within-file dedupe removed 0 rows; target n 57771-57773 share 0.4634; gap carried to M3 (H-ST)
2026-10-01 | data/nsl-kdd | E3 W2 per-file sample f=0.4 then dedupe over concatenation, seeds 0-19 | n=59292-59330 share=0.4804-0.4807 n_residual=1519-1557 share_residual=+0.0170..+0.0173 | measured | data_nsl_kdd_perfile_ed44a12351a2742b | target n 57771-57773 share 0.4634; gap carried to M3 (H-ST)
2026-10-01 | data/unsw-nb15 | D0 category counts vs [RECALLED] (training 175,341 / testing 82,332 / raw 2,540,044 after boundary rule) | cells_equal=30/30 boundary_dropped=3 (expected 3) label_category_inconsistent=0 | measured | data_unsw_nb15_87aca3c544ef6aad | recalled counts confirmed; C4 NaN/inf rule drops 1,452,842 of 2,540,044 rows (ct_flw_http_mthd, ct_ftp_cmd, is_ftp_login blank)
2026-10-01 | data/unsw-nb15 | D1 Table 6 family (C1-C4 x A0/A1/A2/B, f in [0.0100,0.9900] step 0.0001, half_up/half_even, global/per-file) | verdict=NOT-FOUND hits=0 | measured | data_unsw_nb15_87aca3c544ef6aad | closest miss (information only): C1 B on A0 f=0.6144 half_up global max|diff|=14920; C3 B per-file 16633; C2 A0 20625; C4 B 39083
2026-10-01 | data/unsw-nb15 | D2 H-nobalance, target n 42601-42603 and attack share .5547 +- .01, 24 pipelines (A0/A1/A2 per candidate; no Pi*) | verdict=REFUTED hits=0 | measured | data_unsw_nb15_87aca3c544ef6aad | smallest n of any pipeline 53,456 (C2 A1(K1), share .3602) in C1-C3; C4 n=1.01-1.09M after NaN drop
2026-10-02 | data/cic-ids2017 | D0 class counts vs [RECALLED] (8 day files, S0 2,830,743 rows) | cells_equal=46/46 rows_nan_or_inf=2867 | measured | data_cic_ids2017_b13971f0deee8c64 | recalled and EXTERNAL counts confirmed; NaN/inf only in Flow Bytes/s, Flow Packets/s
2026-10-02 | data/cic-ids2017 | D1 Table 4 vs f=0.02 per-file half_up and half_even | verdict=EXACT classes_matching=13/13 total=56614 | measured | data_cic_ids2017_b13971f0deee8c64 | per-file sum of round(0.02 n_file_class); post-hoc rule of DEV-16 Am. 3 replicated
2026-10-02 | data/cic-ids2017 | D1 Table 4 vs f=0.02 global half_up and half_even | verdict=NOT-EXACT diff_benign=+1 total=56615 | measured | data_cic_ids2017_b13971f0deee8c64 | only Benign differs: 45462 vs Table 4 45461; one discriminating integer, moderate confirmation
2026-10-02 | data/cic-ids2017 | D1 Benign count by scope (Table 4 45461) | benign_per_file=45461 benign_global=45462 | measured | data_cic_ids2017_b13971f0deee8c64 | pre-registered prediction held
2026-10-02 | data/cic-ids2017 | D2 f scan [0.0100,0.0400] step 0.0001 | per_file_exact_f=0.0200(only) global_exact_f=none | measured | data_cic_ids2017_b13971f0deee8c64 | informational; both roundings identical
2026-10-02 | data/cic-ids2017 | D3 cleaning of S0 (drop NaN/inf, then dedupe on features+label across files) | rows_nan_inf=2867 duplicates_removed=307078 clean_unique=2520798 | measured | data_cic_ids2017_b13971f0deee8c64 | informational
2026-10-02 | data/cic-ids2017 | D3 S1 sampled set, per-file f=0.02 | n=56614 attack_share=0.1970 | measured | data_cic_ids2017_b13971f0deee8c64 | equals Table 4 total
2026-10-02 | data/cic-ids2017 | D3 (a) clean then sample per-file f=0.02 | n=50416 share=0.1689 benign=41901 two_x_benign=83802 gap_n=38635 gap_2xbenign=5249 gap_share=-0.3333 | measured | data_cic_ids2017_b13971f0deee8c64 | target n 89051-89053 prevalence .50221; unexplained, carried to M3 (H-ST)
2026-10-02 | data/cic-ids2017 | D3 (b) sample then clean per-file f=0.02 seeds 0-19 | n=54746-54914 share=0.1829-0.1848 two_x_benign=89418-89626 mean_gap_2xbenign=474.7 mean_gap_n=34207.2 | measured | data_cic_ids2017_b13971f0deee8c64 | 2xBenign lies 365-573 rows above the target window; unexplained, carried to M3 (H-ST)
2026-10-02 | data/cse-cic-ids2018 | D0 streaming label pass vs Table 2 (10 files) | cells_equal=31/31 data_rows=16232943 header_lines=59 records=16233002 | measured | data_cse_cic_ids2018_7e468b110b270cf6 | data rows + header lines = Table 2 sum; data rows = text total 16228322 + 4621; Label cells (1/33/25) equal the header lines
2026-10-02 | data/cse-cic-ids2018 | D0 global class totals vs Table 2 cell sums and docs totals | classes_equal=15/15 xss=230 sql=87 | measured | data_cse_cic_ids2018_7e468b110b270cf6 | no class absorbs the header lines: Table 2 class cells already exclude them
2026-10-02 | data/cse-cic-ids2018 | D1 Table 3 vs f=0.002, all four rules (global and per-file x half_up and half_even) | verdict=EXACT classes_matching=13/13 total=32464 outcome=both | measured | data_cse_cic_ids2018_7e468b110b270cf6 | scopes coincide, roundings coincide, no cell on a .5 tie; the data cannot discriminate the scopes; header-line pseudo-class rounds to 0
2026-10-02 | data/cse-cic-ids2018 | D2 f scan [0.00100,0.00400] step 0.00001 | exact_f=0.00200(only) in every scope x rounding | measured | data_cse_cic_ids2018_7e468b110b270cf6 | informational
2026-10-02 | data/cse-cic-ids2018 | D3 S1 sampled set f=0.002 (identical for all four rules) | n=32464 attack_share=0.1693 | measured | data_cse_cic_ids2018_7e468b110b270cf6 | equals Table 3 total
2026-10-02 | data/cse-cic-ids2018 | D3 sample then clean (drop NaN/inf, dedupe features+label) seeds 0-19 | n=30612-30698 benign=26094-26193 attack=4485-4534 share=0.1464-0.1477 dropped_nan_inf=176-217 duplicates_removed=1565-1650 | measured | data_cse_cic_ids2018_7e468b110b270cf6 | Fig 7 (about 26.4k/4.6k read off bars): mean gap benign -251, attack -92; unexplained
2026-10-02 | data/cse-cic-ids2018 | D3 2 x Benign vs F4 window n 51941-51943 | two_x_benign=52188-52386 mean_gap=356 | measured | data_cse_cic_ids2018_7e468b110b270cf6 | 245-445 rows above the window; cleaned n and share (.146) far from F4 (.498); unexplained, carried to M3 (H-ST)
2026-10-02 | data/unsw-nb15 raw | R0 census of the 4 raw CSVs (boundary rule applied) | rows=2540044 blank_cells: ct_flw_http_mthd=1348143 ct_ftp_cmd=1429877 is_ftp_login=1429877 attack_cat=2218761; rows_with_blank_in_3_cols=1452842 (57.2%); other_numeric_blank_rows=0; non-numeric/non-finite numeric tokens=0 | measured | data_unsw_nb15_raw_blanks_e873389e0b2acfed | files 2-4 only (file 1 has none); identifier cols srcip 43 / dstip 47 distinct IPv4, sport 64600 / dsport 64630 distinct (hex 6/297, dash 2/7), stime 85348 / ltime 85361 distinct, no blanks
2026-10-02 | data/unsw-nb15 raw | R1 Table 6 vs C4 under P_fill0 and P_keep x K1-K4 (8 cells), rule A2(K) | verdict=NOT-EXACT in 8/8 cells; total=2046599 (K1,K2) 2014221 (K3) 2014682 (K4); max_abs_class_dev=1940283 (K1,K2) 1918647 (K3) 1918867 (K4) | measured | data_unsw_nb15_raw_blanks_e873389e0b2acfed | Q9 = none; paper_reported Table 6 total 80960; the drop rule removes 0 rows under either policy so the two policies give identical numbers
2026-10-02 | data/unsw-nb15 raw | R2 F4 window n in [42601,42603], share .5547+-.01 vs the 8 cells | n=2014221-2046599 (gap about 1.97-2.00M) share=.0378-.0424 | measured | data_unsw_nb15_raw_blanks_e873389e0b2acfed | out of window and out of tolerance in every cell; paper_reported F4 n 42601-42603
2026-10-02 | data/nsl-kdd | H-ST V1 (dedupe, then per-file sample f=.4) FS_unscaled, seeds 0-4 | n_final=61350-61372 window=57771-57773 status=REFUTED share=.5000 test_prev=.5000 B=30787 L=101-112 synthetic=2418 | measured | data_hst_smotetomek_590ae2c1d6504c28 | paper_reported window 57771-57773, prevalence .463
2026-10-02 | data/nsl-kdd | H-ST V1 FS_scaled, seeds 0-4 | n_final=61370-61400 status=REFUTED share=.5000 B=30787 L=87-102 synthetic=2418 | measured | data_hst_smotetomek_590ae2c1d6504c28 | scaling before SMOTETomek (sensitivity)
2026-10-02 | data/nsl-kdd | H-ST V2 (per-file sample f=.4, then clean) FS_unscaled, seeds 0-4 | n_final=61370-61388 status=REFUTED share=.5000 B=30805-30814 L=112-129 synthetic=2303-2317 | measured | data_hst_smotetomek_590ae2c1d6504c28 | S0 duplicates 629 (rows.dedupe_key) vs 610 (session-9 key)
2026-10-02 | data/nsl-kdd | H-ST V2 FS_scaled, seeds 0-4 | n_final=61426-61454 status=REFUTED share=.5000 B=30805-30814 L=79-99 synthetic=2303-2317 | measured | data_hst_smotetomek_590ae2c1d6504c28 | scaling before SMOTETomek (sensitivity)
2026-10-02 | data/cic-ids2017 | H-ST D3(a) clean-then-sample (f=.02) FS_unscaled, seeds 0-4 | n_final=83416-83514 window=89051-89053 status=REFUTED share=.5000 test_prev=.5000 B=41901 L=144-193 synthetic=33386 | measured | data_hst_smotetomek_590ae2c1d6504c28 | paper_reported window 89051-89053, prevalence .502; clean S0 drops 2867 non-finite, 307078 duplicates
2026-10-02 | data/cic-ids2017 | H-ST D3(a) FS_scaled, seeds 0-4 | n_final=83438-83714 status=REFUTED share=.5000 B=41901 L=44-182 synthetic=33386 | measured | data_hst_smotetomek_590ae2c1d6504c28 | scaling before SMOTETomek (sensitivity)
2026-10-02 | data/cic-ids2017 | H-ST D3(b) sample-then-clean (f=.02) FS_unscaled, seeds 0-4 | n_final=89108-89218 window=89051-89053 status=NEAR share=.5000 test_prev=.5000 B=44730-44777 L=168-181 synthetic=34609-34718 | measured | data_hst_smotetomek_590ae2c1d6504c28 | 55-165 above the window; no seed lands in it
2026-10-02 | data/cic-ids2017 | H-ST D3(b) FS_scaled, seeds 0-4 | n_final=89184-89402 status=NEAR share=.5000 B=44730-44777 L=40-138 synthetic=34609-34718 | measured | data_hst_smotetomek_590ae2c1d6504c28 | scaling before SMOTETomek (sensitivity)
2026-10-02 | data/cse-cic-ids2018 | H-ST D3 sample-then-clean (f=.002) FS_unscaled, seeds 0-4 | n_final=51472-51622 window=51941-51943 status=NEAR share=.5000 test_prev=.5000 B=26115-26172 L=358-379 synthetic=21607-21671 per_class=25736-25811 | measured | data_hst_smotetomek_e508e1d6117c326b | paper_reported window 51941-51943 (25971 per class), prevalence .498; Q2: classes equal, 160-235 below 25971
2026-10-02 | data/cse-cic-ids2018 | H-ST D3 FS_scaled, seeds 0-4 | n_final=51742-51868 status=NEAR share=.5000 B=26115-26172 L=237-257 synthetic=21607-21671 per_class=25871-25934 | measured | data_hst_smotetomek_e508e1d6117c326b | scaling before SMOTETomek (sensitivity); 37-100 below 25971 per class
