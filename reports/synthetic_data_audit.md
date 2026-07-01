# Synthetic Data Audit

- Status: PASS
- Synthetic directory: `processed\synthetic_counterfactuals_smoke`
- Manifest rows: 8
- Bad or non-training-only files: 0

## Counts

| item | value |
| --- | --- |
| synthetic_rows | 8 |
| bad_files | 0 |
| class_counts | {'alarm': 4, 'safe': 4} |
| method_counts | {'physics_counterfactual_shift_gap_noise': 8} |
| shape_counts | {'(5, 720)': 8} |

## Boundary

- Synthetic data is permitted only for training augmentation.
- Validation and test evidence must use real held-out ATL events only.
- This audit checks artifact hygiene; it does not prove that augmentation improves real-event performance.
