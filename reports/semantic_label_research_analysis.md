# 弱语义标签与 Gold Set 后续研究分析

## 当前完成情况

这里的 `gold set` 特指 beam/span 级语义 gold set，不是 `alarm/safe` 事件级标签。事件级 `alarm/safe` 标签已经由文件夹人工分类确定，并已用于既有监督训练和评估。

| 项目 | 结果 |
| --- | --- |
| keyframe events | 213 |
| keyframe event classes | {'alarm': 13, 'safe': 200} |
| selection modes | {'normalized_progress': 213} |
| keyframes | 1065 |
| beams per keyframe | 720 |
| pseudo label rows | 766800 |
| gold-label events | {'alarm': 13, 'safe': 50} |
| gold-label tasks | 315 |
| gold-label task classes | {'alarm': 65, 'safe': 250} |
| completed semantic gold tasks | 0 |
| validation status | coverage/confidence only |

由于 `atl_heights_v2.csv` 仍未恢复有效物理高度，当前 keyframe 全部来自 normalized progress 0/25/50/75/100% fallback，而不是 0/300/500/650/800 mm 高度点。

## 弱语义标签分布

| Label | Count | Coverage | Mean confidence | High-confidence count |
| --- | --- | --- | --- | --- |
| container | 293691 | 0.383 | 0.620 | 0 |
| chassis | 170131 | 0.222 | 0.550 | 0 |
| wheel | 1004 | 0.001 | 0.633 | 0 |
| ground | 138392 | 0.180 | 0.480 | 0 |
| gap | 9651 | 0.013 | 0.890 | 8443 |
| noise | 28544 | 0.037 | 0.950 | 28544 |
| unknown | 125387 | 0.164 | 0.350 | 0 |

## 研究含义

弱语义标签可以用于解释性可视化、gold 任务优先级排序、failure case 分析，以及带明确 provenance 的弱语义实验。当前最可靠的弱标签是 `gap/noise`；`container/chassis/ground/wheel` 仍需人工 gold 验证。

暂时不能支持的强结论包括：人工语义分割已完成、container/chassis/wheel/ground 标签已准确验证、semantic-motion 的效果已经由 gold 语义证据证明。

## 后续顺序

1. 完成 `labels/gold_label_tasks.jsonl` 中的最小语义 gold 子集。
2. 重跑 `scripts/66_validate_pseudo_labels.py` 获得 pseudo-vs-gold 准确率。
3. 在 fixed-keyframe 数据上做 CNN/semantic-motion 控制实验，检验是否仍能超过长度泄漏基线。
4. 若语义 gold 准确率不足，只保留 gap/noise 或高置信伪标签作为解释证据。

当前 full run anchor: `acml_full_20260626_102640`
