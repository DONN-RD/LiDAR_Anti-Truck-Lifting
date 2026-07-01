# K4 多 seed 稳定性审计与 K5 LOAO 推进计划

生成时间：2026-06-29

## 1. 阶段目标

本阶段承接 K3 full 的 seed0 结果，检验语义辅助监督是否只是单一 split 上的偶然现象。

核心问题：

```text
semantic-aux 是否在 seed0-seed4 上稳定保持 alarm recall，并降低 safe false alarm？
semantic-confirmation 是否可以作为 notification 硬门？
下一步是否需要 leave-one-alarm-out？
```

## 2. K4 multi-seed 完成情况

用户已完成：

```cmd
cmd /c scripts\run_semantic_multitask_atl_multiseed.cmd
```

关键产物：

- `runs\semantic_multitask_atl_event_only_seed0` 到 `seed4`
- `runs\semantic_multitask_atl_aux_seed0` 到 `seed4`
- `reports\semantic_multitask_atl_multiseed_summary.md`
- `reports\tables\table_semantic_multitask_atl_multiseed.csv`
- `reports\tables\table_semantic_multitask_atl_multiseed_summary.csv`

## 3. K4 聚合结果

| policy | runs | recall mean | FAR mean | BA mean | AUPRC mean | semantic macro F1 mean |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| event_only_default05 | 5 | 1.000000 | 0.020000 | 0.990000 | 0.983333 |  |
| semantic_aux_default05 | 5 | 1.000000 | 0.015000 | 0.992500 | 0.983333 | 0.507386 |
| semantic_confirm_event05_aux_margin | 5 | 0.866667 | 0.010000 | 0.928333 |  |  |

解释：

- event-only 和 semantic-aux 默认阈值都在 pooled seed test rows 上保持了 100% alarm recall。
- semantic-aux 默认阈值将 FAR 从 0.020 降到 0.015，幅度很小，但方向符合“语义辅助可减少误报”的假设。
- semantic-confirmation margin 虽然 FAR 更低，但 recall 均值降到 0.866667，不能作为 notification 硬门。

## 4. Pooled development 风险上界

| policy | misses/alarm rows | false alarms/safe rows | miss upper95 | FAR upper95 | unique alarm events | unique safe events |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| event_only_default05 | 0/15 | 4/200 | 0.181036 | 0.045180 | 9 | 134 |
| semantic_aux_default05 | 0/15 | 3/200 | 0.181036 | 0.038310 | 9 | 134 |
| semantic_confirm_event05_aux_margin | 2/15 | 2/200 | 0.363442 | 0.031143 | 9 | 134 |

边界：

- 15 个 alarm rows 来自 5 个 seed 的 test 抽样，不等价于 15 个完全独立 alarm 事件。
- unique alarm events 只有 9 个，尚未覆盖全部 13 个 alarm。
- 即使 0 miss，95% miss upper bound 仍为 0.181036，距离 0.001 认证目标很远。

## 5. 失败案例诊断

semantic-confirmation 硬门漏掉了两个 alarm rows：

| seed | event | event score | semantic score | threshold |
| --- | --- | ---: | ---: | ---: |
| 1 | alarm:portatl_alarm_0001 | 0.886153 | 0.915115 | 0.956002 |
| 4 | alarm:portatl_alarm_0012 | 0.997728 | 0.845827 | 0.971400 |

这说明：

```text
semantic_score below validation margin does not mean safe.
```

因此，语义确认更适合做：

- alarm-stop 确认层
- hard-negative review cue
- 解释性证据
- second-stage safety fusion

而不是：

```text
notification 的唯一硬门
```

## 6. 当前可支持的结论

可以说：

```text
Semantic-auxiliary supervision preserves alarm recall across five fixed-keyframe seeds and slightly reduces mean false alarm rate compared with event-only CNN.
```

也可以说：

```text
Semantic confirmation is useful as secondary evidence, but strict validation-margin confirmation can miss alarms and should not replace the primary notification path.
```

不能说：

```text
semantic-aware ATL is fully proven superior to CNN1D.
field-level 0.001 risk is certified.
semantic confirmation alone is safe as a notification gate.
```

## 7. K5 LOAO 已准备并 smoke

新增脚本：

- `scripts\106_make_semantic_loao_splits.py`
- `scripts\107_compare_semantic_loao.py`
- `scripts\run_semantic_multitask_atl_loao_smoke.cmd`
- `scripts\run_semantic_multitask_atl_loao_full.cmd`

已运行 smoke：

```cmd
cmd /c scripts\run_semantic_multitask_atl_loao_smoke.cmd
```

smoke 结论：

- LOAO split 生成正常。
- event-only 与 semantic-aux 两条训练/评估链路正常。
- LOAO 汇总脚本正常。
- smoke 是短训练，只验证流程，不用于性能结论。

## 8. 下一步

下一步应执行完整 LOAO：

```cmd
cmd /c scripts\run_semantic_multitask_atl_loao_full.cmd
```

LOAO full 将逐一 hold out 13 个 alarm，每轮 test 包含：

- 1 个 held-out alarm
- 40 个 safe events

它将回答：

1. event-only 是否能覆盖全部 13 个 held-out alarm？
2. semantic-aux 是否能保持 13/13 alarm recall？
3. semantic-aux 是否继续降低 safe false alarm？
4. semantic-confirmation 是否仍然漏 alarm？
5. 哪些 alarm 是真正的 hard alarm cases？

如果 LOAO full 仍支持 semantic-aux 稳定高召回且误报不升高，才适合把 semantic-aux 作为论文主结果之一；否则应把它放在解释性/融合辅助贡献中。
