# ATL Height Decode

- Generated at: 2026-06-26T10:26:49
- Output: `<REPO_ROOT>\processed\atl_heights.csv`
- Manual CSV mode: `False`
- Limit events: `none`

## Summary

| Metric | Value |
| --- | --- |
| Selected manifest events | 213 |
| Output rows | 20415 |
| Events in output | 213 |
| Parse status counts | {'yes': 20415} |
| Height summary | min=2600 max=2600 frames=20415 |

## Notes

- Height decoding follows Atl_Replay frmMain.cs formula: data[1] + (data[0] << 8).
- Timestamp uses the raw line time-of-day and the manifest date when available.
- Raw replay files were read only and not modified.
