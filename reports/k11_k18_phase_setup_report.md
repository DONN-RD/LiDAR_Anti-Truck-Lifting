# K11-K18 Phase Setup and K11 Smoke Report

Date: 2026-06-29

## Purpose

This phase follows `ATL_ACML_K11_K18_experiment_agent_guide.md`.

The immediate research question is:

```text
Can saliency-guided keyframes plus semantic auxiliary TCN recover the remaining hard alarm under full LOAO without materially increasing false alarms?
```

## New Configuration

- `configs/k11_k18_paths.yaml`
- `configs/k11_smoke.yaml`
- `configs/k11_full.yaml`
- `configs/k12_k18_full.yaml`

The path config points human semantic labels to:

```text
labels/gold_label_tasks_human_confirmed.jsonl
```

## New Code

- `src/atl_lidar_next/common.py`
- `scripts/80_make_loao_splits_saliency.py`
- `scripts/81_train_saliency_loao.py`
- `scripts/82_eval_loao_summary.py`
- `scripts/run_k11_smoke.cmd`
- `scripts/run_k11_full.cmd`

The K11 training script delegates to the existing verified trainer/evaluator:

- `scripts/100_train_semantic_multitask_atl.py`
- `scripts/101_eval_semantic_multitask_atl.py`

This keeps K11 focused on LOAO splitting, saliency-index selection, orchestration, and summary.

## Replay-Live Domain Gap Integration

Companion project memory `PROJECT_MEMORY_20260629.md` shows:

```text
Raw online point-cloud data is not a perfect frame-level replay of field `new test:` decisions.
```

K11 therefore remains offline replay evidence. It must not be claimed as online field-log equivalence.

Domain-gap note:

- `reports/k11_replay_live_domain_gap_protocol.md`

## Smoke Command

```cmd
cmd /c scripts\run_k11_smoke.cmd
```

## Smoke Outputs

- `processed/splits/k11_saliency_loao_seed0.json`
- `processed/splits/k11_saliency_loao_index.csv`
- `runs/k11_saliency_loao_tcn_seed0_fold00`
- `runs/k11_saliency_loao_tcn_seed0_fold01`
- `reports/k11_saliency_loao_report.md`
- `reports/tables/table_k11_saliency_loao_summary.csv`
- `reports/tables/table_k11_alarm_by_alarm.csv`
- `reports/tables/table_k11_threshold_curve.csv`

## Smoke Result

The smoke run completed two LOAO folds:

| model | seed | folds | alarm detected | false alarms | P0 detected |
| --- | ---: | ---: | --- | --- | --- |
| tcn | 0 | 2 | 2/2 | 20/20 | yes |

Interpretation:

- The pipeline is functional.
- The smoke metrics are not performance evidence because the run used only 1 epoch and max_steps=20.
- The all-safe false alarm behavior in smoke is expected for an under-trained smoke run and should not guide scientific conclusions.

## Manual Full Command

Run full K11 manually:

```cmd
cmd /c scripts\run_k11_full.cmd
```

The full script runs:

- saliency LOAO split generation for seeds 0, 1, 2
- semantic-aux TCN for seeds 0, 1, 2 across all alarm folds
- semantic-aux CNN control for seed 0
- K11 summary aggregation

## Full Acceptance Criteria

Useful:

```text
P0 recovered in full LOAO and false alarms not materially above K5 baseline 9/520.
```

Strong:

```text
13/13 alarms and false alarms near or below 9/520.
```

If false alarms rise strongly, treat K11 as representation evidence only and continue to K14 risk control or K12 richer keyframe pooling.

