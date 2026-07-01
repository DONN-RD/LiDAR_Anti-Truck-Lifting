# ATL Label Task Export

- Generated at: 2026-06-26T10:27:23
- Output: `<REPO_ROOT>\labels\label_tasks.jsonl`
- Limit events: `none`
- Key heights: `[0, 300, 500, 650, 800]`

## Summary

| Metric | Value |
| --- | --- |
| Events | 213 |
| Tasks | 1065 |
| Tasks within 50 mm of target | 0 |
| Classes | container, chassis, wheel, ground, noise, unknown |

## Notes

- Tasks reference tensor_path and frame_idx; labels are intentionally empty for manual annotation.
- If no close key height exists, the nearest available height frame is selected and abs_height_error_mm records the mismatch.
- No point-level semantic labels are claimed or synthesized.
