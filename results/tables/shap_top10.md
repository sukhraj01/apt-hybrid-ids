# Top-10 features by mean |SHAP| per unit

Mean |SHAP| of the attack class from `shap.TreeExplainer` on the explained rows of the test split, in each model's native output space (random_forest: probability; xgboost: log-odds). The two spaces are never added. `gate` = the re-trained model reproduces the committed run log exactly. Descriptive only.

| dataset | mode | model | output_space | rank | feature | mean_abs_shap |
|---|---|---|---|---|---|---|
| cse_cic_ids2018 | paper_mode | random_forest | probability | 1 | Dst Port | 0.062332 |
| cse_cic_ids2018 | paper_mode | random_forest | probability | 2 | Init Fwd Win Byts | 0.048789 |
| cse_cic_ids2018 | paper_mode | random_forest | probability | 3 | Fwd Pkt Len Max | 0.044391 |
| cse_cic_ids2018 | paper_mode | random_forest | probability | 4 | Fwd Pkt Len Mean | 0.043396 |
| cse_cic_ids2018 | paper_mode | random_forest | probability | 5 | Fwd Seg Size Min | 0.043134 |
| cse_cic_ids2018 | paper_mode | random_forest | probability | 6 | Tot Bwd Pkts | 0.038515 |
| cse_cic_ids2018 | paper_mode | random_forest | probability | 7 | Init Bwd Win Byts | 0.026547 |
| cse_cic_ids2018 | paper_mode | random_forest | probability | 8 | Flow IAT Mean | 0.025760 |
| cse_cic_ids2018 | paper_mode | random_forest | probability | 9 | Tot Fwd Pkts | 0.020765 |
| cse_cic_ids2018 | paper_mode | random_forest | probability | 10 | Flow Byts/s | 0.020682 |
| cse_cic_ids2018 | paper_mode | xgboost | log-odds | 1 | Init Fwd Win Byts | 1.616153 |
| cse_cic_ids2018 | paper_mode | xgboost | log-odds | 2 | Fwd Pkt Len Max | 1.507359 |
| cse_cic_ids2018 | paper_mode | xgboost | log-odds | 3 | Dst Port | 1.126255 |
| cse_cic_ids2018 | paper_mode | xgboost | log-odds | 4 | Fwd Seg Size Min | 0.730196 |
| cse_cic_ids2018 | paper_mode | xgboost | log-odds | 5 | Fwd Pkt Len Min | 0.478493 |
| cse_cic_ids2018 | paper_mode | xgboost | log-odds | 6 | RST Flag Cnt | 0.402928 |
| cse_cic_ids2018 | paper_mode | xgboost | log-odds | 7 | Flow IAT Mean | 0.380138 |
| cse_cic_ids2018 | paper_mode | xgboost | log-odds | 8 | Flow Duration | 0.344339 |
| cse_cic_ids2018 | paper_mode | xgboost | log-odds | 9 | Fwd Pkt Len Mean | 0.296670 |
| cse_cic_ids2018 | paper_mode | xgboost | log-odds | 10 | Tot Bwd Pkts | 0.272223 |
| cse_cic_ids2018 | honest_U | random_forest | probability | 1 | Dst Port | 0.034685 |
| cse_cic_ids2018 | honest_U | random_forest | probability | 2 | Init Fwd Win Byts | 0.028109 |
| cse_cic_ids2018 | honest_U | random_forest | probability | 3 | Fwd Pkt Len Mean | 0.026870 |
| cse_cic_ids2018 | honest_U | random_forest | probability | 4 | Fwd Pkt Len Max | 0.021038 |
| cse_cic_ids2018 | honest_U | random_forest | probability | 5 | Fwd Seg Size Min | 0.020206 |
| cse_cic_ids2018 | honest_U | random_forest | probability | 6 | Tot Bwd Pkts | 0.018608 |
| cse_cic_ids2018 | honest_U | random_forest | probability | 7 | Bwd Pkts/s | 0.016821 |
| cse_cic_ids2018 | honest_U | random_forest | probability | 8 | Flow Duration | 0.015633 |
| cse_cic_ids2018 | honest_U | random_forest | probability | 9 | Flow Pkts/s | 0.015561 |
| cse_cic_ids2018 | honest_U | random_forest | probability | 10 | Flow IAT Mean | 0.013141 |
| cse_cic_ids2018 | honest_U | xgboost | log-odds | 1 | Fwd Pkt Len Max | 1.177878 |
| cse_cic_ids2018 | honest_U | xgboost | log-odds | 2 | Dst Port | 0.917125 |
| cse_cic_ids2018 | honest_U | xgboost | log-odds | 3 | Init Fwd Win Byts | 0.894457 |
| cse_cic_ids2018 | honest_U | xgboost | log-odds | 4 | Fwd Seg Size Min | 0.396768 |
| cse_cic_ids2018 | honest_U | xgboost | log-odds | 5 | Flow Duration | 0.377298 |
| cse_cic_ids2018 | honest_U | xgboost | log-odds | 6 | Flow IAT Mean | 0.318556 |
| cse_cic_ids2018 | honest_U | xgboost | log-odds | 7 | RST Flag Cnt | 0.305773 |
| cse_cic_ids2018 | honest_U | xgboost | log-odds | 8 | Bwd Pkt Len Max | 0.242533 |
| cse_cic_ids2018 | honest_U | xgboost | log-odds | 9 | Bwd Pkt Len Mean | 0.185571 |
| cse_cic_ids2018 | honest_U | xgboost | log-odds | 10 | Flow Byts/s | 0.185435 |
| cic_ids2017 | paper_mode | random_forest | probability | 1 | Bwd Packet Length Max | 0.068989 |
| cic_ids2017 | paper_mode | random_forest | probability | 2 | Destination Port | 0.068359 |
| cic_ids2017 | paper_mode | random_forest | probability | 3 | Init_Win_bytes_backward | 0.049087 |
| cic_ids2017 | paper_mode | random_forest | probability | 4 | Bwd Packet Length Min | 0.035220 |
| cic_ids2017 | paper_mode | random_forest | probability | 5 | PSH Flag Count | 0.035159 |
| cic_ids2017 | paper_mode | random_forest | probability | 6 | Fwd Packet Length Max | 0.033830 |
| cic_ids2017 | paper_mode | random_forest | probability | 7 | Init_Win_bytes_forward | 0.029974 |
| cic_ids2017 | paper_mode | random_forest | probability | 8 | Min Packet Length | 0.029436 |
| cic_ids2017 | paper_mode | random_forest | probability | 9 | Fwd Packet Length Mean | 0.024876 |
| cic_ids2017 | paper_mode | random_forest | probability | 10 | Total Length of Fwd Packets | 0.023269 |
| cic_ids2017 | paper_mode | xgboost | log-odds | 1 | Bwd Packet Length Max | 1.913566 |
| cic_ids2017 | paper_mode | xgboost | log-odds | 2 | Destination Port | 1.640194 |
| cic_ids2017 | paper_mode | xgboost | log-odds | 3 | Init_Win_bytes_forward | 1.495125 |
| cic_ids2017 | paper_mode | xgboost | log-odds | 4 | Bwd Packet Length Min | 1.080550 |
| cic_ids2017 | paper_mode | xgboost | log-odds | 5 | Init_Win_bytes_backward | 1.000530 |
| cic_ids2017 | paper_mode | xgboost | log-odds | 6 | Fwd Header Length | 0.879484 |
| cic_ids2017 | paper_mode | xgboost | log-odds | 7 | Fwd Packet Length Max | 0.655931 |
| cic_ids2017 | paper_mode | xgboost | log-odds | 8 | Bwd Packets/s | 0.644302 |
| cic_ids2017 | paper_mode | xgboost | log-odds | 9 | Flow IAT Min | 0.583288 |
| cic_ids2017 | paper_mode | xgboost | log-odds | 10 | PSH Flag Count | 0.575121 |
| cic_ids2017 | honest_U | random_forest | probability | 1 | Bwd Packet Length Max | 0.044245 |
| cic_ids2017 | honest_U | random_forest | probability | 2 | Destination Port | 0.041178 |
| cic_ids2017 | honest_U | random_forest | probability | 3 | Fwd Packet Length Max | 0.027400 |
| cic_ids2017 | honest_U | random_forest | probability | 4 | PSH Flag Count | 0.023219 |
| cic_ids2017 | honest_U | random_forest | probability | 5 | Init_Win_bytes_backward | 0.022762 |
| cic_ids2017 | honest_U | random_forest | probability | 6 | Init_Win_bytes_forward | 0.019784 |
| cic_ids2017 | honest_U | random_forest | probability | 7 | Bwd Packet Length Min | 0.018196 |
| cic_ids2017 | honest_U | random_forest | probability | 8 | Total Length of Fwd Packets | 0.017667 |
| cic_ids2017 | honest_U | random_forest | probability | 9 | Min Packet Length | 0.016488 |
| cic_ids2017 | honest_U | random_forest | probability | 10 | Fwd Packet Length Mean | 0.016348 |
| cic_ids2017 | honest_U | xgboost | log-odds | 1 | Destination Port | 1.384973 |
| cic_ids2017 | honest_U | xgboost | log-odds | 2 | Init_Win_bytes_forward | 1.363369 |
| cic_ids2017 | honest_U | xgboost | log-odds | 3 | Bwd Packet Length Max | 1.304908 |
| cic_ids2017 | honest_U | xgboost | log-odds | 4 | Bwd Packet Length Min | 1.024263 |
| cic_ids2017 | honest_U | xgboost | log-odds | 5 | Init_Win_bytes_backward | 0.985749 |
| cic_ids2017 | honest_U | xgboost | log-odds | 6 | Total Length of Fwd Packets | 0.858067 |
| cic_ids2017 | honest_U | xgboost | log-odds | 7 | Fwd Packet Length Max | 0.831570 |
| cic_ids2017 | honest_U | xgboost | log-odds | 8 | Flow IAT Min | 0.682736 |
| cic_ids2017 | honest_U | xgboost | log-odds | 9 | Bwd Packets/s | 0.676210 |
| cic_ids2017 | honest_U | xgboost | log-odds | 10 | Fwd Header Length | 0.573253 |
| nsl_kdd | paper_mode | random_forest | probability | 1 | src_bytes | 0.138532 |
| nsl_kdd | paper_mode | random_forest | probability | 2 | dst_bytes | 0.082276 |
| nsl_kdd | paper_mode | random_forest | probability | 3 | flag_SF | 0.053968 |
| nsl_kdd | paper_mode | random_forest | probability | 4 | diff_srv_rate | 0.027481 |
| nsl_kdd | paper_mode | random_forest | probability | 5 | dst_host_diff_srv_rate | 0.026206 |
| nsl_kdd | paper_mode | random_forest | probability | 6 | logged_in | 0.025825 |
| nsl_kdd | paper_mode | random_forest | probability | 7 | service_http | 0.025292 |
| nsl_kdd | paper_mode | random_forest | probability | 8 | same_srv_rate | 0.021408 |
| nsl_kdd | paper_mode | random_forest | probability | 9 | count | 0.021042 |
| nsl_kdd | paper_mode | random_forest | probability | 10 | dst_host_srv_count | 0.019768 |
| nsl_kdd | paper_mode | xgboost | log-odds | 1 | src_bytes | 3.492776 |
| nsl_kdd | paper_mode | xgboost | log-odds | 2 | service_http | 1.328214 |
| nsl_kdd | paper_mode | xgboost | log-odds | 3 | dst_bytes | 0.967844 |
| nsl_kdd | paper_mode | xgboost | log-odds | 4 | serror_rate | 0.613002 |
| nsl_kdd | paper_mode | xgboost | log-odds | 5 | count | 0.611129 |
| nsl_kdd | paper_mode | xgboost | log-odds | 6 | dst_host_same_src_port_rate | 0.553474 |
| nsl_kdd | paper_mode | xgboost | log-odds | 7 | dst_host_srv_count | 0.482678 |
| nsl_kdd | paper_mode | xgboost | log-odds | 8 | service_private | 0.461320 |
| nsl_kdd | paper_mode | xgboost | log-odds | 9 | dst_host_count | 0.440484 |
| nsl_kdd | paper_mode | xgboost | log-odds | 10 | srv_count | 0.340287 |
| nsl_kdd | honest_U | random_forest | probability | 1 | src_bytes | 0.128166 |
| nsl_kdd | honest_U | random_forest | probability | 2 | dst_bytes | 0.082709 |
| nsl_kdd | honest_U | random_forest | probability | 3 | flag_SF | 0.055168 |
| nsl_kdd | honest_U | random_forest | probability | 4 | dst_host_srv_count | 0.028629 |
| nsl_kdd | honest_U | random_forest | probability | 5 | logged_in | 0.027285 |
| nsl_kdd | honest_U | random_forest | probability | 6 | same_srv_rate | 0.024702 |
| nsl_kdd | honest_U | random_forest | probability | 7 | diff_srv_rate | 0.021278 |
| nsl_kdd | honest_U | random_forest | probability | 8 | service_http | 0.020001 |
| nsl_kdd | honest_U | random_forest | probability | 9 | count | 0.019621 |
| nsl_kdd | honest_U | random_forest | probability | 10 | dst_host_same_src_port_rate | 0.018807 |
| nsl_kdd | honest_U | xgboost | log-odds | 1 | src_bytes | 3.295320 |
| nsl_kdd | honest_U | xgboost | log-odds | 2 | service_http | 1.270850 |
| nsl_kdd | honest_U | xgboost | log-odds | 3 | count | 0.914897 |
| nsl_kdd | honest_U | xgboost | log-odds | 4 | serror_rate | 0.725284 |
| nsl_kdd | honest_U | xgboost | log-odds | 5 | dst_bytes | 0.603593 |
| nsl_kdd | honest_U | xgboost | log-odds | 6 | dst_host_srv_count | 0.495457 |
| nsl_kdd | honest_U | xgboost | log-odds | 7 | service_domain_u | 0.441647 |
| nsl_kdd | honest_U | xgboost | log-odds | 8 | dst_host_same_src_port_rate | 0.406790 |
| nsl_kdd | honest_U | xgboost | log-odds | 9 | service_private | 0.388821 |
| nsl_kdd | honest_U | xgboost | log-odds | 10 | logged_in | 0.388619 |
| unsw_nb15 | paper_mode | random_forest | probability | 1 | sttl | 0.104310 |
| unsw_nb15 | paper_mode | random_forest | probability | 2 | ct_state_ttl | 0.085142 |
| unsw_nb15 | paper_mode | random_forest | probability | 3 | ct_dst_src_ltm | 0.077799 |
| unsw_nb15 | paper_mode | random_forest | probability | 4 | service_- | 0.045652 |
| unsw_nb15 | paper_mode | random_forest | probability | 5 | dttl | 0.043708 |
| unsw_nb15 | paper_mode | random_forest | probability | 6 | smean | 0.028927 |
| unsw_nb15 | paper_mode | random_forest | probability | 7 | dload | 0.026395 |
| unsw_nb15 | paper_mode | random_forest | probability | 8 | tcprtt | 0.022648 |
| unsw_nb15 | paper_mode | random_forest | probability | 9 | dmean | 0.019696 |
| unsw_nb15 | paper_mode | random_forest | probability | 10 | state_INT | 0.019220 |
| unsw_nb15 | paper_mode | xgboost | log-odds | 1 | sttl | 4.074609 |
| unsw_nb15 | paper_mode | xgboost | log-odds | 2 | ct_dst_src_ltm | 1.317638 |
| unsw_nb15 | paper_mode | xgboost | log-odds | 3 | service_- | 0.835907 |
| unsw_nb15 | paper_mode | xgboost | log-odds | 4 | smean | 0.641713 |
| unsw_nb15 | paper_mode | xgboost | log-odds | 5 | ct_srv_src | 0.567075 |
| unsw_nb15 | paper_mode | xgboost | log-odds | 6 | tcprtt | 0.456957 |
| unsw_nb15 | paper_mode | xgboost | log-odds | 7 | ct_dst_ltm | 0.441461 |
| unsw_nb15 | paper_mode | xgboost | log-odds | 8 | dload | 0.438897 |
| unsw_nb15 | paper_mode | xgboost | log-odds | 9 | dmean | 0.342415 |
| unsw_nb15 | paper_mode | xgboost | log-odds | 10 | ct_dst_sport_ltm | 0.289585 |
| unsw_nb15 | honest_U | random_forest | probability | 1 | sttl | 0.099830 |
| unsw_nb15 | honest_U | random_forest | probability | 2 | ct_dst_src_ltm | 0.088285 |
| unsw_nb15 | honest_U | random_forest | probability | 3 | ct_state_ttl | 0.069854 |
| unsw_nb15 | honest_U | random_forest | probability | 4 | dttl | 0.054736 |
| unsw_nb15 | honest_U | random_forest | probability | 5 | service_- | 0.032119 |
| unsw_nb15 | honest_U | random_forest | probability | 6 | tcprtt | 0.028286 |
| unsw_nb15 | honest_U | random_forest | probability | 7 | ct_srv_src | 0.024974 |
| unsw_nb15 | honest_U | random_forest | probability | 8 | dload | 0.022535 |
| unsw_nb15 | honest_U | random_forest | probability | 9 | smean | 0.022021 |
| unsw_nb15 | honest_U | random_forest | probability | 10 | dmean | 0.018861 |
| unsw_nb15 | honest_U | xgboost | log-odds | 1 | sttl | 4.543410 |
| unsw_nb15 | honest_U | xgboost | log-odds | 2 | ct_dst_src_ltm | 1.273173 |
| unsw_nb15 | honest_U | xgboost | log-odds | 3 | service_- | 0.659660 |
| unsw_nb15 | honest_U | xgboost | log-odds | 4 | smean | 0.586299 |
| unsw_nb15 | honest_U | xgboost | log-odds | 5 | dmean | 0.452203 |
| unsw_nb15 | honest_U | xgboost | log-odds | 6 | ct_srv_src | 0.409617 |
| unsw_nb15 | honest_U | xgboost | log-odds | 7 | dload | 0.356224 |
| unsw_nb15 | honest_U | xgboost | log-odds | 8 | ct_dst_ltm | 0.331886 |
| unsw_nb15 | honest_U | xgboost | log-odds | 9 | tcprtt | 0.322776 |
| unsw_nb15 | honest_U | xgboost | log-odds | 10 | ct_state_ttl | 0.287718 |
