# ProviderA + Label Studio 语义标注方案

## 结论

技术上可行，但应定位为：

1. ProviderA V4 Pro 只做 beam/span 语义预标注建议。
2. Label Studio 负责人工查看、修正和确认。
3. 只有经过人工确认并导回 `gold_labels` 的结果，才能作为语义 gold labels。

这不会改变既有 `alarm/safe` 事件级人工标签。当前要补的是 `container/chassis/wheel/ground/gap/noise/unknown` 这些 beam/span 级语义标签。

## 已生成产物

| 产物 | 路径 | 说明 |
| --- | --- | --- |
| Label Studio 导入任务 | `labels/label_studio_semantic/label_studio_tasks.json` | 315 个 keyframe 语义标注任务 |
| Label Studio 配置 | `labels/label_studio_semantic/label_config.xml` | TimeSeries span 标注 + PNG 参考图 + JSON 文本框 |
| profile CSV | `labels/label_studio_semantic/profiles` | 每个任务一个 720 beam profile |
| profile PNG | `labels/label_studio_semantic/images` | 每个任务一个带伪标签颜色的可视化图 |
| 本地规则预标注 | `labels/provider_a_semantic_prelables.jsonl` | 当前为 rule-only，315 行 |
| 启动脚本 | `scripts/run_label_studio_semantic.cmd` | 启动 Label Studio 并启用本地文件读取 |
| 导出回流脚本 | `scripts/91_import_label_studio_semantic_export.py` | 将 Label Studio export 转回 gold-label JSONL |

## 启动 Label Studio

```cmd
cmd /c scripts\run_label_studio_semantic.cmd
```

打开：

```text
http://localhost:8080
```

创建项目后：

1. 粘贴 `labels/label_studio_semantic/label_config.xml`。
2. 导入 `labels/label_studio_semantic/label_studio_tasks.json`。
3. 对 `semantic_spans` 做 span 标注；如果 TimeSeries span 工具不顺手，也可在 `gold_labels_json` 文本框填写 JSON。

推荐 JSON 格式：

```json
[
  {"start_beam_idx": 10, "end_beam_idx": 120, "label": "container"},
  {"start_beam_idx": 121, "end_beam_idx": 180, "label": "gap"}
]
```

## 可选 ProviderA API 预标注

不要把 API key 写入脚本、报告或 memory。只在当前 shell 中设置环境变量。

PowerShell 示例：

```powershell
$env:PROVIDER_API_KEY = '<your_provider_a_api_key>'
conda run -n atl_lidar --no-capture-output python -u scripts\90_provider_a_semantic_prelabeled_spans.py --config configs\paths.yaml --gold labels\gold_label_tasks.jsonl --pseudo labels\pseudo_labels.jsonl --out labels\provider_a_semantic_prelables_api_smoke.jsonl --limit-tasks 5 --use-api --model provider_a-v4-pro
conda run -n atl_lidar --no-capture-output python -u scripts\89_prepare_label_studio_semantic_tasks.py --config configs\paths.yaml --gold labels\gold_label_tasks.jsonl --pseudo labels\pseudo_labels.jsonl --prelabels labels\provider_a_semantic_prelables_api_smoke.jsonl --out-dir labels\label_studio_semantic_api_smoke --limit-tasks 5
```

smoke 通过后，再做 full：

```powershell
$env:PROVIDER_API_KEY = '<your_provider_a_api_key>'
conda run -n atl_lidar --no-capture-output python -u scripts\90_provider_a_semantic_prelabeled_spans.py --config configs\paths.yaml --gold labels\gold_label_tasks.jsonl --pseudo labels\pseudo_labels.jsonl --out labels\provider_a_semantic_prelables_api.jsonl --use-api --model provider_a-v4-pro
conda run -n atl_lidar --no-capture-output python -u scripts\89_prepare_label_studio_semantic_tasks.py --config configs\paths.yaml --gold labels\gold_label_tasks.jsonl --pseudo labels\pseudo_labels.jsonl --prelabels labels\provider_a_semantic_prelables_api.jsonl --out-dir labels\label_studio_semantic
```

## 标注完成后的回流

从 Label Studio 导出 JSON 后，假设文件保存为：

```text
labels\label_studio_semantic\label_studio_export.json
```

运行：

```cmd
conda run -n atl_lidar --no-capture-output python -u scripts\91_import_label_studio_semantic_export.py --config configs\paths.yaml --export labels\label_studio_semantic\label_studio_export.json --out labels\gold_label_tasks_completed.jsonl
conda run -n atl_lidar --no-capture-output python -u scripts\66_validate_pseudo_labels.py --config configs\paths.yaml --pseudo labels\pseudo_labels.jsonl --gold labels\gold_label_tasks_completed.jsonl
```

输出会更新：

```text
reports\pseudo_label_quality.md
reports\tables\table_pseudo_label_quality.csv
```

## 科学边界

- ProviderA 输出不是 gold label。
- Label Studio 中人工确认后的导出结果才是语义 gold label。
- 若人工验证显示 `container/chassis` 准确率不足，论文中只能保留 `gap/noise` 或高置信伪标签作为解释性证据。
- 语义 gold labels 只用于解释性和 semantic-motion 消融；事件级 `alarm/safe` 标签已经存在，不需要重新标。
