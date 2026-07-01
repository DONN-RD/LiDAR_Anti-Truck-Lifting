"""Quantize exported ONNX models for edge deployment checks."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Dict, Iterable, List, Optional

import yaml
from onnxruntime.quantization import QuantType, quantize_dynamic


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Quantize ATL ONNX models.")
    parser.add_argument("--config", default="configs/paths.yaml", help="Path config YAML.")
    parser.add_argument("--onnx", default=None, help="Single ONNX model to quantize.")
    parser.add_argument("--out", default=None, help="Output path for single ONNX quantization.")
    parser.add_argument("--run-root", default=None, help="Run root containing model.onnx files.")
    parser.add_argument("--run-prefix", default=None, help="Only quantize run directories starting with this prefix.")
    parser.add_argument("--method", default="int8_ptq", choices=["int8_ptq"], help="Quantization method.")
    return parser.parse_args()


def load_paths(path: Path) -> Dict[str, object]:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def onnx_candidates(run_root: Path, run_prefix: Optional[str] = None) -> Iterable[Path]:
    for path in sorted(run_root.glob("*/model.onnx")):
        if run_prefix and not path.parent.name.startswith(run_prefix + "_"):
            continue
        yield path


def quantize_one(onnx_path: Path, out_path: Path, method: str) -> Dict[str, object]:
    if method != "int8_ptq":
        raise ValueError(f"unsupported quantization method: {method}")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    quantize_dynamic(str(onnx_path), str(out_path), weight_type=QuantType.QInt8)
    return {
        "input": str(onnx_path),
        "output": str(out_path),
        "method": method,
        "input_size_mb": onnx_path.stat().st_size / (1024 * 1024),
        "output_size_mb": out_path.stat().st_size / (1024 * 1024),
    }


def main() -> int:
    args = parse_args()
    paths = load_paths(Path(args.config))
    records: List[Dict[str, object]] = []
    if args.onnx:
        onnx_path = Path(args.onnx)
        out_path = Path(args.out) if args.out else onnx_path.with_name(onnx_path.stem + ".int8.onnx")
        records.append(quantize_one(onnx_path, out_path, args.method))
    elif args.run_root:
        for onnx_path in onnx_candidates(Path(args.run_root), args.run_prefix):
            records.append(
                quantize_one(
                    onnx_path,
                    onnx_path.with_name(onnx_path.stem + ".int8.onnx"),
                    args.method,
                )
            )
    else:
        raise ValueError("Provide --onnx or --run-root.")

    report_path = Path(paths["reports_dir"]) / "51_quantize_onnx.json"
    report_path.write_text(json.dumps({"quantized": records}, indent=2) + "\n", encoding="utf-8")
    for record in records:
        print(f"Wrote quantized ONNX: {record['output']}")
    print(f"Wrote quantization report: {report_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
