# K3 full 与语义校准安全融合分析

生成时间：2026-06-29

## 1. 研究定位

本阶段承接 K2 beam-level semantic head 与 K3 semantic-aware ATL multi-task full run，目标不是重新声称某个模型“绝对最好”，而是回答一个更贴近安全研究主线的问题：

```text
human-confirmed beam-level semantic evidence 是否能改善 ATL alarm/safe 判别的风险排序、阈值校准和安全融合？
```

当前结论只适用于 seed0 固定 keyframe split。它不能替代原始 5-seed ACML 主实验，也不能构成 field-level 0.001 风险认证。

## 2. K3 full 结果

已完成命令：

```cmd
cmd /c scripts\run_semantic_multitask_atl_full.cmd
```

关键产物：

- `runs\semantic_multitask_atl_event_only_full`
- `runs\semantic_multitask_atl_aux_full`
- `reports\semantic_multitask_atl_full_comparison.md`
- `reports\tables\table_semantic_multitask_atl_full_comparison.csv`
- `reports\tables\table_semantic_multitask_atl_full_comparison_semantic.csv`

event-level test 结果：

| model | test events | alarm recall | safe FAR | BA | F1 | AUROC | AUPRC |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| event-only CNN | 43 | 1.0000 | 0.0250 | 0.9875 | 0.8571 | 1.0000 | 1.0000 |
| semantic-aux CNN | 43 | 1.0000 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 |

semantic auxiliary head 在 test semantic-gold keyframes 上：

| metric | value |
| --- | ---: |
| evaluated keyframes | 55 |
| semantic accuracy | 0.9061 |
| semantic macro F1 | 0.5971 |
| semantic mean IoU | 0.5331 |

解释：

- semantic-aux full 在 seed0 test 上消除了 event-only CNN 的 1 个 safe false alarm。
- 语义辅助头本身也从 smoke 的 macro F1 0.2939 提升到 full 的 0.5971。
- 但 test alarm 只有 3 个，统计上不能放大成强安全认证结论。

## 3. 验证集阈值校准

已完成命令：

```cmd
cmd /c scripts\run_semantic_multitask_safety_calibration.cmd
```

阈值分布：

| model | min val alarm | max val safe | separable | recall1 threshold | margin threshold |
| --- | ---: | ---: | --- | ---: | ---: |
| event-only | 0.897598 | 0.989184 | no | 0.897598 | 0.897598 |
| semantic-aux | 0.970370 | 0.505643 | yes | 0.970370 | 0.738006 |

关键观察：

- event-only 在 validation 中存在一个高分 safe，分数为 0.989184，高于最低 alarm 分数 0.897598。
- semantic-aux 在 validation 中出现可分间隔：最高 safe 分数 0.505643，最低 alarm 分数 0.970370。
- 因此，semantic-aux 的 margin threshold 0.738006 是一个比默认 0.5 更有解释性的安全阈值候选。

## 4. 校准策略结果

test 上零漏报、零误报的策略包括：

| policy | event threshold | semantic threshold | observed miss | observed FAR |
| --- | ---: | ---: | ---: | ---: |
| semantic_aux_default05 | 0.500000 | 0.500000 | 0/3 | 0/40 |
| event_only_val_recall1 | 0.897598 | 0.500000 | 0/3 | 0/40 |
| semantic_aux_val_margin | 0.500000 | 0.738006 | 0/3 | 0/40 |
| fusion_and_default05 | 0.500000 | 0.500000 | 0/3 | 0/40 |
| semantic_confirm_event05_aux_margin | 0.500000 | 0.738006 | 0/3 | 0/40 |
| fusion_or_val_margin | 0.897598 | 0.738006 | 0/3 | 0/40 |

推荐作为下一阶段 safety fusion 候选的是：

```text
semantic_confirm_event05_aux_margin
```

理由：

- event_score >= 0.5 保留原事件分类模型的高召回入口。
- semantic_score >= 0.738006 利用 human-confirmed semantic supervision 学到的验证集间隔，过滤 event-only 的高分 safe。
- 相比单模型阈值，它更符合“语义证据作为确认层/安全融合层”的论文主线。

## 5. 风险边界

即使 test 上观察到 0 miss 和 0 false alarm，95% exact binomial upper bound 仍然很宽：

| risk type | observed | n | 95% upper bound |
| --- | ---: | ---: | ---: |
| miss | 0 | 3 alarm events | 0.631597 |
| false alarm | 0 | 40 safe events | 0.072158 |

若要在 95% confidence 下用 zero-failure 方式支持 0.001 风险目标，需要约：

```text
2995 independent zero-failure samples
```

因此本阶段只能说：

```text
semantic-aux and semantic-confirmation policies show promising development-set evidence.
```

不能说：

```text
field miss/false-alarm risk below 0.001 is certified.
```

## 6. 下一步研究

当前最自然的下一步是多 seed 稳定性验证：

```text
K4: repeat semantic-aware ATL event-only vs semantic-aux over seed0-seed4 fixed keyframe splits.
```

必须回答：

1. semantic-aux 是否在 5 个 seed 上稳定降低 false alarm？
2. semantic confirmation policy 是否比 event-only 更稳？
3. 是否存在某些 alarm 在 leave-one-alarm-out 或不同 seed 中被 semantic margin threshold 漏掉？
4. semantic head 的 rare class 弱点是否会影响 event-level safety fusion？

推荐下一条手动 full 命令：

```cmd
cmd /c scripts\run_semantic_multitask_atl_multiseed.cmd
```

结论边界：

- CNN1D 仍是原 ACML 5-seed 主线中的最强事件级 baseline。
- K3 seed0 full 支持语义辅助监督具有潜在增益，尤其是 false alarm filtering。
- 下一阶段需要多 seed 或 LOAO 证据，才能把它从“有希望的安全融合候选”提升为论文主结果。
