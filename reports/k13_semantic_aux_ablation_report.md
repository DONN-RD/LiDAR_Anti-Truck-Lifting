# K13 Semantic Auxiliary Ablation Report

## Summary

| semantic variant | folds | alarm detected | false alarms | BA | P0 detected |
| --- | --- | --- | --- | --- | --- |
| event_only | 13 | 13/13 | 31/520 | 0.970192 | yes |
| human_semantic_aux | 13 | 11/13 | 18/520 | 0.905769 | no |
| shuffled_semantic_aux | 13 | 12/13 | 20/520 | 0.942308 | no |

## Negative Controls

| comparison | delta recall | delta FAR | delta BA | human P0 | other P0 |
| --- | --- | --- | --- | --- | --- |
| human_semantic_aux_minus_event_only | -0.153846 | -0.025000 | -0.064423 | no | yes |
| human_semantic_aux_minus_shuffled_semantic_aux | -0.076923 | -0.003847 | -0.036539 | no | no |

## Alignment Audit

- Semantic alignment for saliency_k8: exact 19/315, within-one-frame 29/315.

## Boundary

- K13 tests whether the semantic auxiliary objective contributes beyond keyframe representation.
- If semantic labels are not aligned with saliency-selected frames, the semantic-aux result should be interpreted as a methodology/negative-control audit, not proof of object-level semantic causality.
- Event-only results remain valid event-level representation evidence.
