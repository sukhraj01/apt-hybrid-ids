# paper_mode against honest arm U: agreement of the SHAP rankings

Mean |SHAP| of the attack class from `shap.TreeExplainer` on the explained rows of the test split, in each model's native output space (random_forest: probability; xgboost: log-odds). The two spaces are never added. `gate` = the re-trained model reproduces the committed run log exactly. Descriptive only.

| dataset | model | output_space | top5_overlap | top10_overlap | spearman_paper_vs_honest | spearman_n | port_rank_paper_mode | port_rank_honest_U |
|---|---|---|---|---|---|---|---|---|
| cse_cic_ids2018 | random_forest | probability | 5 | 7 | 0.936 | 29 | 1 | 1 |
| cse_cic_ids2018 | xgboost | log-odds | 4 | 7 | 0.789 | 29 | 3 | 2 |
| cic_ids2017 | random_forest | probability | 4 | 10 | 0.961 | 28 | 2 | 2 |
| cic_ids2017 | xgboost | log-odds | 5 | 9 | 0.861 | 28 | 2 | 1 |
| nsl_kdd | random_forest | probability | 3 | 9 | 0.964 | 27 |  |  |
| nsl_kdd | xgboost | log-odds | 5 | 8 | 0.909 | 27 |  |  |
| unsw_nb15 | random_forest | probability | 5 | 9 | 0.939 | 27 |  |  |
| unsw_nb15 | xgboost | log-odds | 4 | 9 | 0.881 | 27 |  |  |
