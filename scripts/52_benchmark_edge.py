"""Benchmark ATL edge inference artifacts."""

from __future__ import annotations

import argparse
import csv
import json
import statistics
import sys
import time
from pathlib import Path
from typing import Dict, Iterable, List, Optional

import numpy as np
import onnxruntime as ort
import torch
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from atl_lidar.deploy import count_parameters, load_event_model_from_run


TABLE5_COLUMNS = [
    "Model",
    "Precision",
    "Params",
    "Model size MB",
    "Latency p50 ms",
    "Latency p95 ms",
    "Throughput FPS",
    "Memory MB",
    "Metric drop vs FP32",
]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Benchmark ATL edge inference latency.")
    parser.add_argument("--config", default="configs/paths.yaml", help="Path config YAML.")
    parser.add_argument("--onnx", default=None, help="Single ONNX model to benchmark.")
    parser.add_argument("--run-root", default=None, help="Run root containing model.onnx files.")
    parser.add_argument("--run-prefix", default=None, help="Only benchmark run directories starting with this prefix.")
    parser.add_argument("--repeats", type=int, default=50, help="Timed inference repeats.")
    parser.add_argument("--batch-size", type=int, default=1, help="Batch size for latency.")
    parser.add_argument("--checkpoint", default="best.pt", help="PyTorch checkpoint filename.")
    return parser.parse_args()


def load_paths(path: Path) -> Dict[str, object]:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def write_csv(path: Path, rows: List[Dict[str, object]], columns: Iterable[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(columns))
        writer.writeheader()
        writer.writerows(rows)


def csv_to_tex(csv_path: Path, tex_path: Path) -> None:
    with csv_path.open("r", newline="", encoding="utf-8-sig") as handle:
        rows = list(csv.DictReader(handle))
    if not rows:
        tex_path.write_text("% No rows\n", encoding="utf-8")
        return
    columns = list(rows[0].keys())
    lines = ["\\begin{tabular}{" + "l" * len(columns) + "}", "\\toprule"]
    lines.append(" & ".join(columns) + " \\\\")
    lines.append("\\midrule")
    for row in rows:
        lines.append(" & ".join(str(row[col]) for col in columns) + " \\\\")
    lines.extend(["\\bottomrule", "\\end{tabular}", ""])
    tex_path.parent.mkdir(parents=True, exist_ok=True)
    tex_path.write_text("\n".join(lines), encoding="utf-8")


def latency_stats(samples_ms: List[float], batch_size: int) -> Dict[str, float]:
    if not samples_ms:
        return {"p50_ms": 0.0, "p90_ms": 0.0, "p95_ms": 0.0, "throughput_fps": 0.0}
    p50 = float(np.percentile(samples_ms, 50))
    p90 = float(np.percentile(samples_ms, 90))
    p95 = float(np.percentile(samples_ms, 95))
    throughput = float(batch_size / max(p50 / 1000.0, 1e-12))
    return {"p50_ms": p50, "p90_ms": p90, "p95_ms": p95, "throughput_fps": throughput}


def benchmark_torch(run_dir: Path, checkpoint: str, batch_size: int, repeats: int) -> Dict[str, object] | None:
    if not (run_dir / checkpoint).exists() or not (run_dir / "args.json").exists():
        return None
    model, run_args, _checkpoint = load_event_model_from_run(run_dir, checkpoint, map_location="cpu")
    window_len = int(run_args.get("window_len", 32))
    x = torch.zeros((batch_size, window_len, 720), dtype=torch.float32)
    heights = torch.zeros((batch_size, window_len), dtype=torch.float32)
    model.eval()
    with torch.no_grad():
        for _ in range(min(10, max(1, repeats // 5))):
            _ = model(x, heights)
        samples: List[float] = []
        for _ in range(repeats):
            start = time.perf_counter()
            _ = model(x, heights)
            samples.append((time.perf_counter() - start) * 1000.0)
    stats = latency_stats(samples, batch_size)
    params = count_parameters(model)
    return {
        "model": run_dir.name,
        "precision": "PyTorch FP32",
        "params": params,
        "model_size_mb": (run_dir / checkpoint).stat().st_size / (1024 * 1024),
        "latency_samples_ms": samples,
        "latency": stats,
        "memory_mb": "",
        "metric_drop_vs_fp32": "",
        "approx_param_ops": params * window_len,
    }


def feed_for_session(session: ort.InferenceSession, batch_size: int, window_len: int) -> Dict[str, np.ndarray]:
    feed: Dict[str, np.ndarray] = {}
    for input_info in session.get_inputs():
        name = input_info.name
        if "height" in name:
            feed[name] = np.zeros((batch_size, window_len), dtype=np.float32)
        else:
            feed[name] = np.zeros((batch_size, window_len, 720), dtype=np.float32)
    return feed


def read_export_report(onnx_path: Path) -> Dict[str, object]:
    candidates = [
        onnx_path.with_suffix(".onnx_export_report.json"),
        onnx_path.parent / "model.onnx_export_report.json",
    ]
    for path in candidates:
        if path.exists():
            return json.loads(path.read_text(encoding="utf-8"))
    return {}


def benchmark_onnx(onnx_path: Path, precision: str, batch_size: int, repeats: int) -> Dict[str, object]:
    providers = ["CPUExecutionProvider"]
    session = ort.InferenceSession(str(onnx_path), providers=providers)
    report = read_export_report(onnx_path)
    window_len = int(report.get("window_len", 32))
    feed = feed_for_session(session, batch_size, window_len)
    for _ in range(min(10, max(1, repeats // 5))):
        _ = session.run(None, feed)
    samples: List[float] = []
    for _ in range(repeats):
        start = time.perf_counter()
        _ = session.run(None, feed)
        samples.append((time.perf_counter() - start) * 1000.0)
    params = int(report.get("parameters", 0) or 0)
    return {
        "model": onnx_path.parent.name,
        "precision": precision,
        "params": params,
        "model_size_mb": onnx_path.stat().st_size / (1024 * 1024),
        "latency_samples_ms": samples,
        "latency": latency_stats(samples, batch_size),
        "memory_mb": "",
        "metric_drop_vs_fp32": "",
        "approx_param_ops": params * window_len if params else "",
    }


def unsupported_record(onnx_path: Path, precision: str, error: Exception) -> Dict[str, object]:
    report = read_export_report(onnx_path)
    return {
        "model": onnx_path.parent.name,
        "precision": precision,
        "params": int(report.get("parameters", 0) or 0),
        "model_size_mb": onnx_path.stat().st_size / (1024 * 1024) if onnx_path.exists() else 0.0,
        "latency_samples_ms": [],
        "latency": {"p50_ms": "", "p90_ms": "", "p95_ms": "", "throughput_fps": ""},
        "memory_mb": "",
        "metric_drop_vs_fp32": f"unsupported: {type(error).__name__}",
        "error": str(error),
    }


def onnx_variants(onnx_path: Path) -> List[tuple[Path, str]]:
    variants = [(onnx_path, "ONNX FP32")]
    fp16 = onnx_path.with_name(onnx_path.stem + ".fp16.onnx")
    int8 = onnx_path.with_name(onnx_path.stem + ".int8.onnx")
    if fp16.exists():
        variants.append((fp16, "ONNX FP16"))
    if int8.exists():
        variants.append((int8, "ONNX INT8 PTQ"))
    return variants


def onnx_candidates(args: argparse.Namespace) -> List[Path]:
    if args.onnx:
        return [Path(args.onnx)]
    if args.run_root:
        output = []
        for path in sorted(Path(args.run_root).glob("*/model.onnx")):
            if args.run_prefix and not path.parent.name.startswith(args.run_prefix + "_"):
                continue
            output.append(path)
        return output
    raise ValueError("Provide --onnx or --run-root.")


def table_row(record: Dict[str, object]) -> Dict[str, str]:
    latency = record["latency"]
    def fmt(value: object, digits: int = 6) -> str:
        if value == "" or value is None:
            return ""
        return f"{float(value):.{digits}f}"

    return {
        "Model": str(record["model"]),
        "Precision": str(record["precision"]),
        "Params": str(record["params"]),
        "Model size MB": f"{float(record['model_size_mb']):.6f}",
        "Latency p50 ms": fmt(latency["p50_ms"]),
        "Latency p95 ms": fmt(latency["p95_ms"]),
        "Throughput FPS": fmt(latency["throughput_fps"], digits=3),
        "Memory MB": str(record["memory_mb"]),
        "Metric drop vs FP32": str(record["metric_drop_vs_fp32"]),
    }


def main() -> int:
    args = parse_args()
    paths = load_paths(Path(args.config))
    if args.batch_size != 1:
        print("Warning: edge latency is normally reported with batch-size 1.")

    records: List[Dict[str, object]] = []
    for onnx_path in onnx_candidates(args):
        run_dir = onnx_path.parent
        torch_record = benchmark_torch(run_dir, args.checkpoint, args.batch_size, args.repeats)
        if torch_record is not None:
            records.append(torch_record)
        for variant_path, precision in onnx_variants(onnx_path):
            try:
                records.append(benchmark_onnx(variant_path, precision, args.batch_size, args.repeats))
            except Exception as exc:
                print(f"Warning: {precision} benchmark unsupported for {variant_path}: {exc}")
                records.append(unsupported_record(variant_path, precision, exc))

        run_report_path = run_dir / "latency_report.json"
        run_records = [record for record in records if record["model"] == run_dir.name]
        run_report_path.write_text(json.dumps({"records": run_records}, indent=2) + "\n", encoding="utf-8")

    table_rows = [table_row(record) for record in records]
    table_path = Path(paths["reports_dir"]) / "tables" / "table5_deployment.csv"
    write_csv(table_path, table_rows, TABLE5_COLUMNS)
    tex_path = Path(paths["root"]) / "paper" / "tables" / "table5_deployment.tex"
    csv_to_tex(table_path, tex_path)
    report_path = Path(paths["reports_dir"]) / "52_benchmark_edge.json"
    report_path.write_text(
        json.dumps(
            {
                "repeats": args.repeats,
                "batch_size": args.batch_size,
                "run_prefix": args.run_prefix,
                "records": records,
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    print(f"Wrote deployment table: {table_path}")
    print(f"Wrote deployment TeX: {tex_path}")
    print(f"Wrote benchmark report: {report_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
