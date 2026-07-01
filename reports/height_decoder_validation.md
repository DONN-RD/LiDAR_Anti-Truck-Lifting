# ATL Height Decoder Validation

- Generated at: 2026-06-26T15:03:54
- Output: `<REPO_ROOT>\processed\atl_heights_v2.csv`
- Selected events: 3
- Parsed rows: 3047
- Parse failures: 0
- Height source: `unresolved`
- Height quality: `fallback_progress`
- Valid for detection-height latency: `no`
- Missing height_mm_v2 ratio: 1.000

## Candidate Field Summary

| Candidate | Count | Min | Max | Unique | Range | Monotonic fraction |
| --- | --- | --- | --- | --- | --- | --- |
| csharp_container_height_mm | 3047 | 2600.0 | 2600.0 | 1 | 0.0 | 1.000 |
| csharp_container_height_le | 3047 | 10250.0 | 10250.0 | 1 | 0.0 | 1.000 |
| trolley_counter_be | 3047 | 150.0 | 150.0 | 1 | 0.0 | 1.000 |
| trolley_counter_le | 3047 | 38400.0 | 38400.0 | 1 | 0.0 | 1.000 |
| hoist_counter_be | 3047 | 3809.0 | 4454.0 | 201 | 645.0 | 0.974 |
| hoist_counter_le | 3047 | 17.0 | 65296.0 | 201 | 65279.0 | 0.973 |
| box_weight_be | 3047 | 0.0 | 65530.0 | 347 | 65530.0 | 0.860 |
| box_weight_le | 3047 | 0.0 | 65281.0 | 347 | 65281.0 | 0.859 |

## Suspicious Constant Fields

- `csharp_container_height_mm`
- `csharp_container_height_le`
- `trolley_counter_be`
- `trolley_counter_le`

## Event Summary

| Event | Class | Frames | CSharp height min | CSharp height max | CSharp height unique | Hoist counter min | Hoist counter max | Hoist counter unique | Hoist monotonic fraction |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| alarm:portatl_alarm_0001 | alarm | 1238 | 2600.0 | 2600.0 | 1 | 3811.0 | 4454.0 | 100 | 0.966 |
| alarm:portatl_alarm_0002 | alarm | 1404 | 2600.0 | 2600.0 | 1 | 3809.0 | 4434.0 | 93 | 0.974 |
| alarm:portatl_alarm_0003 | alarm | 405 | 2600.0 | 2600.0 | 1 | 3818.0 | 4400.0 | 50 | 1.000 |

## Manual Comparison

| Metric | Value |
| --- | --- |
| Manual comparison points | 0 |
| Manual comparison status | not_available |

## Manual Export Checklist

1. Open the same ATL event in Atl_Replay.
2. Record event_id, frame_idx, displayed height, trolley counter, and hoist counter for 10-20 frames.
3. Include early, middle, and late frames for each checked event.
4. Save as processed/manual_replay_height_points.csv with columns event_id,frame_idx,height_mm.
5. Re-run scripts/61_validate_height_decoder.py with the same command.

## Notes

- Automatic replay height is valid only if the source-labeled height field varies.
- Current validation keeps dynamic counters separate from physical millimeter height.
- If `height_source` is unresolved, downstream key-height sampling should use normalized progress fallback.
- Raw ATL files and Atl_Replay files were read only.
- The C# labeled height field is constant in the selected events; no validated physical height was recovered.
- `hoist_counter_be` is dynamic and may be useful, but it needs manual/vendor calibration before being treated as height.
