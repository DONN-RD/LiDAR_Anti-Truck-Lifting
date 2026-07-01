# ACML Reviewer V8 图表解释、结果分析与数据核对记录

日期：2026-06-30

本文档用于固化当前 v8 版本所有生成图表的解释、结果分析、可用结论、审稿风险和本地数据核对结果。图由 `scripts/134_make_acml_reviewer_figures_v8.py` 在 `atl_lidar` 虚拟环境中用 Python 后端生成。图像输出位于 `paper/figures/acml_reviewer_v8`，图像源数据位于 `paper/figures/acml_reviewer_v8/source_data`，表格位于 `paper/tables/acml_reviewer_v8`。

## 1. 总体图表逻辑

当前 v8 图表包围绕一个核心论点组织：saliency-guided event representation 是恢复困难告警事件的主要证据；系统几何图、LOAO 主证据、消融控制、压力测试、部署策略和语义支撑共同限定这个结论的适用范围。

建议阅读顺序如下：

1. Fig. 1 先说明单线 LiDAR 的物理场景、数据规模，以及为什么 P0 hard alarm 是后续分析的核心困难样本。
2. Fig. 2 给出主要 LOAO 证据，说明 saliency-guided event representation 为什么是最关键的表示方式。
3. Fig. 3 用表示消融、语义控制和 dropout stress map 检查主结果是否稳健、是否存在替代解释。
4. Fig. 4 将模型分数转化为策略层面的 notify/stop 操作点，并给出 hard-negative 和部署运行时边界。
5. Fig. S1 用人工确认的 beam-level 语义标注支撑“事件信号具有物理可解释结构”，同时暴露 gap 等小类别仍然困难。

需要特别注意：这些图支持的是 development-stage 的稀有事件证据链，而不是已经认证的安全系统。正文中应突出 saliency-guided event representation 的正面结果，同时要保留对 hard negatives、dropout sensitivity、semantic gap weakness 和 deployment boundary 的限定。

## 2. 本地数据核对摘要

已对当前生成图表与本地表格/source data 做核对：

- Fig. 1b 与 `reports/tables/table1_dataset_updated.csv` 一致：alarm events = 13，safe events = 200，FROG source frames = 170,484。
- Fig. 1c 与 `reports/tables/table_k12_p0_keyframe_indices.csv` 一致。P0 hard alarm 中，saliency-guided event 的选择帧为 `56;223;318;472;726;927;1069;1105`，fixed progress 的选择帧为 `0;309;618;928;1237`。
- 本地 label task 的高度集合为 `[0, 300, 500, 650, 800]`。Fig. 1a 右上角仅展示 high-lift 子集 `500/650/800 mm`，不是完整高度集合。
- Fig. 4a 的四个 operating points 已从 `reports/tables/table6_k14_risk_operating_policy.csv` 重新计算核对：
  - Default threshold：safe false alarms = 3.46%，alarm recall = 100.00%。
  - Strict stop threshold：safe false alarms = 1.73%，alarm recall = 84.62%。
  - Layered notify：safe false alarms = 2.50%，alarm recall = 100.00%。
  - Layered stop：safe false alarms = 1.73%，alarm recall = 84.62%。
- Fig. 4a 中 strict stop 和 layered stop 的真实坐标非常接近/一致，图中做了轻微视觉避让；source data 中仍保留真实坐标。
- 所有主图均导出 SVG/PDF/PNG/TIFF，每个定量 panel 均有对应 source CSV。

## 3. Fig. 1：System Geometry, Data Scale, and Hard-Alarm Frame Evidence

图路径：`paper/figures/acml_reviewer_v8/fig_acml01_system_geometry_v8.*`

源数据：

- `fig_acml01b_dataset_scale_source.csv`
- `fig_acml01c_hard_alarm_frame_source.csv`
- `fig_acml01_summary_source.csv`

### 3.1 图的目的

Fig. 1 是入口图，负责建立问题背景。它回答三个问题：

1. 单线 LiDAR 在什么物理几何中采样。
2. 为什么 gap/lift 等几何线索与风险状态有关。
3. 为什么后续要关注 P0 hard alarm 以及 saliency-guided frame selection。

### 3.2 Panel a：单线 LiDAR 几何和事件证据

Panel a 是示意图，不是严格比例图。它展示单线 LiDAR 对 truck chassis 和 lifted container 的扫描关系。图中的核心语义为：

- `gap`：从车架/车厢顶面到箱体底面的垂直间隙。
- `lift`：从地面基线到箱体顶面的整体举升高度。
- `side distance / drift`：与扫描平面相关的水平偏移/漂移线索。
- `scan plane`：单线 LiDAR 的垂直扫描平面。

右上角小车 inset 展示 `500/650/800 mm` 三个 high-lift keyframe 示例。需要在 caption 或正文中明确：本地 label task 的完整高度集合是 `[0, 300, 500, 650, 800]`，图中只展示 high-lift 子集，用来说明安全/风险分离最相关的高举升场景。

右侧流程 `seed vote -> keyframes -> four-state policy` 表示从 seed alarm 到 keyframe evidence，再到策略状态的简化路径。它不应被解释为完整网络结构图。

### 3.3 Panel b：数据规模

Panel b 用 `log10(count + 1)` 展示数据规模：

- Rare alarm events：13。
- Safe events：200。
- Public FROG source frames：170,484。

这个 panel 的核心含义是稀有事件不平衡。目标告警事件只有 13 个，因此不能只用普通分类准确率来讲故事，必须强调 leave-one-alarm-out 和 hard alarm 恢复。

### 3.4 Panel c：困难告警事件的帧证据

Panel c 展示 P0 hard alarm 事件内的 frame selection。该事件包含 1,238 个 source frames：

- Fixed progress 选帧：`0;309;618;928;1237`。
- Saliency-guided event 选帧：`56;223;318;472;726;927;1069;1105`。

这说明 hard alarm 的证据并非均匀分布在整个事件中。saliency-guided event representation 不是任意增加 keyframes，而是将帧选择集中到更可能携带风险证据的位置。

### 3.5 可写入正文的结论

Fig. 1 支撑以下表述：单线 LiDAR 场景中的风险证据由 lift、gap 和 side drift 等几何线索共同构成；由于告警事件稀有且证据在长事件序列中稀疏分布，saliency-guided event representation 是比固定进度采样更合理的表示方式。

### 3.6 审稿风险

- 需要说明 panel a 是 schematic，不是按真实比例绘制。
- 需要说明 500/650/800 mm 是 high-lift subset，不是完整高度集合。
- 不要把右侧流程描述成完整模型架构，完整策略证据应放到 Fig. 4。

## 4. Fig. 2：Main LOAO Recovery Evidence

图路径：`paper/figures/acml_reviewer_v8/fig_acml02_main_evidence_v8.*`

源数据：

- `fig_acml02a_loao_matrix_source.csv`
- `fig_acml02b_hard_alarm_score_source.csv`
- `fig_acml02c_loao_recovery_count_source.csv`
- `fig_acml02d_full_recall_source.csv`

### 4.1 图的目的

Fig. 2 是主证据图。它回答：在 leave-one-alarm-out 评估中，哪种 event representation 最能恢复 held-out alarm，尤其是 P0 hard alarm？

### 4.2 Panel a：LOAO recovery matrix

Panel a 展示 13 个 held-out alarm events 和 5 种 representation 的恢复情况。蓝色表示 recovered，红色表示 missed。第一列 E01 被黑框标注，代表 P0 hard alarm。

恢复计数为：

- Fixed progress：10/13。
- Uniform progress：11/13。
- Top-saliency frames：10/13。
- Saliency-guided event：13/13。
- Local saliency context：10/13。

该 panel 的优势是直接展示哪些 fold 失败，而不只是展示总数。最重要的正面结果是 saliency-guided event 是唯一 13/13 恢复的表示。

### 4.3 Panel b：Hard-alarm score

Panel b 聚焦 P0 hard alarm，默认阈值为 0.5。P0 分数为：

- Fixed progress：0.437，missed。
- Uniform progress：0.338，missed。
- Top-saliency frames：0.301，missed。
- Saliency-guided event：0.911，recovered。
- Local saliency context：0.939，recovered。

该 panel 说明 P0 不是轻易能被恢复的样本。只有 saliency-aware 表示能明显超过默认阈值。但需要注意：local saliency context 虽然恢复 P0，在总体 LOAO 中只有 10/13，所以不能将其作为主方法优于 saliency-guided event 的证据。

### 4.4 Panel c：LOAO recovery count

Panel c 将 panel a 汇总为恢复数量。saliency-guided event 的 13/13 是最核心正面结果。Uniform progress 为 11/13，其余三个为 10/13。

该 panel 适合在正文中直接引用，因为它是审稿人最容易理解的主结果。

### 4.5 Panel d：Cost of full recall

Panel d 展示如果强行达到 100% alarm recall，各 representation 需要付出的 safe false alarm cost：

- Saliency-guided event：13/520，2.50%。
- Top-saliency frames：24/520，4.62%。
- Fixed progress：92/520，17.69%。
- Uniform progress：130/520，25.00%。
- Local saliency context：272/520，52.31%。

这说明 saliency-guided event 不只是能达到 full recall，而且达到 full recall 的 safe false alarm cost 最低。

### 4.6 可写入正文的结论

Fig. 2 支撑最强主张：saliency-guided event representation 在 LOAO 中恢复 13/13 个 held-out alarm，并且在 full recall 条件下只产生 13/520 safe false alarms，是所有比较表示中最有利的 recall-cost trade-off。

### 4.7 审稿风险

- 需要明确 LOAO 是 13 个 alarm events 的 leave-one-alarm-out。
- 需要说明 safe false alarms 的定义，即 safe events 被错误触发。
- 不要只强调 P0；P0 是 hard case，但核心证据是 13/13 的 LOAO 整体恢复。

## 5. Fig. 3：Representation Ablations, Semantic Controls, and Dropout Stress

图路径：`paper/figures/acml_reviewer_v8/fig_acml03_ablation_controls_v8.*`

源数据：

- `fig_acml03ab_representation_ablation_source.csv`
- `fig_acml03c_semantic_control_source.csv`
- `fig_acml03d_dropout_stress_map_source.csv`
- `fig_acml03_fewshot_source_available.csv`

### 5.1 图的目的

Fig. 3 是控制和限制图。它回答：主结果是否依赖 representation choice？语义辅助是否能解释结果？dropout stress 下模型是否暴露风险？

### 5.2 Panel a：Representation recall

Panel a 展示不同表示的 alarm recall：

- Saliency-guided event：100%。
- Uniform progress：84.62%。
- Fixed progress：76.92%。
- Top-saliency frames：76.92%。
- Local saliency context：76.92%。

正面结果是 saliency-guided event 唯一达到 100% alarm recall。

### 5.3 Panel b：False-alarm cost

Panel b 展示默认 operating point 下的 safe false event counts：

- Fixed progress：25/520。
- Uniform progress：17/520。
- Top-saliency frames：16/520。
- Saliency-guided event：18/520。
- Local saliency context：12/520。

这说明 saliency-guided event 并不是所有指标都最低。更准确的说法是：它以可接受的 false-alarm cost 换取了最强的 alarm recall 和 LOAO recovery。

### 5.4 Panel c：Semantic-control check

Panel c 比较 event-only 和 semantic auxiliary variants：

- Event labels only：13/13 recall，31/520 false alarms，P0 recovered。
- Human semantic aid：11/13 recall，18/520 false alarms，P0 missed。
- Shuffled semantic aid：12/13 recall，20/520 false alarms，P0 missed。

这组结果说明，在当前设置下加入语义辅助并没有增强事件级分类器。它应作为 negative/control evidence 使用，而不是作为语义分支成功的主结果。

### 5.5 Panel d：Dropout stress map

Panel d 显示在 recall-oriented threshold 下，beam dropout 和 frame dropout 对 recall `R` 与 false-alarm rate `F` 的影响。

关键点：

- 无 dropout：R = 100.0%，F = 2.5%。
- 0% beam dropout + 20% frame dropout：R = 41.0%，F = 1.0%。
- 5% beam dropout + 0% frame dropout：R = 79.5%，F = 31.4%。
- 10% beam dropout + 0% frame dropout：R = 89.7%，F = 58.5%。
- 20% beam dropout + 0% frame dropout：R = 94.9%，F = 80.6%。
- 20% beam dropout + 20% frame dropout：R = 82.1%，F = 69.4%。

这里的现象不是简单“dropout 越大 recall 越低”。Beam dropout 会显著推高 false alarm rate，而 frame dropout 会明显降低 recall。该 panel 应被解释为 stress-test limitation，而不是纯正面的 robustness 结果。

### 5.6 Few-shot source data

当前导出了 few-shot source data，但没有在 Fig. 3 版面中绘制。其内容为 saliency_k8 event-only TCN 在 5、7、10、12 shots 下的三 seed 结果。平均 recall 约在 0.60 到 0.67，且标准差较大。它更适合作为补充材料或后续单独图表，不建议在主文中作为强主张。

### 5.7 可写入正文的结论

Fig. 3 支撑“主结果具有 representation-specific 特征”，同时也给出限制：semantic auxiliary 没有带来稳定收益，dropout stress 暴露出部署敏感性。因此这张图的价值在于让结果更可信，而不是单纯堆叠正面指标。

### 5.8 审稿风险

- 不要把 dropout stress 说成全面鲁棒。
- 不要把 semantic auxiliary 说成提升性能，因为当前数据不支持。
- 如果正文提到 few-shot，必须说明它是 source-data level 的补充结果。

## 6. Fig. 4：Policy Operating Points, Hard-Negative Review, and Runtime Reporting

图路径：`paper/figures/acml_reviewer_v8/fig_acml04_policy_deployment_v8.*`

源数据：

- `fig_acml04a_policy_operating_points_source.csv`
- `fig_acml04b_policy_cost_source.csv`
- `fig_acml04c_hard_negative_source.csv`
- `fig_acml04d_deployment_source.csv`

### 6.1 图的目的

Fig. 4 将模型输出转化为策略层证据。它回答：如何在保持 high-recall notification 的同时减少严重 stop false positives？部署运行时和 hard-negative 边界是否支持有限的实际使用主张？

### 6.2 Panel a：Policy operating points

Panel a 的四个关键点为：

- Default threshold：safe false alarms = 3.46%，alarm recall = 100%。
- High-recall layered notify：safe false alarms = 2.50%，alarm recall = 100%。
- Strict stop：safe false alarms = 1.73%，alarm recall = 84.62%。
- Layered stop：safe false alarms = 1.73%，alarm recall = 84.62%。

Strict stop 和 layered stop 的真实坐标接近/一致，因此图中做了轻微视觉避让。正文和 caption 可以说明“points are visually separated where needed; source data retain true operating coordinates”。

### 6.3 Panel b：Policy false-event cost

Panel b 拆分 notify 和 stop 的 false-event counts：

- Default threshold：false notify = 18/520，false stop = 18/520。
- High-recall threshold：false notify = 13/520，false stop = 13/520。
- Layered policy：false notify = 13/520，false stop = 9/520。
- Strict stop threshold：false notify = 9/520，false stop = 9/520。

Layered policy 的优势是保留 13/13 notification recall，同时将 stop false events 降到 9/520。它适合支持“分层响应策略”，而不是单阈值硬停止。

### 6.4 Panel c：Hard-negative boundary

Panel c 排列 50 个最高分 safe hard negatives，并叠加 notify/stop thresholds。前几个 safe negative 的分数接近 1.0，说明 hard-negative boundary 确实存在。

该 panel 的审稿价值很高：它主动展示边界问题，避免论文只给正面指标。正文中可写成：hard negatives motivate layered policy rather than immediate stop at every high score。

### 6.5 Panel d：Runtime reporting

Panel d 报告部署 artifact 的延迟与状态：

- PyTorch FP32：p50 = 6.279 ms，p95 = 6.876 ms。
- ONNX FP32：p50 = 1.686 ms，p95 = 4.425 ms。
- ONNX FP16：unsupported，原因是缺少 `onnxconverter_common`。
- ONNX INT8 QLinear：p50 = 1.471 ms，p95 = 2.132 ms。

因此部署主张必须有边界：可以报告 ONNX FP32 和 INT8 的 latency/size；不能宣称 FP16 已成功部署或有加速。

### 6.6 可写入正文的结论

Fig. 4 支持策略层结论：layered notify/stop policy 可以保持 high-recall notification，同时降低 stop-level false positives；但 hard negatives 和不完整的 FP16 artifact 限定了部署主张。

### 6.7 审稿风险

- 需要说明 Fig. 4a 中部分点为视觉避让，真实坐标在 source data 中。
- 不要宣称 FP16 deployment。
- 不要隐藏 hard-negative 高分现象，应把它作为 layered policy 的动机。

## 7. Fig. S1：Supporting Semantic Beam Profile and Keyframe Stack

图路径：`paper/figures/acml_reviewer_v8/fig_acmlS01_semantic_support_v8.*`

源数据：

- `fig_acmlS01a_semantic_profile_source.csv`
- `fig_acmlS01b_keyframe_stack_source.csv`
- `fig_acmlS01c_gold_semantic_metrics_source.csv`
- `fig_acmlS01c_beam_head_metrics_source.csv`
- `fig_acmlS01c_boundary_quality_source.csv`

### 7.1 图的目的

Fig. S1 是支撑材料图。它展示人工确认的 beam-level semantic labels 如何对应 container、chassis、ground、gap 等物理结构，同时也展示 gap 等小类别在 beam-head prediction 中仍然很难。

### 7.2 Panel a：Human-confirmed semantic beam profile

Panel a 展示 P0 hard alarm 的一个人工确认 beam profile。横轴是 beam index，纵轴是 range，颜色表示 semantic label。该图说明单线 LiDAR 信号不是完全黑盒的数值序列，而是可以分解成 container/chassis/ground/gap 等物理结构片段。

该 panel 可用于支撑 Fig. 1 的物理图示，但不应替代主证据 Fig. 2。

### 7.3 Panel b：Keyframe stack view

Panel b 将五个 keyframes 以简化 3D stack 展示，使用 range/angle 近似转换为 scan coordinate，并按 semantic label 着色。

该 panel 是 qualitative support。它不是完整三维点云重建，也不是完整 semantic segmentation 系统结果。

### 7.4 Panel c：Semantic evidence quality

Panel c 对比 gold span IoU 和 beam-head F1：

- Container：gold IoU = 98.23%，beam-head F1 = 97.30%。
- Chassis：gold IoU = 98.14%，beam-head F1 = 95.67%。
- Ground：gold IoU = 98.39%，beam-head F1 = 95.28%。
- Gap：gold IoU = 97.72%，beam-head F1 = 13.02%。
- Unknown：gold IoU = 91.99%，beam-head F1 = 86.35%。

这个结果需要谨慎解释。大结构类别，如 container、chassis、ground，beam-head 表现较好；但 gap 的 beam-head F1 很低，说明 gap 是小型/过渡类别，直接预测很困难。不能将 Fig. S1 解读成所有语义类别都已经可靠解决。

Boundary audit 共有 315 个 task/keyframe rows，当前导出表中的 mean nearest-boundary error 为 0.0 beams。这表示当前 boundary audit 的边界位置一致，但它和 gap beam-head F1 不是同一个问题：边界对齐不代表 gap 类别分类已经可靠。

### 7.5 可写入正文或补充材料的结论

Fig. S1 支撑“事件信号具有可解释的物理语义结构”，但也限制了语义主张：major structural classes 较强，gap 等小类别仍是弱点。因此更适合放在 supporting material，而不是作为主图中的核心证据。

### 7.6 审稿风险

- 不要称 panel b 为完整 3D point-cloud semantic segmentation。
- 不要过度宣传 gap 语义，因为 beam-head F1 只有 13.02%。
- 如果正文提到语义支持，应强调它是 interpretability/supporting evidence，而不是主分类器提升的来源。

## 8. Table：Representation Evidence

表路径：`paper/tables/acml_reviewer_v8/table_acml_v8_representation_evidence.tex`

该表给出 representation evidence 的 manuscript-level 汇总：

| Representation | Alarm recall | False safe | Hard alarm |
| --- | --- | --- | --- |
| Fixed progress | 10/13 | 25/520 | missed |
| Uniform progress | 11/13 | 17/520 | missed |
| Top-saliency frames | 10/13 | 16/520 | missed |
| Saliency-guided event | 13/13 | 18/520 | recovered |
| Local saliency context | 10/13 | 12/520 | recovered |

表格的价值是让审稿人快速核对 Fig. 2 的主张。它也能防止过度解释：local saliency context 恢复 P0，但总体只有 10/13，不是最优 representation。

建议：该表可放在 Fig. 2 附近，或者作为 supplementary table。

## 9. Table：Policy Evidence

表路径：`paper/tables/acml_reviewer_v8/table_acml_v8_policy_evidence.tex`

该表总结 notify/stop policy：

| Policy | Notify recall | False notify | Stop recall | False stop |
| --- | --- | --- | --- | --- |
| Default threshold | 13/13 | 18/520 | 13/13 | 18/520 |
| High-recall threshold | 13/13 | 13/520 | 13/13 | 13/520 |
| Strict stop threshold | 11/13 | 9/520 | 11/13 | 9/520 |
| Layered policy | 13/13 | 13/520 | 11/13 | 9/520 |
| Balanced point | 13/13 | 13/520 | 13/13 | 13/520 |

该表清楚说明 layered policy 的 trade-off：保持 notify recall 为 13/13，同时将 stop false events 降到 9/520。它不应被描述为所有指标都最优，而应被描述为风险响应分层。

建议：该表与 Fig. 4 一起使用，用于解释 notify 和 stop 的分离。

## 10. Manifest 和 LaTeX 集成

相关文件：

- Figure manifest：`paper/figures/acml_reviewer_v8/acml_reviewer_v8_figure_manifest.csv`
- Table manifest：`paper/tables/acml_reviewer_v8/acml_reviewer_v8_table_manifest.csv`
- LaTeX snippet：`paper/latex/acml_reviewer_v8/acml_v8_figures_tables_snippets.tex`

Figure manifest 记录每张图的 SVG/PDF/PNG/TIFF 路径。Table manifest 记录两张 LaTeX 表。LaTeX snippet 已包含五张图和两张表的 `includegraphics` / `input` 调用，可作为后续 camera-ready 集成入口。

## 11. 建议写入论文的结果段落

可以考虑如下表述：

Saliency-guided event representation 在 13 个 held-out alarm events 的 LOAO 评估中恢复了全部告警事件，包括 fixed progress、uniform progress 和 top-saliency frames 均未恢复的 P0 hard alarm。在 full-recall operating point 下，该表示只需要 13/520 safe false alarms，低于 fixed progress、uniform progress、top-saliency frames 和 local saliency context，说明其在 rare-event recovery 和 safe false-alarm cost 之间提供了最有利的 trade-off。

## 12. 建议写入论文的限制段落

可以考虑如下表述：

这些结果应被解释为 development-stage rare-event evidence，而不是已认证的安全部署。Dropout stress 暴露出 beam/frame corruption 下的敏感性，hard-negative safe events 可获得接近告警阈值的高分，gap 等小型语义类别的 beam-head F1 仍然较低。此外，部署结果只支持 ONNX FP32 和 INT8 的 latency/size 报告，不支持 FP16 加速主张。

## 13. 后续分析检查清单

- Fig. 1a caption 必须说明 schematic is not to scale。
- Fig. 1a 中 `500/650/800 mm` 必须说明是 high-lift examples，而不是完整高度集合。
- Fig. 2 结果要同时强调 P0 recovery 和 13/13 LOAO recovery，不能只讲 P0。
- Fig. 3d 要作为 stress-test limitation 解释，不能说成全面鲁棒。
- Fig. 4a 若提到点位重合，需要说明视觉避让不改变 source coordinates。
- Fig. S1 不能宣称完整语义分割，尤其不能过度声称 gap 类别可靠。
- 所有数值主张都应能追溯到 `paper/figures/acml_reviewer_v8/source_data` 中的 CSV。
