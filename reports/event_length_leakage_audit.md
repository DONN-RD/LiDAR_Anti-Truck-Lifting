# Event Length Leakage Audit

- Generated at: 2026-06-26T15:23:11
- Run prefix: `acml_full_20260626_102640`

## Summary

| Leak model | Rows | Mean recall | Mean FAR | Mean BA | Mean AUPRC |
| --- | --- | --- | --- | --- | --- |
| frames_only | 5 | 0.867 | 0.070 | 0.898 | 0.697 |
| length_metadata | 5 | 0.733 | 0.070 | 0.832 | 0.627 |

## Interpretation

- This audit intentionally uses only event length and metadata features.
- High performance here means downstream models may exploit event duration or file-size artifacts.
- The fixed-keyframe dataset from scripts/63_resample_keyframes.py is intended to reduce this leakage path.
