# K13 Semantic Auxiliary Ablation Report

## Summary

| semantic variant | folds | alarm detected | false alarms | BA | P0 detected |
| --- | --- | --- | --- | --- | --- |
| event_only | 1 | 1/1 | 10/10 | 0.500000 | yes |
| human_semantic_aux | 1 | 1/1 | 10/10 | 0.500000 | yes |
| shuffled_semantic_aux | 1 | 1/1 | 10/10 | 0.500000 | yes |

## Negative Controls

| comparison | delta recall | delta FAR | delta BA | human P0 | other P0 |
| --- | --- | --- | --- | --- | --- |
| human_semantic_aux_minus_event_only | 0.000000 | 0.000000 | 0.000000 | yes | yes |
| human_semantic_aux_minus_shuffled_semantic_aux | 0.000000 | 0.000000 | 0.000000 | yes | yes |

## Alignment Audit

- Semantic alignment for saliency_k8: exact 19/315, within-one-frame 29/315.

## Boundary

- K13 tests whether the semantic auxiliary objective contributes beyond keyframe representation.
- If semantic labels are not aligned with saliency-selected frames, the semantic-aux result should be interpreted as a methodology/negative-control audit, not proof of object-level semantic causality.
- Event-only results remain valid event-level representation evidence.
