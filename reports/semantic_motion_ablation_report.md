# Semantic-motion Ablation Summary

| variant | n_runs | mean_alarm_recall | mean_far | mean_ba | std_ba | mean_auprc | delta_ba_vs_cnn1d | delta_auprc_vs_cnn1d | status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| cnn1d | 5 | 0.8 | 0.01 | 0.8949999999999999 | 0.14524873302201297 | 0.9466668 | 0.0 | 0.0 | existing_full_run_summary |
| cnn_tcn | 5 | 0.7333334 | 0.02 | 0.8566666 | 0.1276659203636585 | 0.917778 | -0.03833339999999996 | -0.028888800000000048 | existing_full_run_summary |
| cnn_transformer | 5 | 0.6666666 | 0.015000000000000003 | 0.8258334000000002 | 0.16389342489038417 | 0.8685714000000001 | -0.06916659999999974 | -0.07809539999999993 | existing_full_run_summary |
| ours_sem_motion | 5 | 0.8000002 | 0.015000000000000003 | 0.8924997999999998 | 0.08113792526741118 | 0.917778 | -0.0025002000000000635 | -0.028888800000000048 | existing_full_run_summary |
| frog_ssl_cnn1d | 5 | 0.6666666 | 0.01 | 0.8283334 | 0.16068413027520795 | 0.9444446 | -0.06666659999999991 | -0.002222200000000063 | existing_full_run_summary |
| frog_ssl_cnn_tcn | 5 | 0.6666668 | 0.025 | 0.8208332 | 0.19671786056863266 | 0.9185715999999999 | -0.07416679999999987 | -0.028095200000000098 | existing_full_run_summary |

## Interpretation

- This is an existing full-run summary, not a new retraining ablation.
- Current evidence supports semantic-motion as competitive and interpretable, not uniformly better than CNN1D.
- Auto-silver semantic labels can support additional weak-label analyses, but not human-verified segmentation claims.
