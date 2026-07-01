# K13 Semantic Label Alignment Audit

## Inputs

- Semantic gold: `<REPO_ROOT>\labels\gold_label_tasks_human_confirmed.jsonl`
- Keyframe index: `processed\ablation_indices\atl_keyframe_index_saliency_k8.csv`
- Variant: `saliency_k8`
- Shuffled negative-control labels: `labels\k13_gold_label_tasks_shuffled_event_seed0.jsonl`

## Alignment Summary

| rows | rows with gold | exact matches | within 1 frame | exact rate | within1 rate | median abs delta | max abs delta |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1704 | 315 | 19 | 29 | 0.060317 | 0.092063 | 10 | 1037 |

## Label Provenance

| label_type | rows |
| --- | --- |
| human_confirmed_semantic_gold | 315 |

## Boundary

- The confirmed semantic labels were produced for normalized-progress keyframes.
- If exact/within-one-frame alignment is low for a saliency keyframe variant, K13 semantic-aux results should be treated as a negative-control/methodology audit rather than proof of object-level semantic benefit.
- Event-level alarm/safe labels remain valid; this audit only concerns beam-level auxiliary labels.
