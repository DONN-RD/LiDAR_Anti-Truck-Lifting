# Deployment Backend Report

| method | precision | n_rows | mean_latency_p50_ms | std_latency_p50_ms | mean_latency_p95_ms | unsupported_rows | status |
| --- | --- | --- | --- | --- | --- | --- | --- |
| cnn1d | ONNX FP32 | 3 | 26.137116666666667 | 0.10832973199142196 | 37.512591666666665 | 0 | measured |
| cnn1d | ONNX INT8 PTQ | 3 | 0.0 | 0.0 | 0.0 | 3 | unsupported |
| cnn1d | PyTorch FP32 | 3 | 72.62775 | 2.9381475018283236 | 86.84605666666666 | 0 | measured |

## Interpretation

- ONNX FP32 has measured latency benefits in the existing benchmark table.
- ONNX INT8 PTQ rows are unsupported where ConvInteger is not implemented by the runtime.
- Do not claim INT8 speedup unless a supported QLinear/QDQ backend benchmark succeeds.
