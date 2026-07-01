# ATL LiDAR ACML 全量实验结果分析与后续研究备忘

- 生成时间：2026-06-26 13:57:02 +08:00
- 工作目录：`<REPO_ROOT>`
- 当前有效 full run：`acml_full_20260626_102640`
- 核心依据：`logs/full_20260626_102640/RUN_STATUS.json`、`reports/tables/*.csv`、`runs/acml_full_20260626_102640_*_seed*/predictions.csv`
- 配套报告：`reports/result_analysis_acml_full_20260626_102640.md`、`reports/framework_comparison_acml_full_20260626_102640.md`

## 0. 结论摘要

当前全量实验已经形成可复核的主结果：213 个 ATL 事件完成预处理，seed0 到 seed4 五个事件级划分均已训练和评估，Rule baseline、Classical RF、ATL-only 深度模型、FROG SSL 迁移模型、以及 Ours semantic-motion 均已进入统一 Table 2 汇总。

最重要的研究结论是：`Ours semantic-motion` 是一个有竞争力的框架，但在当前 full-data 设置下不能声称全面优于现有最强方法。按五个 seed 的平均 balanced accuracy 排名，最强方法仍是 `ATL CNN1D`，其 balanced accuracy 为 0.895，AUPRC 为 0.947；`Ours semantic-motion` 的 balanced accuracy 为 0.892，AUPRC 为 0.918。二者差距很小，但方向上并未支持“新框架全面更优”的强结论。

可以支持的表述是：semantic-motion 框架在 alarm recall 上达到 `ATL CNN1D` 的同等均值 0.800，并且 recall 标准差更低；同时它明显优于 Rule baseline、Classical RF、ATL TCN、ATL Transformer 和当前 FROG SSL 迁移变体的平均 balanced accuracy。它更适合作为“具有语义和运动一致性解释能力的竞争性扩展”，而不是目前版本中的绝对 SOTA。

仍需补齐的关键研究证据包括：few-shot alarm5 训练、消融实验、鲁棒性实验、阈值校准、检测高度延迟、人工语义标签、FP16 或可运行 INT8 benchmark、以及 fig1/fig2/fig6/fig7 等论文图件。

## 1. 当前产物可信度审计

| 项目 | 当前状态 |
| --- | --- |
| full run prefix | `acml_full_20260626_102640` |
| RUN_STATUS | `complete` |
| completed stages | 12 个阶段全部完成 |
| Table 2 rows | 45 行，9 个方法族，每族 5 个 seed |
| Bootstrap CI rows | 45 行 |
| Deployment rows | 105 行 |
| 有效主结果报告 | `reports/result_analysis_acml_full_20260626_102640.md` |
| 框架比较报告 | `reports/framework_comparison_acml_full_20260626_102640.md` |

注意：早期的 `acml_full_20260626_084455` 是一次全流程演练，当时 `processed/atl_index.csv` 仍只有 smoke 规模数据，不能作为最终 ACML 证据。后续研究应统一使用 `acml_full_20260626_102640`。

## 2. 数据与划分分析

| 数据项 | 数值 |
| --- | --- |
| ATL manifest events | 213 |
| ATL processed events | 213 |
| ATL processing coverage | 100.0% |
| ATL alarm events | 13 |
| ATL safe events | 200 |
| ATL alarm frames | 7579 |
| ATL safe frames | 12836 |
| Mean frames per alarm event | 583.000 |
| Mean frames per safe event | 64.180 |
| ATL parse errors | 0 |
| Decoded height rows | 20415 |
| Decoded height range | 2600 到 2600 mm，唯一值为 1 |
| FROG indexed scans | 170484 |
| Manual label tasks | 1065 条，当前 0 条完成 |

五个 seed 的划分结构一致：

| Seed | Train alarm/safe | Val alarm/safe | Test alarm/safe | Duplicate event_id |
| --- | --- | --- | --- | --- |
| seed0 | 7/120 | 3/40 | 3/40 | 0 |
| seed1 | 7/120 | 3/40 | 3/40 | 0 |
| seed2 | 7/120 | 3/40 | 3/40 | 0 |
| seed3 | 7/120 | 3/40 | 3/40 | 0 |
| seed4 | 7/120 | 3/40 | 3/40 | 0 |

这里最大的统计风险是 alarm test event 数量非常少。每个 seed 的 test 集只有 3 个 alarm 事件，因此 alarm recall 的一个错误就会产生约 0.333 的跳变。这也是 bootstrap CI 很宽的主要原因。当前结果适合做阶段性研究判断，但在论文中需要明确写出小样本 alarm 事件带来的不确定性。

## 3. 指标解释与优先级

本任务是安全相关检测任务，建议按照以下优先级解释结果：

| 优先级 | 指标 | 解释 |
| --- | --- | --- |
| 1 | Alarm recall | 对危险事件的召回能力，漏报风险最关键 |
| 2 | Safe false alarm rate | 对安全事件误报为 alarm 的比例，影响现场可用性 |
| 3 | Balanced accuracy | 同时考虑 alarm recall 和 safe specificity，适合类别极不均衡 |
| 4 | AUPRC | 在 alarm 稀少时比 AUROC 更贴近正类检测质量 |
| 5 | F1 | 反映当前阈值下 precision 与 recall 的折中 |
| 6 | Detection height latency | 当前不可用，因为 height 解码为常数 |

AUROC 在本实验中只能作为排序能力的辅助指标。Rule baseline 的 AUROC 不低，但当前固定阈值下 alarm recall 为 0，说明排序信号和实际 operating point 之间存在断裂。后续研究中应优先做阈值校准和 operating curve，而不是只比较 AUROC。

## 4. 主结果总览

| Method family | Rows | Alarm recall mean +/- std | False alarm mean +/- std | Balanced accuracy mean +/- std | F1 mean | AUROC mean | AUPRC mean |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Rule baseline | 5 | 0.000 +/- 0.000 | 0.000 +/- 0.000 | 0.500 +/- 0.000 | 0.000 | 0.917 | 0.495 |
| Classical RF | 5 | 0.533 +/- 0.298 | 0.005 +/- 0.011 | 0.764 +/- 0.148 | 0.613 | 0.980 | 0.812 |
| ATL CNN1D | 5 | 0.800 +/- 0.298 | 0.010 +/- 0.022 | 0.895 +/- 0.145 | 0.810 | 0.993 | 0.947 |
| ATL TCN | 5 | 0.733 +/- 0.279 | 0.020 +/- 0.027 | 0.857 +/- 0.128 | 0.720 | 0.992 | 0.918 |
| ATL Transformer | 5 | 0.667 +/- 0.333 | 0.015 +/- 0.022 | 0.826 +/- 0.164 | 0.690 | 0.985 | 0.869 |
| FROG SSL + CNN1D | 5 | 0.667 +/- 0.333 | 0.010 +/- 0.022 | 0.828 +/- 0.161 | 0.710 | 0.995 | 0.944 |
| FROG SSL + TCN | 5 | 0.667 +/- 0.408 | 0.025 +/- 0.025 | 0.821 +/- 0.197 | 0.596 | 0.988 | 0.919 |
| FROG SSL + Transformer | 5 | 0.667 +/- 0.408 | 0.020 +/- 0.027 | 0.823 +/- 0.199 | 0.624 | 0.973 | 0.773 |
| Ours semantic-motion | 5 | 0.800 +/- 0.183 | 0.015 +/- 0.022 | 0.892 +/- 0.081 | 0.801 | 0.992 | 0.918 |

按 balanced accuracy 排名：

| Rank | Method family | Balanced accuracy | Alarm recall | False alarm rate | AUPRC |
| --- | --- | --- | --- | --- | --- |
| 1 | ATL CNN1D | 0.895 | 0.800 | 0.010 | 0.947 |
| 2 | Ours semantic-motion | 0.892 | 0.800 | 0.015 | 0.918 |
| 3 | ATL TCN | 0.857 | 0.733 | 0.020 | 0.918 |
| 4 | FROG SSL + CNN1D | 0.828 | 0.667 | 0.010 | 0.944 |
| 5 | ATL Transformer | 0.826 | 0.667 | 0.015 | 0.869 |
| 6 | FROG SSL + Transformer | 0.823 | 0.667 | 0.020 | 0.773 |
| 7 | FROG SSL + TCN | 0.821 | 0.667 | 0.025 | 0.919 |
| 8 | Classical RF | 0.764 | 0.533 | 0.005 | 0.812 |
| 9 | Rule baseline | 0.500 | 0.000 | 0.000 | 0.495 |

## 5. 新框架是否优于现有方法

实验指导方案关注新框架是否优于现有方法。当前证据需要分层回答：

| 比较对象 | 当前结论 |
| --- | --- |
| Rule baseline | Ours 明显更好，alarm recall 和 balanced accuracy 均显著更高 |
| Classical RF | Ours 更好，但 Classical RF 的 false alarm 更低，需要在安全召回优先的前提下解释 |
| ATL TCN | Ours 平均 balanced accuracy 更高，alarm recall 更高，false alarm 更低 |
| ATL Transformer | Ours 平均 balanced accuracy 更高，alarm recall 更高 |
| FROG SSL variants | Ours 平均 balanced accuracy 更高，当前不支持 FROG SSL 带来稳定收益 |
| ATL CNN1D | Ours 没有超过，二者 alarm recall 均为 0.800，但 ATL CNN1D 的 balanced accuracy 和 AUPRC 更高 |

与 `ATL CNN1D` 的配对 seed 差异最关键：

| 指标 | Ours minus ATL CNN1D |
| --- | --- |
| Alarm recall delta | 0.000 |
| False alarm delta | +0.005 |
| Balanced accuracy delta | -0.003 |
| AUPRC delta | -0.029 |
| Ours better BA seeds | 1/5 |

因此，当前不能写“semantic-motion framework outperforms all baselines”。更稳妥的论文表述是：

> The semantic-motion model is competitive and provides weak semantic/motion-consistency evidence, but the strongest ATL-only CNN1D remains marginally better in mean balanced accuracy and AUPRC under the current full-data evaluation. We therefore position the semantic-motion branch as an interpretable and competitive extension rather than a uniformly superior detector.

中文解释为：semantic-motion 是一个有希望的可解释扩展，但目前还不是全局最优主干。后续若要支撑“新框架优于现有方法”，必须通过 few-shot、消融、阈值校准、或更多 alarm 样本证明它在特定低标注或可解释条件下具有优势。

## 6. Ours 与 ATL CNN1D 的 per-seed 细看

| Method | Seed | Alarm recall | False alarm | Balanced accuracy | F1 | AUROC | AUPRC |
| --- | --- | --- | --- | --- | --- | --- | --- |
| ATL CNN1D | 0 | 1.000 | 0.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| ATL CNN1D | 1 | 0.667 | 0.000 | 0.833 | 0.800 | 1.000 | 1.000 |
| ATL CNN1D | 2 | 1.000 | 0.050 | 0.975 | 0.750 | 0.983 | 0.867 |
| ATL CNN1D | 3 | 0.333 | 0.000 | 0.667 | 0.500 | 0.983 | 0.867 |
| ATL CNN1D | 4 | 1.000 | 0.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| Ours semantic-motion | 0 | 0.667 | 0.000 | 0.833 | 0.800 | 0.983 | 0.867 |
| Ours semantic-motion | 1 | 0.667 | 0.000 | 0.833 | 0.800 | 1.000 | 1.000 |
| Ours semantic-motion | 2 | 1.000 | 0.050 | 0.975 | 0.750 | 0.992 | 0.917 |
| Ours semantic-motion | 3 | 1.000 | 0.025 | 0.988 | 0.857 | 0.983 | 0.806 |
| Ours semantic-motion | 4 | 0.667 | 0.000 | 0.833 | 0.800 | 1.000 | 1.000 |

这个表提示两个方向：

1. `ATL CNN1D` 在 seed0 和 seed4 表现非常强，拉高了均值。
2. `Ours semantic-motion` 在 seed3 明显优于 `ATL CNN1D`，说明它可能对某些划分有稳健性优势。
3. Ours 的 recall std 为 0.183，低于 ATL CNN1D 的 0.298，可以作为“稳定性线索”，但不能夸大为显著优势。

## 7. Bootstrap CI 解释

当前 `reports/tables/table2_bootstrap_ci.csv` 对 45 个方法 seed 行都做了 stratified event-level bootstrap。bootstrap 的重点是阈值安全指标：alarm recall、safe false alarm rate、balanced accuracy 和 F1。AUROC/AUPRC 目前保留为点估计。

CI 宽的原因不是脚本不稳定，而是每个 test split 只有 3 个 alarm 事件。比如当某个 seed 的 alarm recall 为 0.667 时，本质上是 3 个 alarm 中命中 2 个；bootstrap 重采样会很容易抽到更极端的组合。因此当前 CI 更适合用于提示不确定性，而不适合做严格显著性结论。

建议后续分析中同时报告：

| 内容 | 理由 |
| --- | --- |
| mean +/- std across seeds | 反映 seed 稳定性 |
| stratified bootstrap CI per seed | 反映小 test set 下的事件级不确定性 |
| paired seed delta | 比单独均值更适合比较同一划分上的方法差异 |
| operating curve | 判断不同阈值下 recall 和 false alarm 的折中 |

## 8. FROG SSL 迁移结果

当前 FROG SSL 迁移没有显示稳定的全量收益：

| 对比 | 观察 |
| --- | --- |
| FROG SSL + CNN1D vs ATL CNN1D | BA 0.828 vs 0.895，AUPRC 0.944 vs 0.947 |
| FROG SSL + TCN vs ATL TCN | BA 0.821 vs 0.857 |
| FROG SSL + Transformer vs ATL Transformer | BA 0.823 vs 0.826 |

这说明 FROG SSL 预训练在当前 full-data setting 下不是明显增益项。它仍可能在 few-shot 条件下有价值，因为预训练通常更容易在低标签场景中体现优势。因此后续应优先跑 alarm5 few-shot，而不是直接放弃 FROG SSL。

推荐研究问题：

1. 当每个 seed 只使用 5 个 alarm 训练样本时，FROG SSL 是否提升 alarm recall？
2. FROG SSL 是否减少 seed 间方差？
3. FROG SSL 是否只对某个 backbone 有效，例如 CNN1D 有效但 Transformer 无效？

## 9. 部署与边缘推理结果

`reports/tables/table5_deployment.csv` 当前有 105 行：35 个深度模型目录，每个模型对应 PyTorch FP32、ONNX FP32、ONNX INT8 PTQ 三类产物或尝试。

| Precision | Median p50 latency ms | Median p95 latency ms | Median model size MB |
| --- | --- | --- | --- |
| PyTorch FP32 | 71.882 | 86.980 | 2.461 |
| ONNX FP32 | 26.156 | 37.544 | 0.840 |
| ONNX INT8 PTQ | 不可用 | 不可用 | 0.266 |

部署结论：

1. ONNX FP32 有明确收益，median p50 从 71.882 ms 降到 26.156 ms，约 2.75 倍加速。
2. ONNX FP32 的模型体积也明显下降，median size 从 2.461 MB 到 0.840 MB。
3. INT8 PTQ 产物已经生成，体积更小，median size 约 0.266 MB。
4. 当前 ONNX Runtime CPUExecutionProvider 无法执行 INT8 ConvInteger 节点，因此 INT8 latency 不能作为有效结果。

INT8 的问题不是训练失败，而是运行时后端支持问题。后续可以尝试 QLinearConv 格式、不同 ONNX Runtime 版本、OpenVINO、TensorRT、或 DirectML 后端。

## 10. 与实验指导文件的差距

| 模块 | 当前状态 | 后续动作 |
| --- | --- | --- |
| Table 1 dataset | 已生成 | 可用于论文数据描述 |
| Table 2 main results | 已完成 45 行 per-seed 汇总 | 需要加入更严格的统计解释 |
| Table 3 few-shot | 仍是 placeholder | 运行 alarm5 few-shot 训练 |
| Table 4 ablation | 仍是 placeholder | 对 semantic、motion、pretrain、temporal 分支做消融 |
| Table 5 deployment | 已有 PyTorch/ONNX/INT8 artifact 结果 | 修复 INT8 runtime 或补充 FP16 |
| Table 6 robustness | 仍是 placeholder | 加噪声、dropout、缺帧、扰动实验 |
| Detection height latency | 当前为空 | 审计 height/hoist_counter 解码 |
| Semantic evidence | 当前弱证据 | 完成人工标签或语义规则标注 |
| Figures | fig3/fig4/fig5/fig8 已有 | 补 fig1/fig2/fig6/fig7 |

当前最影响论文主张的是 Table 3 和 Table 4。若 few-shot 和消融结果支持 semantic-motion，则即使 full-data 下 ATL CNN1D 略强，仍可把论文贡献转向“低标注稳定性”和“机制解释性”。

## 11. 风险与限制

### 11.1 样本量风险

总 alarm 事件只有 13 个，每个 test split 只有 3 个 alarm。任何模型的 recall 都会受到单个事件的强烈影响。建议在论文中避免过度强调小数点后三位差异。

### 11.2 阈值风险

Rule baseline 的 AUROC 不低，但固定阈值下 recall 为 0。这说明只报告单一阈值可能掩盖模型排序能力。所有方法都应补充 operating curve，尤其是 alarm recall vs false alarm rate 曲线。

### 11.3 高度解码风险

`processed/atl_heights.csv` 中 `hoist_height_mm` 为常数 2600，导致 detection height latency 无法解释。必须检查原始字段含义、字节序、缩放因子、或是否需要从 hoist_counter 反推高度。

### 11.4 语义证据风险

当前 manual label tasks 为 1065 条，但 0 条完成。semantic-motion 中的 semantic evidence 仍属于弱语义或规则辅助证据，不能写成已经由人工语义标注验证。

### 11.5 INT8 benchmark 风险

INT8 artifacts 存在，但 benchmark unsupported。论文部署表中不能把 INT8 latency 填成有效提升，只能报告 artifact size 或说明当前 runtime 不支持。

## 12. 后续研究优先级

### Priority A：立即补强论文主张

1. 运行 few-shot alarm5 实验，重点看 Ours 和 FROG SSL 在低标签下是否优于 ATL CNN1D。
2. 运行 semantic-motion 消融：去掉 semantic、去掉 motion、去掉二者融合、只保留 CNN backbone。
3. 生成 paired seed delta 表和 operating curve，用于支撑阈值层面的安全分析。
4. 检查 height decoder，让 detection height latency 成为可解释指标。

### Priority B：补强方法可信度

1. 完成人工语义标签的一小批 gold set，优先覆盖 alarm 事件和 hard negatives。
2. 增加 robustness：缺帧、噪声、点云稀疏化、距离扰动。
3. 对 Classical RF 进行阈值扫描，避免 baseline 被固定阈值低估或高估。
4. 对 ATL CNN1D 和 Ours 做同一阈值策略比较，例如固定 recall 或固定 false alarm。

### Priority C：补齐论文工程产物

1. 补 fig1、fig2、fig6、fig7。
2. 修复 INT8 backend，或补充 FP16 benchmark。
3. 输出最终 LaTeX 表格和统一图件样式。
4. 将研究结论同步到 `reports/acml_summary.md` 和论文草稿。

## 13. 推荐论文表述边界

可以写：

- Ours semantic-motion reaches competitive alarm recall with lower recall variance than ATL CNN1D.
- Ours outperforms rule-based, classical RF, ATL TCN, ATL Transformer, and FROG-transfer variants by mean balanced accuracy.
- ONNX FP32 provides a clear deployment benefit, reducing median p50 latency from 71.882 ms to 26.156 ms.
- FROG SSL transfer does not show a stable full-data improvement in the current run.

暂时不要写：

- Ours is the best method overall.
- Semantic-motion significantly outperforms ATL CNN1D.
- INT8 quantization improves latency.
- Detection height latency validates early alarm capability.
- Semantic evidence has been manually verified.

更稳妥的主线是：

> 当前 full-data 主结果显示，简单 ATL CNN1D 仍是最强平均性能基线；semantic-motion 与其非常接近，并在稳定性、解释性和部分 seed 上显示优势。下一步需要通过 few-shot、消融和语义标签验证，把贡献从“绝对性能第一”转向“低标注、可解释、稳定的安全检测框架”。

## 14. 可复现实验入口

当前已完成的 baseline 聚合和 bootstrap CI：

```cmd
conda run -n atl_lidar --no-capture-output python -u scripts\43_baseline_bootstrap_ci.py --config configs\paths.yaml --run-prefix acml_full_20260626_102640 --bootstrap 1000
```

重新生成主表：

```cmd
conda run -n atl_lidar --no-capture-output python -u scripts\41_make_acml_tables.py --paths configs\paths.yaml --run-root runs --out reports\tables --run-prefix acml_full_20260626_102640
```

重新生成图件：

```cmd
conda run -n atl_lidar --no-capture-output python -u scripts\42_make_acml_figures.py --paths configs\paths.yaml --run-root runs --out paper\figures --run-prefix acml_full_20260626_102640
```

全量脚本入口：

```cmd
cmd /c scripts\run_acml_full.cmd
```

从 benchmark 阶段恢复：

```cmd
cmd /c scripts\run_acml_full_resume.cmd --start-at benchmark
```

## 15. 文件索引

| 文件 | 用途 |
| --- | --- |
| `reports/tables/table1_dataset.csv` | 数据集统计 |
| `reports/tables/table2_main_results.csv` | 主结果表，已含 45 行 per-seed 结果 |
| `reports/tables/table2_bootstrap_ci.csv` | bootstrap CI 详细结果 |
| `reports/tables/table5_deployment.csv` | 部署 benchmark 结果 |
| `reports/framework_comparison_acml_full_20260626_102640.md` | 新框架与现有方法比较 |
| `reports/result_analysis_acml_full_20260626_102640.md` | 全量产物审计和结果分析 |
| `reports/research_result_analysis_acml_full_20260626_102640.md` | 本研究备忘录 |
| `reports/research_result_analysis_latest.md` | 本研究备忘录的稳定入口 |

## 16. 下一步建议

最建议的下一步是运行 few-shot alarm5。原因是当前 full-data 下 Ours 没有超过 ATL CNN1D，如果 few-shot 能证明 semantic-motion 或 FROG SSL 在低标签条件下更稳，论文主张会更自然。第二优先级是消融实验，它可以回答 semantic-motion 的性能是否真的来自语义和运动模块，而不是普通 CNN backbone 的偶然波动。
