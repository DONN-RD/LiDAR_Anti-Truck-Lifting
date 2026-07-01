"""K17 deployment export and benchmark report for the saliency-k8 TCN model."""

from __future__ import annotations

import argparse
import importlib.util
import json
import statistics
import sys
import time
from pathlib import Path
from typing import Dict, Iterable, List, Optional

import numpy as np
import onnx
import onnxruntime as ort
import torch
from torch import nn

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.atl_lidar_next.common import append_status, markdown_table, read_csv, read_json, read_yaml, write_csv, write_text


FIELDS = [
    "artifact",
    "precision",
    "status",
    "source_run_dir",
    "artifact_path",
    "model_size_mb",
    "latency_p50_ms",
    "latency_p95_ms",
    "throughput_fps",
    "speedup_vs_torch_fp32",
    "max_abs_diff_vs_onnx_fp32",
    "allowed_claim",
    "error_type",
    "error",
]


class EventLogitWrapper(nn.Module):
    def __init__(self, model: nn.Module) -> None:
        super().__init__()
        self.model = model

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        logits, _semantic_logits = self.model(x)
        return logits


class TensorCalibrationReader:
    def __init__(self, samples: List[np.ndarray]) -> None:
        self.samples = list(samples)
        self.index = 0

    def get_next(self) -> Optional[Dict[str, np.ndarray]]:
        if self.index >= len(self.samples):
            return None
        sample = self.samples[self.index]
        self.index += 1
        return {"x": sample}

    def rewind(self) -> None:
        self.index = 0


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Export and benchmark K17 deployment artifacts.")
    parser.add_argument("--paths", default="configs/k11_k18_paths.yaml")
    parser.add_argument("--run-dir", default="runs/k12_keyframe_ablation_saliency_k8_tcn_seed0_fold00")
    parser.add_argument("--out-dir", default="runs/k11_best")
    parser.add_argument("--checkpoint", default="best.pt")
    parser.add_argument("--repeats", type=int, default=1000)
    parser.add_argument("--batch-size", type=int, default=1)
    parser.add_argument("--calibration-samples", type=int, default=16)
    parser.add_argument("--opset", type=int, default=17)
    parser.add_argument("--tag", default="", help="Optional output suffix, e.g. _smoke.")
    return parser.parse_args()


def load_train_module():
    path = ROOT / "scripts" / "100_train_semantic_multitask_atl.py"
    spec = importlib.util.spec_from_file_location("semantic_multitask_train_for_k17", path)
    if spec is None or spec.loader is None:
        raise ImportError(f"Cannot load {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def fmt(value: object, digits: int = 6) -> str:
    if value is None or value == "":
        return ""
    if isinstance(value, str):
        return value
    return f"{float(value):.{digits}f}"


def latency(samples_ms: List[float], batch_size: int) -> Dict[str, float]:
    if not samples_ms:
        return {"p50": 0.0, "p95": 0.0, "throughput": 0.0}
    p50 = float(np.percentile(samples_ms, 50))
    p95 = float(np.percentile(samples_ms, 95))
    return {
        "p50": p50,
        "p95": p95,
        "throughput": float(batch_size / max(p50 / 1000.0, 1e-12)),
    }


def fixed_x(x: np.ndarray, expected_keyframes: int) -> np.ndarray:
    x = np.asarray(x, dtype=np.float32)
    if x.ndim == 2 and x.shape == (expected_keyframes, 720):
        return x
    out = np.zeros((expected_keyframes, 720), dtype=np.float32)
    frames = min(expected_keyframes, x.shape[0] if x.ndim >= 1 else 0)
    beams = min(720, x.shape[1] if x.ndim == 2 else 0)
    if frames and beams:
        out[:frames, :beams] = x[:frames, :beams]
    return out


def load_samples(run_dir: Path, expected_keyframes: int, count: int) -> List[np.ndarray]:
    samples: List[np.ndarray] = []
    seen = set()
    for table_name in ["test_predictions.csv", "val_predictions.csv"]:
        for row in read_csv(run_dir / table_name):
            tensor_path = str(row.get("keyframe_tensor_path", ""))
            if not tensor_path or tensor_path in seen:
                continue
            seen.add(tensor_path)
            try:
                with np.load(tensor_path, allow_pickle=True) as data:
                    samples.append(fixed_x(np.asarray(data["x"], dtype=np.float32), expected_keyframes)[None, :, :])
            except Exception:
                continue
            if len(samples) >= count:
                return samples
    if not samples:
        samples.append(np.zeros((1, expected_keyframes, 720), dtype=np.float32))
    return samples


def load_model(run_dir: Path, checkpoint: str):
    train_mod = load_train_module()
    checkpoint_path = run_dir / checkpoint
    ckpt = torch.load(checkpoint_path, map_location="cpu", weights_only=False)
    ckpt_args = dict(ckpt.get("args", {}))
    model = train_mod.SemanticAwareATLModel(
        ckpt_args.get("mode", "event_only"),
        ckpt_args.get("model", "tcn"),
        int(ckpt_args.get("hidden", 64)),
        int(ckpt_args.get("latent", 128)),
    )
    model.load_state_dict(ckpt["model"])
    model.eval()
    return model, ckpt_args, ckpt


def export_fp32(model: nn.Module, ckpt_args: Dict[str, object], out_path: Path, opset: int) -> Dict[str, object]:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    expected_keyframes = int(ckpt_args.get("expected_keyframes", 8))
    wrapper = EventLogitWrapper(model).eval()
    dummy = torch.zeros((1, expected_keyframes, 720), dtype=torch.float32)
    with torch.no_grad():
        torch.onnx.export(
            wrapper,
            dummy,
            out_path,
            input_names=["x"],
            output_names=["logits"],
            dynamic_axes={"x": {0: "batch"}, "logits": {0: "batch"}},
            opset_version=opset,
        )
    onnx_model = onnx.load(str(out_path))
    onnx.checker.check_model(onnx_model)
    meta = {
        "source": "scripts/126_k17_deployment_report.py",
        "mode": ckpt_args.get("mode", ""),
        "model": ckpt_args.get("model", ""),
        "expected_keyframes": expected_keyframes,
        "opset": opset,
    }
    out_path.with_suffix(".onnx_export_report.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    return meta


def try_fp16(fp32_path: Path, out_path: Path) -> Dict[str, object]:
    spec = importlib.util.find_spec("onnxconverter_common")
    if spec is None:
        return {"status": "unsupported", "error_type": "MissingDependency", "error": "onnxconverter_common is not installed"}
    from onnxconverter_common import float16

    model = onnx.load(str(fp32_path))
    converted = float16.convert_float_to_float16(model, keep_io_types=True)
    onnx.save(converted, str(out_path))
    onnx.checker.check_model(onnx.load(str(out_path)))
    return {"status": "exported"}


def try_int8_qlinear(fp32_path: Path, out_path: Path, samples: List[np.ndarray]) -> Dict[str, object]:
    from onnxruntime.quantization import CalibrationDataReader, CalibrationMethod, QuantFormat, QuantType, quantize_static

    class Reader(TensorCalibrationReader, CalibrationDataReader):
        pass

    reader = Reader(samples)
    quantize_static(
        str(fp32_path),
        str(out_path),
        reader,
        quant_format=QuantFormat.QOperator,
        activation_type=QuantType.QUInt8,
        weight_type=QuantType.QInt8,
        calibrate_method=CalibrationMethod.MinMax,
        op_types_to_quantize=["Conv", "MatMul", "Gemm"],
    )
    onnx.checker.check_model(onnx.load(str(out_path)))
    return {"status": "exported"}


def benchmark_torch(model: nn.Module, x: torch.Tensor, repeats: int) -> List[float]:
    with torch.no_grad():
        for _ in range(min(20, max(1, repeats // 10))):
            _ = model(x)
        samples: List[float] = []
        for _ in range(repeats):
            start = time.perf_counter()
            _ = model(x)
            samples.append((time.perf_counter() - start) * 1000.0)
    return samples


def benchmark_onnx(path: Path, x: np.ndarray, repeats: int) -> tuple[List[float], np.ndarray]:
    session = ort.InferenceSession(str(path), providers=["CPUExecutionProvider"])
    feed = {"x": x}
    for _ in range(min(20, max(1, repeats // 10))):
        _ = session.run(None, feed)
    samples: List[float] = []
    out = session.run(None, feed)[0]
    for _ in range(repeats):
        start = time.perf_counter()
        out = session.run(None, feed)[0]
        samples.append((time.perf_counter() - start) * 1000.0)
    return samples, np.asarray(out)


def success_record(
    artifact: str,
    precision: str,
    path: Path,
    source_run_dir: Path,
    stats: Dict[str, float],
    torch_p50: Optional[float],
    diff: object,
    claim: str,
) -> Dict[str, object]:
    speedup = "" if torch_p50 is None or not stats["p50"] else torch_p50 / stats["p50"]
    return {
        "artifact": artifact,
        "precision": precision,
        "status": "measured",
        "source_run_dir": str(source_run_dir),
        "artifact_path": str(path),
        "model_size_mb": path.stat().st_size / (1024 * 1024),
        "latency_p50_ms": stats["p50"],
        "latency_p95_ms": stats["p95"],
        "throughput_fps": stats["throughput"],
        "speedup_vs_torch_fp32": speedup,
        "max_abs_diff_vs_onnx_fp32": diff,
        "allowed_claim": claim,
        "error_type": "",
        "error": "",
    }


def unsupported_record(
    artifact: str,
    precision: str,
    path: Path,
    source_run_dir: Path,
    error_type: str,
    error: str,
    claim: str,
) -> Dict[str, object]:
    return {
        "artifact": artifact,
        "precision": precision,
        "status": "unsupported",
        "source_run_dir": str(source_run_dir),
        "artifact_path": str(path),
        "model_size_mb": path.stat().st_size / (1024 * 1024) if path.exists() else "",
        "latency_p50_ms": "",
        "latency_p95_ms": "",
        "throughput_fps": "",
        "speedup_vs_torch_fp32": "",
        "max_abs_diff_vs_onnx_fp32": "",
        "allowed_claim": claim,
        "error_type": error_type,
        "error": error,
    }


def maybe_plot(rows: List[Dict[str, object]], figures_dir: Path, tag: str) -> str:
    measured = [row for row in rows if row.get("status") == "measured" and row.get("latency_p50_ms") not in {"", None}]
    if not measured:
        return ""
    try:
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except Exception as exc:  # pragma: no cover
        print(f"Plot skipped: {exc}", flush=True)
        return ""
    labels = [str(row["artifact"]) for row in measured]
    values = [float(row["latency_p50_ms"]) for row in measured]
    figures_dir.mkdir(parents=True, exist_ok=True)
    out = figures_dir / f"fig_k17_latency_boxplot{tag}.png"
    fig, ax = plt.subplots(figsize=(max(5.5, 1.1 * len(labels)), 3.8))
    ax.bar(labels, values, color="#3b6ea8")
    ax.set_ylabel("Latency p50 ms")
    ax.set_xlabel("Artifact")
    ax.grid(axis="y", alpha=0.25)
    for tick in ax.get_xticklabels():
        tick.set_rotation(20)
        tick.set_ha("right")
    fig.tight_layout()
    fig.savefig(out, dpi=180)
    plt.close(fig)
    return str(out)


def output_path(base: str, tag: str) -> Path:
    path = Path(base)
    if tag and not path.stem.endswith(tag):
        return path.with_name(path.stem + tag + path.suffix)
    return path


def write_report(path: Path, rows: List[Dict[str, object]], figure: str, tag: str) -> None:
    display_rows = [
        [
            row["artifact"],
            row["precision"],
            row["status"],
            fmt(row["model_size_mb"]),
            fmt(row["latency_p50_ms"]),
            fmt(row["latency_p95_ms"]),
            fmt(row["speedup_vs_torch_fp32"]),
            row["allowed_claim"],
        ]
        for row in rows
    ]
    lines = [
        "# K17 Deployment Reporting Update",
        "",
        "## Deployment Artifact Summary",
        "",
        markdown_table(
            ["artifact", "precision", "status", "size MB", "p50 ms", "p95 ms", "speedup vs torch", "allowed claim"],
            display_rows,
        ),
        "",
        "## Interpretation",
        "",
        "- ONNX FP32 latency can be reported only when the row status is measured.",
        "- FP16 and INT8 speed must not be claimed when status is unsupported.",
        "- INT8 QLinear artifact size may be reported if the artifact exists, but speed is reportable only after a successful runtime benchmark.",
        "- This is CPU replay-artifact benchmarking, not online replay/live equivalence evidence.",
        "",
        "## Outputs",
        "",
        f"- Table: `reports/tables/table_k17_deployment_saliency_tcn{tag}.csv`",
        f"- Raw report: `reports/k17_deployment_benchmark_raw{tag}.json`",
        f"- Figure: `{figure}`" if figure else "- Figure: not generated.",
        "",
    ]
    write_text(path, "\n".join(lines))


def main() -> int:
    args = parse_args()
    paths = read_yaml(args.paths)
    source_run_dir = Path(args.run_dir)
    out_dir = Path(args.out_dir)
    reports_dir = Path(str(paths.get("reports_dir", "reports")))
    tables_dir = Path(str(paths.get("tables_dir", "reports/tables")))
    figures_dir = Path(str(paths.get("figures_dir", "paper/figures")))
    model, ckpt_args, ckpt = load_model(source_run_dir, args.checkpoint)
    expected_keyframes = int(ckpt_args.get("expected_keyframes", 8))
    samples = load_samples(source_run_dir, expected_keyframes, max(1, args.calibration_samples))
    bench_x_np = samples[0].astype(np.float32)
    if args.batch_size != 1:
        bench_x_np = np.repeat(bench_x_np, args.batch_size, axis=0)
    bench_x_torch = torch.from_numpy(bench_x_np)
    wrapper = EventLogitWrapper(model).eval()

    out_dir.mkdir(parents=True, exist_ok=True)
    fp32_path = out_dir / "model.onnx"
    fp16_path = out_dir / "model_fp16.onnx"
    int8_path = out_dir / "model_int8_qlinear.onnx"
    export_meta = export_fp32(model, ckpt_args, fp32_path, args.opset)
    (out_dir / "source_run.json").write_text(
        json.dumps(
            {
                "source_run_dir": str(source_run_dir),
                "checkpoint": args.checkpoint,
                "mode": ckpt_args.get("mode", ""),
                "model": ckpt_args.get("model", ""),
                "expected_keyframes": expected_keyframes,
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    rows: List[Dict[str, object]] = []
    torch_samples = benchmark_torch(wrapper, bench_x_torch, args.repeats)
    torch_stats = latency(torch_samples, args.batch_size)
    torch_p50 = torch_stats["p50"]
    checkpoint_path = source_run_dir / args.checkpoint
    rows.append(
        success_record(
            "pytorch_fp32",
            "PyTorch FP32",
            checkpoint_path,
            source_run_dir,
            torch_stats,
            None,
            "",
            "baseline runtime only",
        )
    )

    fp32_samples, fp32_out = benchmark_onnx(fp32_path, bench_x_np, args.repeats)
    fp32_stats = latency(fp32_samples, args.batch_size)
    with torch.no_grad():
        torch_out = wrapper(bench_x_torch).detach().cpu().numpy()
    fp32_diff = float(np.max(np.abs(fp32_out - torch_out)))
    rows.append(
        success_record(
            "onnx_fp32",
            "ONNX FP32",
            fp32_path,
            source_run_dir,
            fp32_stats,
            torch_p50,
            fp32_diff,
            "latency and size reportable",
        )
    )

    try:
        fp16_export = try_fp16(fp32_path, fp16_path)
        try:
            fp16_samples, fp16_out = benchmark_onnx(fp16_path, bench_x_np, args.repeats)
            rows.append(
                success_record(
                    "onnx_fp16",
                    "ONNX FP16",
                    fp16_path,
                    source_run_dir,
                    latency(fp16_samples, args.batch_size),
                    torch_p50,
                    float(np.max(np.abs(fp16_out - fp32_out))),
                    "latency and size reportable",
                )
            )
        except Exception as exc:
            rows.append(unsupported_record("onnx_fp16", "ONNX FP16", fp16_path, source_run_dir, type(exc).__name__, str(exc), "artifact only; no speed claim"))
    except Exception as exc:
        rows.append(unsupported_record("onnx_fp16", "ONNX FP16", fp16_path, source_run_dir, type(exc).__name__, str(exc), "not generated; no speed claim"))
    else:
        if fp16_export.get("status") != "exported":
            rows[-1] = unsupported_record(
                "onnx_fp16",
                "ONNX FP16",
                fp16_path,
                source_run_dir,
                str(fp16_export.get("error_type", "Unsupported")),
                str(fp16_export.get("error", "")),
                "not generated; no speed claim",
            )

    try:
        try_int8_qlinear(fp32_path, int8_path, samples)
        try:
            int8_samples, int8_out = benchmark_onnx(int8_path, bench_x_np, args.repeats)
            rows.append(
                success_record(
                    "onnx_int8_qlinear",
                    "ONNX INT8 QLinear",
                    int8_path,
                    source_run_dir,
                    latency(int8_samples, args.batch_size),
                    torch_p50,
                    float(np.max(np.abs(int8_out - fp32_out))),
                    "latency and size reportable",
                )
            )
        except Exception as exc:
            rows.append(unsupported_record("onnx_int8_qlinear", "ONNX INT8 QLinear", int8_path, source_run_dir, type(exc).__name__, str(exc), "artifact size only; no speed claim"))
    except Exception as exc:
        rows.append(unsupported_record("onnx_int8_qlinear", "ONNX INT8 QLinear", int8_path, source_run_dir, type(exc).__name__, str(exc), "not generated; no speed claim"))

    tag = args.tag
    table_rows = []
    for row in rows:
        table_rows.append({field: fmt(row.get(field, "")) if field in {"model_size_mb", "latency_p50_ms", "latency_p95_ms", "throughput_fps", "speedup_vs_torch_fp32", "max_abs_diff_vs_onnx_fp32"} else row.get(field, "") for field in FIELDS})
    write_csv(tables_dir / f"table_k17_deployment_saliency_tcn{tag}.csv", table_rows, FIELDS)
    raw = {
        "repeats": args.repeats,
        "batch_size": args.batch_size,
        "calibration_samples": len(samples),
        "source_run_dir": str(source_run_dir),
        "out_dir": str(out_dir),
        "export_meta": export_meta,
        "rows": rows,
        "torch_samples_ms": torch_samples,
        "onnx_fp32_samples_ms": fp32_samples,
    }
    (reports_dir / f"k17_deployment_benchmark_raw{tag}.json").write_text(json.dumps(raw, indent=2) + "\n", encoding="utf-8")
    figure = maybe_plot(rows, figures_dir, tag)
    report_path = output_path("reports/k17_deployment_report.md", tag)
    write_report(report_path, rows, figure, tag)
    append_status(f"K17 deployment report generated: {report_path}, rows={len(rows)}")
    print(f"Wrote {report_path}")
    print(f"Wrote reports/tables/table_k17_deployment_saliency_tcn{tag}.csv")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
