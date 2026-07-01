# K17 Deployment Reporting Update

## Deployment Artifact Summary

| artifact | precision | status | size MB | p50 ms | p95 ms | speedup vs torch | allowed claim |
| --- | --- | --- | --- | --- | --- | --- | --- |
| pytorch_fp32 | PyTorch FP32 | measured | 1.172323 | 9.157950 | 23.370515 |  | baseline runtime only |
| onnx_fp32 | ONNX FP32 | measured | 1.156022 | 4.832450 | 5.287670 | 1.895095 | latency and size reportable |
| onnx_fp16 | ONNX FP16 | unsupported |  |  |  |  | not generated; no speed claim |
| onnx_int8_qlinear | ONNX INT8 QLinear | measured | 0.325123 | 2.052800 | 3.315150 | 4.461199 | latency and size reportable |

## Interpretation

- ONNX FP32 latency can be reported only when the row status is measured.
- FP16 and INT8 speed must not be claimed when status is unsupported.
- INT8 QLinear artifact size may be reported if the artifact exists, but speed is reportable only after a successful runtime benchmark.
- This is CPU replay-artifact benchmarking, not online replay/live equivalence evidence.

## Outputs

- Table: `reports/tables/table_k17_deployment_saliency_tcn_smoke.csv`
- Raw report: `reports/k17_deployment_benchmark_raw_smoke.json`
- Figure: `<REPO_ROOT>\paper\figures\fig_k17_latency_boxplot_smoke.png`
