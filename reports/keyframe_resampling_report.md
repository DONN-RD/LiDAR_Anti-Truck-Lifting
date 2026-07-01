# ATL Keyframe Resampling

- Generated at: 2026-06-26T15:43:15
- Output dir: `<REPO_ROOT>\processed\atl_keyframe_tensors`
- Index: `<REPO_ROOT>\processed\atl_keyframe_index.csv`
- Events: 213
- Keyframes per event: 5

## Selection Modes

| Mode | Events |
| --- | --- |
| normalized_progress | 213 |

## Notes

- Valid height rows select nearest frames at 0, 300, 500, 650, and 800 mm.
- If height is unresolved, selection uses normalized progress 0, 25, 50, 75, and 100 percent.
- This script writes new processed tensors and does not modify raw data or original ATL tensors.
