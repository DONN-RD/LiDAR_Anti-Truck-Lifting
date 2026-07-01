# K5 LOAO Full Analysis and K6 Hard-case Direction

Generated: 2026-06-29

## 1. Purpose

K5 LOAO was designed to test whether the semantic-aware ATL result remains reliable when each alarm event is held out once. This is stricter than the seed0-seed4 random event splits because it covers all 13 alarm events as held-out test alarms.

The goal is not field certification. The goal is to identify whether semantic-auxiliary supervision is robust enough to become a main research result, and to expose hard alarms/hard negatives for the next phase.

## 2. Completed Command

```cmd
cmd /c scripts\run_semantic_multitask_atl_loao_full.cmd
```

Key outputs:

- `processed\splits\semantic_loao\loao_index.csv`
- `runs\semantic_multitask_atl_event_only_loao_00` through `loao_12`
- `runs\semantic_multitask_atl_aux_loao_00` through `loao_12`
- `reports\semantic_multitask_loao_summary.md`
- `reports\tables\table_semantic_multitask_loao.csv`
- `reports\tables\table_semantic_multitask_loao_summary.csv`

## 3. LOAO Summary

| policy | alarm detected | false alarms | recall | FAR | BA | miss upper95 | FAR upper95 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| event_only_default05 | 11/13 | 9/520 | 0.846154 | 0.017308 | 0.914423 | 0.410099 | 0.030008 |
| semantic_aux_default05 | 12/13 | 9/520 | 0.923077 | 0.017308 | 0.952885 | 0.316340 | 0.030008 |
| semantic_confirm_event05_aux_margin | 10/13 | 4/520 | 0.769231 | 0.007692 | 0.880769 | 0.494650 | 0.017516 |

Interpretation:

- Semantic-aux improves held-out alarm recall from 11/13 to 12/13.
- Semantic-aux does not reduce LOAO false alarms relative to event-only in this protocol: both have 9/520 false alarms.
- Semantic-confirmation margin reduces false alarms, but it misses 3/13 alarms and is therefore not safe as a notification gate.

## 4. Hard Alarm Diagnosis

The hardest alarm is:

```text
alarm:portatl_alarm_0001
```

It is missed by both event-only and semantic-aux:

| event | event-only score | semantic-aux score | source frames | semantic source |
| --- | ---: | ---: | ---: | --- |
| alarm:portatl_alarm_0001 | 0.140258 | 0.080591 | 1238 | human-confirmed gold |

A second difficult alarm is:

```text
alarm:portatl_alarm_0012
```

It is missed by event-only but recovered by semantic-aux:

| event | event-only score | semantic-aux score | source frames | semantic source |
| --- | ---: | ---: | ---: | --- |
| alarm:portatl_alarm_0012 | 0.467144 | 0.845169 | 1847 | human-confirmed gold |

This is the clearest positive evidence for semantic auxiliary supervision: it rescues one held-out alarm that the event-only model misses.

## 5. Hard Negative Diagnosis

Repeated safe false alarms include:

| event | event-only failures | semantic-aux failures | max event score | max semantic score | source frames |
| --- | ---: | ---: | ---: | ---: | ---: |
| safe:portatl_safe_0198 | 4 | 2 | 0.966026 | 0.955154 | 277 |
| safe:portatl_safe_0199 | 2 | 2 | 0.977400 | 0.955218 | 849 |
| safe:portatl_safe_0197 | 1 | 2 | 0.887729 | 0.901130 | 114 |
| safe:portatl_safe_0200 | 2 | 1 | 0.852462 | 0.582312 | 1028 |

These should be treated as hard negatives for review or targeted training. They are not evidence that the event labels are wrong; they are evidence that some safe events are alarm-like under the current fixed-keyframe protocol.

## 6. Semantic Profile Notes

The missed hard alarm `alarm:portatl_alarm_0001` has human-confirmed semantic labels with:

- container ratio: 0.4489
- chassis ratio: 0.2333
- gap ratio: 0.0067
- unknown+noise ratio: 0.1306

This does not obviously look like a high-gap alarm profile, which may explain why the semantic-aux model gives it a low alarm score. It should become the primary case for qualitative waveform/semantic profile inspection.

## 7. Current Claim Boundary

Supported:

```text
Semantic-auxiliary training improves LOAO held-out alarm recall from 11/13 to 12/13 and rescues one alarm missed by event-only training.
```

Supported:

```text
Strict semantic-confirmation gating is unsafe as the sole notification path because it misses held-out alarms.
```

Not supported:

```text
semantic-aware ATL has solved all held-out alarms.
field-level 0.001 risk is certified.
semantic confirmation alone is safe as a notification gate.
```

## 8. K6 Next Step

The next phase should be hard-case focused rather than broad model expansion:

```text
K6: hard alarm and hard-negative review / targeted robustness study.
```

Recommended work:

1. Generate a hard-case review package for `alarm:portatl_alarm_0001` and repeated safe false alarms.
2. Compare their fixed keyframe profiles and semantic spans against normal detected alarms.
3. Test whether hard-negative-aware training can reduce repeated safe false alarms without losing `alarm:portatl_alarm_0001`.
4. Preserve the main safety rule: semantic confirmation may support stop/review decisions, but notification must remain high-recall.

Prepared command:

```cmd
cmd /c scripts\run_semantic_loao_hard_case_audit.cmd
```

The hard-case audit has already been run and produced:

- `reports\semantic_loao_hard_case_audit.md`
- `reports\tables\table_semantic_loao_hard_events.csv`
- `reports\tables\table_semantic_loao_hard_failures.csv`
- `reports\tables\table_semantic_loao_hard_semantics.csv`
- `reports\tables\table_semantic_loao_aux_threshold_curve.csv`
- `labels\semantic_loao_hard_case_review_candidates.csv`

## 9. Threshold Sensitivity Check

Lowering the semantic-aux threshold does not cleanly solve the remaining missed alarm.

| semantic-aux threshold | alarm detected | false alarms | alarm recall | FAR |
| ---: | ---: | ---: | ---: | ---: |
| 0.500000 | 12/13 | 9/520 | 0.923077 | 0.017308 |
| 0.400000 | 12/13 | 11/520 | 0.923077 | 0.021154 |
| 0.300000 | 12/13 | 11/520 | 0.923077 | 0.021154 |
| 0.200000 | 12/13 | 13/520 | 0.923077 | 0.025000 |
| 0.100000 | 12/13 | 20/520 | 0.923077 | 0.038462 |
| 0.080591 | 13/13 | 25/520 | 1.000000 | 0.048077 |

The missed hard alarm `alarm:portatl_alarm_0001` only becomes positive when the threshold is lowered to its semantic-aux score, 0.080591. That also raises false alarms from 9/520 to 25/520.

Therefore, K6 should not be framed as simple threshold tuning. It should focus on why the hard alarm is represented as safe-like under both event-only and semantic-aux models, and why the repeated hard negatives are represented as alarm-like.

## 10. K6 Review Candidates

The review table prioritizes the next hard-case work:

| priority | reason | event |
| --- | --- | --- |
| P0 | missed_by_semantic_aux | `alarm:portatl_alarm_0001` |
| P1 | missed_by_event_only_rescued_by_semantic_aux | `alarm:portatl_alarm_0012` |
| P1 | repeated_semantic_aux_false_alarm | `safe:portatl_safe_0197` |
| P1 | repeated_semantic_aux_false_alarm | `safe:portatl_safe_0198` |
| P1 | repeated_semantic_aux_false_alarm | `safe:portatl_safe_0199` |

Next experimental step:

```text
K6: hard-case review and targeted robustness design.
```

The recommended K6 order is:

1. Qualitatively inspect the P0/P1 hard cases using fixed keyframe tensors and semantic ratios.
2. Compare P0/P1 cases against correctly detected alarms and correctly rejected safe events.
3. Design a hard-negative-aware or hard-case-aware training test only after the hard-case mechanism is identified.
4. Keep the notification path high-recall; use semantic confirmation as secondary evidence, not a sole gate.

## 11. K6 Profile Package Status

The first K6 lightweight profile package has been generated:

```cmd
cmd /c scripts\run_semantic_k6_hard_case_profile_package.cmd
```

Outputs:

- `reports\semantic_k6_hard_case_profile_package.md`
- `reports\tables\table_semantic_k6_hard_case_profiles.csv`
- `reports\tables\table_semantic_k6_reference_profiles.csv`
- `reports\figures\semantic_k6_hard_cases\*.png`

Initial K6 profile finding:

- P0 missed alarm `alarm:portatl_alarm_0001` has lower profile mean than the alarm reference group (`z=-0.858`) and lower beam-gradient mean (`z=-1.418`).
- This supports the working hypothesis that the P0 alarm is represented as safe-like under the current fixed-keyframe profile representation.
- P1 alarm `alarm:portatl_alarm_0012` has higher profile mean (`z=1.064`) and is rescued by semantic-aux, making it a useful positive-control case for semantic auxiliary supervision.
- Repeated hard negatives are heterogeneous, so they should not be treated as one simple threshold problem.

The next training experiment should only be designed after reviewing these profiles against normal detected alarms and normal rejected safe events.
