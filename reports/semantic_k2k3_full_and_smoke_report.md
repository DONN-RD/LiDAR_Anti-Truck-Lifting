# K2/K3 Semantic Evidence Phase Report

Generated: 2026-06-29

## 1. Scope

This report records the next semantic phase after the human-confirmed semantic gold subset:

- K2 full beam-level semantic head training/evaluation.
- K3 semantic-aware ATL multi-task smoke.

The work stays on the main research route: rare-event ATL safety learning with human-confirmed beam-level semantic evidence. It does not claim that Transformer is best, that all-frame semantic segmentation is solved, or that field risk below 0.001 is certified.

## 2. K2 Full Beam Semantic Head

Command completed by the user:

```cmd
cmd /c scripts\run_semantic_beam_head_full.cmd
```

Key artifacts:

- `runs\semantic_beam_head_full`
- `reports\semantic_beam_head_train_report.md`
- `reports\semantic_beam_head_eval_report.md`
- `reports\tables\table_semantic_beam_head_metrics.csv`
- `reports\tables\table_semantic_beam_head_confusion.csv`

Setup:

- Model: CNN beam head.
- Inputs: LiDAR value plus normalized beam-position channel.
- Split: event-level split over the 63 human-confirmed semantic-gold events.
- Train/val/test events: 38/13/12.
- Train/val/test tasks: 190/65/60.

Main result:

| metric | value |
| --- | --- |
| best val macro F1 | 0.6383 |
| test accuracy | 0.9353 |
| test macro F1 | 0.6742 |
| test mean IoU | 0.6137 |

Per-class interpretation:

| class | support | F1 | IoU | interpretation |
| --- | ---: | ---: | ---: | --- |
| container | 15897 | 0.9730 | 0.9475 | strong |
| chassis | 9875 | 0.9567 | 0.9169 | strong |
| ground | 7670 | 0.9528 | 0.9099 | strong |
| noise | 1599 | 0.8042 | 0.6725 | usable but not final |
| unknown | 7688 | 0.8635 | 0.7598 | usable |
| gap | 417 | 0.1302 | 0.0696 | weak rare class |
| wheel | 54 | 0.0388 | 0.0198 | weak rare class |

Conclusion:

The K2 full run supports the claim that the human-confirmed semantic subset can supervise a beam-level semantic head for dominant profile regions. It does not support a full all-class segmentation claim because rare classes, especially `wheel` and `gap`, remain weak.

## 3. K3 Semantic-aware ATL Multi-task Smoke

Smoke command run by the agent:

```cmd
cmd /c scripts\run_semantic_multitask_atl_smoke.cmd
```

New scripts:

- `scripts\100_train_semantic_multitask_atl.py`
- `scripts\101_eval_semantic_multitask_atl.py`
- `scripts\102_compare_semantic_multitask_atl.py`
- `scripts\run_semantic_multitask_atl_smoke.cmd`
- `scripts\run_semantic_multitask_atl_full.cmd`

Protocol:

- Input: fixed keyframe tensor, shape `5 x 720`.
- Event target: alarm/safe.
- Auxiliary target: beam-level semantics, only where human-confirmed semantic gold exists.
- Split source: `processed\splits\seed0_split.csv`.
- Test reporting separates all test events from the semantic-gold-covered test subset.
- Smoke trains a paired event-only CNN and semantic-auxiliary CNN for a quick path check.

Event-level smoke comparison:

| model | scope | alarm recall | safe false alarm rate | BA | AUROC | AUPRC |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| event-only CNN | all test events | 0.6667 | 0.4500 | 0.6083 | 0.6500 | 0.1357 |
| event-only CNN | semantic-gold test events | 0.6667 | 0.6250 | 0.5208 | 0.4583 | 0.3175 |
| semantic-aux CNN | all test events | 1.0000 | 0.9000 | 0.5500 | 0.9667 | 0.8095 |
| semantic-aux CNN | semantic-gold test events | 1.0000 | 1.0000 | 0.5000 | 1.0000 | 1.0000 |

Auxiliary semantic head on the K3 smoke model:

| metric | value |
| --- | --- |
| evaluated semantic keyframes | 55 |
| semantic accuracy | 0.6379 |
| semantic macro F1 | 0.2939 |
| semantic mean IoU | 0.2257 |

K3 smoke interpretation:

- The K3 training/evaluation pipeline is functional.
- The semantic-auxiliary model gives a much stronger risk ranking signal in this smoke run, as shown by AUROC/AUPRC.
- The default 0.5 threshold is not acceptable: the semantic-auxiliary smoke model over-notifies safe events.
- Therefore, the correct next interpretation is threshold calibration and safety fusion, not "semantic multi-task already beats CNN1D."
- The K3 smoke semantic head is under-trained and weaker than the dedicated K2 full semantic head.

## 4. Research Direction After This Phase

The next scientifically aligned step is:

```cmd
cmd /c scripts\run_semantic_multitask_atl_full.cmd
```

After the full paired run finishes, analyze:

1. Whether semantic auxiliary supervision improves all-event test AUPRC/AUROC.
2. Whether a validation-calibrated threshold can reduce the high false alarm rate.
3. Whether semantic features should enter J5 safety fusion as confirmation/fail-safe signals rather than direct replacement for CNN1D.
4. Whether rare semantic classes need class-balanced augmentation or a separate boundary-focused loss.

Claim boundary:

- CNN1D remains the current strongest event-level ACML baseline until full K3 and calibrated fusion prove otherwise.
- K2 supports supervised beam-level profile semantics on the confirmed subset.
- K3 currently supports a viable multi-task research path, not a final performance claim.
