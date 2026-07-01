# K17 Deployment Reporting Update

## Deployment Artifact Summary

| artifact | precision | status | size MB | p50 ms | p95 ms | speedup vs torch | allowed claim |
| --- | --- | --- | --- | --- | --- | --- | --- |
| pytorch_fp32 | PyTorch FP32 | measured | 1.172323 | 6.278750 | 6.875795 |  | baseline runtime only |
| onnx_fp32 | ONNX FP32 | measured | 1.156022 | 1.685750 | 4.425370 | 3.724603 | latency and size reportable |
| onnx_fp16 | ONNX FP16 | unsupported |  |  |  |  | not generated; no speed claim |
| onnx_int8_qlinear | ONNX INT8 QLinear | measured | 0.325122 | 1.470550 | 2.131970 | 4.269661 | latency and size reportable |

## Interpretation

- ONNX FP32 latency can be reported only when the row status is measured.
- FP16 and INT8 speed must not be claimed when status is unsupported.
- INT8 QLinear artifact size may be reported if the artifact exists, but speed is reportable only after a successful runtime benchmark.
- This is CPU replay-artifact benchmarking, not online replay/live equivalence evidence.

## Outputs

- Table: `reports/tables/table_k17_deployment_saliency_tcn.csv`
- Raw report: `reports/k17_deployment_benchmark_raw.json`
- Figure: `<REPO_ROOT>\paper\figures\fig_k17_latency_boxplot.png`
