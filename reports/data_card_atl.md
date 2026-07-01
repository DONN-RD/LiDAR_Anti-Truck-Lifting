# ATL Data Card

## Scope

- Task: anti-truck-lifting rare-event detection with single-line vertical LiDAR.
- Raw folders: data/port_atl/anonymized_events/alarm and data/port_atl/anonymized_events/safe.
- Raw data folders were not modified by the next-phase scripts.

## Counts

- Events: 213
- Class counts: {'alarm': 13, 'safe': 200}
- Frame count min/mean/max: 1/95.8/2167
- Keyframe rows: 213
- Keyframe selection modes: {'normalized_progress': 213}
- Auto-silver semantic tasks: 315
- Human-confirmed semantic gold tasks: 315

## Labeling

- Event-level alarm/safe labels are folder-derived supervised labels.
- Human-confirmed semantic gold labels are stored in labels/gold_label_tasks_human_confirmed.jsonl.
- Provenance: LLM-assisted prelabeling followed by full human confirmation.
- The human-confirmed semantic subset covers selected keyframes, not every frame from all events.

## Limitations

- Only 13 alarm events are available.
- Height decoding remains unresolved; keyframes currently use normalized progress.
- Event length leakage is a known confound and must be reported.
- Current data cannot certify field miss/false-alarm probability below 0.001.
- Synthetic data is training-only and cannot be used as validation/test evidence.
