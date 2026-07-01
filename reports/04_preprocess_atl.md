# ATL Preprocess

- Generated at: 2026-06-26T10:27:03
- Output dir: `<REPO_ROOT>\processed\atl_tensors`
- Limit events: `none`

## Summary

| Metric | Value |
| --- | --- |
| Events | 213 |
| Frames | 20415 |
| Class counts | {'alarm': 13, 'safe': 200} |
| Tensor bins | 720 |
| Parse errors | 0 |
| Range normalization | meters clipped to 61.0m then divided by 61.0 |

## Notes

- Each ATL raw file is treated as one candidate event from the Phase B manifest.
- Tensors are event-level arrays with shape [frames, 720].
- Raw data were read only and not modified.
