# Pseudo Semantic Label Quality

- Generated at: 2026-06-28T10:48:40
- Pseudo labels: `labels\pseudo_labels.jsonl`
- Gold tasks: `labels\gold_label_tasks_human_confirmed.jsonl`
- Status: `gold_comparison_available`
- Comparison label types: {'human_confirmed_semantic_gold': 315}
- Pseudo rows: 766800
- Events covered: 213
- Frames covered: 1041
- Gold matched rows: 226800
- Gold accuracy: 0.986

## Label Quality Table

| Label | Count | Coverage | Mean confidence | High confidence | Gold matched | Gold accuracy |
| --- | --- | --- | --- | --- | --- | --- |
| container | 293691 | 0.383 | 0.620 | 0 | 85033 | 0.9823833100090553 |
| chassis | 170131 | 0.222 | 0.550 | 0 | 51691 | 0.9813700644212726 |
| wheel | 1004 | 0.001 | 0.633 | 0 | 271 | 0.955719557195572 |
| ground | 138392 | 0.180 | 0.480 | 0 | 40892 | 0.9838599237014575 |
| gap | 9651 | 0.013 | 0.890 | 8443 | 2809 | 0.9772160911356355 |
| noise | 28544 | 0.037 | 0.950 | 28544 | 9244 | 1.0 |
| unknown | 125387 | 0.164 | 0.350 | 0 | 36860 | 0.9997015735214324 |

## Research Interpretation

- The supervised event labels for alarm/safe already exist and are not missing.
- Gold labels in this report are the human-confirmed beam/span-level semantic subset.
- The reported accuracy is pseudo-vs-human-confirmed semantic gold agreement on matched keyframes.
- The confirmed subset covers selected keyframes, not every frame from all 213 events.
- These labels can now support semantic-head and semantic-motion supervised experiments with explicit provenance.
