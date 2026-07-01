# K11 to K12 Phase Transition Report

## K11 Full Result

K11 did not meet the guide success criterion.

| model | seed | alarm detected | false alarms | P0 detected | missed alarm events |
| --- | --- | --- | --- | --- | --- |
| cnn | 0 | 12/13 | 28/520 | yes | alarm:portatl_alarm_0002 |
| tcn | 0 | 12/13 | 15/520 | no | alarm:portatl_alarm_0001 |
| tcn | 1 | 11/13 | 19/520 | no | alarm:portatl_alarm_0001;alarm:portatl_alarm_0005 |
| tcn | 2 | 10/13 | 16/520 | no | alarm:portatl_alarm_0001;alarm:portatl_alarm_0002;alarm:portatl_alarm_0008 |

Reference K5 semantic multitask baseline:

| policy | alarm detected | false alarms | balanced accuracy |
| --- | --- | --- | --- |
| event_only_default05 | 11/13 | 9/520 | 0.914423 |
| semantic_aux_default05 | 12/13 | 9/520 | 0.952885 |
| semantic_confirm_event05_aux_margin | 10/13 | 4/520 | 0.880769 |

Interpretation:

- The primary TCN line failed to recover P0 in all three seeds.
- The CNN control recovered P0, but false alarms rose to 28/520 and another alarm was missed.
- Therefore K11 is not evidence that saliency keyframes solve the hard alarm. The most plausible next hypothesis is a representation/pooling bottleneck, not a solved classifier.

## K12 Implementation Status

The K12 keyframe representation ablation pipeline has been added and smoke-tested.

New or updated files:

- `scripts/100_train_semantic_multitask_atl.py`: added `--expected-keyframes`; default remains 5 for backward compatibility.
- `scripts/101_eval_semantic_multitask_atl.py`: evaluation now reads `expected_keyframes` from checkpoint args.
- `scripts/81_train_saliency_loao.py`: now accepts `--keyframe-index` and `--max-keyframes`, so the same LOAO splits can train different keyframe representations.
- `scripts/115_make_k12_keyframe_ablation_indices.py`: generates K12 keyframe-ablation tensors and indices.
- `scripts/116_run_k12_keyframe_ablation.py`: runs K12 variants through the existing train/eval chain.
- `scripts/117_eval_k12_keyframe_ablation.py`: aggregates K12 fold predictions into summary, P0, and threshold tables.
- `scripts/run_k12_keyframe_ablation_smoke.cmd`: smoke entrypoint.
- `scripts/run_k12_keyframe_ablation_full.cmd`: manual full entrypoint.
- `configs/k12_smoke.yaml`: smoke configuration.

Smoke verification completed:

- `cmd /c scripts\run_k12_keyframe_ablation_smoke.cmd` passed.
- The smoke run only used one LOAO fold and 20 training steps per variant.
- All smoke rows are therefore chain-validation evidence only, not research-performance evidence.

Current smoke table:

| variant | keyframes | folds | P0 detected | false alarms |
| --- | --- | --- | --- | --- |
| fixed_k5 | 5 | 1 | yes | 10/10 |
| saliency_k5 | 5 | 1 | yes | 10/10 |
| saliency_k8 | 8 | 1 | yes | 10/10 |
| saliency_window_k12 | 12 | 1 | yes | 10/10 |

The 10/10 safe false alarms show the smoke model is undertrained and threshold-unstable. Do not cite these smoke scores as improvement.

## P0 Keyframe Coverage

K12 generated P0 selections under different representations:

| variant | keyframes | selected source frames |
| --- | --- | --- |
| fixed_k5 | 5 | 0;309;618;928;1237 |
| saliency_k5 | 5 | 56;472;726;927;1105 |
| saliency_k8 | 8 | 56;223;318;472;726;927;1069;1105 |
| saliency_window_k12 | 12 | 40;41;48;49;50;51;55;56;1101;1102;1103;1105 |

This supports the next full test: determine whether adding more saliency coverage or local windows improves P0 recall without unacceptable false alarms under the same LOAO split design.

## Next Manual Full Step

Run:

```cmd
cmd /c scripts\run_k12_keyframe_ablation_full.cmd
```

This runs primary TCN seed0 across all 13 LOAO folds for:

- `fixed_k5`
- `uniform_k5`
- `saliency_k5`
- `saliency_k8`
- `saliency_window_k12`

Expected outputs:

- `reports/tables/table_k12_keyframe_ablation_summary.csv`
- `reports/tables/table_k12_p0_scores.csv`
- `reports/tables/table_k12_threshold_curve.csv`
- `reports/k12_keyframe_ablation_report.md`

Decision rules after full:

- If no TCN variant recovers P0, proceed to K13 semantic negative controls plus K14 pooling/threshold diagnostics.
- If P0 is recovered but false alarms are high, proceed to K14 layered safety and hard-negative threshold review.
- If P0 is recovered and false alarms are at or below the K5 baseline neighborhood, run multiseed confirmation and then K13/K14/K15 closure checks.

## Boundary

- K12 changes keyframe representation only; event labels and LOAO split logic remain fixed.
- Extra k8/k12 frames have event supervision; beam semantic labels remain limited to the human-confirmed subset.
- No field-safety or replay/live equivalence claim is supported at this stage.
