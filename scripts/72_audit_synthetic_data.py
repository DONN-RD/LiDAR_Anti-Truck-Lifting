"""Audit generated synthetic counterfactual data."""

from __future__ import annotations

import argparse
from collections import Counter
from pathlib import Path

import numpy as np

from next_phase_utils import markdown_table, read_csv, write_csv, write_text


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Audit ATL synthetic counterfactual tensors.")
    parser.add_argument("--config", default="configs/paths.yaml")
    parser.add_argument("--synthetic", default="processed/synthetic_counterfactuals_smoke")
    parser.add_argument("--out-report", default="reports/synthetic_data_audit.md")
    parser.add_argument("--out-table", default="reports/tables/table_synthetic_data_audit.csv")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    synthetic_dir = Path(args.synthetic)
    manifest_path = synthetic_dir / "manifest.csv"
    rows = read_csv(manifest_path)
    class_counts = Counter(row.get("class_label", "") for row in rows)
    method_counts = Counter(row.get("generation_method", "") for row in rows)
    shape_counts = Counter()
    bad_files = []
    for row in rows:
        path = Path(str(row.get("synthetic_path", "")))
        if not path.exists():
            bad_files.append(str(path))
            continue
        try:
            data = np.load(path, allow_pickle=True)
            x = np.asarray(data["x"])
            shape_counts[str(tuple(x.shape))] += 1
            if str(data.get("training_only", "False")) not in {"True", "true", "1"}:
                bad_files.append(str(path))
        except Exception:
            bad_files.append(str(path))
    table_rows = [
        {"item": "synthetic_rows", "value": len(rows)},
        {"item": "bad_files", "value": len(bad_files)},
        {"item": "class_counts", "value": dict(class_counts)},
        {"item": "method_counts", "value": dict(method_counts)},
        {"item": "shape_counts", "value": dict(shape_counts)},
    ]
    write_csv(Path(args.out_table), table_rows, ["item", "value"])
    status = "PASS" if rows and not bad_files else "CHECK"
    report = "\n".join(
        [
            "# Synthetic Data Audit",
            "",
            f"- Status: {status}",
            f"- Synthetic directory: `{synthetic_dir}`",
            f"- Manifest rows: {len(rows)}",
            f"- Bad or non-training-only files: {len(bad_files)}",
            "",
            "## Counts",
            "",
            markdown_table(["item", "value"], [(row["item"], row["value"]) for row in table_rows]),
            "",
            "## Boundary",
            "",
            "- Synthetic data is permitted only for training augmentation.",
            "- Validation and test evidence must use real held-out ATL events only.",
            "- This audit checks artifact hygiene; it does not prove that augmentation improves real-event performance.",
            "",
        ]
    )
    write_text(Path(args.out_report), report)
    print(f"Wrote {args.out_report}")
    print(f"Wrote {args.out_table}")
    print(f"Status: {status}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
