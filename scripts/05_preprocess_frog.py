"""Preprocess FROG H5 scans into normalized 1D tensors."""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import hashlib
from pathlib import Path
from typing import Dict, Iterable, List

import h5py
import numpy as np


MAX_RANGE_M = 61.0
INDEX_COLUMNS = [
    "scan_uid",
    "source_path",
    "tensor_path",
    "row_idx",
    "source_scan_idx",
    "split_hint",
    "split_value",
    "timestamp",
    "num_bins",
]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Convert FROG h5 scans to normalized tensor npz files.")
    parser.add_argument("--config", default="configs/paths.yaml", help="Path to paths.yaml.")
    parser.add_argument("--manifest", default="processed/frog_manifest.csv", help="FROG manifest CSV.")
    parser.add_argument("--limit-scans", type=int, default=None, help="Optional total scan cap for smoke runs.")
    return parser.parse_args()


def load_simple_yaml(path: Path) -> Dict[str, str]:
    data: Dict[str, str] = {}
    for line_no, raw_line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if ":" not in line:
            raise ValueError(f"Invalid config line {line_no}: {raw_line}")
        key, value = line.split(":", 1)
        value = value.strip()
        if (value.startswith('"') and value.endswith('"')) or (
            value.startswith("'") and value.endswith("'")
        ):
            value = value[1:-1]
        data[key.strip()] = value
    return data


def read_csv(path: Path) -> List[Dict[str, str]]:
    with path.open("r", newline="", encoding="utf-8-sig") as handle:
        return list(csv.DictReader(handle))


def scan_uid(source_path: str, scan_idx: int) -> str:
    digest = hashlib.sha1(f"{source_path}:{scan_idx}".encode("utf-8")).hexdigest()[:16]
    return f"frog_{digest}"


def normalize_scans(scans: np.ndarray) -> np.ndarray:
    x = np.asarray(scans, dtype=np.float32)
    x = np.nan_to_num(x, nan=0.0, posinf=MAX_RANGE_M, neginf=0.0)
    x = np.clip(x, 0.0, MAX_RANGE_M) / MAX_RANGE_M
    return x.astype(np.float32)


def write_index(path: Path, rows: List[Dict[str, str]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=INDEX_COLUMNS)
        writer.writeheader()
        writer.writerows(rows)


def table(headers: Iterable[str], rows: Iterable[Iterable[object]]) -> str:
    def clean(cell: object) -> str:
        return str(cell).replace("\n", " ").replace("|", "\\|")

    header_list = list(headers)
    lines = [
        "| " + " | ".join(header_list) + " |",
        "| " + " | ".join(["---"] * len(header_list)) + " |",
    ]
    for row in rows:
        lines.append("| " + " | ".join(clean(cell) for cell in row) + " |")
    return "\n".join(lines)


def main() -> int:
    args = parse_args()
    paths = load_simple_yaml(Path(args.config))
    processed_dir = Path(paths["processed_dir"])
    out_dir = processed_dir / "frog_tensors"
    out_dir.mkdir(parents=True, exist_ok=True)

    manifest_rows = read_csv(Path(args.manifest))
    arrays: List[np.ndarray] = []
    index_rows: List[Dict[str, str]] = []
    source_scan_indices: List[int] = []
    split_values: List[int] = []
    timestamps: List[float] = []
    sources: List[str] = []
    split_hints: List[str] = []
    total = 0

    for manifest_row in manifest_rows:
        if args.limit_scans is not None and total >= args.limit_scans:
            break
        source_path = manifest_row["path"]
        with h5py.File(source_path, "r") as handle:
            scans = handle["scans"]
            take = scans.shape[0]
            if args.limit_scans is not None:
                take = min(take, args.limit_scans - total)
            if take <= 0:
                continue
            x = normalize_scans(scans[:take])
            arrays.append(x)
            split_dataset = handle["split"][:take] if "split" in handle else np.full(take, -1)
            ts_dataset = handle["timestamps"][:take] if "timestamps" in handle else np.full(take, np.nan)
            for local_idx in range(take):
                source_scan_indices.append(local_idx)
                split_values.append(int(split_dataset[local_idx]))
                timestamps.append(float(ts_dataset[local_idx]))
                sources.append(source_path)
                split_hints.append(manifest_row.get("split_hint", ""))
            total += take

    if arrays:
        all_scans = np.concatenate(arrays, axis=0).astype(np.float32)
    else:
        all_scans = np.zeros((0, 720), dtype=np.float32)

    tensor_path = out_dir / "frog_scans.npz"
    np.savez_compressed(
        tensor_path,
        x=all_scans,
        source_scan_idx=np.asarray(source_scan_indices, dtype=np.int64),
        split_value=np.asarray(split_values, dtype=np.int16),
        timestamps=np.asarray(timestamps, dtype=np.float64),
        sources=np.asarray(sources),
        split_hints=np.asarray(split_hints),
    )

    for row_idx in range(all_scans.shape[0]):
        index_rows.append(
            {
                "scan_uid": scan_uid(sources[row_idx], source_scan_indices[row_idx]),
                "source_path": sources[row_idx],
                "tensor_path": str(tensor_path),
                "row_idx": str(row_idx),
                "source_scan_idx": str(source_scan_indices[row_idx]),
                "split_hint": split_hints[row_idx],
                "split_value": str(split_values[row_idx]),
                "timestamp": str(timestamps[row_idx]),
                "num_bins": str(all_scans.shape[1]),
            }
        )

    index_path = processed_dir / "frog_index.csv"
    write_index(index_path, index_rows)
    report_path = Path(paths["reports_dir"]) / "05_preprocess_frog.md"
    report = "\n".join(
        [
            "# FROG Preprocess",
            "",
            f"- Generated at: {dt.datetime.now().isoformat(timespec='seconds')}",
            f"- Output tensor: `{tensor_path}`",
            f"- Limit scans: `{args.limit_scans if args.limit_scans is not None else 'none'}`",
            "",
            "## Summary",
            "",
            table(
                ["Metric", "Value"],
                [
                    ("Scans", all_scans.shape[0]),
                    ("Bins", all_scans.shape[1] if all_scans.ndim == 2 else 0),
                    ("Source files used", len(set(sources))),
                    ("Range normalization", f"meters clipped to {MAX_RANGE_M}m then divided by {MAX_RANGE_M}"),
                ],
            ),
            "",
            "## Notes",
            "",
            "- H5 scans are read from the public FROG files and normalized to [0, 1].",
            "- NaN and -inf are mapped to 0; +inf is clipped to max range.",
            "- Raw FROG files were read only and not modified.",
        ]
    ) + "\n"
    report_path.write_text(report, encoding="utf-8")

    print(f"Wrote FROG tensor: {tensor_path} scans={all_scans.shape[0]}")
    print(f"Wrote FROG index: {index_path}")
    print(f"Wrote report: {report_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
