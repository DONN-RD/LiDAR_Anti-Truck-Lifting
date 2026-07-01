# 下一步研究计划：基于人工确认语义 gold 子集

生成时间：2026-06-28

## 1. 当前事实基础

- ATL 总事件数：213，alarm=13，safe=200。
- 有效 full run：`acml_full_20260626_102640`。
- 当前主结果：ATL CNN1D 仍是平均 BA/AUPRC 最强基线；semantic-motion 与 CNN1D 接近，但不能宣称全面优于 CNN1D。
- 高度解码仍未解决：当前 keyframe 使用 `normalized_progress`，不能报告真实 detection-height latency。
- 语义标签状态已更新：`labels\gold_label_tasks_human_confirmed.jsonl` 包含 315 个人工确认语义任务。
- 语义 gold 覆盖：63 个事件，315 个 keyframes，226800 个 beams。
- 标注 provenance：ProviderA+ProviderB 预标注，经用户全量确认后作为 human-confirmed semantic gold subset。

## 2. 科学定位调整

之前只能说：

```text
weak semantic evidence / auto-silver consistency
```

现在可以说：

```text
LLM-assisted human-confirmed beam-level semantic gold subset
```

但仍不能说：

```text
full all-frame semantic segmentation is solved
field risk below 0.001 is certified
Transformer is the best model
semantic-motion uniformly outperforms CNN1D
```

语义 gold 子集的正确表述是：

```text
We construct a beam-level semantic gold subset for single-line LiDAR profiles via LLM-assisted prelabeling followed by full human confirmation.
```

## 3. 这些语义标注的后续作用

这些标签的单位是 single-line vertical LiDAR 的 beam，而不是完整 3D 点云实例。

每个任务：

```text
5 keyframes per event
720 beams per keyframe
labels: container / chassis / wheel / ground / gap / noise / unknown
```

后续可支持三类模型：

1. Beam-level semantic head  
   输入 `5 x 720` profile，输出每个 keyframe/beam 的语义类别。

2. Semantic-motion feature model  
   把语义标签转成 `gap width`、`container span`、`chassis exposure`、`unknown/noise ratio` 等随 keyframe 变化的特征。

3. Semantic-aware ATL classifier / Transformer  
   事件分类仍预测 alarm/safe，但增加语义辅助监督或语义 token，使模型不只是二分类黑盒。

## 4. 推荐下一阶段问题

### Q1: 规则伪标签是否接近人工确认语义 gold？

当前结果：

```text
Pseudo rows: 766800
Matched beams on confirmed subset: 226800
Pseudo-vs-human-confirmed gold accuracy: 0.986
```

下一步：

- 报告 per-class precision/recall/F1/IoU，而不只 accuracy。
- 单独分析 rare classes：`wheel`、`gap`。
- 分析 conflict/unknown 区域的误差来源。

### Q2: 能否训练一个 per-beam semantic head？

建议实现：

```text
scripts\97_train_semantic_beam_head.py
scripts\98_eval_semantic_beam_head.py
```

模型候选：

- CNN beam head
- TCN beam head
- Transformer encoder beam head

指标：

- per-class F1
- mean IoU
- macro F1
- unknown/gap/noise recall
- boundary error

要求：

- split 必须按 event，不按 beam/frame 随机切。
- 同一 event 的 5 个 keyframes 不能跨 train/test 泄漏。
- human-confirmed gold 子集用于 semantic eval。

### Q3: 语义监督是否改善 ATL alarm/safe？

建议实现 multi-task 训练：

```text
input: fixed keyframe tensor, shape 5 x 720
output A: event-level alarm/safe
output B: beam-level semantics on confirmed keyframes
loss = event BCE + lambda * semantic CE
```

对比：

- CNN1D event only
- CNN1D + semantic auxiliary head
- TCN event only
- TCN + semantic auxiliary head
- Transformer event only
- Transformer + semantic auxiliary head
- semantic-motion handcrafted features

核心判断：

- 如果 BA/AUPRC 没有超过 CNN1D，也可以保留为解释性/稳定性贡献。
- 不能把论文押在 Transformer 更强上。

### Q4: 语义证据能否改善 safety fusion？

把新语义信息进入 J5 fusion：

```text
semantic_confidence
gap_width
container_span
chassis_exposure
semantic_unknown_ratio
semantic_motion_consistency
```

比较策略：

- CNN1D only
- CNN1D OR semantic-motion
- low-threshold CNN1D + semantic confirmation
- CNN1D + semantic unknown/fail-safe

指标：

- notification recall
- false notification rate
- unknown/fail-safe rate
- recall=1 operating point
- exact binomial risk bound

### Q5: 反事实增强是否对真实 test 有帮助？

已有脚本生成 training-only counterfactual tensors。

下一步应训练：

- real-only baseline
- real + physics counterfactual
- real + hard negative mining
- real + semantic-guided counterfactual

必须坚持：

- synthetic 只进 train。
- val/test 只用真实事件。
- 不能用 synthetic 改善结果来证明现场安全。

## 5. 建议执行顺序

### Step 0: 冻结人工确认语义 gold

已完成：

```cmd
cmd /c scripts\confirm_semantic_gold_from_review.cmd
```

关键产物：

```text
labels\gold_label_tasks_human_confirmed.jsonl
reports\semantic_human_confirmed_gold_report.md
reports\pseudo_label_quality.md
```

### Step 1: 语义 gold 深度审计

目标：补充 per-class confusion、IoU、边界误差、失败案例。

建议新增：

```text
scripts\97_audit_semantic_gold_quality.py
reports\semantic_gold_quality_deep_audit.md
reports\tables\table_semantic_gold_confusion.csv
```

### Step 2: Beam semantic head smoke

目标：证明语义标签可训练、可泛化、不是只做静态报告。

建议新增：

```text
scripts\98_train_semantic_beam_head.py
scripts\99_eval_semantic_beam_head.py
scripts\run_semantic_beam_head_smoke.cmd
```

### Step 3: Semantic-aware ATL multi-task smoke

目标：验证语义监督是否改善 alarm/safe 或解释性。

建议新增：

```text
scripts\100_train_semantic_multitask_atl.py
scripts\101_eval_semantic_multitask_atl.py
scripts\run_semantic_multitask_atl_smoke.cmd
```

### Step 4: Full 手动实验脚本

只有 smoke 通过后再生成 full：

```text
scripts\run_semantic_beam_head_full.cmd
scripts\run_semantic_multitask_atl_full.cmd
scripts\run_safety_fusion_semantic_gold_full.cmd
```

## 6. 当前可立即运行的已有命令

当前不需要重新训练即可刷新文档和汇总：

```cmd
cmd /c scripts\confirm_semantic_gold_from_review.cmd
cmd /c scripts\run_acml_next_post_label_smoke.cmd
```

全量审计/汇总手动命令：

```cmd
cmd /c scripts\run_acml_next_post_label_full.cmd
```

## 7. 论文主线建议

推荐主线从：

```text
Transformer/semantic-motion 是否最强
```

调整为：

```text
rare-event safety learning with human-confirmed beam-level semantic evidence
```

推荐贡献表述：

1. 构建单线垂直 LiDAR ATL 的 event-level 安全检测协议。
2. 建立 LLM-assisted + human-confirmed beam-level semantic gold subset。
3. 用 semantic-motion 和 semantic head 提供可解释证据，而不是只追求平均 BA 第一。
4. 用 CNN1D 作为高召回强基线，语义分支作为确认/解释/安全融合证据。
5. 用 operating curve 和 exact risk bounds 控制安全声明边界。
6. 用 physics counterfactual 和 hard negatives 作为 training-only 增强，不污染真实 test。

## 8. 风险和边界

- 语义 gold 子集覆盖 63 events，不是全 213 events 的所有帧。
- 高度解码仍 unresolved，不能做真实高度延迟结论。
- 13 个 alarm 事件无法统计认证 field-level 0.001 风险。
- Transformer 可以做 semantic-aware 模型，但不能预设它会赢。
- 语义分割指标应作为 beam-level profile semantics，不应写成 3D point-cloud instance segmentation。

## 9. 下一步最推荐动作

优先实现并 smoke：

```text
K1: semantic gold deep audit
K2: semantic beam head training/evaluation
K3: semantic-aware multi-task ATL smoke
```

理由：

- 这是人工确认语义 gold 带来的最大新增价值。
- 它能把研究从“弱语义解释”推进到“可监督的语义证据”。
- 它不要求扩充 raw data，也不会破坏既有 ACML 结果。

## 10. 2026-06-29 K1/K2 smoke status

Completed:

```text
K1 semantic gold deep audit
K2 beam-level semantic head smoke
```

Key outputs:

```text
reports\semantic_gold_quality_deep_audit.md
reports\semantic_beam_head_train_report.md
reports\semantic_beam_head_eval_report.md
reports\semantic_beam_head_phase_summary.md
runs\semantic_beam_head_smoke
```

K1 result:

```text
Pseudo-vs-human-confirmed semantic gold
accuracy = 0.9859
macro F1 = 0.9854
mean IoU = 0.9715
```

K2 smoke result:

```text
CNN beam head with LiDAR value + beam-position channels
test accuracy = 0.4635
test macro F1 = 0.1796
test mean IoU = 0.1310
```

Interpretation:

```text
The semantic-head training path is functional, but the smoke model is under-trained.
The next manual full run should use scripts\run_semantic_beam_head_full.cmd.
Transformer remains an optional architecture comparison, not the main claim.
```

## 11. 2026-06-29 K2 full and K3 smoke status

Completed:

```text
K2 full beam-level semantic head
K3 semantic-aware ATL multi-task smoke
```

K2 full result:

```text
runs\semantic_beam_head_full
test accuracy = 0.9353
test macro F1 = 0.6742
test mean IoU = 0.6137
```

K2 interpretation:

```text
Dominant semantic regions are learnable with supervised beam labels.
Rare classes remain weak: wheel F1 = 0.0388 and gap F1 = 0.1302.
Do not claim full all-class semantic segmentation.
```

K3 smoke result:

```text
event-only CNN, all test events:
alarm recall = 0.6667
safe false alarm rate = 0.4500
balanced accuracy = 0.6083
AUROC = 0.6500
AUPRC = 0.1357

semantic-aux CNN, all test events, threshold 0.5:
alarm recall = 1.0000
safe false alarm rate = 0.9000
balanced accuracy = 0.5500
AUROC = 0.9667
AUPRC = 0.8095
```

K3 interpretation:

```text
The semantic auxiliary branch produces a promising ranking signal in smoke.
The default 0.5 threshold is not acceptable because false alarms are high.
The correct next step is full paired training followed by validation-threshold calibration and safety fusion.
Do not claim semantic multi-task ATL beats CNN1D yet.
```

Next manual command:

```cmd
cmd /c scripts\run_semantic_multitask_atl_full.cmd
```

## 12. 2026-06-29 K3 full, calibration, and K4 stability plan

Completed:

```text
K3 semantic-aware ATL multi-task full
K3 validation-threshold safety calibration
K4 multi-seed stability script preparation
```

K3 full result:

```text
event-only CNN:
recall = 1.0000
safe false alarm rate = 0.0250
balanced accuracy = 0.9875
AUPRC = 1.0000

semantic-aux CNN:
recall = 1.0000
safe false alarm rate = 0.0000
balanced accuracy = 1.0000
AUPRC = 1.0000
beam semantic macro F1 = 0.5971
```

Calibration result:

```text
event-only validation scores:
min alarm = 0.897598
max safe = 0.989184
separable = no

semantic-aux validation scores:
min alarm = 0.970370
max safe = 0.505643
separable = yes
semantic margin threshold = 0.738006
```

Recommended safety-fusion candidate:

```text
semantic_confirm_event05_aux_margin
event_score >= 0.5 AND semantic_score >= 0.738006
```

Risk boundary:

```text
seed0 test observed misses = 0/3
seed0 test observed false alarms = 0/40
95% miss upper bound = 0.631597
95% false-alarm upper bound = 0.072158
zero-failure samples needed for 0.001 risk target at 95% confidence = about 2995
```

Interpretation:

```text
K3 seed0 full is promising, especially for semantic-confirmation false-alarm filtering.
It is not yet a main superiority claim and not a field certification claim.
The next required evidence is multi-seed stability.
```

Next manual command:

```cmd
cmd /c scripts\run_semantic_multitask_atl_multiseed.cmd
```

## 13. 2026-06-29 K4 multi-seed and K5 LOAO status

Completed:

```text
K4 semantic multi-seed stability run
K4 failure/risk audit
K5 LOAO smoke and full-script preparation
```

K4 aggregate result:

```text
event_only_default05:
recall = 1.0000
safe false alarm rate = 0.0200
balanced accuracy = 0.9900
AUPRC = 0.9833

semantic_aux_default05:
recall = 1.0000
safe false alarm rate = 0.0150
balanced accuracy = 0.9925
AUPRC = 0.9833
semantic macro F1 = 0.5074

semantic_confirm_event05_aux_margin:
recall = 0.8667
safe false alarm rate = 0.0100
balanced accuracy = 0.9283
```

K4 risk-bound result:

```text
event_only_default05:
0/15 misses, 4/200 false alarms
miss upper95 = 0.181036
FAR upper95 = 0.045180

semantic_aux_default05:
0/15 misses, 3/200 false alarms
miss upper95 = 0.181036
FAR upper95 = 0.038310

semantic_confirm_event05_aux_margin:
2/15 misses, 2/200 false alarms
miss upper95 = 0.363442
FAR upper95 = 0.031143
```

Interpretation:

```text
semantic_aux_default05 is currently the more stable event-level semantic-aware candidate.
semantic_confirm_event05_aux_margin is too strict for the notification layer because it misses alarms.
semantic confirmation should be a secondary evidence/stop/review layer, not the only notification gate.
The improvement over event-only is small and remains development evidence, not field certification.
```

K5 prepared:

```text
scripts\106_make_semantic_loao_splits.py
scripts\107_compare_semantic_loao.py
scripts\run_semantic_multitask_atl_loao_smoke.cmd
scripts\run_semantic_multitask_atl_loao_full.cmd
```

LOAO smoke:

```cmd
cmd /c scripts\run_semantic_multitask_atl_loao_smoke.cmd
```

Smoke result:

```text
Pipeline works: LOAO split generation, event-only training/eval, semantic-aux training/eval, and LOAO aggregation.
Smoke is short-training only and must not be used as performance evidence.
```

Next manual command:

```cmd
cmd /c scripts\run_semantic_multitask_atl_loao_full.cmd
```

## 14. 2026-06-29 K5 LOAO full and K6 hard-case status

Completed:

```text
K5 leave-one-alarm-out full run
K5/K6 hard-case audit
K6 hard-case profile package
```

K5 LOAO result:

```text
event_only_default05:
alarm detected = 11/13
false alarms = 9/520
recall = 0.846154
FAR = 0.017308
BA = 0.914423

semantic_aux_default05:
alarm detected = 12/13
false alarms = 9/520
recall = 0.923077
FAR = 0.017308
BA = 0.952885

semantic_confirm_event05_aux_margin:
alarm detected = 10/13
false alarms = 4/520
recall = 0.769231
FAR = 0.007692
BA = 0.880769
```

Interpretation:

```text
semantic_aux_default05 improves LOAO held-out alarm detection by one event, but it does not solve all held-out alarms.
semantic_confirm_event05_aux_margin is too strict for notification and should remain a secondary review/confirmation signal.
```

Hard cases:

```text
P0 missed alarm:
alarm:portatl_alarm_0001
event-only score = 0.140258
semantic-aux score = 0.080591

Positive-control rescued alarm:
alarm:portatl_alarm_0012
event-only score = 0.467144
semantic-aux score = 0.845169

Repeated semantic-aux hard negatives:
safe:portatl_safe_0197
safe:portatl_safe_0198
safe:portatl_safe_0199
```

Threshold check:

```text
semantic-aux threshold 0.500000:
12/13 alarms, 9/520 false alarms

semantic-aux threshold 0.080591:
13/13 alarms, 25/520 false alarms
```

Conclusion:

```text
The remaining missed alarm cannot be cleanly solved by simple threshold lowering.
K6 should focus on hard-case mechanism analysis and targeted robustness, not broad model expansion.
```

K6 outputs:

```text
reports\semantic_k5_loao_full_analysis.md
reports\semantic_loao_hard_case_audit.md
reports\semantic_k6_hard_case_profile_package.md
reports\tables\table_semantic_k6_hard_case_profiles.csv
reports\tables\table_semantic_k6_reference_profiles.csv
reports\figures\semantic_k6_hard_cases\*.png
```

K6 initial profile finding:

```text
P0 alarm:portatl_alarm_0001 has profile_mean z=-0.858 and beam_abs_grad_mean z=-1.418 relative to alarm events.
This supports a safe-like representation hypothesis for the missed alarm.
```

Next action:

```text
Review the K6 hard-case profiles against normal detected alarms and normal rejected safe events.
Only then design a hard-case-aware training or hard-negative robustness experiment.
```

## 15. 2026-06-29 K6 control comparison and K7 hard-weight setup

Completed:

```text
K6 hard-case versus normal-control comparison
K7 hard-case event-weight table
K7 hard-weight LOAO smoke
```

K6 control comparison:

```text
P0 hard alarm:
alarm:portatl_alarm_0001

nearest normally detected alarm control:
alarm:portatl_alarm_0002

distance = 0.7657
P0 semantic-aux score = 0.080591
nearest control semantic-aux score = 0.873288
```

Interpretation:

```text
P0 is not isolated in aggregate fixed-keyframe profile or semantic-ratio space.
The remaining miss likely involves subtler keyframe dynamics or training/representation instability.
This supports a targeted robustness experiment rather than threshold-only tuning.
```

K7 event-weight strategy:

```text
Upweight P0-nearest normally detected alarm controls.
Upweight the semantic-aux rescued alarm as a positive control.
Upweight repeated hard-negative safe events.
Apply weights only to train rows in each split to avoid LOAO test leakage.
```

K7 smoke:

```cmd
cmd /c scripts\run_semantic_multitask_atl_loao_hard_weight_smoke.cmd
```

Smoke result:

```text
Pipeline completed.
Weighted semantic-aux fold 00 used 5 weighted train events.
Metrics are not performance evidence because the smoke used 2 epochs and max_steps=30.
```

Next manual full command:

```cmd
cmd /c scripts\run_semantic_multitask_atl_loao_hard_weight_full.cmd
```

Full decision criterion:

```text
Accept the hard-weight strategy only if it recovers P0 or improves beyond 12/13 held-out alarms without materially increasing false alarms beyond 9/520.
Reject or redesign if P0 remains missed or false alarms rise substantially.
```

## 16. 2026-06-29 K7 full result, K8 fusion, and K9 next step

K7 hard-weight full:

```cmd
cmd /c scripts\run_semantic_multitask_atl_loao_hard_weight_full.cmd
```

K7 result:

```text
hard_weight semantic_aux_default05:
alarm detected = 9/13
false alarms = 6/520
recall = 0.692308
FAR = 0.011538
BA = 0.840385
```

Decision:

```text
Reject K7 hard-weight semantic-aux as the main notification model.
It reduces false alarms by sacrificing alarm recall.
P0 remains missed, and three additional alarms become missed.
```

K8 fusion:

```cmd
cmd /c scripts\run_semantic_k8_hard_weight_fusion_analysis.cmd
```

Candidate rule:

```text
K5 semantic_aux_score >= 0.5
AND
K7 hard_weight_semantic_score >= 0.1
```

K8 result:

```text
alarm detected = 12/13
false alarms = 7/520
recall = 0.923077
FAR = 0.013462
BA = 0.954808
```

Interpretation:

```text
K7 hard-weight can be kept as a candidate secondary veto, but not as a standalone model.
K8 still misses P0, so it is not an all-alarm solution.
Because the rule is post-hoc, it needs future pre-registered validation.
```

K9 P0 architecture diagnostic:

```cmd
cmd /c scripts\run_semantic_p0_arch_diagnostic_smoke.cmd
```

Smoke result:

```text
CNN/TCN/Transformer P0 fold00 training and evaluation pipeline works.
Smoke metrics are not performance evidence.
```

Next manual command:

```cmd
cmd /c scripts\run_semantic_p0_arch_diagnostic_full.cmd
```

K9 decision rule:

```text
If TCN or Transformer raises P0 above 0.5 without large fold00 false-alarm increase, expand to full LOAO architecture comparison.
If all architectures miss P0, move to keyframe/feature representation changes rather than stronger weighting.
Do not claim Transformer-best from P0-only evidence.
```

## 17. 2026-06-29 K9 full and K10 saliency-keyframe branch

K9 full:

```cmd
cmd /c scripts\run_semantic_p0_arch_diagnostic_full.cmd
```

K9 result:

```text
K5 CNN baseline P0 score = 0.080591, detected = no, false alarms = 1/40
K7 hard-weight CNN P0 score = 0.078349, detected = no, false alarms = 1/40
K9 CNN P0 score = 0.225960, detected = no, false alarms = 1/40
K9 TCN P0 score = 0.014260, detected = no, false alarms = 1/40
K9 Transformer P0 score = 0.144163, detected = no, false alarms = 1/40
```

Decision:

```text
Changing temporal encoder alone does not recover P0.
Do not expand to full LOAO architecture comparison yet.
The next branch is keyframe/representation.
```

K10 saliency-keyframe branch:

```cmd
cmd /c scripts\run_semantic_p0_saliency_keyframe_smoke.cmd
```

K10 method:

```text
Keep 5 x 720 tensor shape.
Split each event into five normalized-progress bins.
Select one high-saliency frame in each bin.
Saliency uses frame-to-frame change and beam-gradient strength.
```

P0 keyframe change:

```text
Original progress keyframes:
0;309;618;928;1237

Saliency-binmax keyframes:
56;223;726;1069;1105
```

Interpretation:

```text
The fixed normalized-progress representation likely missed transient high-information frames in P0.
K10 directly tests whether representation, not temporal encoder, is the bottleneck.
```

Next manual command:

```cmd
cmd /c scripts\run_semantic_p0_saliency_keyframe_full.cmd
```

K10 decision rule:

```text
If saliency keyframes recover P0 without large fold00 false-alarm increase, expand to full LOAO saliency-keyframe evaluation.
If saliency keyframes still miss P0, move to richer event-level features or more than 5 keyframes.
Do not claim all-alarm solution from P0-only evidence.
```
