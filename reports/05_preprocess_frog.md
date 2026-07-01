# FROG Preprocess

- Generated at: 2026-06-26T10:27:16
- Output tensor: `<REPO_ROOT>\processed\frog_tensors\frog_scans.npz`
- Limit scans: `none`

## Summary

| Metric | Value |
| --- | --- |
| Scans | 170484 |
| Bins | 720 |
| Source files used | 2 |
| Range normalization | meters clipped to 61.0m then divided by 61.0 |

## Notes

- H5 scans are read from the public FROG files and normalized to [0, 1].
- NaN and -inf are mapped to 0; +inf is clipped to max range.
- Raw FROG files were read only and not modified.
