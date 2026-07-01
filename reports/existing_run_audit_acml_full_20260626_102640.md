# Existing Full Run Audit

- Generated at: 2026-06-26T14:59:05
- Run prefix: `acml_full_20260626_102640`
- Root: `<REPO_ROOT>`
- Status: `PASS`

## Required Outputs

| Name | Required | Exists | Path | Size bytes |
| --- | --- | --- | --- | --- |
| RUN_STATUS.json | no | yes | logs\full_20260626_102640\RUN_STATUS.json | 473 |
| table1_dataset.csv | yes | yes | reports\tables\table1_dataset.csv | 287 |
| table2_main_results.csv | yes | yes | reports\tables\table2_main_results.csv | 6648 |
| table5_deployment.csv | yes | yes | reports\tables\table5_deployment.csv | 11222 |
| matrix.json | yes | yes | runs\acml_full_20260626_102640_matrix.json | 46530 |
| matching run directories | yes | yes | runs\acml_full_20260626_102640* | 45 |

## RUN_STATUS

- status: `complete`
- run_name: `acml_full_20260626_102640`
- updated_at: `2026-06-26 12:42:25`

## Run Directories

| Metric | Value |
| --- | --- |
| Matching run directories | 45 |
| Missing predictions.csv | 0 |
| Inventory files | 505 |
| Inventory CSV | processed\existing_run_files_acml_full_20260626_102640.csv |

## Prediction File Coverage

| Run directory | predictions.csv |
| --- | --- |
| acml_full_20260626_102640_classical_rf_seed0 | yes |
| acml_full_20260626_102640_classical_rf_seed1 | yes |
| acml_full_20260626_102640_classical_rf_seed2 | yes |
| acml_full_20260626_102640_classical_rf_seed3 | yes |
| acml_full_20260626_102640_classical_rf_seed4 | yes |
| acml_full_20260626_102640_cnn1d_seed0 | yes |
| acml_full_20260626_102640_cnn1d_seed1 | yes |
| acml_full_20260626_102640_cnn1d_seed2 | yes |
| acml_full_20260626_102640_cnn1d_seed3 | yes |
| acml_full_20260626_102640_cnn1d_seed4 | yes |
| acml_full_20260626_102640_cnn_tcn_seed0 | yes |
| acml_full_20260626_102640_cnn_tcn_seed1 | yes |
| acml_full_20260626_102640_cnn_tcn_seed2 | yes |
| acml_full_20260626_102640_cnn_tcn_seed3 | yes |
| acml_full_20260626_102640_cnn_tcn_seed4 | yes |
| acml_full_20260626_102640_cnn_transformer_seed0 | yes |
| acml_full_20260626_102640_cnn_transformer_seed1 | yes |
| acml_full_20260626_102640_cnn_transformer_seed2 | yes |
| acml_full_20260626_102640_cnn_transformer_seed3 | yes |
| acml_full_20260626_102640_cnn_transformer_seed4 | yes |
| acml_full_20260626_102640_frog_ssl_cnn1d_seed0 | yes |
| acml_full_20260626_102640_frog_ssl_cnn1d_seed1 | yes |
| acml_full_20260626_102640_frog_ssl_cnn1d_seed2 | yes |
| acml_full_20260626_102640_frog_ssl_cnn1d_seed3 | yes |
| acml_full_20260626_102640_frog_ssl_cnn1d_seed4 | yes |
| acml_full_20260626_102640_frog_ssl_cnn_tcn_seed0 | yes |
| acml_full_20260626_102640_frog_ssl_cnn_tcn_seed1 | yes |
| acml_full_20260626_102640_frog_ssl_cnn_tcn_seed2 | yes |
| acml_full_20260626_102640_frog_ssl_cnn_tcn_seed3 | yes |
| acml_full_20260626_102640_frog_ssl_cnn_tcn_seed4 | yes |
| acml_full_20260626_102640_frog_ssl_cnn_transformer_seed0 | yes |
| acml_full_20260626_102640_frog_ssl_cnn_transformer_seed1 | yes |
| acml_full_20260626_102640_frog_ssl_cnn_transformer_seed2 | yes |
| acml_full_20260626_102640_frog_ssl_cnn_transformer_seed3 | yes |
| acml_full_20260626_102640_frog_ssl_cnn_transformer_seed4 | yes |
| acml_full_20260626_102640_ours_sem_motion_seed0 | yes |
| acml_full_20260626_102640_ours_sem_motion_seed1 | yes |
| acml_full_20260626_102640_ours_sem_motion_seed2 | yes |
| acml_full_20260626_102640_ours_sem_motion_seed3 | yes |
| acml_full_20260626_102640_ours_sem_motion_seed4 | yes |
| acml_full_20260626_102640_rule_seed0 | yes |
| acml_full_20260626_102640_rule_seed1 | yes |
| acml_full_20260626_102640_rule_seed2 | yes |
| acml_full_20260626_102640_rule_seed3 | yes |
| acml_full_20260626_102640_rule_seed4 | yes |

## Notes

- This phase is read-only for logs, runs, reports, and raw data.
- The generated inventory records file paths, sizes, mtimes, and SHA1 hashes.
- The inventory can be used as a reproducibility index for downstream safety-study phases.
