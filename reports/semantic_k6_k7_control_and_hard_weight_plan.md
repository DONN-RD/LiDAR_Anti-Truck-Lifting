# K6/K7 Control Comparison and Hard-weight Robustness Plan

Generated: 2026-06-29

## 1. Current Position

K5 LOAO full showed that semantic-aux improves held-out alarm detection from 11/13 to 12/13, but still misses:

```text
alarm:portatl_alarm_0001
```

Lowering the semantic-aux threshold can recover this alarm only at the cost of increasing false alarms from 9/520 to 25/520. Therefore the next phase is a targeted robustness test, not threshold tuning.

## 2. K6 Control Comparison

Command run:

```cmd
cmd /c scripts\run_semantic_k6_hard_case_control_comparison.cmd
```

Outputs:

- `reports\semantic_k6_hard_case_control_comparison.md`
- `reports\tables\table_semantic_k6_all_event_profile_loao.csv`
- `reports\tables\table_semantic_k6_hard_case_nearest_controls.csv`
- `reports\tables\table_semantic_k6_hard_case_control_summary.csv`

Key P0 finding:

| event | nearest normal alarm | distance | P0 semantic score | control semantic score |
| --- | --- | ---: | ---: | ---: |
| `alarm:portatl_alarm_0001` | `alarm:portatl_alarm_0002` | 0.7657 | 0.080591 | 0.873288 |

P0 is not isolated in aggregate profile space. It has normally detected alarm neighbors with similar profile/semantic ratios, but its semantic-aux score is much lower. This suggests the error may come from representation/training instability or subtler keyframe dynamics, rather than a simple global semantic-ratio rule.

Hard-negative finding:

Several repeated safe false alarms also have close normal-safe controls with very low semantic scores. This means hard negatives should be handled as a training/calibration robustness problem, not by assuming the event labels are wrong.

## 3. K7 Event-weighted Robustness Setup

Implemented:

- `scripts\111_make_semantic_hard_case_event_weights.py`
- `scripts\run_semantic_hard_case_event_weights.cmd`
- `scripts\run_semantic_multitask_atl_loao_hard_weight_smoke.cmd`
- `scripts\run_semantic_multitask_atl_loao_hard_weight_full.cmd`

Modified:

- `scripts\100_train_semantic_multitask_atl.py`

The training script now accepts:

```text
--event-weight-table processed\splits\semantic_hard_case_event_weights.csv
```

Weights apply only to train rows in the current split, so held-out LOAO alarms are not leaked into training.

Generated event-weight table:

```text
processed\splits\semantic_hard_case_event_weights.csv
```

Weighted groups:

- P0 nearest normally detected alarm controls: weight 3.0
- Semantic-aux rescued alarm: weight 2.0
- Repeated semantic-aux hard negatives: weight 3.0
- Repeated event-only hard negative: weight 2.0

## 4. K7 Smoke

Command run:

```cmd
cmd /c scripts\run_semantic_multitask_atl_loao_hard_weight_smoke.cmd
```

Smoke outputs:

- `runs\semantic_multitask_atl_event_only_loao_hard_weight_smoke_00`
- `runs\semantic_multitask_atl_aux_loao_hard_weight_smoke_00`
- `reports\semantic_multitask_loao_hard_weight_smoke_summary.md`
- `reports\tables\table_semantic_multitask_loao_hard_weight_smoke.csv`
- `reports\tables\table_semantic_multitask_loao_hard_weight_smoke_summary.csv`

Smoke verification:

- The weighted semantic-aux run read the event-weight table.
- Fold 00 used 5 weighted train events.
- Train, val eval, test eval, and LOAO aggregation all completed.

Smoke performance is not meaningful because it uses only 2 epochs and 30 max steps. It is pipeline verification only.

## 5. Full Experiment Command

Next manual full command:

```cmd
cmd /c scripts\run_semantic_multitask_atl_loao_hard_weight_full.cmd
```

The full command trains weighted semantic-aux models for all 13 LOAO folds and compares them against the existing K5 event-only LOAO baseline.

Expected full outputs:

- `runs\semantic_multitask_atl_aux_loao_hard_weight_00` through `_12`
- `reports\semantic_multitask_loao_hard_weight_summary.md`
- `reports\tables\table_semantic_multitask_loao_hard_weight.csv`
- `reports\tables\table_semantic_multitask_loao_hard_weight_summary.csv`
- `reports\semantic_loao_hard_weight_hard_case_audit.md`
- `labels\semantic_loao_hard_weight_review_candidates.csv`

## 6. Decision Criteria

The hard-weight strategy is useful only if full LOAO shows:

1. P0 `alarm:portatl_alarm_0001` is recovered, or held-out alarm detection improves beyond 12/13.
2. False alarms do not increase materially beyond the K5 semantic-aux baseline of 9/520.
3. Semantic-confirmation remains secondary only; it must not become the sole notification gate.

If full LOAO still misses P0 or increases false alarms substantially, the hard-weight strategy should be rejected and the next step should move to architecture/representation diagnostics rather than stronger weighting.

## 7. Claim Boundary

This phase still does not support:

```text
field-level 0.001 certification
all held-out alarms solved
full all-frame semantic segmentation
Transformer-best claim
```

It is a targeted development robustness test motivated by the K6 hard-case analysis.
