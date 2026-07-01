# Gold Label Task Summary

- Generated at: 2026-06-26T15:44:10
- Output: `<REPO_ROOT>\labels\gold_label_tasks.jsonl`
- Events: 63
- Tasks: 315
- Label set: `container, chassis, wheel, ground, gap, noise, unknown`

## Event Counts

| Class | Events |
| --- | --- |
| alarm | 13 |
| safe | 50 |

## Selection Modes

| Mode | Events |
| --- | --- |
| normalized_progress | 63 |

## Notes

- Event-level alarm/safe labels are already manually determined by folder placement.
- Gold label tasks here mean beam/span-level semantic annotation tasks for container/chassis/wheel/ground/gap/noise/unknown.
- Alarm events are included first where available.
- Safe events are ranked by existing seed0 model/rule scores as hard-safe candidates.
- Current tasks use normalized progress frames because height remains unresolved.
- Human gold labels are empty until manually completed.
