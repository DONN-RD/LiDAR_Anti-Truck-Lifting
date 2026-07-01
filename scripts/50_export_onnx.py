"""Export ATL event detectors to ONNX."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Dict, Iterable, List, Optional

import onnx
import torch
import yaml
from torch import nn

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from atl_lidar.deploy import count_parameters, load_event_model_from_run


class ExportWrapper(nn.Module):
    """Keep both model inputs visible in ONNX even if height is unused."""

    def __init__(self, model: nn.Module) -> None:
        super().__init__()
        self.model = model

    def forward(self, x: torch.Tensor, heights: torch.Tensor) -> torch.Tensor:
        logits = self.model(x, heights)
        return logits + heights.sum(dim=1) * 0.0


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Export ATL event detector checkpoints to ONNX.")
    parser.add_argument("--config", default="configs/paths.yaml", help="Path config YAML.")
    parser.add_argument("--run-dir", default=None, help="Single run directory to export.")
    parser.add_argument("--out", default=None, help="Output ONNX path for single-run export.")
    parser.add_argument("--checkpoint", default="best.pt", help="Checkpoint filename.")
    parser.add_argument("--select-best", action="store_true", help="Export every run under --run-root with a checkpoint.")
    parser.add_argument("--run-root", default="runs", help="Run root for --select-best.")
    parser.add_argument("--run-prefix", default=None, help="Only export run directories starting with this prefix.")
    parser.add_argument("--opset", type=int, default=17, help="ONNX opset version.")
    return parser.parse_args()


def load_paths(path: Path) -> Dict[str, object]:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def is_event_run(path: Path) -> bool:
    args_path = path / "args.json"
    if not args_path.exists():
        return False
    try:
        payload = json.loads(args_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return False
    return "model" in payload


def candidate_run_dirs(run_root: Path, checkpoint: str, run_prefix: Optional[str] = None) -> Iterable[Path]:
    for path in sorted(run_root.iterdir()):
        if run_prefix and not path.name.startswith(run_prefix + "_"):
            continue
        if path.is_dir() and (path / checkpoint).exists() and is_event_run(path):
            yield path


def export_one(run_dir: Path, out_path: Path, checkpoint_name: str, opset: int) -> Dict[str, object]:
    model, run_args, _checkpoint = load_event_model_from_run(run_dir, checkpoint_name, map_location="cpu")
    if hasattr(torch.backends, "mha") and hasattr(torch.backends.mha, "set_fastpath_enabled"):
        torch.backends.mha.set_fastpath_enabled(False)
    model.eval()
    window_len = int(run_args.get("window_len", 32))
    wrapper = ExportWrapper(model).eval()
    x = torch.zeros((1, window_len, 720), dtype=torch.float32)
    heights = torch.zeros((1, window_len), dtype=torch.float32)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    print(f"[onnx] exporting {run_dir} -> {out_path}", flush=True)
    with torch.no_grad():
        torch.onnx.export(
            wrapper,
            (x, heights),
            out_path,
            input_names=["x", "heights"],
            output_names=["logits"],
            dynamic_axes={"x": {0: "batch"}, "heights": {0: "batch"}, "logits": {0: "batch"}},
            opset_version=opset,
        )
    onnx_model = onnx.load(str(out_path))
    onnx.checker.check_model(onnx_model)
    params = count_parameters(model)
    report = {
        "run_dir": str(run_dir),
        "checkpoint": checkpoint_name,
        "onnx": str(out_path),
        "model": run_args.get("model", ""),
        "window_len": window_len,
        "input_shape_x": [1, window_len, 720],
        "input_shape_heights": [1, window_len],
        "parameters": params,
        "model_size_mb": out_path.stat().st_size / (1024 * 1024),
        "opset": opset,
    }
    (out_path.with_suffix(".onnx_export_report.json")).write_text(
        json.dumps(report, indent=2) + "\n",
        encoding="utf-8",
    )
    print(f"[onnx] exported {out_path}", flush=True)
    return report


def main() -> int:
    args = parse_args()
    paths = load_paths(Path(args.config))
    reports: List[Dict[str, object]] = []
    failures: List[Dict[str, str]] = []
    if args.select_best:
        run_root = Path(args.run_root)
        for run_dir in candidate_run_dirs(run_root, args.checkpoint, args.run_prefix):
            try:
                reports.append(export_one(run_dir, run_dir / "model.onnx", args.checkpoint, args.opset))
            except Exception as exc:
                failure = {"run_dir": str(run_dir), "error_type": type(exc).__name__, "error": str(exc)}
                failures.append(failure)
                print(f"[onnx] warning: failed to export {run_dir}: {type(exc).__name__}: {exc}", flush=True)
    else:
        if not args.run_dir:
            raise ValueError("--run-dir is required unless --select-best is used.")
        run_dir = Path(args.run_dir)
        out_path = Path(args.out) if args.out else run_dir / "model.onnx"
        reports.append(export_one(run_dir, out_path, args.checkpoint, args.opset))

    report_path = Path(paths["reports_dir"]) / "50_onnx_export.json"
    report_path.write_text(json.dumps({"exports": reports, "failures": failures}, indent=2) + "\n", encoding="utf-8")
    for report in reports:
        print(f"Wrote ONNX: {report['onnx']}")
    if failures:
        print(f"ONNX export warnings: {len(failures)} failed run(s); see {report_path}")
    if args.select_best and not reports:
        raise RuntimeError("No ONNX exports succeeded.")
    print(f"Wrote export report: {report_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
