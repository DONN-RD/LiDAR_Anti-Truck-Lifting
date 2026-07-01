# 标注层级纠偏与实验偏差审计

## 结论摘要

用户判断是正确的：本项目的事件级 `alarm/safe` 类别已经由人工按文件夹完成标注，并且既有全量训练、划分和主表评估使用的正是这套事件级标签。之前报告里 `gold labels=0` 的含义不是缺少 `alarm/safe` 分类标签，而是缺少 `container/chassis/wheel/ground/gap/noise/unknown` 这些 beam/span 级语义人工金标准。

因此，既有主实验不存在“分类标签缺失导致训练目标错误”的偏差；需要纠正的是报告术语和语义证据边界。真正需要严肃处理的实验偏差是事件长度泄漏、物理高度未解析、语义伪标签尚未人工验证，以及每个 seed 测试集中 alarm 事件数只有 3 个带来的高方差。

## 标注层级

| 层级 | 当前状态 | 用途 | 是否已人工确定 |
| --- | --- | --- | --- |
| 事件级类别 | `alarm` / `safe` | 监督训练、划分、主指标评估 | 是，来自 `data/port_atl/anonymized_events/alarm` 与 `safe` 文件夹 |
| 语义 beam/span | `container/chassis/wheel/ground/gap/noise/unknown` | 解释性、弱语义分支、gold 子集验证 | 否，当前为伪标签与待标注任务 |

## 数据与 keyframe 覆盖

| 项目 | 结果 |
| --- | --- |
| processed/atl_index.csv 事件数 | 213 |
| 事件级类别计数 | {'alarm': 13, 'safe': 200} |
| processed/atl_keyframe_index.csv 事件数 | 213 |
| keyframe 类别计数 | {'alarm': 13, 'safe': 200} |
| selection_mode | {'normalized_progress': 213} |
| 理论 keyframes | 1065 |
| unique source frames | 1041 |
| 重复 keyframe 事件数 | 6 |

重复 keyframe 来自 6 个只有 1 帧的 safe 事件，5 个 normalized progress 采样点会映射到同一帧。这不是事件缺失，但在后续 fixed-keyframe 训练中应记录为低信息量样本。

## 全量 J3 语义伪标签结果

| 项目 | 结果 |
| --- | --- |
| pseudo label rows | 766800 |
| 事件覆盖 | 213 |
| 每事件 keyframes | 5 |
| 高置信伪标签总数 | 36987 |
| gold-label 任务数 | 315 |
| gold-label 事件构成 | {'alarm': 13, 'safe': 50} |
| gold-label 任务构成 | {'alarm': 65, 'safe': 250} |
| 已完成语义 gold 任务 | 0 |

| Label | Count | Coverage | Mean confidence | High confidence | Gold matched |
| --- | --- | --- | --- | --- | --- |
| container | 293691 | 0.383 | 0.620 | 0 | 0 |
| chassis | 170131 | 0.222 | 0.550 | 0 | 0 |
| wheel | 1004 | 0.001 | 0.633 | 0 | 0 |
| ground | 138392 | 0.180 | 0.480 | 0 | 0 |
| gap | 9651 | 0.013 | 0.890 | 8443 | 0 |
| noise | 28544 | 0.037 | 0.950 | 28544 | 0 |
| unknown | 125387 | 0.164 | 0.350 | 0 | 0 |

当前可较放心使用的是 `gap/noise` 这类基于无效距离和局部突变的弱标签；`container/chassis/ground/wheel` 仍主要依赖 beam 位置和平滑性启发式，必须写成弱语义证据，不能写成人工语义分割结果。

## 既有主实验是否被本次纠偏推翻

没有被推翻。主表的二分类训练目标是事件级 `alarm/safe`，这套标签已经存在且统计一致。纠偏后的解释是：主表能支持事件级 ATL 检测比较，但不能单独支持“语义分割已经人工验证”或“semantic-motion 的提升来自可靠语义标签”的强结论。

| 方法 | Alarm recall | Safe FAR | BA | AUPRC |
| --- | --- | --- | --- | --- |
| cnn1d | 0.800 | 0.010 | 0.895 | 0.947 |
| ours_sem_motion | 0.800 | 0.015 | 0.892 | 0.918 |
| cnn_tcn | 0.733 | 0.020 | 0.857 | 0.918 |
| cnn_transformer | 0.667 | 0.015 | 0.826 | 0.869 |
| frog_ssl_cnn1d | 0.667 | 0.010 | 0.828 | 0.944 |
| Classical RF | 0.533 | 0.005 | 0.764 | 0.812 |
| Rule baseline | 0.000 | 0.000 | 0.500 | 0.495 |

当前 full 结果仍显示 `cnn1d` 是最强均值 BA/AUPRC 基线，`ours_sem_motion` 与其非常接近但没有超过它。因此不能声称新框架在全量主表上优于所有现有方法；更稳妥的主张是新框架在事件级检测上有竞争力，并提供了后续安全融合、可解释性和固定 keyframe 控制实验的研究路径。

## 真正需要纠正的偏差

| 偏差来源 | 证据 | 处理方式 |
| --- | --- | --- |
| 事件长度泄漏 | metadata-only/frames-only 分类器接近强模型表现 | 用 fixed-keyframe 数据重新训练和评估 |
| 高度字段未恢复 | 当前高度仍用 normalized progress fallback | 等待人工或厂商校准，检测高度延迟暂不声明 |
| 语义 gold 缺失 | 315 个 beam/span 任务已导出但 0 个完成 | 人工完成子集后重跑 pseudo-vs-gold 质量评估 |
| 小样本 alarm 测试 | 每 seed test 只有 3 个 alarm | 报告 bootstrap/exact bounds，并增加 leave-one-alarm-out 审计 |

| 长度泄漏模型 | Alarm recall | Safe FAR | BA | AUPRC |
| --- | --- | --- | --- | --- |
| frames_only | 0.867 | 0.070 | 0.898 | 0.697 |
| length_metadata | 0.733 | 0.070 | 0.832 | 0.627 |

## 后续研究步骤

1. 在 `labels/gold_label_tasks.jsonl` 中完成最小语义 gold 子集，优先所有 alarm keyframes 与 hard-safe keyframes 的 gap/container/chassis/unknown 边界。
2. 重跑 `scripts/66_validate_pseudo_labels.py`，得到 pseudo-vs-gold 语义准确率；若准确率不足，只保留 gap/noise 或高置信标签用于解释。
3. 基于 `processed/atl_keyframe_tensors` 做 fixed-keyframe 训练/评估，检验 CNN1D 与 semantic-motion 在控制事件长度后是否仍优于长度泄漏基线。
4. 继续 J5 full 5-seed 安全融合，但报告为开发集/测试集上的 operating point，不把当前数据写成千分之一现场风险认证。
5. 更新 data card 与 paper claim checklist，把 `alarm/safe 标签已人工确定` 和 `语义 gold 标签未完成` 分开列出。

## 相关产物

- 项目根目录: `<REPO_ROOT>`
- `processed/atl_keyframe_index.csv`
- `labels/pseudo_labels.jsonl`
- `labels/gold_label_tasks.jsonl`
- `reports/pseudo_label_quality.md`
- `reports/gold_label_task_summary.md`
- `reports/event_length_leakage_audit.md`
- full run: `acml_full_20260626_102640`
