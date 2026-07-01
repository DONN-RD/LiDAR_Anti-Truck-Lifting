# ProviderA + ProviderB 冗余互补全自动语义标注方案

## 定位

当前阶段无法人工标注，因此可用 ProviderA V4 Pro 与 ProviderB 进行全自动冗余标注。但这类输出必须定义为 `auto_silver`，不是人工 `gold`。

建议规则：

1. ProviderA 与 ProviderB 在同一 beam 上标签一致时接受。
2. 两者冲突时默认降级为 `unknown`。
3. 对 `gap/noise`，如果原规则伪标签置信度 >= 0.8，可作为保守 rule guard 保留。
4. 输出可以进入后续 fixed-keyframe 训练/消融，但论文中必须写成 auto-silver semantic labels。

## 安全用法

不要把 API key 写入脚本、报告或 memory。只在当前 shell 中设置环境变量。

```powershell
$env:PROVIDER_API_KEY = '<your_provider_a_key>'
$env:PROVIDER_API_KEY = '<your_provider_b_key>'
```

如果使用 DashScope 环境变量，也可以设置：

```powershell
$env:PROVIDER_API_KEY = '<your_provider_b_or_dashscope_key>'
```

## API smoke

先只跑 3 个任务：

```powershell
conda run -n atl_lidar --no-capture-output python -u scripts\92_llm_semantic_ensemble_autolabel.py --config configs\paths.yaml --gold labels\gold_label_tasks.jsonl --pseudo labels\pseudo_labels.jsonl --out labels\semantic_silver_auto_labels_api_smoke.jsonl --raw-dir labels\llm_semantic_raw_api_smoke --providers provider_a provider_b --limit-tasks 3 --min-agreement 2 --provider_a-model provider_a-v4-pro --provider_b-model provider_b3.7-plus
```

脚本默认优先使用 `certifi` CA bundle，避免 Windows 证书库异常。如果仍遇到证书问题，可显式指定：

```powershell
conda run -n atl_lidar --no-capture-output python -c "import certifi; print(certifi.where())"
```

然后给 smoke 命令追加：

```text
--cafile D:\Anaconda\envs\atl_lidar\lib\site-packages\certifi\cacert.pem
```

`--ssl-no-verify` 只作为临时排障兜底，不建议用于正式结果生成。

如果 ProviderB API 平台不是 DashScope compatible endpoint，需要加：

```powershell
--provider_b-base-url '<your_provider_b_openai_compatible_base_url>'
```

## Full auto-silver

smoke 成功后运行：

```cmd
cmd /c scripts\run_llm_semantic_ensemble_autolabel.cmd
```

等价 Python 命令：

```powershell
conda run -n atl_lidar --no-capture-output python -u scripts\92_llm_semantic_ensemble_autolabel.py --config configs\paths.yaml --gold labels\gold_label_tasks.jsonl --pseudo labels\pseudo_labels.jsonl --out labels\semantic_silver_auto_labels.jsonl --raw-dir labels\llm_semantic_raw --providers provider_a provider_b --resume --min-agreement 2 --provider_a-model provider_a-v4-pro --provider_b-model provider_b3.7-plus
```

## 写回 Label Studio 格式

```powershell
conda run -n atl_lidar --no-capture-output python -u scripts\93_make_label_studio_auto_export.py --tasks labels\label_studio_semantic\label_studio_tasks.json --silver labels\semantic_silver_auto_labels.jsonl --out labels\label_studio_semantic_auto_export.json
conda run -n atl_lidar --no-capture-output python -u scripts\91_import_label_studio_semantic_export.py --config configs\paths.yaml --export labels\label_studio_semantic_auto_export.json --out labels\gold_label_tasks_auto_silver.jsonl
```

注意：`gold_label_tasks_auto_silver.jsonl` 只是为了兼容现有验证脚本字段名，其中 `label_type`/报告应明确为 auto-silver。

## 后续验证

```powershell
conda run -n atl_lidar --no-capture-output python -u scripts\66_validate_pseudo_labels.py --config configs\paths.yaml --pseudo labels\pseudo_labels.jsonl --gold labels\gold_label_tasks_auto_silver.jsonl
```

这个结果只能解释为 pseudo-vs-auto-silver consistency，不能解释为 pseudo-vs-human-gold accuracy。

## 已完成本地 dry-run smoke

| 项目 | 结果 |
| --- | --- |
| py_compile | pass |
| --help | pass |
| dry-run ensemble tasks | 3 |
| dry-run Label Studio export-like JSON | generated |
| dry-run import back to JSONL | generated |

## 2026-06-27 resume failure triage

- Current full output: `labels\semantic_silver_auto_labels.jsonl`.
- Completed rows before the interruption: 115/315.
- Next missing task: `safe:portatl_safe_0122::kf0`.
- The 315 task count is expected: 63 selected events times 5 keyframes.
- The interruption was `http.client.IncompleteRead` while reading a chunked HTTP response.
- Current evidence points to a transient transport/API stream interruption, not confirmed ProviderB quota exhaustion.
- Completed ProviderB failures are timeouts or SSL EOF; no 429/quota/balance/access/model-unavailable error has been observed in the saved rows.
- ProviderB fallback order now defaults to `provider_b3.7-plus,provider_b3.6-plus,provider_b-max`.
- The script switches ProviderB models automatically on quota/access/model errors.
- For aggressive fallback after any ProviderB failure, append `--provider_b-fallback-on-any-error`.

Recommended resume:

```cmd
cmd /c scripts\run_llm_semantic_ensemble_autolabel.cmd
```

If transient ProviderB failures continue:

```cmd
cmd /c scripts\run_llm_semantic_ensemble_autolabel.cmd --timeout-sec 150 --max-retries 3 --sleep-sec 0.5
```

If the priority is completion over keeping one ProviderB model fixed:

```cmd
cmd /c scripts\run_llm_semantic_ensemble_autolabel.cmd --provider_b-fallback-on-any-error
```

## Retry already-written failed-provider rows

The default `--resume` mode skips any task_id already present in
`labels\semantic_silver_auto_labels.jsonl`. If a row was written with a failed
provider, remove that row first so resume can rerun it.

Dry-run check:

```cmd
cmd /c scripts\prepare_llm_semantic_retry_failed_provider_b.cmd --dry-run
```

Apply retry preparation:

```cmd
cmd /c scripts\prepare_llm_semantic_retry_failed_provider_b.cmd
```

Current applied state on 2026-06-27:

- Backup: `labels\semantic_silver_auto_labels.jsonl.bak_20260627_115654`
- Rows after preparation: 110
- Remaining provider-failure rows: 0
- Next missing task for resume: task 88, `safe:portatl_safe_0073::kf2`

## 研究边界

- 可以用 auto-silver 支撑无法人工标注阶段的后续实验推进。
- 不能把 auto-silver 写成人工 gold。
- 若 ProviderA/ProviderB 一致率很低，应减少语义标签粒度，只保留 `gap/noise/unknown` 或使用语义标签作为解释性辅助。
- 后续 J7 fixed-keyframe 控制实验可以比较：无语义、规则伪语义、LLM auto-silver 语义。
